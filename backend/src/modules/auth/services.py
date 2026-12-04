from .schemas import User
from werkzeug.security import generate_password_hash, check_password_hash
from flask_jwt_extended import create_access_token, create_refresh_token
from flask import current_app

import secrets

from ... import repositories as repositories

    
class NotFoundError(Exception):
    pass


class BadRequestError(Exception):
    pass


class ConflictError(Exception):
    pass
    
    
class Forbidden(Exception):
    pass
    
    
class Unauthorized(Exception):
    pass



def _generate_tokens(identity: str) -> dict:
    return {
        "access_token": create_access_token(identity=identity),
        "refresh_token": create_refresh_token(identity=identity),
    }



def register_user(login: str, password: str):
    # проверка, что пользователь с такой почтой уже зарегистрирован
    db = current_app.config['db']
    redis = current_app.extensions['redis']
    user = repositories.get_user_by_login(db, login)
    if user is None:
        raise NotFoundError("Пользователь с указанной почтой не найден в списках НГУ")
    
    if user.password_hash is not None:
        raise ConflictError("Аккаунт уже активирован")
    
    hashed_password = generate_password_hash(password)
    
    verify_code = f"{secrets.randbelow(1_000_000):06d}"
    
    # отправить письмо
    
    temp_token = secrets.token_urlsafe(32)
    
    # сохраняем в redis
    repositories.set_temporary_id(redis, temp_token, {"login": login,
                                                      "password": hashed_password,
                                                      "saved_code": verify_code})
    
    return temp_token



def verify_user(temp_token: str, verify_code: str) -> dict:
    db = current_app.config['db']
    redis = current_app.extensions['redis']
    
    user = repositories.return_temporary_id_data(redis, temp_token) # REDIS
    if user is None:
        raise BadRequestError("Неверный пользователь")
    
    saved_code = user["saved_code"]


    if saved_code != verify_code:
        raise BadRequestError("Неверный или просроченный код подтверждения")
    

    
    tokens = _generate_tokens(identity=user["login"])
    
    user_unauthorized = repositories.get_user_by_login(db, user["login"])
    if user_unauthorized is None:
        raise BadRequestError("Неверный пользователь")
    
    id = user_unauthorized.id
    role = user_unauthorized.role
    
    repositories.activate_user_account(db, id, user["password"])
    
    return {"message": "Аккаунт успешно активирован", "role": role, **tokens}




def login_user(login: str, password: str) -> dict:
    db = current_app.config['db']
    redis = current_app.extensions['redis']
    user = repositories.get_user_by_login(db, login)
    
    if user is None:
        raise NotFoundError("Пользователь с указанной почтой не найден в списках НГУ")
    
    
    if user.password_hash is None:
        raise Forbidden("Аккаунт ещё не активирован. Подтвердите email")
    
    if not check_password_hash(user.password_hash, password):
        raise Unauthorized("Неверный пароль")
        
    
    access_token = create_access_token(identity=login)
    refresh_token = create_refresh_token(identity=login)

    payload = user.model_dump()
    
    repositories.set_access_token(redis, access_token, payload)
    repositories.set_refresh_token(redis, refresh_token, payload)
    
    return {"role": user.role, "access_token": access_token, "refresh_token": refresh_token}
    
