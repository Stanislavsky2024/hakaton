from io import BytesIO

from flask import Blueprint, current_app, jsonify, send_file
from flask_pydantic import validate

from ... import repositories
from ...decorators import require_roles
from ...errors import AppError, HttpCode
from ...repositories import Roles
from . import services
from .schemas import (
    PairGradesBulkResponseSchema,
    PairGradesBulkSchema,
    PairWeekQuerySchema,
    SingleGradePatchSchema,
)

teachers_blueprint = Blueprint("teachers", __name__)


@teachers_blueprint.route("/teachers/me/pairs", methods=["GET"])
@require_roles(Roles.TEACHER, Roles.ADMIN)
def get_pairs(current_user: repositories.UserBaseSchema):
    db = current_app.config["db"]
    pairs = services.get_teacher_pairs(db, current_user.id)
    return jsonify([pair.model_dump() for pair in pairs]), 200


@teachers_blueprint.route("/teachers/me/weeks", methods=["GET"])
@require_roles(Roles.TEACHER, Roles.ADMIN)
def get_weeks(current_user: repositories.UserBaseSchema):
    weeks = services.get_teacher_weeks()
    year = weeks[-1]
    weeks = weeks[:-1]
    for i in range(len(weeks)):
        weeks[i] = weeks[i].model_dump()
        weeks[i]['year'] = year
    return jsonify(weeks), 200


@teachers_blueprint.route("/teachers/pairs/<int:pair_id>/grades", methods=["GET"])
@require_roles(Roles.TEACHER, Roles.ADMIN)
@validate()
def get_pair_grades(
    current_user: repositories.UserBaseSchema, pair_id: int, query: PairWeekQuerySchema
):
    db = current_app.config["db"]
    if not services.verify_teacher_pair_access(db, current_user.id, pair_id):
        raise AppError(HttpCode.Forbidden, "У пользователя нет прав на операцию")

    grades_data = services.get_pair_grades_sheet(db, pair_id, query.year, query.test_week_num)
    if grades_data is None: raise AppError(HttpCode.NotFound, "Пользователь не найден")
    return jsonify(grades_data.model_dump()), 200


@teachers_blueprint.route("/teachers/pairs/<int:pair_id>/grades", methods=["POST"])
@require_roles(Roles.TEACHER, Roles.ADMIN)
@validate()
def upsert_pair_grades(
    current_user: repositories.UserBaseSchema, pair_id: int, body: PairGradesBulkSchema
):
    db = current_app.config["db"]
    if not services.verify_teacher_pair_access(db, current_user.id, pair_id):
        raise AppError(HttpCode.Forbidden, "У пользователя нет прав на операцию")

    updated_count = services.upsert_pair_grades_bulk(
        db=db,
        pair_id=pair_id,
        year=body.year,
        test_week_num=body.test_week_num,
        grades=body.grades,
    )
    response = PairGradesBulkResponseSchema(updated_count=updated_count)
    return jsonify(response.model_dump()), 200


@teachers_blueprint.route(
    "/teachers/pairs/<int:pair_id>/grades/<int:student_id>", methods=["PATCH"]
)
@require_roles(Roles.TEACHER, Roles.ADMIN)
@validate()
def update_single_grade(
    current_user: repositories.UserBaseSchema,
    pair_id: int,
    student_id: int,
    body: SingleGradePatchSchema,
):
    db = current_app.config["db"]
    if not services.verify_teacher_pair_access(db, current_user.id, pair_id):
        raise AppError(HttpCode.Forbidden, "У пользователя нет прав на операцию")

    result = services.upsert_single_student_grade(
        db=db,
        pair_id=pair_id,
        student_id=student_id,
        year=body.year,
        test_week_num=body.test_week_num,
        grade=body.grade,
    )
    if result is None: raise AppError(HttpCode.NotFound, "Пользователь не найден")
    return jsonify(result.model_dump()), 200


@teachers_blueprint.route("/teachers/pairs/<int:pair_id>/export", methods=["GET"])
@require_roles(Roles.TEACHER, Roles.ADMIN)
@validate()
def export_grades(
    current_user: repositories.UserBaseSchema, pair_id: int, query: PairWeekQuerySchema
):
    db = current_app.config["db"]
    if not services.verify_teacher_pair_access(db, current_user.id, pair_id):
        raise AppError(HttpCode.Forbidden, "У пользователя нет прав на операцию")

    grades_data = services.get_pair_grades_sheet(db, pair_id, query.year, query.test_week_num)
    if grades_data is None: raise AppError(HttpCode.NotFound, "Пользователь не найден")
    excel_bytes = services.build_grades_excel(grades_data)

    filename = f"{grades_data.group_name}_{grades_data.subject_name}_w{query.test_week_num}.xlsx"
    return send_file(
        BytesIO(excel_bytes),
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        as_attachment=True,
        download_name=filename,
    )
