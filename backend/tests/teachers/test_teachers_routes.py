from unittest.mock import MagicMock

import pytest
from src import repositories

TEACHER_ID = 201

INVALID_SHEET_QUERIES = [
    "",
    "?year=2026",
    "?test_week_num=1",
    "?year=abc&test_week_num=1",
    "?year=2026&test_week_num=0",
    "?year=2026&test_week_num=99",
]


@pytest.fixture(autouse=True)
def mock_teacher_user(monkeypatch):
    monkeypatch.setattr(
        repositories,
        "get_user_by_id",
        lambda db, uid: repositories.UserBaseSchema(
            id=uid,
            full_name="Преподаватель Тест Тестович",
            login="teacher@nsu.ru",
            role=[repositories.Roles.TEACHER],
        ),
    )


@pytest.fixture
def allow_pair_access(monkeypatch):
    access_mock = MagicMock(return_value=True)
    monkeypatch.setattr(repositories, "verify_teacher_pair_access", access_mock)
    return access_mock


@pytest.fixture
def deny_pair_access(monkeypatch):
    access_mock = MagicMock(return_value=False)
    monkeypatch.setattr(repositories, "verify_teacher_pair_access", access_mock)
    return access_mock


def _make_grades_sheet(pair_id, year, test_week_num, students=None):
    return repositories.PairGradesSheetSchema(
        pair_id=pair_id,
        group_name="26240",
        subject_name="Математический анализ",
        year=year,
        test_week_num=test_week_num,
        students=students or [],
    )


def _extract_call_arg(call, index, *names):
    for name in names:
        if name in call.kwargs:
            return call.kwargs[name]
    return call.args[index]


def _assert_error_response(response, status_code: int, error_code: str) -> None:
    assert response.status_code == status_code
    data = response.get_json()
    assert data["error"] == error_code
    assert isinstance(data.get("message"), str) and data["message"]


# --- Ролевой доступ ---


@pytest.mark.parametrize(
    ("method", "url", "payload"),
    [
        ("get", "/api/teachers/me/pairs", None),
        ("get", "/api/teachers/me/weeks", None),
        ("get", "/api/teachers/pairs/101/grades?year=2026&test_week_num=1", None),
        ("get", "/api/teachers/pairs/101/export?year=2026&test_week_num=1", None),
        (
            "post",
            "/api/teachers/pairs/101/grades",
            {"year": 2026, "test_week_num": 1, "grades": []},
        ),
        (
            "patch",
            "/api/teachers/pairs/101/grades/12",
            {"year": 2026, "test_week_num": 1, "grade": "5"},
        ),
    ],
)
def test_teacher_endpoints_forbidden_for_non_teacher_role(
    client, student_headers, monkeypatch, method, url, payload
):
    monkeypatch.setattr(
        repositories,
        "get_user_by_id",
        lambda db, uid: repositories.UserBaseSchema(
            id=uid,
            full_name="Студент Тест Тестович",
            login="student@nsu.ru",
            role=[repositories.Roles.STUDENT],
        ),
    )

    request_fn = getattr(client, method)
    kwargs = {"headers": student_headers}
    if payload is not None:
        kwargs["json"] = payload

    response = request_fn(url, **kwargs)

    _assert_error_response(response, 403, "Forbidden")


def test_teacher_endpoints_return_404_when_user_not_found(client, teacher_headers, monkeypatch):
    monkeypatch.setattr(repositories, "get_user_by_id", lambda db, uid: None)

    response = client.get("/api/teachers/me/pairs", headers=teacher_headers)

    _assert_error_response(response, 404, "NotFound")


# --- GET /api/teachers/me/pairs ---


def test_teacher_pairs_happy_path(client, teacher_headers, monkeypatch):
    get_pairs_mock = MagicMock(
        return_value=[
            repositories.TeacherPairSchema(
                pair_id=101,
                group_id=5,
                group_name="26240",
                subject_id=8,
                subject_name="Математический анализ",
                type="семинар",
            )
        ]
    )
    monkeypatch.setattr(repositories, "get_teacher_pairs", get_pairs_mock)

    response = client.get("/api/teachers/me/pairs", headers=teacher_headers)

    assert response.status_code == 200
    data = response.get_json()
    assert len(data) == 1
    assert data[0]["pair_id"] == 101
    assert data[0]["group_name"] == "26240"
    get_pairs_mock.assert_called_once()
    assert _extract_call_arg(get_pairs_mock.call_args, 1, "teacher_id", "tid") == TEACHER_ID


def test_teacher_pairs_empty_list_edge_case(client, teacher_headers, monkeypatch):
    monkeypatch.setattr(repositories, "get_teacher_pairs", lambda db, tid: [])

    response = client.get("/api/teachers/me/pairs", headers=teacher_headers)

    assert response.status_code == 200
    assert response.get_json() == []


