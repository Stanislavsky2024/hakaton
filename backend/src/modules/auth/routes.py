from flask import Blueprint, jsonify
from flask_pydantic import validate
from .schemas import User
from . import services

bp = Blueprint("auth", __name__)

@bp.post("/register")
@validate()
def register(body: User):
    try:
        user = services.register_user(
            login=body.login,
            password=body.password,
        )
        return jsonify(user), 201
    
    except services.UserAlreadyExistsError as e:
        return jsonify({"error": str(e)}), 409
            
