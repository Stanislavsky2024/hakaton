import os
import sys
from pathlib import Path
from unittest.mock import MagicMock

import pytest
from flask_jwt_extended import create_access_token

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

os.environ.setdefault("SECRET_KEY", "test-secret-key-for-pytest-32chars!")
os.environ.setdefault("DB_NAME", "test_db")
os.environ.setdefault("DB_USER", "test_user")
os.environ.setdefault("DB_PASSWORD", "test_db_password")
os.environ.setdefault("DB_HOST", "localhost")
os.environ.setdefault("DB_PORT", "5432")
os.environ.setdefault("REDIS_HOST", "localhost")
os.environ.setdefault("REDIS_PORT", "6379")
os.environ.setdefault("REDIS_PASSWORD", "test_redis_password")


def make_mock_db_pool() -> MagicMock:
    db_pool = MagicMock(name="DatabasePool")
    conn = MagicMock(name="Connection")
    cursor = MagicMock(name="Cursor")
    pipeline = MagicMock(name="Pipeline")

    db_pool.connection.return_value.__enter__.return_value = conn
    db_pool.connection.return_value.__exit__.return_value = False
    conn.cursor.return_value.__enter__.return_value = cursor
    conn.cursor.return_value.__exit__.return_value = False
    conn.pipeline.return_value.__enter__.return_value = pipeline
    conn.pipeline.return_value.__exit__.return_value = False
    return db_pool


def make_mock_redis_pool() -> MagicMock:
    redis_pool = MagicMock(name="RedisPool")
    client = MagicMock(name="RedisClient")
    pipe = MagicMock(name="RedisPipeline")

    client.pipeline.return_value.__enter__.return_value = pipe
    client.pipeline.return_value.__exit__.return_value = False
    redis_pool.get_client.return_value = client
    return redis_pool


@pytest.fixture
def mock_db():
    return make_mock_db_pool()


@pytest.fixture
def mock_redis():
    return make_mock_redis_pool()


@pytest.fixture
def app(monkeypatch, mock_db, mock_redis):
    monkeypatch.setenv("SECRET_KEY", "test-secret-key-for-pytest-32chars!")
    monkeypatch.setenv("DB_NAME", "test_db")
    monkeypatch.setenv("DB_USER", "test_user")
    monkeypatch.setenv("DB_PASSWORD", "test_db_password")
    monkeypatch.setenv("REDIS_PASSWORD", "test_redis_password")

    import src

    monkeypatch.setattr(src, "DatabasePool", lambda: mock_db)
    monkeypatch.setattr(src, "RedisPool", lambda: mock_redis)

    flask_app = src.create_app()
    flask_app.config.update(
        TESTING=True,
        SECRET_KEY="test-secret-key-for-pytest-32chars!",
        JWT_SECRET_KEY="test-secret-key-for-pytest-32chars!",
    )
    return flask_app


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def make_auth_headers(app):
    def _make_headers(user_id: int | str) -> dict[str, str]:
        with app.app_context():
            token = create_access_token(identity=str(user_id))
        return {"Authorization": f"Bearer {token}"}

    return _make_headers


@pytest.fixture
def student_headers(make_auth_headers):
    return make_auth_headers(101)


@pytest.fixture
def teacher_headers(make_auth_headers):
    return make_auth_headers(201)


@pytest.fixture
def admin_headers(make_auth_headers):
    return make_auth_headers(301)