def test_teacher_pairs_requires_jwt(client):
    assert client.get("/api/teachers/me/pairs").status_code == 401
    assert (
        client.get(
            "/api/teachers/me/pairs",
            headers={"Authorization": "Bearer malformed.jwt.value"},
        ).status_code
        in (401, 422)
    )


# --- GET /api/teachers/me/weeks ---


def test_teacher_weeks_happy_path(client, teacher_headers, monkeypatch):
    schedule_mock = MagicMock(
        return_value=[
            repositories.AttestationScheduleSchema(
                week=1, dates="6 - 12 октября", is_open=True
            ),
            repositories.AttestationScheduleSchema(
                week=2, dates="16 - 22 ноября", is_open=False
            ),
        ]
    )
    monkeypatch.setattr(repositories, "get_attestation_schedule", schedule_mock)

    response = client.get("/api/teachers/me/weeks", headers=teacher_headers)

    assert response.status_code == 200
    data = response.get_json()
    assert len(data) == 2
    assert data[0]["week"] == 1
    assert data[0]["is_open"] is True
    schedule_mock.assert_called_once()


def test_teacher_weeks_requires_jwt(client):
    assert client.get("/api/teachers/me/weeks").status_code == 401


# --- GET /api/teachers/pairs/{pair_id}/grades ---


def test_get_pair_grades_sheet_happy_path(
    client, teacher_headers, allow_pair_access, monkeypatch
):
    sheet = _make_grades_sheet(
        pair_id=101,
        year=2026,
        test_week_num=1,
        students=[
            repositories.StudentRowGradeSchema(
                student_id=12,
                record_book_num="262001",
                full_name="Иванов Иван Иванович",
                grade="5",
            ),
            repositories.StudentRowGradeSchema(
                student_id=13,
                record_book_num="262002",
                full_name="Смирнова Анна Сергеевна",
                grade=None,
            ),
        ],
    )
    get_sheet_mock = MagicMock(return_value=sheet)
    monkeypatch.setattr(repositories, "get_pair_grades_sheet", get_sheet_mock)

    response = client.get(
        "/api/teachers/pairs/101/grades?year=2026&test_week_num=1",
        headers=teacher_headers,
    )

    assert response.status_code == 200
    data = response.get_json()
    assert data["pair_id"] == 101
    assert data["year"] == 2026
    assert data["test_week_num"] == 1
    assert len(data["students"]) == 2
    assert data["students"][1]["grade"] is None

    allow_pair_access.assert_called_once()
    assert _extract_call_arg(allow_pair_access.call_args, 1, "teacher_id", "tid") == TEACHER_ID
    assert _extract_call_arg(allow_pair_access.call_args, 2, "pair_id", "pid") == 101

    get_sheet_mock.assert_called_once()
    call = get_sheet_mock.call_args
    assert _extract_call_arg(call, 1, "pair_id", "pid") == 101
    assert _extract_call_arg(call, 2, "year", "yr") == 2026
    assert _extract_call_arg(call, 3, "test_week_num", "wk") == 1


def test_get_pair_grades_sheet_requires_jwt(client):
    response = client.get("/api/teachers/pairs/101/grades?year=2026&test_week_num=1")
    assert response.status_code == 401


def test_get_pair_grades_sheet_forbidden_for_other_teacher(
    client, teacher_headers, deny_pair_access, monkeypatch
):
    get_sheet_mock = MagicMock()
    monkeypatch.setattr(repositories, "get_pair_grades_sheet", get_sheet_mock)

    response = client.get(
        "/api/teachers/pairs/999/grades?year=2026&test_week_num=1",
        headers=teacher_headers,
    )

    _assert_error_response(response, 403, "Forbidden")
    get_sheet_mock.assert_not_called()


def test_get_pair_grades_sheet_not_found_returns_404(
    client, teacher_headers, allow_pair_access, monkeypatch
):
    monkeypatch.setattr(
        repositories, "get_pair_grades_sheet", MagicMock(return_value=None)
    )

    response = client.get(
        "/api/teachers/pairs/999/grades?year=2026&test_week_num=1",
        headers=teacher_headers,
    )

    _assert_error_response(response, 404, "NotFound")


@pytest.mark.parametrize("query", INVALID_SHEET_QUERIES)
def test_get_pair_grades_invalid_query_params_return_400_or_422(
    client, teacher_headers, allow_pair_access, monkeypatch, query
):
    get_sheet_mock = MagicMock()
    monkeypatch.setattr(repositories, "get_pair_grades_sheet", get_sheet_mock)

    response = client.get(
        f"/api/teachers/pairs/101/grades{query}", headers=teacher_headers
    )

    _assert_error_response(response, 400, "BadRequest")
    get_sheet_mock.assert_not_called()


