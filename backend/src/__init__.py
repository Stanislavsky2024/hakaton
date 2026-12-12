from flask import Flask
from flask_jwt_extended import JWTManager

from .config import Config
from .db import DatabasePool, RedisPool
from .errors import register_error_handlers
from .modules.auth.routes import bp
from .modules.students.routes import students_blueprint
from .modules.teachers.routes import teachers_blueprint
from .modules.admin.routes import admin_blueprint


def create_app() -> Flask:
    app = Flask(__name__)

    JWTManager(app)
    register_error_handlers(app)

    app.config.from_object(Config)

    db = DatabasePool()
    db.pool_start()


    app.config["db"] = db
    app.extensions['redis'] = RedisPool()

    app.register_blueprint(students_blueprint, url_prefix="/api/")
    app.register_blueprint(bp, url_prefix="/api/auth")
    app.register_blueprint(teachers_blueprint, url_prefix="/api")
    app.register_blueprint(admin_blueprint, url_prefix="/api")
    return app