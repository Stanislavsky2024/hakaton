from functools import wraps

from flask import current_app
from flask_jwt_extended import get_jwt_identity, verify_jwt_in_request

from . import repositories
from .errors import AppError, HttpCode
from .repositories import Roles


def require_roles(*allowed_roles: Roles):
    if not allowed_roles:
        raise ValueError("Укажите хотя бы одну роль")
    allowed = set(allowed_roles)

    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            verify_jwt_in_request()

            db = current_app.config["db"]
            user = repositories.get_user_by_id(db, int(get_jwt_identity()))
            if user is None:
                raise AppError(HttpCode.NotFound, "Пользователь не найден")

            if allowed.isdisjoint(user.role):
                raise AppError(HttpCode.Forbidden, "У пользователя нет прав на операцию")

            return func(*args, current_user=user, **kwargs)
        return wrapper
    return decorator

