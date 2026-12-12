from ... import repositories
from ...db import DatabasePool
from ...errors import AppError, HttpCode
from ...repositories import Roles
from .schemas import MeResponseSchema


def get_current_semester() -> repositories.CurSemesterSchema:
    return repositories.get_current_semester()


def get_attestation_schedule(year: int | None = None) -> list[repositories.AttestationScheduleSchema]:
    return repositories.get_attestation_schedule(year)


def get_student_available_weeks(
    db: DatabasePool, student_id: int
) -> list[repositories.WeekOptionSchema]:
    return repositories.get_student_available_weeks(db, student_id) or []


def get_student_subjects(
    db: DatabasePool, student_id: int
) -> list[repositories.StudentSubjectSchema]:
    return repositories.get_student_subjects(db, student_id) or []


def get_student_grades(
    db: DatabasePool, student_id: int, year: int, test_week_num: int
) -> list[repositories.StudentGradeItemSchema]:
    return repositories.get_student_grades(db, student_id, year, test_week_num) or []


def get_student_scholarships(
    db: DatabasePool,
    student_id: int,
    year: int | None,
    test_week_num: int | None,
) -> repositories.ScholarshipSummarySchema:
    result = repositories.get_student_scholarships(
        db=db,
        student_id=student_id,
        year=year,
        test_week_num=test_week_num,
    )
    if result is None:
        raise AppError(HttpCode.NotFound, "Данные о стипендиях не найдены")
    return result


def get_me_profile(db: DatabasePool, user_id: int) -> MeResponseSchema:
    user = repositories.get_user_by_id(db, user_id)
    if not user:
        raise AppError(HttpCode.NotFound, "Пользователь не найден")

    name_parts = user.full_name.split()
    last_name = name_parts[0] if len(name_parts) > 0 else ""
    first_name = name_parts[1] if len(name_parts) > 1 else ""
    middle_name = name_parts[2] if len(name_parts) > 2 else None

    role = user.role

    response_data: dict[str, object] = {
        "id": user.id,
        "first_name": first_name,
        "last_name": last_name,
        "middle_name": middle_name,
        "login": user.login,
        "roles": role,
    }
    if Roles.STUDENT in role:
        student = repositories.get_student_profile(db, user_id)
        if student:
            response_data["student_info"] = {
                "record_book_num": student.record_book_num,
                "actual_group_id": student.actual_group_id,
                "group_name": student.group_name,
                "faculty": student.faculty,
                "ed_start_year": student.ed_start_year,
                "ed_end_year": student.ed_start_year + 4,
                "dorm": student.dorm,
                "admission_type": student.admission_type,
            }
    if Roles.TEACHER in role or Roles.ADMIN in role:
        teacher = repositories.get_teacher_profile(db, user_id)
        if teacher:
            response_data["teacher_info"] = {
                "speciality": teacher.speciality,
                "position": teacher.position,
            }

    return MeResponseSchema(**response_data)
