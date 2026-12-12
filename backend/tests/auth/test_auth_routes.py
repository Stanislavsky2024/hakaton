from unittest.mock import MagicMock

import pytest


def test_register_happy_path_returns_201_and_temp_token(client, monkeypatch):
    from src.modules.auth import services

    register_mock = MagicMock(return_value="mock-temp-token")
    monkeypatch.setattr(services, "register_user", register_mock)

    response = client.post(
        "/api/auth/register",
        json={"login": "I.Ivanov@G.NSU.RU", "password": "TestPassword123"},
    )

    assert response.status_code == 201
    data = response.get_json()
    assert data["temp_token"] == "mock-temp-token"
    assert "message" in data
    register_mock.assert_called_once_with(
        login="i.ivanov@g.nsu.ru",
        password="TestPassword123",
    )


@pytest.mark.parametrize(
    "payload",
    [
        {"login": "user@gmail.com", "password": "TestPassword123"},
        {"login": "i.ivanov@g.nsu.ru", "password": "short"},
        {"login": "not-an-email", "password": "TestPassword123"},
        {"login": "i.ivanov@g.nsu.ru"},
        {"password": "TestPassword123"},
        {},
    ],
)
def test_register_validation_errors_return_400(client, payload):
    response = client.post("/api/auth/register", json=payload)

    assert response.status_code in (400, 422)


def test_register_malformed_json_returns_400(client):
    response = client.post(
        "/api/auth/register",
        data="{invalid-json",
        content_type="application/json",
    )

    assert response.status_code in (400, 422)


def test_register_user_not_found_returns_404(client, monkeypatch):
    from src.modules.auth import services

    monkeypatch.setattr(
        services,
        "register_user",
        MagicMock(side_effect=services.NotFoundError("not found")),
    )

    response = client.post(
        "/api/auth/register",
        json={"login": "unknown@g.nsu.ru", "password": "TestPassword123"},
    )

    assert response.status_code == 404
    assert response.get_json()["error"] == "NotFound"


def test_register_already_activated_returns_409(client, monkeypatch):
    from src.modules.auth import services

    monkeypatch.setattr(
        services,
        "register_user",
        MagicMock(side_effect=services.ConflictError("conflict")),
    )

    response = client.post(
        "/api/auth/register",
        json={"login": "active@g.nsu.ru", "password": "TestPassword123"},
    )

    assert response.status_code == 409
    assert response.get_json()["error"] == "Conflict"


def test_verify_happy_path_returns_200_with_tokens(client, monkeypatch):
    from src.modules.auth import services

    monkeypatch.setattr(
        services,
        "verify_user",
        MagicMock(
            return_value={
                "message": "Аккаунт успешно активирован",
                "role": ["student"],
                "access_token": "fake-access-jwt",
                "refresh_token": "fake-refresh-jwt",
            }
        ),
    )

    response = client.post(
        "/api/auth/verify",
        json={"temp_token": "mock-temp-token", "verify_code": "482910"},
    )

    assert response.status_code == 200
    data = response.get_json()
    assert data["access_token"] == "fake-access-jwt"
    assert data["refresh_token"] == "fake-refresh-jwt"
    assert data["role"] == ["student"]


def test_verify_wrong_code_returns_400(client, monkeypatch):
    from src.modules.auth import services

    monkeypatch.setattr(
        services,
        "verify_user",
        MagicMock(side_effect=services.BadRequestError("invalid code")),
    )

    response = client.post(
        "/api/auth/verify",
        json={"temp_token": "mock-temp-token", "verify_code": "000000"},
    )

    assert response.status_code == 400
    assert response.get_json()["error"] == "BadRequest"


def test_verify_missing_temp_token_in_redis_returns_404(client, monkeypatch):
    from src.modules.auth import services

    monkeypatch.setattr(
        services,
        "verify_user",
        MagicMock(side_effect=services.NotFoundError("expired or unknown token")),
    )

    response = client.post(
        "/api/auth/verify",
        json={"temp_token": "expired-token", "verify_code": "482910"},
    )

    assert response.status_code == 404
    assert response.get_json()["error"] == "NotFound"


def test_verify_invalid_payload_returns_400(client):
    response = client.post("/api/auth/verify", json={"temp_token": "only-token"})

    assert response.status_code in (400, 422)


def test_login_happy_path_returns_200_with_tokens(client, monkeypatch):
    from src.modules.auth import services

    monkeypatch.setattr(
        services,
        "login_user",
        MagicMock(
            return_value={
                "role": ["student"],
                "access_token": "fake-access-jwt",
                "refresh_token": "fake-refresh-jwt",
            }
        ),
    )

    response = client.post(
        "/api/auth/login",
        json={"login": "i.ivanov@g.nsu.ru", "password": "TestPassword123"},
    )

    assert response.status_code == 200
    data = response.get_json()
    assert data["access_token"] == "fake-access-jwt"
    assert data["refresh_token"] == "fake-refresh-jwt"
    assert data["role"] == ["student"]


def test_login_wrong_password_returns_401(client, monkeypatch):
    from src.modules.auth import services

    monkeypatch.setattr(
        services,
        "login_user",
        MagicMock(side_effect=services.Unauthorized("wrong password")),
    )

    response = client.post(
        "/api/auth/login",
        json={"login": "i.ivanov@g.nsu.ru", "password": "WrongPassword123"},
    )

    assert response.status_code == 401
    assert response.get_json()["error"] == "Unauthorized"


def test_login_unactivated_account_returns_403(client, monkeypatch):
    from src.modules.auth import services

    monkeypatch.setattr(
        services,
        "login_user",
        MagicMock(side_effect=services.Forbidden("not activated")),
    )

    response = client.post(
        "/api/auth/login",
        json={"login": "i.ivanov@g.nsu.ru", "password": "TestPassword123"},
    )

    assert response.status_code == 403
    assert response.get_json()["error"] == "Forbidden"


def test_login_unknown_user_returns_404(client, monkeypatch):
    from src.modules.auth import services

    monkeypatch.setattr(
        services,
        "login_user",
        MagicMock(side_effect=services.NotFoundError("not found")),
    )

    response = client.post(
        "/api/auth/login",
        json={"login": "missing@g.nsu.ru", "password": "TestPassword123"},
    )

    assert response.status_code == 404
    assert response.get_json()["error"] == "NotFound"


@pytest.mark.parametrize(
    "payload",
    [
        {"login": "user@yandex.ru", "password": "TestPassword123"},
        {"login": "i.ivanov@g.nsu.ru", "password": "123"},
        {},
    ],
)
def test_login_validation_errors_return_400(client, payload):
    response = client.post("/api/auth/login", json=payload)

    assert response.status_code in (400, 422)


def test_revoked_access_token_is_rejected_with_401(client, student_headers, monkeypatch):
    from src import repositories

    monkeypatch.setattr(repositories, "is_access_revoked", lambda pool, jti: True)

    response = client.get("/api/me", headers=student_headers)

    assert response.status_code == 401


@pytest.mark.parametrize(
    ("path", "payload"),
    [
        ("/api/auth/refresh", {"refresh_token": "fake-refresh-jwt"}),
        ("/api/auth/logout", {"refresh_token": "fake-refresh-jwt"}),
        ("/api/auth/change-password", {"old_password": "OldPass123!", "new_password": "NewPass123!"}),
        ("/api/auth/reset-password", {"login": "i.ivanov@g.nsu.ru"}),
    ],
)

def test_documented_auth_endpoints_exist(client, student_headers, path, payload):
    response = client.post(path, headers=student_headers, json=payload)

    assert response.status_code != 404
