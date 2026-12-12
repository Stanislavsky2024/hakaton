
from io import BytesIO

import pytest
from openpyxl import load_workbook

from ...src.modules.admin.services import _build_admin_report_excel
from ...src.repositories import AdminResultRowSchema


@pytest.fixture
def admin_results():
    return [
        AdminResultRowSchema(
            faculty="ФИТ",
            group_name="21201",
            subject_name="Математический анализ",
            teacher_name="Иванов Иван Иванович",
            student_name="Петров Петр Петрович",
            record_book_num="123456",
            grade="5",
        ),
        AdminResultRowSchema(
            faculty="ФИТ",
            group_name="21201",
            subject_name="Дискретная математика",
            teacher_name="Сидоров Сидор Сидорович",
            student_name="Петров Петр Петрович",
            record_book_num="123456",
            grade="ЗАЧЕТ",
        ),
    ]


def test_build_admin_report_excel_returns_bytesio(admin_results):
    result = _build_admin_report_excel(
        results=admin_results,
        year=2026,
        test_week_num=2,
    )

    assert isinstance(result, BytesIO)


def test_build_admin_report_excel_sheet_name(admin_results):
    result = _build_admin_report_excel(
        results=admin_results,
        year=2026,
        test_week_num=2,
    )

    workbook = load_workbook(result)

    assert "Сводная ведомость" in workbook.sheetnames


def test_build_admin_report_excel_metadata(admin_results):
    result = _build_admin_report_excel(
        results=admin_results,
        year=2026,
        test_week_num=2,
    )

    workbook = load_workbook(result)
    sheet = workbook["Сводная ведомость"]

    assert sheet["A1"].value == "Сводная ведомость"
    assert sheet["A2"].value == "Учебный год:"
    assert sheet["A3"].value == "Аттестационная неделя:"


def test_build_admin_report_excel_headers(admin_results):
    result = _build_admin_report_excel(
        results=admin_results,
        year=2026,
        test_week_num=2,
    )

    workbook = load_workbook(result)
    sheet = workbook["Сводная ведомость"]

    expected_headers = [
        "№",
        "Факультет",
        "Группа",
        "Дисциплина",
        "Преподаватель",
        "Студент",
        "Номер зачётной книжки",
        "Оценка",
    ]

    actual_headers = [
        sheet.cell(row=5, column=column).value
        for column in range(1, 9)
    ]

    assert actual_headers == expected_headers


def test_build_admin_report_excel_data(admin_results):
    result = _build_admin_report_excel(
        results=admin_results,
        year=2026,
        test_week_num=2,
    )

    workbook = load_workbook(result)
    sheet = workbook["Сводная ведомость"]

    assert sheet["A6"].value == 1
    assert sheet["B6"].value == "ФИТ"
    assert sheet["C6"].value == "21201"
    assert sheet["D6"].value == "Математический анализ"
    assert sheet["E6"].value == "Иванов Иван Иванович"
    assert sheet["F6"].value == "Петров Петр Петрович"
    assert sheet["G6"].value == "123456"
    assert sheet["H6"].value == "5"

    assert sheet["A7"].value == 2
    assert sheet["D7"].value == "Дискретная математика"
    assert sheet["H7"].value == "ЗАЧЕТ"


def test_build_admin_report_excel_empty_results():
    result = _build_admin_report_excel(
        results=[],
        year=2026,
        test_week_num=2,
    )

    workbook = load_workbook(result)
    sheet = workbook["Сводная ведомость"]

    assert sheet.max_row == 5
    assert sheet["A5"].value == "№"


def test_build_admin_report_excel_freeze_panes(admin_results):
    result = _build_admin_report_excel(
        results=admin_results,
        year=2026,
        test_week_num=2,
    )

    workbook = load_workbook(result)
    sheet = workbook["Сводная ведомость"]

    assert sheet.freeze_panes == "A6"


def test_build_admin_report_excel_auto_filter(admin_results):
    result = _build_admin_report_excel(
        results=admin_results,
        year=2026,
        test_week_num=2,
    )

    workbook = load_workbook(result)
    sheet = workbook["Сводная ведомость"]

    assert sheet.auto_filter.ref == "A5:H7"
