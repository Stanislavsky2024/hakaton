from unittest.mock import MagicMock

import pytest


@pytest.fixture(autouse=True)
def mock_student_user(monkeypatch):
    from src import repositories

    monkeypatch.setattr(
        repositories,
        "get_user_by_id",
        lambda db, uid: repositories.UserBaseSchema(
            id=uid,
            full_name="Иванов Иван Иванович",
            login="i.ivanov@g.nsu.ru",
            role=[repositories.Roles.STUDENT],
        ),
    )


def test_current_semester_public_happy_path(client, monkeypatch):
    from src import repositories

    monkeypatch.setattr(
        repositories,
        "get_current_semester",
        lambda: repositories.CurSemesterSchema(name="Осенний семестр", year=2026),
    )

    response = client.get("/api/current-semester")

    assert response.status_code == 200
    assert response.get_json() == {"name": "Осенний семестр", "year": 2026}


def test_attestation_schedule_public_happy_path(client, monkeypatch):
    from src import repositories

    monkeypatch.setattr(
        repositories,
        "get_attestation_schedule",
        lambda year=None: [
            repositories.AttestationScheduleSchema(week=1, dates="6 - 12 октября", is_open=True),
            repositories.AttestationScheduleSchema(week=2, dates="16 - 22 ноября", is_open=False),
        ],
    )

    response = client.get("/api/attestation-schedule")

    assert response.status_code == 200
    assert response.get_json() == [
        {"week": 1, "dates": "6 - 12 октября", "is_open": True},
        {"week": 2, "dates": "16 - 22 ноября", "is_open": False},
    ]


def test_student_weeks_happy_path(client, student_headers, monkeypatch):
    from src import repositories

    weeks_mock = MagicMock(
        return_value=[
            repositories.WeekOptionSchema(year=2026, test_week_num=1),
            repositories.WeekOptionSchema(year=2026, test_week_num=2),
        ]
    )
    monkeypatch.setattr(repositories, "get_student_available_weeks", weeks_mock)

    response = client.get("/api/students/me/weeks", headers=student_headers)

    assert response.status_code == 200
    assert response.get_json() == [
        {"year": 2026, "test_week_num": 1},
        {"year": 2026, "test_week_num": 2},
    ]
    assert weeks_mock.call_args.args[1] == 101


def test_student_weeks_empty_list_edge_case(client, student_headers, monkeypatch):
    from src import repositories

    monkeypatch.setattr(repositories, "get_student_available_weeks", lambda db, sid: [])

    response = client.get("/api/students/me/weeks", headers=student_headers)

    assert response.status_code == 200
    assert response.get_json() == []


def test_student_weeks_requires_valid_jwt(client):
    assert client.get("/api/students/me/weeks").status_code == 401
    malformed = client.get(
        "/api/students/me/weeks",
        headers={"Authorization": "Bearer not.a.jwt"},
    )
    assert malformed.status_code in (401, 422)


def test_student_subjects_happy_path(client, student_headers, monkeypatch):
    from src import repositories

    monkeypatch.setattr(
        repositories,
        "get_student_subjects",
        lambda db, sid: [
            repositories.StudentSubjectSchema(
                subject_id=8,
                subject_name="Математический анализ",
                category="Математика",
                type="семинар",
                hours_per_week=4,
                teacher_name="Петров Пётр Петрович",
            )
        ],
    )

    response = client.get("/api/students/me/subjects", headers=student_headers)

    assert response.status_code == 200
    data = response.get_json()
    assert len(data) == 1
    assert data[0]["subject_name"] == "Математический анализ"


def test_student_subjects_empty_list_and_auth_check(client, student_headers, monkeypatch):
    from src import repositories

    assert client.get("/api/students/me/subjects").status_code == 401

    monkeypatch.setattr(repositories, "get_student_subjects", lambda db, sid: [])
    response = client.get("/api/students/me/subjects", headers=student_headers)
    assert response.status_code == 200
    assert response.get_json() == []


