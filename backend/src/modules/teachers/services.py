from datetime import date
from io import BytesIO

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from ... import repositories
from ...db import DatabasePool
from .schemas import (
    GradeInputItem,
    PairGradesSheetSchema,
    StudentRowGradeSchema,
    TeacherPairSchema,
)


def get_current_academic_year(today: date | None = None) -> int:
    current_date = today or date.today()
    return current_date.year if current_date.month >= 9 else current_date.year - 1


def get_teacher_pairs(db: DatabasePool, teacher_id: int) -> list[TeacherPairSchema]:
    return repositories.get_teacher_pairs(db, teacher_id) or []


def get_teacher_weeks(
    today: date | None = None,
):
    academic_year = get_current_academic_year(today)
    lst = repositories.get_attestation_schedule(academic_year)
    lst.append(academic_year)
    return lst


def verify_teacher_pair_access(db: DatabasePool, teacher_id: int, pair_id: int) -> bool:
    return repositories.verify_teacher_pair_access(db, teacher_id, pair_id)


def get_pair_grades_sheet(
    db: DatabasePool, pair_id: int, year: int, test_week_num: int
) -> PairGradesSheetSchema | None:
    return repositories.get_pair_grades_sheet(db, pair_id, year, test_week_num)


def upsert_pair_grades_bulk(
    db: DatabasePool,
    pair_id: int,
    year: int,
    test_week_num: int,
    grades: list[GradeInputItem],
) -> int:
    return repositories.upsert_pair_grades_bulk(
        db=db,
        pair_id=pair_id,
        year=year,
        test_week_num=test_week_num,
        grades=grades,
    )


def upsert_single_student_grade(
    db: DatabasePool,
    pair_id: int,
    student_id: int,
    year: int,
    test_week_num: int,
    grade: str | None,
) -> StudentRowGradeSchema | None:
    return repositories.upsert_single_student_grade(
        db=db,
        pair_id=pair_id,
        student_id=student_id,
        year=year,
        test_week_num=test_week_num,
        grade=grade,
    )


def build_grades_excel(sheet: PairGradesSheetSchema) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = "Ведомость"

    ws.append(["Группа:", sheet.group_name])
    ws.append(["Дисциплина:", sheet.subject_name])
    ws.append(["Год / Неделя:", f"{sheet.year} / {sheet.test_week_num}"])
    ws.append([])

    ws.append(["№", "ФИО студента", "Оценка"])
    for cell in ws[ws.max_row]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill(start_color="2F5597", end_color="2F5597", fill_type="solid")
        cell.alignment = Alignment(horizontal="center")

    for idx, student in enumerate(sheet.students, start=1):
        ws.append([
            idx,
            student.full_name,
            student.grade if student.grade is not None else "",
        ])

    for col_idx, col_cells in enumerate(ws.columns, start=1):
        max_len = max(len(str(c.value or "")) for c in col_cells)
        ws.column_dimensions[get_column_letter(col_idx)].width = max_len + 4

    buf = BytesIO()
    wb.save(buf)
    return buf.getvalue()
