from datetime import date
from io import BytesIO
from unittest.mock import MagicMock

import pytest
from openpyxl import load_workbook
from src import repositories
from src.modules.teachers import services
from src.modules.teachers.schemas import (
    GradeInputItem,
    PairGradesSheetSchema,
    StudentRowGradeSchema,
    TeacherPairSchema,
)


@pytest.mark.parametrize(
    "current_date,expected_year",
    [
        (date(2026, 1, 15), 2025),
        (date(2026, 8, 31), 2025),
        (date(2026, 9, 1), 2026),
        (date(2026, 12, 10), 2026),
    ],
)
def test_get_current_academic_year(current_date, expected_year):
    assert services.get_current_academic_year(current_date) == expected_year


def test_get_teacher_weeks_uses_academic_year(monkeypatch):
    expected = [
        repositories.AttestationScheduleSchema(week=1, dates="6 - 12 октября", is_open=True)
    ]
    schedule_mock = MagicMock(return_value=expected)
    monkeypatch.setattr(repositories, "get_attestation_schedule", schedule_mock)

    result = services.get_teacher_weeks(date(2026, 5, 10))

    assert result == expected
    schedule_mock.assert_called_once_with(2025)


def test_get_teacher_pairs_returns_list_or_empty(monkeypatch):
    pair = TeacherPairSchema(
        pair_id=101,
        group_id=5,
        group_name="26240",
        subject_id=8,
        subject_name="Математический анализ",
        type="семинар",
    )
    monkeypatch.setattr(repositories, "get_teacher_pairs", lambda db, tid: [pair])
    assert services.get_teacher_pairs(MagicMock(), 201) == [pair]

    monkeypatch.setattr(repositories, "get_teacher_pairs", lambda db, tid: None)
    assert services.get_teacher_pairs(MagicMock(), 201) == []


def test_service_repository_delegations(monkeypatch):
    db = MagicMock()
    sheet = PairGradesSheetSchema(
        pair_id=101,
        group_name="26240",
        subject_name="Математический анализ",
        year=2026,
        test_week_num=1,
        students=[],
    )
    updated_row = StudentRowGradeSchema(
        student_id=12,
        record_book_num="262001",
        full_name="Иванов Иван Иванович",
        grade="5",
    )

    monkeypatch.setattr(repositories, "verify_teacher_pair_access", lambda d, t, p: True)
    monkeypatch.setattr(repositories, "get_pair_grades_sheet", lambda d, p, y, w: sheet)
    monkeypatch.setattr(repositories, "upsert_pair_grades_bulk", lambda **kw: len(kw["grades"]))
    monkeypatch.setattr(repositories, "upsert_single_student_grade", lambda **kw: updated_row)

    assert services.verify_teacher_pair_access(db, 201, 101) is True
    assert services.get_pair_grades_sheet(db, 101, 2026, 1) == sheet
    assert (
        services.upsert_pair_grades_bulk(
            db, 101, 2026, 1, [GradeInputItem(student_id=12, grade="5")]
        )
        == 1
    )
    assert services.upsert_single_student_grade(db, 101, 12, 2026, 1, "5") == updated_row


def test_build_grades_excel_returns_valid_xlsx_bytes():
    sheet = PairGradesSheetSchema(
        pair_id=101,
        group_name="26240",
        subject_name="Математический анализ",
        year=2026,
        test_week_num=1,
        students=[
            StudentRowGradeSchema(
                student_id=12,
                record_book_num="262001",
                full_name="Иванов Иван Иванович",
                grade="5",
            ),
            StudentRowGradeSchema(
                student_id=13,
                record_book_num="262002",
                full_name="Смирнова Анна Сергеевна",
                grade=None,
            ),
        ],
    )

    raw_bytes = services.build_grades_excel(sheet)

    assert isinstance(raw_bytes, bytes)
    wb = load_workbook(BytesIO(raw_bytes))
    ws = wb.active
    assert ws.title == "Ведомость"
    rows = list(ws.iter_rows(values_only=True))
    assert rows[0][:2] == ("Группа:", "26240")
    assert rows[1][:2] == ("Дисциплина:", "Математический анализ")
    assert rows[2][:2] == ("Год / Неделя:", "2026 / 1")
    assert rows[4] == ("№", "ФИО студента", "Оценка")
    assert rows[5] == (1, "Иванов Иван Иванович", "5")
    assert rows[6] == (2, "Смирнова Анна Сергеевна", None)