def test_me_student_profile_happy_path(client, student_headers, monkeypatch):
    from src import repositories

    monkeypatch.setattr(
        repositories,
        "get_user_by_id",
        lambda db, uid: repositories.UserBaseSchema(
            id=uid,
            full_name="Иванов Иван Иванович",
            login="i.ivanov@g.nsu.ru",
            role=["student"],
        ),
    )
    monkeypatch.setattr(
        repositories,
        "get_student_profile",
        lambda db, uid: repositories.StudentProfileSchema(
            student_id=uid,
            record_book_num="262001",
            actual_group_id=5,
            group_name="26240",
            faculty="FIT",
            ed_start_year=2026,
            dorm=True,
            admission_type="общий конкурс",
        ),
    )

    response = client.get("/api/me", headers=student_headers)

    assert response.status_code == 200
    data = response.get_json()
    assert data["id"] == 101
    assert data["last_name"] == "Иванов"
    assert data["first_name"] == "Иван"
    assert data["middle_name"] == "Иванович"
    assert data["roles"] == ["student"]
    assert data["student_info"]["record_book_num"] == "262001"
    assert data["student_info"]["ed_end_year"] == 2030


def test_me_teacher_profile_and_two_part_name_omits_middle_name(client, teacher_headers, monkeypatch):
    from src import repositories

    monkeypatch.setattr(
        repositories,
        "get_user_by_id",
        lambda db, uid: repositories.UserBaseSchema(
            id=uid,
            full_name="Сидоров Алексей",
            login="a.sidorov@nsu.ru",
            role=["teacher"],
        ),
    )
    monkeypatch.setattr(
        repositories,
        "get_teacher_profile",
        lambda db, uid: repositories.TeacherProfileSchema(
            teacher_id=uid,
            speciality="Алгебра",
            position="доцент",
        ),
    )

    response = client.get("/api/me", headers=teacher_headers)

    assert response.status_code == 200
    data = response.get_json()
    assert data["last_name"] == "Сидоров"
    assert data["first_name"] == "Алексей"
    assert "middle_name" not in data
    assert data["roles"] == ["teacher"]
    assert data["teacher_info"] == {"speciality": "Алгебра", "position": "доцент"}


def test_me_user_not_found_returns_404(client, student_headers, monkeypatch):
    from src import repositories

    monkeypatch.setattr(repositories, "get_user_by_id", lambda db, uid: None)

    response = client.get("/api/me", headers=student_headers)

    assert response.status_code == 404
    assert response.get_json()["error"] == "NotFound"


def test_me_requires_jwt(client):
    assert client.get("/api/me").status_code == 401
    bad_auth = client.get("/api/me", headers={"Authorization": "Bearer invalid-token"})
    assert bad_auth.status_code in (401, 422)


def test_student_grades_happy_path_returns_list_of_grades(client, student_headers, monkeypatch):
    """Bug C1: routes.student_grades calls result.model_dump() on a list returned by repo."""
    from src import repositories

    monkeypatch.setattr(
        repositories,
        "get_student_grades",
        lambda db, sid, year, week: [
            repositories.StudentGradeItemSchema(
                subject_id=8,
                subject_name="Математический анализ",
                teacher_name="Петров Пётр Петрович",
                grade="5",
            )
        ],
    )

    response = client.get(
        "/api/students/me/grades?year=2026&test_week_num=1",
        headers=student_headers,
    )

    assert response.status_code == 200
    assert response.get_json() == [
        {
            "subject_id": 8,
            "subject_name": "Математический анализ",
            "teacher_name": "Петров Пётр Петрович",
            "grade": "5",
        }
    ]


def test_student_grades_empty_none_from_repo_returns_empty_list(client, student_headers, monkeypatch):
    """Bug C1/C2: repo returns None when no grades exist, crashing route with 500."""
    from src import repositories

    monkeypatch.setattr(repositories, "get_student_grades", lambda db, sid, year, week: None)

    response = client.get(
        "/api/students/me/grades?year=2026&test_week_num=1",
        headers=student_headers,
    )

    assert response.status_code == 200
    assert response.get_json() == []


def test_student_grades_missing_required_params_returns_400(client, student_headers, monkeypatch):
    """Bug C3: _read_week_params(required=True) does not reject missing year/test_week_num."""
    from src import repositories

    grades_mock = MagicMock(return_value=[])
    monkeypatch.setattr(repositories, "get_student_grades", grades_mock)

    response = client.get("/api/students/me/grades", headers=student_headers)

    assert response.status_code == 400
    grades_mock.assert_not_called()


def test_student_grades_invalid_non_int_params_returns_400(client, student_headers, monkeypatch):
    """Bug C3: non-integer query params silently become None instead of returning 400."""
    from src import repositories

    grades_mock = MagicMock(return_value=[])
    monkeypatch.setattr(repositories, "get_student_grades", grades_mock)

    response = client.get(
        "/api/students/me/grades?year=abc&test_week_num=xyz",
        headers=student_headers,
    )

    assert response.status_code == 400
    grades_mock.assert_not_called()


