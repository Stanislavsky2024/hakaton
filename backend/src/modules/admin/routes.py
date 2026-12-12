
from io import BytesIO

from flask import Blueprint, current_app, jsonify, send_file
from flask_pydantic import validate

from ... import repositories
from ...decorators import require_roles
from ...errors import AppError, HttpCode
from ...repositories import Roles

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from .schemas import AttestationResultsQuery


admin_blueprint = Blueprint("admin", __name__)


@admin_blueprint.route("/admin/attestation-results", methods=["GET"])
@require_roles(Roles.ADMIN)
@validate()
def get_attestation_results(
    current_user: repositories.UserBaseSchema,
    query: AttestationResultsQuery,
):
    db = current_app.config["db"]

    year = query.year
    test_week_num = query.test_week_num
    faculty = query.faculty
    ed_start_year = query.ed_start_year
    group_id = query.group_id

    results = repositories.get_admin_attestation_results(
        db=db,
        year=year,
        test_week_num=test_week_num,
        faculty=faculty,
        ed_start_year=ed_start_year,
        group_id=group_id,
    )

    if results is None:
        raise AppError(
            HttpCode.NotFound,
            "По выбранным фильтрам данные за контрольную неделю отсутствуют",
        )

    return jsonify({
        "year": year,
        "test_week_num": test_week_num,
        "results": [
            result.model_dump(mode="json") for result in results
        ],
    }), 200


@admin_blueprint.route("/admin/reports/export", methods=["GET"])
@require_roles(Roles.ADMIN)
@validate()
def export_admin_report(
    current_user: repositories.UserBaseSchema,
    query: AttestationResultsQuery,
):
    db = current_app.config["db"]

    year = query.year
    test_week_num = query.test_week_num
    faculty = query.faculty
    ed_start_year = query.ed_start_year
    group_id = query.group_id

    results = repositories.get_admin_attestation_results(
        db=db,
        year=year,
        test_week_num=test_week_num,
        faculty=faculty,
        ed_start_year=ed_start_year,
        group_id=group_id,
    )

    if results is None:
        raise AppError(
            HttpCode.NotFound,
            "По выбранным фильтрам данные за контрольную неделю отсутствуют",
        )

    wb = Workbook()
    ws = wb.active
    ws.title = "Сводная ведомость"

    ws.append(["Сводная ведомость"])
    ws.append(["Учебный год:", year])
    ws.append(["Аттестационная неделя:", test_week_num])
    ws.append([])

    ws.append([
        "№",
        "Факультет",
        "Группа",
        "Дисциплина",
        "Преподаватель",
        "Студент",
        "Номер зачётной книжки",
        "Оценка",
    ])

    for cell in ws[5]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill(
            start_color="2F5597",
            end_color="2F5597",
            fill_type="solid",
        )
        cell.alignment = Alignment(
            horizontal="center",
            vertical="center",
        )

    for idx, result in enumerate(results, start=1):
        ws.append([
            idx,
            result.faculty,
            result.group_name,
            result.subject_name,
            result.teacher_name,
            result.student_name,
            result.record_book_num,
            result.grade if result.grade is not None else "",
        ])

    for col_idx, col_cells in enumerate(ws.columns, start=1):
        max_len = max(
            len(str(cell.value or "")) for cell in col_cells
        )
        ws.column_dimensions[
            get_column_letter(col_idx)
        ].width = max_len + 4

    ws.freeze_panes = "A6"
    ws.auto_filter.ref = f"A5:H{ws.max_row}"

    excel_file = BytesIO()
    wb.save(excel_file)
    excel_file.seek(0)

    filename = f"vedomost_{faculty or 'all'}_{year}_week{test_week_num}.xlsx"

    return send_file(
        excel_file,
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        as_attachment=True,
        download_name=filename,
    )
