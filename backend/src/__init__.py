from flask import Flask
from .modules.students.routes import students_blueprint
from .modules.auth.routes import bp
from .config import Config


def create_app() -> Flask:
    app = Flask(__name__)

    app.config.from_object(Config)
    app.register_blueprint(students_blueprint, url_prefix="/api/")
    app.register_blueprint(bp, url_prefix="/api")
    return app
