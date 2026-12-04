from flask import Blueprint, jsonify
from .services import getCurSemester, getAttestationSchedule, getCurrUser

students_blueprint = Blueprint("students", __name__)

@students_blueprint.route("current-semester", methods=["GET"])
def current_semester():
    semester = getCurSemester()
    return jsonify(semester.model_dump())

@students_blueprint.route("attestation-schedule", methods=["GET"])
def attestation_schedule():
    schedule = getAttestationSchedule()
    return jsonify([week.model_dump() for week in schedule])

@students_blueprint.route("me", methods=["GET"])
def me():
    user = getCurrUser() # пока нет авторизации, только None и 401 Unauthorized соответственно
    if user is None:
        return jsonify({"error": "Unauthorized"}), 401
    return jsonify(user.model_dump()), 200
    