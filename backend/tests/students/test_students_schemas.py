import pytest
from pydantic import ValidationError


def test_student_grade_item_schema_accepts_allowed_grades_and_none():
    from src.modules.students.schemas import StudentGradeItemSchema

    for valid_grade in ("2", "3", "4", "5", "ЗАЧЕТ", "НЕЗАЧЕТ", None):
        item = StudentGradeItemSchema(
            subject_id=1,
            subject_name="Математический анализ",
            category="Математика",
            teacher_name="Петров Пётр Петрович",
            grade=valid_grade,
        )
        assert item.grade == valid_grade


@pytest.mark.parametrize("bad_grade", ["1", "6", "A", "зачет"])
def test_student_grade_item_schema_rejects_invalid_grades(bad_grade):
    from src.modules.students.schemas import StudentGradeItemSchema

    with pytest.raises(ValidationError):
        StudentGradeItemSchema(
            subject_id=1,
            subject_name="Математический анализ",
            category="Математика",
            teacher_name="Петров Пётр Петрович",
            grade=bad_grade,
        )


def test_scholarship_schemas_enforce_non_negative_amounts_and_valid_statuses():
    from src.modules.students.schemas import (
        ScholarshipItemSchema,
        ScholarshipSummarySchema,
    )

    summary = ScholarshipSummarySchema(
        total_expected_amount=3500.0,
        items=[
            ScholarshipItemSchema(
                category="ГАС",
                status="assigned",
                amount=3500.0,
                reason="Все оценки >= 4",
            )
        ],
    )
    assert summary.total_expected_amount == 3500.0

    with pytest.raises(ValidationError):
        ScholarshipItemSchema(
            category="ГАС",
            status="assigned",
            amount=-100.0,
            reason="invalid",
        )

    with pytest.raises(ValidationError):
        ScholarshipItemSchema(
            category="ГАС",
            status="unknown_status",
            amount=0.0,
            reason="invalid",
        )


def test_me_response_schema_optional_fields():
    from src.modules.students.schemas import MeResponseSchema, StudentInfoResponse

    me = MeResponseSchema(
        id=10,
        first_name="Иван",
        last_name="Иванов",
        middle_name=None,
        login="i.ivanov@g.nsu.ru",
        roles=["student"],
        student_info=StudentInfoResponse(
            record_book_num="262001",
            actual_group_id=5,
            group_name="26240",
            faculty="FIT",
            ed_start_year=2026,
            ed_end_year=2030,
            dorm=True,
            admission_type="общий конкурс",
        ),
    )
    dumped = me.model_dump(exclude_none=True)
    assert "middle_name" not in dumped
    assert dumped["roles"] == ["student"]
    assert dumped["student_info"]["group_name"] == "26240"


def test_student_subject_schema_rejects_non_positive_hours_and_ids():
    from src.modules.students.schemas import StudentSubjectSchema

    with pytest.raises(ValidationError):
        StudentSubjectSchema(
            pair_id=-1,
            subject_id=0,
            subject_name="Алгебра",
            category="Математика",
            type="семинар",
            hours_per_week=-4,
            teacher_name="Петров П.П.",
        )


def test_week_option_schema_rejects_out_of_range_week_num():
    from src.modules.students.schemas import WeekOptionSchema

    with pytest.raises(ValidationError):
        WeekOptionSchema(year=2026, test_week_num=0, label="Некорректная неделя")


def test_scholarship_summary_schema_rejects_mismatched_total():
    from src.modules.students.schemas import ScholarshipSummarySchema

    with pytest.raises(ValidationError):
        ScholarshipSummarySchema(total_expected_amount=9999.0, items=[])


def test_scholarship_summary_schema_rejects_negative_total():
    from src.modules.students.schemas import ScholarshipSummarySchema

    with pytest.raises(ValidationError):
        ScholarshipSummarySchema(total_expected_amount=-1.0, items=[])


def test_me_response_schema_accepts_roles_list_and_teacher_info():
    from src.modules.students.schemas import MeResponseSchema, TeacherInfoResponse

    me = MeResponseSchema(
        id=20,
        first_name="Алексей",
        last_name="Сидоров",
        login="a.sidorov@nsu.ru",
        roles=["teacher"],
        teacher_info=TeacherInfoResponse(speciality="Алгебра", position="доцент"),
    )
    dumped = me.model_dump(exclude_none=True)
    assert dumped["roles"] == ["teacher"]
    assert "student_info" not in dumped
    assert dumped["teacher_info"]["position"] == "доцент"


def test_cur_semester_and_attestation_schedule_schemas_happy_path():
    from src.modules.students.schemas import (
        attestationScheduleSchema,
        curSemesterSchema,
    )

    sem = curSemesterSchema(name="Осенний семестр", year=2026)
    sched = attestationScheduleSchema(week=1, dates="6-12 октября")
    assert sem.year == 2026
    assert sched.week == 1

