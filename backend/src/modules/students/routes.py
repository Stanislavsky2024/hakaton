from flask import Blueprint, jsonify, current_app, request
from flask_jwt_extended import jwt_required, get_jwt_identity
from werkzeug.exceptions import HTTPException  
from ... import repositories as repositories
from flask_jwt_extended.exceptions import JWTExtendedException
from jwt.exceptions import PyJWTError
from .schemas import *

students_blueprint = Blueprint("students", __name__)
def _read_week_params(required: bool):
    if not required and "year" not in request.args and "test_week_num" not in request.args:
        return None, None, None

    year = request.args.get("year", type=int)
    week = request.args.get("test_week_num", type=int)
    return year, week, None


@students_blueprint.route("current-semester", methods=["GET"])
def current_semester():
    semester = repositories.get_current_semester()
    return jsonify(semester.model_dump())

@students_blueprint.route("attestation-schedule", methods=["GET"])
def attestation_schedule():
    schedule = repositories.get_attestation_schedule()
    return jsonify([week.model_dump() for week in schedule])

@students_blueprint.route("students/me/weeks", methods=["GET"])
@jwt_required()
def student_available_weeks():
    db = current_app.config["db"]
    student_id = int(get_jwt_identity())

    weeks = repositories.get_student_available_weeks(db, student_id)
    return jsonify([
        week.model_dump()
        for week in weeks
    ]), 200


@students_blueprint.route("students/me/subjects", methods=["GET"])
@jwt_required()
def student_subjects():
    db = current_app.config["db"]
    student_id = int(get_jwt_identity())

    result = repositories.get_student_subjects(db, student_id)
    return jsonify([
        item.model_dump()
        for item in result
    ]), 200


# @students_blueprint.route("students/me/grades", methods=["GET"])
# @jwt_required()
# def student_grades():
#     db = current_app.config["db"]
#     student_id = int(get_jwt_identity())

#     year, test_week_num, error_response = _read_week_params(required=True)
#     if error_response:
#         return error_response

#     result = repositories.get_student_grades(db, student_id, year, test_week_num)
#     return jsonify(result.model_dump()), 200


# @students_blueprint.route("students/me/scholarships", methods=["GET"])
# @jwt_required()
# def student_scholarships():
#     db = current_app.config["db"]
#     student_id = int(get_jwt_identity())
#     year, test_week_num, error_response = _read_week_params(required=False)
#     if error_response:
#         return error_response
#     result = repositories.get_student_scholarships(
#         db=db,
#         student_id=student_id,
#         year=year,
#         test_week_num=test_week_num,
#     )

#     return jsonify(result.model_dump()), 200

#401 Unauthorized пока нет
#Почитал, нужно на уровне приложения делать хэндлер в JWTManager(app)
@students_blueprint.route("me", methods=["GET"])
@jwt_required()
def me():
    db = current_app.config["db"]
    user_id = int(get_jwt_identity())

    user = repositories.get_user_by_id(db, user_id)
    if not user:
        return jsonify({"error": "NotFound", "message": "Пользователь не найден"}), 404

    name_parts = user.full_name.split()
    last_name = name_parts[0] if len(name_parts) > 0 else ""
    first_name = name_parts[1] if len(name_parts) > 1 else ""
    middle_name = name_parts[2] if len(name_parts) > 2 else None

    role = user.role[0] if isinstance(user.role, list) else user.role

    response_data = {
        "id": user.id,
        "first_name": first_name,
        "last_name": last_name,
        "middle_name": middle_name,
        "login": user.login,
        "role": role,
    }
    if role == "student":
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
    elif role == "teacher":
        teacher = repositories.get_teacher_profile(db, user_id)
        if teacher:
            response_data["teacher_info"] = {
                "speciality": teacher.speciality,
                "position": teacher.position,
            }
    validated = MeResponseSchema(**response_data)
    return jsonify(validated.model_dump(exclude_none=True)), 200