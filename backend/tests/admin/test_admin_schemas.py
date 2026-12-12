
import pytest
from pydantic import ValidationError

from ...src.repositories import (
    AttestationResultsQuery,
    AdminResultRowSchema,
)


@pytest.mark.parametrize(
    "data",
    [
        {"year": 2026, "test_week_num": 1},
        {
            "year": 2026,
            "test_week_num": 3,
            "faculty": "ФИТ",
        },
        {
            "year": 2026,
            "test_week_num": 6,
            "faculty": "ФИТ",
            "ed_start_year": 2025,
            "group_id": 101,
        },
    ],
)
def test_attestation_results_query_valid(data):
    query = AttestationResultsQuery(**data)

    assert query.year == data["year"]
    assert query.test_week_num == data["test_week_num"]


@pytest.mark.parametrize(
    "data",
    [
        {"year": 1999, "test_week_num": 1},
        {"year": 2101, "test_week_num": 1},
        {"year": 2026, "test_week_num": 0},
        {"year": 2026, "test_week_num": 7},
        {"year": "abc", "test_week_num": 1},
        {"year": 2026, "test_week_num": "abc"},
    ],
)
def test_attestation_results_query_invalid(data):
    with pytest.raises(ValidationError):
        AttestationResultsQuery(**data)


def test_attestation_results_query_optional_fields():
    query = AttestationResultsQuery(
        year=2026,
        test_week_num=2,
    )

    assert query.faculty is None
    assert query.ed_start_year is None
    assert query.group_id is None


def test_admin_result_row_schema_valid():
    row = AdminResultRowSchema(
        faculty="ФИТ",
        group_name="21201",
        subject_name="Математический анализ",
        teacher_name="Иванов Иван Иванович",
        student_name="Петров Петр Петрович",
        record_book_num="123456",
        grade="5",
    )

    assert row.faculty == "ФИТ"
    assert row.group_name == "21201"
    assert row.grade == "5"


def test_admin_result_row_schema_serialization():
    row = AdminResultRowSchema(
        faculty="ФИТ",
        group_name="21201",
        subject_name="Математический анализ",
        teacher_name="Иванов Иван Иванович",
        student_name="Петров Петр Петрович",
        record_book_num="123456",
        grade="ЗАЧЕТ",
    )

    result = row.model_dump(mode="json")

    assert result["faculty"] == "ФИТ"
    assert result["grade"] == "ЗАЧЕТ"
