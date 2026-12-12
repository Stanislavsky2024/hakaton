from flask import Blueprint, jsonify, request
from flask_pydantic import validate
from .schemas import *
from . import services

from flask_jwt_extended import jwt_required, get_jwt_identity

from ...errors import AppError, HttpCode

bp = Blueprint("auth", __name__)

@bp.post("/register")
@validate()
def register(body: User):
    temp_token = services.register_user(
        login=body.login,
        password=body.password,
    )
    return jsonify({"temp_token": temp_token,"message": "Требуется верификация по email"}), 201


                        

@bp.post("/verify")
@validate()
def verify(body: VerifyCode):
    result = services.verify_user(
        temp_token=body.temp_token,
        verify_code=body.verify_code,
    )
    return jsonify(result), 200



@bp.post("/login")
@validate()
def login(body: User):
    return jsonify(services.login_user(
                        login=body.login,
                        password=body.password
        )), 200
    
@bp.post("/logout")
@validate()
@jwt_required()
def logout(body: Token):
    id = int(get_jwt_identity())

    services.logout_user(refresh_token=body.refresh_token,
                             id=id)
    return jsonify({"message": "Выход выполнен успешно"}), 200


@bp.post("/refresh")
@validate()
def refresh(body: Token):
    return jsonify(services.refresh_user(refresh_token=body.refresh_token)), 200


@bp.post("/change-password")
@validate()
@jwt_required()
def change_password(body: Passwords):
    id = int(get_jwt_identity())
    return jsonify(services.change_user_password(id=id,
                                                 old_password=body.old_password,
                                                 new_password=body.new_password)), 200


@bp.post("reset-password")
def reset_password():
    data = request.get_json(silent=True)
    if not data:
        raise AppError(HttpCode.BadRequest, "Пустой json")
    login = data.get("login")
    reset_code = data.get("reset_code")
    new_password = data.get("new_password")
    temp_token = data.get("temp_token")
    if not reset_code:
        return jsonify(services.send_reset_code(login=login)), 200
    else:
        return jsonify(services.set_password(login=login,
                                             reset_code=reset_code,
                                             new_password=new_password,
                                             temp_token=temp_token)), 200
