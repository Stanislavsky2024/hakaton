import secrets

from flask import current_app
from flask_jwt_extended import create_access_token, create_refresh_token
from werkzeug.security import check_password_hash, generate_password_hash

from ... import repositories
from ...errors import AppError, HttpCode

from .mailer import send_mail

class DataBaseError(Exception):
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
        raise AppError(HttpCode.NotFound, "Пользователь с указанной почтой не найден в списках НГУ")
    
    if user.password_hash is not None:
        raise AppError(HttpCode.Conflict, "Аккаунт уже активирован")
    
    hashed_password = generate_password_hash(password)
    
    verify_code = f"{secrets.randbelow(1_000_000):06d}"


    # print(verify_code, flush=True)


    # отправить письмо
    send_mail(login, "Verify code", f"Уважаемый {user.full_name}, ваш код подтверждения: {verify_code}")

    
    temp_token = secrets.token_urlsafe(32)
    # print(temp_token, flush=True)
    
    # сохраняем в redis

    repositories.set_temporary_id(redis, temp_token, {"login": login,
                                                      "password": hashed_password,
                                                      "saved_code": verify_code})
    
    return temp_token



def verify_user(temp_token: str, verify_code: str) -> dict:
    db = current_app.config['db']
    redis = current_app.extensions['redis']

    # print(temp_token, flush=True)
    
    user = repositories.return_temporary_id_data(redis, temp_token) # REDIS
    if user is None:
        raise AppError(HttpCode.NotFound, "Пользователь с указанной почтой не найден в списках НГУ")
    
    saved_code = user["saved_code"]


    if saved_code != verify_code:
        # print(1, saved_code, verify_code, flush=True)
        raise AppError(HttpCode.BadRequest,"Неверный или просроченный код подтверждения")
    

    

    
    user_unauthorized = repositories.get_user_by_login(db, user["login"])
    if user_unauthorized is None:
        raise AppError(HttpCode.BadRequest, "Неверный пользователь")
    
    id = user_unauthorized.id
    role = user_unauthorized.role

    tokens = _generate_tokens(identity=str(id))
    
    repositories.activate_user_account(db, id, user["password"])
    
    return {"message": "Аккаунт успешно активирован", "roles": role, **tokens}




def login_user(login: str, password: str) -> dict:
    db = current_app.config['db']
    redis = current_app.extensions['redis']
    user = repositories.get_user_by_login(db, login)
    
    if user is None:
        raise AppError(HttpCode.NotFound, "Пользователь с указанной почтой не найден в списках НГУ")
    
    
    if user.password_hash is None:
        raise AppError(HttpCode.Forbidden, "Аккаунт ещё не активирован. Подтвердите email")
    
    if not check_password_hash(user.password_hash, password):
        raise AppError(HttpCode.Unauthorized, "Неверный пароль")
        
    
    access_token = create_access_token(identity=str(user.id))
    refresh_token = create_refresh_token(identity=str(user.id))

    payload = user.model_dump()


    payload['access_token'] = access_token
    payload['id'] = str(payload['id'])
    payload['role'] = "NOTHING"

    repositories.set_access_token(redis, access_token, payload)
    repositories.set_refresh_token(redis, refresh_token, payload)

    
    return {"roles": user.role, "access_token": access_token, "refresh_token": refresh_token}
    

def logout_user(refresh_token: str, id: int):
    db = current_app.config['db']
    redis = current_app.extensions['redis']
    user = repositories.get_user_by_id(db, id)

    if user is None:
        raise AppError(HttpCode.NotFound, "Пользователь не найден в списках НГУ")

    repositories.revoke_access_token(redis, repositories.return_refresh_token_data(redis, refresh_token)['access_token'])
    repositories.revoke_refresh_token(redis, refresh_token)


def refresh_user(refresh_token: str) -> dict:
    redis = current_app.extensions['redis']
    is_revoked = repositories.is_refresh_revoked(redis, refresh_token)
    if is_revoked is None:
        raise AppError(HttpCode.InternalServerError, "Ошибка базы данных")
    if is_revoked:
        raise AppError(HttpCode.Unauthorized, "Refresh-token недействителен, истёк или был отозван")


    user = repositories.return_refresh_token_data(redis, refresh_token)
    id = user['id']

    access_token = create_access_token(identity=str(id))
    user['access_token'] = access_token
    repositories.set_access_token(redis, access_token, user)

    repositories.revive_refresh_token(redis, refresh_token)

    return {"access_token": access_token}


def change_user_password(id: int, old_password: str, new_password: str) -> dict:
    db = current_app.config['db']
    user = repositories.get_user_by_id(db, id)

    if user is None:
        raise AppError(HttpCode.Unauthorized, "Нужно войти в аккаунт")


    user = repositories.get_user_by_login(db, user.login)


    if user.password_hash is None:
        raise AppError(HttpCode.Forbidden, "Аккаунт ещё не активирован. Подтвердите email")

    if not check_password_hash(user.password_hash, old_password):
        raise AppError(HttpCode.Unauthorized, "Неверный текущий пароль")

    if check_password_hash(user.password_hash, new_password):
        raise AppError(HttpCode.UnprocessableEntity, "Новый пароль должен отличаться от старого и содержать минимум 8 символов")

    if not repositories.update_user_password(db, id, generate_password_hash(new_password)):
        raise AppError(HttpCode.InternalServerError, "Возникла ошибка при обращении к бд")

    return {"message": "Пароль успешно сменён"}



def send_reset_code(login: str):
    db = current_app.config['db']
    redis = current_app.extensions['redis']
    user = repositories.get_user_by_login(db, login)

    if user is None:
        raise AppError(HttpCode.NotFound, "Пользователь с такой почтой не найден")

    if user.password_hash is None:
        raise AppError(HttpCode.Forbidden, "Аккаунт ещё не активирован. Подтвердите email")

    reset_code = f"{secrets.randbelow(1_000_000):06d}"

    send_mail(login, "Password reset", f"Уважаемый {user.full_name}, ваш код для сброса пароля: {reset_code}")

    temp_token = secrets.token_urlsafe(32)

    repositories.set_temporary_id(redis, temp_token, {"reset_code": reset_code})

    return {"message": "Письмо с кодом отправлено на почту", "temp_token": temp_token}


def set_password(login: str, reset_code: str, new_password: str, temp_token: str):
    db = current_app.config['db']
    redis = current_app.extensions['redis']
    user = repositories.get_user_by_login(db, login)

    if user is None:
        raise AppError(HttpCode.NotFound, "Пользователь с такой почтой не найден")

    saved_code = repositories.return_temporary_id_data(redis, temp_token)

    if saved_code is None:
        raise AppError(HttpCode.BadRequest, "Просроченный код подтверждения")

    saved_code = saved_code['reset_code']

    if saved_code != reset_code:
        raise AppError(HttpCode.BadRequest, "Неверный код подтверждения")

    id = user.id
    if not repositories.update_user_password(db, id, generate_password_hash(new_password)):
        raise AppError(HttpCode.InternalServerError, "Ошибка при обращении к БД")

    return {"message": "Пароль успешно восстановлен"}