# --- POST /api/teachers/pairs/{pair_id}/grades ---


def test_post_pair_grades_bulk_happy_path(
    client, teacher_headers, allow_pair_access, monkeypatch
):
    upsert_mock = MagicMock(return_value=2)
    monkeypatch.setattr(repositories, "upsert_pair_grades_bulk", upsert_mock)

    response = client.post(
        "/api/teachers/pairs/101/grades",
        headers=teacher_headers,
        json={
            "year": 2026,
            "test_week_num": 1,
            "grades": [
                {"student_id": 12, "grade": "5"},
                {"student_id": 13, "grade": "ЗАЧЕТ"},
            ],
        },
    )

    assert response.status_code == 200
    assert response.get_json() == {"status": "success", "updated_count": 2}
    upsert_mock.assert_called_once()
    call = upsert_mock.call_args
    assert _extract_call_arg(call, 1, "pair_id", "pid") == 101
    assert _extract_call_arg(call, 2, "year", "yr") == 2026
    assert _extract_call_arg(call, 3, "test_week_num", "wk") == 1
    assert len(_extract_call_arg(call, 4, "grades")) == 2


def test_post_pair_grades_bulk_requires_jwt(client):
    assert client.post("/api/teachers/pairs/101/grades", json={}).status_code == 401


def test_post_pair_grades_bulk_forbidden_for_other_teacher(
    client, teacher_headers, deny_pair_access, monkeypatch
):
    upsert_mock = MagicMock()
    monkeypatch.setattr(repositories, "upsert_pair_grades_bulk", upsert_mock)

    response = client.post(
        "/api/teachers/pairs/101/grades",
        headers=teacher_headers,
        json={"year": 2026, "test_week_num": 1, "grades": []},
    )

    _assert_error_response(response, 403, "Forbidden")
    upsert_mock.assert_not_called()


@pytest.mark.parametrize(
    "bad_payload",
    [
        {},
        {"year": 2026},
        {"year": 2026, "test_week_num": 1},
        {"year": 2026, "test_week_num": 0, "grades": []},
        {"year": 2026, "test_week_num": 7, "grades": []},
        {"year": 2026, "test_week_num": 1, "grades": [{"student_id": "bad"}]},
        {"year": 2026, "test_week_num": 1, "grades": [{"student_id": "bad", "grade": "5"}]},
        {"year": 2026, "test_week_num": 1, "grades": [{"student_id": 12, "grade": "1"}]},
        {"year": 2026, "test_week_num": 1, "grades": [{"student_id": 12, "grade": "зачет"}]},
        {"year": 2026, "test_week_num": 1, "grades": [{"student_id": 12, "grade": "A"}]},
    ],
)
def test_post_pair_grades_invalid_payload_returns_400_or_422(
    client, teacher_headers, allow_pair_access, monkeypatch, bad_payload
):
    upsert_mock = MagicMock(return_value=1)
    monkeypatch.setattr(repositories, "upsert_pair_grades_bulk", upsert_mock)

    response = client.post(
        "/api/teachers/pairs/101/grades",
        headers=teacher_headers,
        json=bad_payload,
    )

    _assert_error_response(response, 400, "BadRequest")
    upsert_mock.assert_not_called()


# --- PATCH /api/teachers/pairs/{pair_id}/grades/{student_id} ---


@pytest.mark.parametrize("grade_value", ["2", "3", "4", "5", "ЗАЧЕТ", "НЕЗАЧЕТ", None])
def test_patch_single_grade_accepts_valid_grades(
    client, teacher_headers, allow_pair_access, monkeypatch, grade_value
):
    upsert_mock = MagicMock(
        return_value=repositories.StudentRowGradeSchema(
            student_id=12,
            record_book_num="262001",
            full_name="Иванов Иван Иванович",
            grade=grade_value,
        )
    )
    monkeypatch.setattr(repositories, "upsert_single_student_grade", upsert_mock)

    response = client.patch(
        "/api/teachers/pairs/101/grades/12",
        headers=teacher_headers,
        json={"year": 2026, "test_week_num": 1, "grade": grade_value},
    )

    assert response.status_code == 200
    data = response.get_json()
    assert data["student_id"] == 12
    assert data["grade"] == grade_value
    upsert_mock.assert_called_once()
    call = upsert_mock.call_args
    assert _extract_call_arg(call, 1, "pair_id", "pid") == 101
    assert _extract_call_arg(call, 2, "student_id", "sid") == 12
    assert _extract_call_arg(call, 3, "year", "yr") == 2026
    assert _extract_call_arg(call, 4, "test_week_num", "wk") == 1
    assert _extract_call_arg(call, 5, "grade") == grade_value


