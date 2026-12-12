
from io import BytesIO
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from openpyxl import load_workbook

from ...src import repositories


ADMIN_ID = 301

INVALID_ADMIN_QUERIES = [
    "",
    "?year=2026",
    "?test_week_num=1",
    "?year=abc&test_week_num=1",
    "?year=2026&test_week_num=0",
    "?year=2026&test_week_num=99",
]


@pytest.fixture(autouse=True)
def mock_admin_user(monkeypatch):
    monkeypatch.setattr(
        repositories,
        "get_user_by_id",
        lambda db, uid: repositories.UserBaseSchema(
            id=uid,
            full_name="Администратор Тест Тестович",
            login="admin@nsu.ru",
            role=[repositories.Roles.ADMIN],
        ),
    )


def _make_admin_result():
    data = {
        "faculty": "ФИТ",
        "group_name": "26240",
        "subject_name": "Математический анализ",
        "teacher_name": "Иванов Иван Иванович",
        "student_name": "Петров Пётр Петрович",
        "record_book_num": "262001",
        "grade": "5",
    }

    return SimpleNamespace(
        **data,
        model_dump=lambda mode=None: data,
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
    ("url"),
    [
        "/api/admin/attestation-results?year=2026&test_week_num=1",
        "/api/admin/reports/export?year=2026&test_week_num=1",
    ],
)
def test_admin_endpoints_forbidden_for_non_admin_role(
    client, student_headers, monkeypatch, url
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

    response = client.get(url, headers=student_headers)

    _assert_error_response(response, 403, "Forbidden")


def test_admin_endpoints_return_404_when_user_not_found(
    client, teacher_headers, monkeypatch
):
    monkeypatch.setattr(repositories, "get_user_by_id", lambda db, uid: None)

    response = client.get(
        "/api/admin/attestation-results?year=2026&test_week_num=1",
        headers=teacher_headers,
    )

    _assert_error_response(response, 404, "NotFound")


# --- GET /api/admin/attestation-results ---


def test_get_admin_attestation_results_happy_path(
    client, teacher_headers, monkeypatch
):
    results_mock = MagicMock(return_value=[_make_admin_result()])
    monkeypatch.setattr(
        repositories, "get_admin_attestation_results", results_mock
    )

    response = client.get(
        "/api/admin/attestation-results?year=2026&test_week_num=1",
        headers=teacher_headers,
    )

    assert response.status_code == 200

    data = response.get_json()
    assert data["year"] == 2026
    assert data["test_week_num"] == 1
    assert len(data["results"]) == 1

    result = data["results"][0]
    assert result["faculty"] == "ФИТ"
    assert result["group_name"] == "26240"
    assert result["subject_name"] == "Математический анализ"
    assert result["student_name"] == "Петров Пётр Петрович"
    assert result["grade"] == "5"

    results_mock.assert_called_once()
    call = results_mock.call_args

    assert _extract_call_arg(call, 1, "year") == 2026
    assert _extract_call_arg(call, 2, "test_week_num") == 1


def test_get_admin_attestation_results_empty_list(
    client, teacher_headers, monkeypatch
):
    monkeypatch.setattr(
        repositories,
        "get_admin_attestation_results",
        MagicMock(return_value=[]),
    )

    response = client.get(
        "/api/admin/attestation-results?year=2026&test_week_num=1",
        headers=teacher_headers,
    )

    assert response.status_code == 200
    assert response.get_json()["results"] == []


def test_get_admin_attestation_results_not_found(
    client, teacher_headers, monkeypatch
):
    monkeypatch.setattr(
        repositories,
        "get_admin_attestation_results",
        MagicMock(return_value=None),
    )

    response = client.get(
        "/api/admin/attestation-results?year=2026&test_week_num=1",
        headers=teacher_headers,
    )

    _assert_error_response(response, 404, "NotFound")
    assert response.get_json()["message"] == (
        "По выбранным фильтрам данные за контрольную неделю отсутствуют"
    )


def test_get_admin_attestation_results_requires_jwt(client):
    response = client.get(
        "/api/admin/attestation-results?year=2026&test_week_num=1"
    )
    assert response.status_code == 401


@pytest.mark.parametrize("query", INVALID_ADMIN_QUERIES)
def test_get_admin_attestation_results_invalid_query(
    client, teacher_headers, monkeypatch, query
):
    results_mock = MagicMock()
    monkeypatch.setattr(
        repositories, "get_admin_attestation_results", results_mock
    )

    response = client.get(
        f"/api/admin/attestation-results{query}",
        headers=teacher_headers,
    )

    _assert_error_response(response, 400, "BadRequest")
    results_mock.assert_not_called()


# --- GET /api/admin/reports/export ---


def test_export_admin_report_happy_path(
    client, teacher_headers, monkeypatch
):
    results_mock = MagicMock(return_value=[_make_admin_result()])
    monkeypatch.setattr(
        repositories, "get_admin_attestation_results", results_mock
    )

    response = client.get(
        "/api/admin/reports/export?year=2026&test_week_num=1",
        headers=teacher_headers,
    )

    assert response.status_code == 200
    assert response.data
    assert response.mimetype == (
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    assert "attachment" in response.headers.get(
        "Content-Disposition", ""
    ).lower()

    wb = load_workbook(BytesIO(response.data))
    ws = wb.active

    assert ws.title == "Сводная ведомость"
    assert ws["A1"].value == "Сводная ведомость"
    assert ws["A2"].value == "Учебный год:"
    assert ws["B2"].value == 2026
    assert ws["A3"].value == "Аттестационная неделя:"
    assert ws["B3"].value == 1

    assert ws["A5"].value == "№"
    assert ws["B5"].value == "Факультет"
    assert ws["C5"].value == "Группа"
    assert ws["D5"].value == "Дисциплина"

    assert ws["A6"].value == 1
    assert ws["B6"].value == "ФИТ"
    assert ws["C6"].value == "26240"
    assert ws["D6"].value == "Математический анализ"
    assert ws["H6"].value == "5"

    results_mock.assert_called_once()


def test_export_admin_report_empty_results(
    client, teacher_headers, monkeypatch
):
    monkeypatch.setattr(
        repositories,
        "get_admin_attestation_results",
        MagicMock(return_value=[]),
    )

    response = client.get(
        "/api/admin/reports/export?year=2026&test_week_num=1",
        headers=teacher_headers,
    )

    assert response.status_code == 200
    assert response.data

    wb = load_workbook(BytesIO(response.data))
    ws = wb.active

    assert ws.title == "Сводная ведомость"
    assert ws.max_row == 5


def test_export_admin_report_not_found(
    client, teacher_headers, monkeypatch
):
    monkeypatch.setattr(
        repositories,
        "get_admin_attestation_results",
        MagicMock(return_value=None),
    )

    response = client.get(
        "/api/admin/reports/export?year=2026&test_week_num=1",
        headers=teacher_headers,
    )

    _assert_error_response(response, 404, "NotFound")
    assert response.get_json()["message"] == (
        "По выбранным фильтрам данные за контрольную неделю отсутствуют"
    )


def test_export_admin_report_requires_jwt(client):
    response = client.get(
        "/api/admin/reports/export?year=2026&test_week_num=1"
    )
    assert response.status_code == 401


@pytest.mark.parametrize("query", INVALID_ADMIN_QUERIES)
def test_export_admin_report_invalid_query(
    client, teacher_headers, monkeypatch, query
):
    results_mock = MagicMock()
    monkeypatch.setattr(
        repositories, "get_admin_attestation_results", results_mock
    )

    response = client.get(
        f"/api/admin/reports/export{query}",
        headers=teacher_headers,
    )

    _assert_error_response(response, 400, "BadRequest")
    results_mock.assert_not_called()