def test_student_grades_out_of_range_week_returns_400(client, student_headers, monkeypatch):
    """Bug C3: test_week_num=0 or 99 is not validated (0 silently indexes week 6 in _is_open)."""
    from src import repositories

    grades_mock = MagicMock(return_value=[])
    monkeypatch.setattr(repositories, "get_student_grades", grades_mock)

    response_zero = client.get(
        "/api/students/me/grades?year=2026&test_week_num=0",
        headers=student_headers,
    )
    response_high = client.get(
        "/api/students/me/grades?year=2026&test_week_num=99",
        headers=student_headers,
    )

    assert response_zero.status_code == 400
    assert response_high.status_code == 400
    grades_mock.assert_not_called()


def test_student_weeks_none_from_repo_returns_empty_list(client, student_headers, monkeypatch):
    """Bug C2: real repo returns None when empty; route crashes with TypeError (500)."""
    from src import repositories

    monkeypatch.setattr(repositories, "get_student_available_weeks", lambda db, sid: None)

    response = client.get("/api/students/me/weeks", headers=student_headers)

    assert response.status_code == 200
    assert response.get_json() == []


def test_student_subjects_none_from_repo_returns_empty_list(client, student_headers, monkeypatch):
    """Bug C2: real repo returns None when empty; route crashes with TypeError (500)."""
    from src import repositories

    monkeypatch.setattr(repositories, "get_student_subjects", lambda db, sid: None)

    response = client.get("/api/students/me/subjects", headers=student_headers)

    assert response.status_code == 200
    assert response.get_json() == []


def test_student_scholarships_none_from_repo_returns_404_not_500(client, student_headers, monkeypatch):
    """Bug C2: repo returns None if student missing or DB fails; route crashes with AttributeError (500)."""
    from src import repositories

    monkeypatch.setattr(repositories, "get_student_scholarships", lambda **kwargs: None)

    response = client.get(
        "/api/students/me/scholarships?year=2026&test_week_num=1",
        headers=student_headers,
    )

    assert response.status_code == 404


def test_student_scholarships_invalid_or_partial_params_returns_400(client, student_headers, monkeypatch):
    """Bug C3: partial or non-integer query params for scholarships are not rejected with 400."""
    from src import repositories

    scholarships_mock = MagicMock(
        return_value=repositories.ScholarshipSummarySchema(total_expected_amount=0.0, items=[])
    )
    monkeypatch.setattr(repositories, "get_student_scholarships", scholarships_mock)

    partial_resp = client.get("/api/students/me/scholarships?year=2026", headers=student_headers)
    invalid_resp = client.get(
        "/api/students/me/scholarships?year=bad&test_week_num=1",
        headers=student_headers,
    )

    assert partial_resp.status_code == 400
    assert invalid_resp.status_code == 400
    scholarships_mock.assert_not_called()


def test_student_endpoints_forbid_non_student_role(client, teacher_headers, monkeypatch):
    """Bug C4: /api/students/me/* lacks RBAC check and allows teacher/admin tokens."""
    from src import repositories

    monkeypatch.setattr(
        repositories,
        "get_user_by_id",
        lambda db, uid: repositories.UserBaseSchema(
            id=uid,
            full_name="Сидоров Алексей",
            login="a.sidorov@nsu.ru",
            role=["teacher"],
        ),
    )
    monkeypatch.setattr(repositories, "get_student_available_weeks", lambda db, sid: [])

    response = client.get("/api/students/me/weeks", headers=teacher_headers)

    assert response.status_code == 403


def test_attestation_schedule_forwards_year_query_param(client, monkeypatch):
    """Bug M3: GET /api/attestation-schedule ignores ?year=... query parameter."""
    from src import repositories

    schedule_mock = MagicMock(
        return_value=[
            repositories.AttestationScheduleSchema(week=1, dates="6 - 12 октября", is_open=False)
        ]
    )
    monkeypatch.setattr(repositories, "get_attestation_schedule", schedule_mock)

    response = client.get("/api/attestation-schedule?year=2025")

    assert response.status_code == 200
    schedule_mock.assert_called_once_with(2025)


