import os

from dotenv import load_dotenv

load_dotenv()


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY") or 'dev-key'
    FLASK_PYDANTIC_VALIDATION_ERROR_RAISE = True
