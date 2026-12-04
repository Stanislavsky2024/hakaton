from .schemas import User
from werkzeug.security import generate_password_hash


class UserAlreadyExistsError(Exception):
    pass


def register_user(login: str, password: str):
    # проверка, что пользователь с такой почтой уже зарегистрирован
    if False:
        raise UserAlreadyExistsError("Пользователь с таким email уже существует")
    
    hashed_password = generate_password_hash(password)
    
    user = None # вызов функции обращения к бд
    
    return user
