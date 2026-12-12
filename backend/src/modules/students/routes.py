from flask import Blueprint, current_app, jsonify, request
from flask_jwt_extended import get_jwt_identity, jwt_required

from ...decorators import require_roles
from ...errors import AppError, HttpCode
from ...repositories import Roles, UserBaseSchema, get_student_grades, get_user_by_id, get_teacher_profile, get_student_profile


from . import services
from .schemas import WeekParamsSchema, MeResponseSchema

students_blueprint = Blueprint("students", __name__)


def _read_week_params(required: bool):
    has_year = "year" in request.args
    has_week = "test_week_num" in request.args

    if not required and not has_year and not has_week:
        return None, None

    if has_year != has_week or (required and not (has_year and has_week)):
        raise AppError(HttpCode.BadRequest, "Необходимо передать параметры year и test_week_num")

    '''params = WeekParamsSchema(
        year=request.args.get("year", type=int),
        test_week_num=request.args.get("test_week_num", type=int),
    )'''

    return request.args.get("year", type=int), request.args.get("test_week_num", type=int)


@students_blueprint.route("current-semester", methods=["GET"])
def current_semester():
    semester = services.get_current_semester()
    return jsonify(semester.model_dump())

@students_blueprint.route("attestation-schedule", methods=["GET"])
def attestation_schedule():
    year: int | None = None
    if "year" in request.args:
        raw_year = request.args.get("year")
        try:
            year = int(raw_year)
        except (TypeError, ValueError) as exc:
            raise AppError(HttpCode.BadRequest, "Некорректный параметр year") from exc
        if not 2000 <= year <= 2100:
            raise AppError(HttpCode.BadRequest, "Некорректный параметр year")

    schedule = services.get_attestation_schedule(year)
    return jsonify([week.model_dump() for week in schedule])

@students_blueprint.route("students/me/weeks", methods=["GET"])
@require_roles(Roles.STUDENT)
def student_available_weeks(current_user: UserBaseSchema):
    db = current_app.config["db"]

    weeks = services.get_student_available_weeks(db, current_user.id)

    for i in range(len(weeks)):
        weeks[i] = weeks[i].model_dump()
        if weeks[i]['test_week_num'] == 1:
            weeks[i]['label'] = "6 - 12 октября"
        if weeks[i]['test_week_num'] == 2:
            weeks[i]['label'] = "16 - 22 ноября"
        if weeks[i]['test_week_num'] == 3:
            weeks[i]['label'] = "22 - 29 декабря"
        if weeks[i]['test_week_num'] == 4:
            weeks[i]['label'] = "6 - 12 марта"
        if weeks[i]['test_week_num'] == 5:
            weeks[i]['label'] = "16 - 22 апреля"
        if weeks[i]['test_week_num'] == 6:
            weeks[i]['label'] = "22 - 29 мая"



    return jsonify(weeks), 200


@students_blueprint.route("students/me/subjects", methods=["GET"])
@require_roles(Roles.STUDENT)
def student_subjects(current_user: UserBaseSchema):
    db = current_app.config["db"]

    result = services.get_student_subjects(db, current_user.id)
    return jsonify([
        item.model_dump()
        for item in result
    ]), 200


@students_blueprint.route("students/me/grades", methods=["GET"])
@require_roles(Roles.STUDENT)
#@jwt_required()
def student_grades(current_user: UserBaseSchema):
    db = current_app.config["db"]
    #id = int(get_jwt_identity())
    year, test_week_num = _read_week_params(required=True)

    print("====================", year, test_week_num, type(year), type(test_week_num), flush=True)

    result = services.get_student_grades(db, current_user.id, year, test_week_num)
    #result = get_student_grades(db, current_user.id, year, test_week_num)

    return jsonify([
        item.model_dump()
        for item in result
    ]), 200


@students_blueprint.route("students/me/scholarships", methods=["GET"])
@require_roles(Roles.STUDENT)
def student_scholarships(current_user: UserBaseSchema):
    db = current_app.config["db"]
    year, test_week_num = _read_week_params(required=False)
    result = services.get_student_scholarships(
        db=db,
        student_id=current_user.id,
        year=year,
        test_week_num=test_week_num,
    )

    return jsonify(result.model_dump()), 200

#401 Unauthorized пока нет
#Почитал, нужно на уровне приложения делать хэндлер в JWTManager(app)
@students_blueprint.route("me", methods=["GET"])
@jwt_required()
def me():
    db = current_app.config["db"]
    user_id = int(get_jwt_identity())

    user = get_user_by_id(db, user_id)
    if not user:
        return jsonify({"error": "NotFound", "message": "Пользователь не найден"}), 404

    name_parts = user.full_name.split()
    last_name = name_parts[0] if len(name_parts) > 0 else ""
    first_name = name_parts[1] if len(name_parts) > 1 else ""
    middle_name = name_parts[2] if len(name_parts) > 2 else None

    role = user.role

    response_data = {
        "id": user.id,
        "first_name": first_name,
        "last_name": last_name,
        "middle_name": middle_name,
        "login": user.login,
        "roles": role,
    }
    if "student" in role:
        student = get_student_profile(db, user_id)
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
    if "teacher" in role or "admin" in role:
        teacher = get_teacher_profile(db, user_id)
        if teacher:
            response_data["teacher_info"] = {
                "speciality": teacher.speciality,
                "position": teacher.position,
            }
    validated = MeResponseSchema(**response_data)
    return jsonify(validated.model_dump(exclude_none=True)), 200