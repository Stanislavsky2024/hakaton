import pytest


def test_repo_get_student_scholarships_does_not_assign_gss_for_general_admission(mock_db):
    from src import repositories

    cursor = mock_db.connection.return_value.__enter__.return_value.cursor.return_value.__enter__.return_value
    cursor.fetchone.return_value = {
        "is_actual": 1,
        "standard_scholarship": 1,
        "admission_type": "общий конкурс",
    }

    result = repositories.get_student_scholarships(mock_db, 101, 2026, 1)

    assert result is not None
    gss_item = result.items[1]
    assert gss_item.status == "not_assigned"
    assert gss_item.amount == 0
    assert result.total_expected_amount == 3500


def test_repo_get_student_available_weeks_returns_rows(mock_db):
    from src import repositories

    cursor = mock_db.connection.return_value.__enter__.return_value.cursor.return_value.__enter__.return_value
    expected = [repositories.WeekOptionSchema(year=2026, test_week_num=1)]
    cursor.fetchall.return_value = expected

    result = repositories.get_student_available_weeks(mock_db, 101)

    assert result == expected
    cursor.execute.assert_called_once()


def test_repo_get_student_scholarships_assigned_gas_and_gss(mock_db):
    from src import repositories

    cursor = mock_db.connection.return_value.__enter__.return_value.cursor.return_value.__enter__.return_value
    cursor.fetchone.return_value = {
        "is_actual": 1,
        "standard_scholarship": 1,
        "admission_type": "сирота",
    }

    result = repositories.get_student_scholarships(mock_db, 101, 2026, 1)

    assert result is not None
    assert result.total_expected_amount == 6500
    assert result.items[0].status == "assigned"
    assert result.items[0].amount == 3500
    assert result.items[1].status == "assigned"
    assert result.items[1].amount == 3000


def test_repo_get_student_scholarships_pending_gas_and_no_gss(mock_db):
    from src import repositories

    cursor = mock_db.connection.return_value.__enter__.return_value.cursor.return_value.__enter__.return_value
    cursor.fetchone.return_value = {
        "is_actual": 0,
        "standard_scholarship": 1,
        "admission_type": None,
    }

    result = repositories.get_student_scholarships(mock_db, 101, 2026, 1)

    assert result is not None
    assert result.total_expected_amount == 0
    assert result.items[0].status == "pending"
    assert result.items[1].status == "not_assigned"


def test_repo_get_student_scholarships_bad_grades_not_assigned(mock_db):
    from src import repositories

    cursor = mock_db.connection.return_value.__enter__.return_value.cursor.return_value.__enter__.return_value
    cursor.fetchone.return_value = {
        "is_actual": 1,
        "standard_scholarship": 0,
        "admission_type": None,
    }

    result = repositories.get_student_scholarships(mock_db, 101, 2026, 1)

    assert result is not None
    assert result.total_expected_amount == 0
    assert result.items[0].status == "not_assigned"
    assert result.items[1].status == "not_assigned"


def test_repo_get_student_grades_switches_query_for_open_and_closed_week(mock_db, monkeypatch):
    from src import repositories

    cursor = mock_db.connection.return_value.__enter__.return_value.cursor.return_value.__enter__.return_value
    row = repositories.StudentGradeItemSchema(
        subject_id=1,
        subject_name="Алгебра",
        teacher_name="Петров П.П.",
        grade="4",
    )
    cursor.fetchall.return_value = [row]

    monkeypatch.setattr(repositories, "_is_open", lambda y, w: True)
    open_res = repositories.get_student_grades(mock_db, 101, 2026, 1)
    assert open_res == [row]

    monkeypatch.setattr(repositories, "_is_open", lambda y, w: False)
    closed_res = repositories.get_student_grades(mock_db, 101, 2026, 1)
    assert closed_res == [row]
    assert cursor.execute.call_count == 2


@pytest.mark.parametrize(
    ("db_row", "expected_roles"),
    [
        ({"login": "s@g.nsu.ru", "name": "Студент С", "is_student": 1, "is_teacher": 0}, ["student"]),
        ({"login": "t@nsu.ru", "name": "Препод П", "is_student": None, "is_teacher": 1}, ["teacher"]),
        ({"login": "a@nsu.ru", "name": "Админ А", "is_student": None, "is_teacher": 2}, ["admin"]),
        ({"login": "st@nsu.ru", "name": "Аспирант А", "is_student": 5, "is_teacher": 1}, ["student", "teacher"]),
    ],
)
def test_repo_get_user_by_id_maps_roles_correctly(mock_db, db_row, expected_roles):
    from src import repositories

    cursor = mock_db.connection.return_value.__enter__.return_value.cursor.return_value.__enter__.return_value
    cursor.fetchone.return_value = db_row

    user = repositories.get_user_by_id(mock_db, 42)

    assert user is not None
    assert user.id == 42
    assert user.role == expected_roles
