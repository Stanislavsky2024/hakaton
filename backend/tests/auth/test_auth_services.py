from unittest.mock import MagicMock

import pytest
from werkzeug.security import check_password_hash, generate_password_hash


def test_register_user_stores_hashed_password_and_6_digit_code_in_redis(app, monkeypatch):
    from src import repositories
    from src.modules.auth import services

    record = repositories.UserAuthRecord(
        id=10,
        login="i.ivanov@g.nsu.ru",
        password_hash=None,
        role=["student"],
        full_name="Иванов Иван Иванович",
    )
    monkeypatch.setattr(repositories, "get_user_by_login", lambda db, login: record)
    set_temp_mock = MagicMock(return_value=True)
    monkeypatch.setattr(repositories, "set_temporary_id", set_temp_mock)

    with app.app_context():
        temp_token = services.register_user("i.ivanov@g.nsu.ru", "TestPass123!")

    assert isinstance(temp_token, str) and len(temp_token) >= 20
    set_temp_mock.assert_called_once()
    _, passed_token, payload = set_temp_mock.call_args.args
    assert passed_token == temp_token
    assert payload["login"] == "i.ivanov@g.nsu.ru"

    assert payload["password"] != "TestPass123!"
    assert check_password_hash(payload["password"], "TestPass123!")
    assert len(payload["saved_code"]) == 6
    assert payload["saved_code"].isdigit()


def test_register_user_raises_not_found_for_unknown_email(app, monkeypatch):
    from src import repositories
    from src.modules.auth import services

    monkeypatch.setattr(repositories, "get_user_by_login", lambda db, login: None)

    with app.app_context(), pytest.raises(services.NotFoundError):
        services.register_user("missing@g.nsu.ru", "TestPass123!")


def test_register_user_raises_conflict_if_already_activated(app, monkeypatch):
    from src import repositories
    from src.modules.auth import services

    activated = repositories.UserAuthRecord(
        id=10,
        login="i.ivanov@g.nsu.ru",
        password_hash=generate_password_hash("ExistingPass1!"),
        role=["student"],
        full_name="Иванов Иван Иванович",
    )
    monkeypatch.setattr(repositories, "get_user_by_login", lambda db, login: activated)

    with app.app_context(), pytest.raises(services.ConflictError):
        services.register_user("i.ivanov@g.nsu.ru", "TestPass123!")


def test_verify_user_activates_account_and_returns_tokens(app, monkeypatch):
    from src import repositories
    from src.modules.auth import services

    hashed = generate_password_hash("TestPass123!")
    monkeypatch.setattr(
        repositories,
        "return_temporary_id_data",
        lambda redis, tok: {"login": "i.ivanov@g.nsu.ru", "password": hashed, "saved_code": "123456"},
    )
    monkeypatch.setattr(
        repositories,
        "get_user_by_login",
        lambda db, login: repositories.UserAuthRecord(
            id=42,
            login=login,
            password_hash=None,
            role=["student"],
            full_name="Иванов Иван Иванович",
        ),
    )
    activate_mock = MagicMock(return_value=True)
    monkeypatch.setattr(repositories, "activate_user_account", activate_mock)

    with app.app_context():
        result = services.verify_user("temp-token-xyz", "123456")

    activate_mock.assert_called_once_with(app.config["db"], 42, hashed)
    assert result["message"] == "Аккаунт успешно активирован"
    assert result["role"] == ["student"]
    assert isinstance(result["access_token"], str) and result["access_token"]
    assert isinstance(result["refresh_token"], str) and result["refresh_token"]


def test_verify_user_raises_not_found_when_temp_token_missing(app, monkeypatch):
    from src import repositories
    from src.modules.auth import services

    monkeypatch.setattr(repositories, "return_temporary_id_data", lambda redis, tok: None)

    with app.app_context(), pytest.raises(services.NotFoundError):
        services.verify_user("expired-token", "123456")


def test_verify_user_raises_bad_request_on_wrong_code(app, monkeypatch):
    from src import repositories
    from src.modules.auth import services

    monkeypatch.setattr(
        repositories,
        "return_temporary_id_data",
        lambda redis, tok: {"login": "i.ivanov@g.nsu.ru", "password": "hash", "saved_code": "123456"},
    )

    with app.app_context(), pytest.raises(services.BadRequestError):
        services.verify_user("temp-token-xyz", "000000")