def test_patch_single_grade_requires_jwt(client):
    assert client.patch("/api/teachers/pairs/101/grades/12", json={}).status_code == 401


def test_patch_single_grade_forbidden_for_other_teacher(
    client, teacher_headers, deny_pair_access, monkeypatch
):
    upsert_mock = MagicMock()
    monkeypatch.setattr(repositories, "upsert_single_student_grade", upsert_mock)

    response = client.patch(
        "/api/teachers/pairs/101/grades/12",
        headers=teacher_headers,
        json={"year": 2026, "test_week_num": 1, "grade": "4"},
    )

    _assert_error_response(response, 403, "Forbidden")
    upsert_mock.assert_not_called()


def test_patch_single_grade_not_found_returns_404(
    client, teacher_headers, allow_pair_access, monkeypatch
):
    monkeypatch.setattr(
        repositories, "upsert_single_student_grade", MagicMock(return_value=None)
    )

    response = client.patch(
        "/api/teachers/pairs/101/grades/9999",
        headers=teacher_headers,
        json={"year": 2026, "test_week_num": 1, "grade": "4"},
    )

    _assert_error_response(response, 404, "NotFound")


@pytest.mark.parametrize(
    "bad_payload",
    [
        {},
        {"grade": "5"},
        {"year": 2026, "test_week_num": 0, "grade": "5"},
        {"year": 2026, "test_week_num": 7, "grade": "5"},
        {"year": 2026, "test_week_num": 1, "grade": "1"},
        {"year": 2026, "test_week_num": 1, "grade": "зачет"},
        {"year": 2026, "test_week_num": 1, "grade": "INVALID"},
    ],
)
def test_patch_single_grade_invalid_payload_returns_400_or_422(
    client, teacher_headers, allow_pair_access, monkeypatch, bad_payload
):
    upsert_mock = MagicMock()
    monkeypatch.setattr(repositories, "upsert_single_student_grade", upsert_mock)

    response = client.patch(
        "/api/teachers/pairs/101/grades/12",
        headers=teacher_headers,
        json=bad_payload,
    )

    _assert_error_response(response, 400, "BadRequest")
    upsert_mock.assert_not_called()


# --- GET /api/teachers/pairs/{pair_id}/export ---


def test_export_grades_happy_path(
    client, teacher_headers, allow_pair_access, monkeypatch
):
    get_sheet_mock = MagicMock(
        return_value=_make_grades_sheet(pair_id=101, year=2026, test_week_num=1)
    )
    monkeypatch.setattr(repositories, "get_pair_grades_sheet", get_sheet_mock)

    response = client.get(
        "/api/teachers/pairs/101/export?year=2026&test_week_num=1",
        headers=teacher_headers,
    )

    assert response.status_code == 200
    assert response.data
    assert response.mimetype != "application/json"
    assert "attachment" in response.headers.get("Content-Disposition", "").lower()

    get_sheet_mock.assert_called_once()
    call = get_sheet_mock.call_args
    assert _extract_call_arg(call, 1, "pair_id", "pid") == 101
    assert _extract_call_arg(call, 2, "year", "yr") == 2026
    assert _extract_call_arg(call, 3, "test_week_num", "wk") == 1


def test_export_grades_requires_jwt(client):
    response = client.get("/api/teachers/pairs/101/export?year=2026&test_week_num=1")
    assert response.status_code == 401


def test_export_grades_forbidden_for_other_teacher(
    client, teacher_headers, deny_pair_access, monkeypatch
):
    get_sheet_mock = MagicMock()
    monkeypatch.setattr(repositories, "get_pair_grades_sheet", get_sheet_mock)

    response = client.get(
        "/api/teachers/pairs/999/export?year=2026&test_week_num=1",
        headers=teacher_headers,
    )

    _assert_error_response(response, 403, "Forbidden")
    get_sheet_mock.assert_not_called()


def test_export_grades_not_found_returns_404(
    client, teacher_headers, allow_pair_access, monkeypatch
):
    monkeypatch.setattr(
        repositories, "get_pair_grades_sheet", MagicMock(return_value=None)
    )

    response = client.get(
        "/api/teachers/pairs/999/export?year=2026&test_week_num=1",
        headers=teacher_headers,
    )

    _assert_error_response(response, 404, "NotFound")


@pytest.mark.parametrize("query", INVALID_SHEET_QUERIES)
def test_export_grades_invalid_query_params_return_400_or_422(
    client, teacher_headers, allow_pair_access, monkeypatch, query
):
    get_sheet_mock = MagicMock()
    monkeypatch.setattr(repositories, "get_pair_grades_sheet", get_sheet_mock)

    response = client.get(
        f"/api/teachers/pairs/101/export{query}", headers=teacher_headers
    )

    _assert_error_response(response, 400, "BadRequest")
    get_sheet_mock.assert_not_called()