def test_student_grades_requires_jwt(client):
    assert client.get("/api/students/me/grades?year=2026&test_week_num=1").status_code == 401
    malformed = client.get(
        "/api/students/me/grades?year=2026&test_week_num=1",
        headers={"Authorization": "Bearer not.a.jwt"},
    )
    assert malformed.status_code in (401, 422)


def test_student_scholarships_requires_jwt(client):
    assert client.get("/api/students/me/scholarships").status_code == 401
    malformed = client.get(
        "/api/students/me/scholarships",
        headers={"Authorization": "Bearer not.a.jwt"},
    )
    assert malformed.status_code in (401, 422)


def test_student_scholarships_happy_path_with_params(client, student_headers, monkeypatch):
    from src import repositories

    scholarships_mock = MagicMock(
        return_value=repositories.ScholarshipSummarySchema(
            total_expected_amount=3500.0,
            items=[
                repositories.ScholarshipItemSchema(
                    category="ГАС",
                    status="assigned",
                    amount=3500.0,
                    reason="Все оценки >= 4",
                )
            ],
        )
    )
    monkeypatch.setattr(repositories, "get_student_scholarships", scholarships_mock)

    response = client.get(
        "/api/students/me/scholarships?year=2026&test_week_num=1",
        headers=student_headers,
    )

    assert response.status_code == 200
    data = response.get_json()
    assert data["total_expected_amount"] == 3500.0
    assert len(data["items"]) == 1
    assert scholarships_mock.call_args.kwargs["student_id"] == 101
    assert scholarships_mock.call_args.kwargs["year"] == 2026
    assert scholarships_mock.call_args.kwargs["test_week_num"] == 1


def test_me_dual_role_student_and_teacher_returns_both_profiles(client, student_headers, monkeypatch):
    from src import repositories

    monkeypatch.setattr(
        repositories,
        "get_user_by_id",
        lambda db, uid: repositories.UserBaseSchema(
            id=uid,
            full_name="Петров Пётр Петрович",
            login="p.petrov@nsu.ru",
            role=["student", "teacher"],
        ),
    )
    monkeypatch.setattr(
        repositories,
        "get_student_profile",
        lambda db, uid: repositories.StudentProfileSchema(
            student_id=uid,
            record_book_num="262002",
            actual_group_id=5,
            group_name="26240",
            faculty="FIT",
            ed_start_year=2026,
            dorm=False,
            admission_type="общий конкурс",
        ),
    )
    monkeypatch.setattr(
        repositories,
        "get_teacher_profile",
        lambda db, uid: repositories.TeacherProfileSchema(
            teacher_id=uid,
            speciality="Информатика",
            position="ассистент",
        ),
    )

    response = client.get("/api/me", headers=student_headers)

    assert response.status_code == 200
    data = response.get_json()
    assert data["roles"] == ["student", "teacher"]
    assert "student_info" in data
    assert "teacher_info" in data


def test_me_admin_role_fetches_teacher_profile(client, admin_headers, monkeypatch):
    from src import repositories

    monkeypatch.setattr(
        repositories,
        "get_user_by_id",
        lambda db, uid: repositories.UserBaseSchema(
            id=uid,
            full_name="Админов Админ",
            login="admin@nsu.ru",
            role=["admin"],
        ),
    )
    monkeypatch.setattr(
        repositories,
        "get_teacher_profile",
        lambda db, uid: repositories.TeacherProfileSchema(
            teacher_id=uid,
            speciality="Деканат",
            position="сотрудник деканата",
        ),
    )

    response = client.get("/api/me", headers=admin_headers)

    assert response.status_code == 200
    data = response.get_json()
    assert data["roles"] == ["admin"]
    assert data["teacher_info"]["position"] == "сотрудник деканата"
    assert "student_info" not in data


def test_me_single_word_name_and_missing_student_profile(client, student_headers, monkeypatch):
    from src import repositories

    monkeypatch.setattr(
        repositories,
        "get_user_by_id",
        lambda db, uid: repositories.UserBaseSchema(
            id=uid,
            full_name="Иванов",
            login="ivanov@g.nsu.ru",
            role=["student"],
        ),
    )
    monkeypatch.setattr(repositories, "get_student_profile", lambda db, uid: None)

    response = client.get("/api/me", headers=student_headers)

    assert response.status_code == 200
    data = response.get_json()
    assert data["last_name"] == "Иванов"
    assert data["first_name"] == ""
    assert "middle_name" not in data
    assert "student_info" not in data