def test_verify_user_raises_bad_request_if_user_deleted_before_verify(app, monkeypatch):
    from src import repositories
    from src.modules.auth import services

    monkeypatch.setattr(
        repositories,
        "return_temporary_id_data",
        lambda redis, tok: {"login": "ghost@g.nsu.ru", "password": "hash", "saved_code": "123456"},
    )
    monkeypatch.setattr(repositories, "get_user_by_login", lambda db, login: None)

    with app.app_context(), pytest.raises(services.BadRequestError):
        services.verify_user("temp-token-xyz", "123456")


def test_login_user_success_and_stores_tokens_in_redis(app, monkeypatch):
    from src import repositories
    from src.modules.auth import services

    user_record = repositories.UserAuthRecord(
        id=77,
        login="p.petrov@nsu.ru",
        password_hash=generate_password_hash("TestPass123!"),
        role=["teacher"],
        full_name="Петров Пётр Петрович",
    )
    monkeypatch.setattr(repositories, "get_user_by_login", lambda db, login: user_record)
    set_access_mock = MagicMock(return_value=True)
    set_refresh_mock = MagicMock(return_value=True)
    monkeypatch.setattr(repositories, "set_access_token", set_access_mock)
    monkeypatch.setattr(repositories, "set_refresh_token", set_refresh_mock)

    with app.app_context():
        result = services.login_user("p.petrov@nsu.ru", "TestPass123!")

    assert result["role"] == ["teacher"]
    assert result["access_token"]
    assert result["refresh_token"]
    set_access_mock.assert_called_once()
    set_refresh_mock.assert_called_once()


def test_login_user_errors_for_missing_unactivated_and_wrong_password(app, monkeypatch):
    from src import repositories
    from src.modules.auth import services

    monkeypatch.setattr(repositories, "get_user_by_login", lambda db, login: None)
    with app.app_context(), pytest.raises(services.NotFoundError):
        services.login_user("nobody@g.nsu.ru", "TestPass123!")

    unactivated = repositories.UserAuthRecord(
        id=1,
        login="new@g.nsu.ru",
        password_hash=None,
        role=["student"],
        full_name="Новый Студент",
    )
    monkeypatch.setattr(repositories, "get_user_by_login", lambda db, login: unactivated)
    with app.app_context(), pytest.raises(services.Forbidden):
        services.login_user("new@g.nsu.ru", "TestPass123!")

    activated = repositories.UserAuthRecord(
        id=1,
        login="new@g.nsu.ru",
        password_hash=generate_password_hash("CorrectPass123!"),
        role=["student"],
        full_name="Новый Студент",
    )
    monkeypatch.setattr(repositories, "get_user_by_login", lambda db, login: activated)
    with app.app_context(), pytest.raises(services.Unauthorized):
        services.login_user("new@g.nsu.ru", "WrongPass123!")


def test_login_user_stores_flat_string_payload_without_password_hash_in_redis(app, monkeypatch):
    from src import repositories
    from src.modules.auth import services

    user_record = repositories.UserAuthRecord(
        id=77,
        login="p.petrov@nsu.ru",
        password_hash=generate_password_hash("TestPass123!"),
        role=["teacher"],
        full_name="Петров Пётр Петрович",
    )
    monkeypatch.setattr(repositories, "get_user_by_login", lambda db, login: user_record)
    set_access_mock = MagicMock(return_value=True)
    set_refresh_mock = MagicMock(return_value=True)
    monkeypatch.setattr(repositories, "set_access_token", set_access_mock)
    monkeypatch.setattr(repositories, "set_refresh_token", set_refresh_mock)

    with app.app_context():
        services.login_user("p.petrov@nsu.ru", "TestPass123!")

    _, _, access_payload = set_access_mock.call_args.args
    assert "password_hash" not in access_payload
    assert all(isinstance(v, str) for v in access_payload.values())


def test_verify_user_rejects_replay_when_already_activated(app, monkeypatch):
    from src import repositories
    from src.modules.auth import services

    hashed = generate_password_hash("TestPass123!")
    activate_called = False

    def fake_activate(*args, **kwargs):
        nonlocal activate_called
        activate_called = True

    monkeypatch.setattr(
        repositories,
        "return_temporary_id_data",
        lambda redis, tok: {
            "login": "i.ivanov@g.nsu.ru",
            "password": hashed,
            "saved_code": "123456",
        },
    )
    monkeypatch.setattr(
        repositories,
        "get_user_by_login",
        lambda db, login: repositories.UserAuthRecord(
            id=42,
            login=login,
            password_hash=hashed,
            role=["student"],
            full_name="Иванов Иван Иванович",
        ),
    )
    monkeypatch.setattr(repositories, "activate_user_account", fake_activate)

    with app.app_context(), pytest.raises(services.ConflictError):
        services.verify_user("temp-token-xyz", "123456")

    assert not activate_called
