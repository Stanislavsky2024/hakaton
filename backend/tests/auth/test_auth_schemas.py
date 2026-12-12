import pytest
from pydantic import ValidationError


def test_user_schema_accepts_valid_g_nsu_email_and_normalizes_case():
    from src.modules.auth.schemas import User

    user = User(login="I.Ivanov@G.NSU.RU", password="TestPassword123")

    assert str(user.login) == "i.ivanov@g.nsu.ru"
    assert user.password == "TestPassword123"


def test_user_schema_accepts_nsu_ru_domain():
    from src.modules.auth.schemas import User

    user = User(login="teacher@nsu.ru", password="TestPassword123")

    assert str(user.login) == "teacher@nsu.ru"


@pytest.mark.parametrize(
    "bad_email",
    [
        "user@gmail.com",
        "user@mail.ru",
        "user@sub.g.nsu.ru",
        "user@nsu.ru.evil.com",
        "not-an-email",
        "",
    ],
)
def test_user_schema_rejects_non_nsu_or_invalid_email(bad_email):
    from src.modules.auth.schemas import User

    with pytest.raises(ValidationError):
        User(login=bad_email, password="TestPassword123")


def test_user_schema_password_min_length_boundary():
    from src.modules.auth.schemas import User

    valid = User(login="a.petrov@g.nsu.ru", password="a" * 8)
    assert len(valid.password) == 8

    with pytest.raises(ValidationError):
        User(login="a.petrov@g.nsu.ru", password="a" * 7)


def test_verify_code_schema_requires_both_fields():
    from src.modules.auth.schemas import VerifyCode

    model = VerifyCode(temp_token="tok-123", verify_code="482910")
    assert model.temp_token == "tok-123"
    assert model.verify_code == "482910"

    with pytest.raises(ValidationError):
        VerifyCode(temp_token="tok-123")
