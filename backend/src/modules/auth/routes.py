from flask import Blueprint, jsonify
from flask_pydantic import validate
from .schemas import User, VerifyCode
from . import services

bp = Blueprint("auth", __name__)

@bp.post("/register")
@validate()
def register(body: User):
    try:
        temp_token = services.register_user(
            login=body.login,
            password=body.password,
        )
        return jsonify({"temp_token": temp_token,"message": "Требуется верификация по email"}), 201
    

    except services.NotFoundError as e:
        return jsonify({"error": "NotFound",
                        "message": "Пользователь с указанной почтой не найден в списках НГУ"}), 404
                     
    except services.ConflictError as e:
        return jsonify({"error": "Conflict",
                        "message": "Аккаунт уже активирован"}), 409

                        

@bp.post("/verify")
@validate()
def verify(body: VerifyCode):
    try:
        result = services.verify_user(
            temp_token=body.temp_token,
            verify_code=body.verify_code,
        )
        return jsonify(result), 200
    except services.BadRequestError as e:
        return jsonify({
                       "error": "BadRequest",
                       "message": "Неверный или просроченный код подтверждения",
            }), 400


@bp.post("/login")
@validate()
def login(body: User):
    try:
        return jsonify(services.login_user(
                        login=body.login,
                        password=body.password
        )), 200
    except services.Unauthorized as e:
        return jsonify({"error": "Unauthorized",
                        "message": "Неверный пароль"}), 401
    except services.Forbidden as e:
        return jsonify({"error": "Forbidden",
                        "message": "Аккаунт ещё не активирован. Подтвердите email"}), 403
                        
    except services.NotFoundError as e:
        return jsonify({"error": "NotFound",
                        "message": "Пользователь с указанной почтой не найден в списках НГУ"}), 404
    
