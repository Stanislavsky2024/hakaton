import pytest
from pydantic import ValidationError
from src.modules.teachers.schemas import (
    GradeInputItem,
    PairGradesBulkResponseSchema,
    PairGradesBulkSchema,
    PairGradesSheetSchema,
    PairWeekQuerySchema,
    SingleGradePatchSchema,
    StudentRowGradeSchema,
    TeacherPairSchema,
)


def test_teacher_pair_and_sheet_schemas_serialize():
    pair = TeacherPairSchema(
        pair_id=101,
        group_id=5,
        group_name="26240",
        subject_id=8,
        subject_name="Математический анализ",
        type="семинар",
    )
    row = StudentRowGradeSchema(
        student_id=12,
        record_book_num="262001",
        full_name="Иванов Иван Иванович",
        grade="5",
    )
    sheet = PairGradesSheetSchema(
        pair_id=101,
        group_name="26240",
        subject_name="Математический анализ",
        year=2026,
        test_week_num=1,
        students=[row],
    )

    assert pair.pair_id == 101
    assert sheet.students[0].grade == "5"


@pytest.mark.parametrize("year,week", [(2000, 1), (2026, 3), (2100, 6)])
def test_pair_week_query_schema_accepts_valid_boundaries(year, week):
    query = PairWeekQuerySchema(year=year, test_week_num=week)
    assert query.year == year
    assert query.test_week_num == week


@pytest.mark.parametrize(
    "year,week",
    [(1999, 1), (2101, 1), (2026, 0), (2026, 7), ("abc", 1)],
)
def test_pair_week_query_schema_rejects_invalid_values(year, week):
    with pytest.raises(ValidationError):
        PairWeekQuerySchema(year=year, test_week_num=week)


@pytest.mark.parametrize("grade", ["2", "3", "4", "5", "ЗАЧЕТ", "НЕЗАЧЕТ", None])
def test_grade_input_item_and_patch_accept_allowed_grades(grade):
    item = GradeInputItem(student_id=12, grade=grade)
    patch = SingleGradePatchSchema(year=2026, test_week_num=1, grade=grade)

    assert item.grade == grade
    assert patch.grade == grade


@pytest.mark.parametrize("bad_grade", ["1", "6", "A", "зачет", "незачет", ""])
def test_grade_input_item_and_patch_reject_invalid_grades(bad_grade):
    with pytest.raises(ValidationError):
        GradeInputItem(student_id=12, grade=bad_grade)

    with pytest.raises(ValidationError):
        SingleGradePatchSchema(year=2026, test_week_num=1, grade=bad_grade)


@pytest.mark.parametrize("bad_student_id", [0, -1, "bad"])
def test_grade_input_item_rejects_invalid_student_id(bad_student_id):
    with pytest.raises(ValidationError):
        GradeInputItem(student_id=bad_student_id, grade="5")


def test_pair_grades_bulk_and_response_schemas():
    bulk = PairGradesBulkSchema(
        year=2026,
        test_week_num=2,
        grades=[
            GradeInputItem(student_id=12, grade="5"),
            GradeInputItem(student_id=13, grade=None),
        ],
    )
    resp = PairGradesBulkResponseSchema(updated_count=2)

    assert len(bulk.grades) == 2
    assert resp.model_dump() == {"status": "success", "updated_count": 2}
