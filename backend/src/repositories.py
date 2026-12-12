from datetime import date
from enum import StrEnum

import psycopg
import redis
from psycopg.rows import class_row, dict_row
from pydantic import BaseModel

from .db import DatabasePool, RedisPool
from .modules.teachers.schemas import (
    GradeInputItem,
    PairGradesSheetSchema,
    StudentRowGradeSchema,
    TeacherPairSchema,
)


def errors_handler(exception):           #Реализовать обработчик ошибок
    print(exception)

class Roles(StrEnum):
    ADMIN = 'admin'
    STUDENT = 'student'
    TEACHER = 'teacher'

class CurSemesterSchema(BaseModel):
    name: str
    year: int

class AttestationScheduleSchema(BaseModel):
    test_week_num: int
    dates: str
    is_editable: bool = False

class UserAuthRecord(BaseModel):
    id: int
    login: str
    password_hash: str | None
    role: list[Roles]
    full_name: str

class UserBaseSchema(BaseModel):
    id: int
    full_name: str
    login: str
    role: list[Roles]

class StudentProfileSchema(BaseModel):
    student_id: int
    record_book_num: str
    actual_group_id: int
    group_name: str
    faculty: str
    ed_start_year: int
    dorm: bool
    admission_type: str

class TeacherProfileSchema(BaseModel):
    teacher_id: int
    speciality: str
    position: str

class AdminResultRowSchema(BaseModel):
    faculty: str
    group_name: str
    subject_name: str
    teacher_name: str
    student_name: str
    record_book_num: str
    grade: str | None = None

class StudentSubjectSchema(BaseModel):
    subject_id: int
    subject_name: str
    category: str
    type: str
    hours_per_week: int
    teacher_name: str

class StudentGradeItemSchema(BaseModel):
    subject_id: int
    subject_name: str
    teacher_name: str
    category: str
    grade: str | None

class WeekOptionSchema(BaseModel):
    year: int
    test_week_num: int

class ScholarshipItemSchema(BaseModel):
    category: str
    status: str
    amount: float
    reason: str

class ScholarshipSummarySchema(BaseModel):
    total_expected_amount: float
    items: list[ScholarshipItemSchema]

# 1. Справочники

def get_current_semester() -> CurSemesterSchema:
    today = date.today()

    month = today.month
    year = today.year if month >= 9 else today.year - 1
    name = 'Осенний семестр' if month >= 9 or month == 1 else 'Весенний семестр'

    res = CurSemesterSchema(name = name, year = year)

    return res

def get_attestation_schedule(year: int | None = None) -> list[AttestationScheduleSchema]:
    res = []

    dates = {
        1 : {
            'start' : 6,
            'end' : 12,
            'month_name' : 'октября',
            'month_num' : 10
        },
        2 : {
            'start': 16,
            'end': 22,
            'month_name': 'ноября',
            'month_num': 11
             },
        3 : {
            'start': 22,
            'end': 29,
            'month_name': 'декабря',
            'month_num': 12
             },
        4 : {
            'start': 6,
            'end': 12,
            'month_name': 'марта',
            'month_num': 3
             },
        5 : {
            'start': 16,
            'end': 22,
            'month_name': 'апреля',
            'month_num' : 4
             },
        6 : {
            'start': 22,
            'end': 29,
            'month_name': 'мая',
            'month_num': 5
             },
    }

    current_date = date.today()

    if year is None:
        academic_year = current_date.year if current_date.month >= 9 else current_date.year - 1
    else:
        academic_year = year

    for i in range(1, 7):
        current_cr_week = dates[i]
        res_dates = f'{current_cr_week['start']} - {current_cr_week['end']} {current_cr_week['month_name']}'

        week_year = academic_year if i <= 3 else academic_year + 1
        current_cr_start = date(week_year, current_cr_week['month_num'], current_cr_week['start'])
        current_cr_end = date(week_year, current_cr_week['month_num'], current_cr_week['end'])
        is_open = current_cr_start <= current_date <= current_cr_end

        res_obj = AttestationScheduleSchema(test_week_num = i, dates = res_dates, is_editable = is_open)
        res.append(res_obj)

    return res

#2. Авторизация и профили

def get_user_by_login(db: DatabasePool, login: str) -> UserAuthRecord | None:
    try:
        with db.connection() as conn:
            with conn.cursor(row_factory = dict_row) as cur:
                query = t'''SELECT users.id, users.password_hash, students.student_id AS is_student, CASE WHEN teachers.role = 'сотрудник деканата' 
                THEN 2 WHEN teachers.role IS NULL THEN 0 ELSE 1 END AS is_teacher, users.name FROM users LEFT OUTER JOIN students ON students.student_id = users.id 
                LEFT OUTER JOIN teachers ON teachers.teacher_id = users.id WHERE users.login = {login}; 
                '''

                cur.execute(query)
                resp = cur.fetchone()

                if resp:
                    id = resp['id']
                    full_name = resp['name']
                    password_hash = resp['password_hash']

                    roles = []
                    if resp['is_student']:
                        roles.append('student')

                    if resp['is_teacher'] == 2:
                        roles.append('admin')

                    elif resp['is_teacher'] == 1:
                        roles.append('teacher')

                    res = UserAuthRecord(login = login, id = id, full_name = full_name, password_hash = password_hash, role = roles)

                    return res

                else:
                    return None


    except Exception as exp:
        errors_handler(exp)

        return None


def get_user_by_id(db: DatabasePool, user_id: int) -> UserBaseSchema | None:
    try:
        with db.connection() as conn:
            with conn.cursor(row_factory = dict_row) as cur:
                query = t'''SELECT users.login, students.student_id AS is_student, CASE WHEN teachers.role = 'сотрудник деканата' 
                THEN 2 WHEN teachers.role IS NULL THEN 0 ELSE 1 END AS is_teacher, users.name FROM users LEFT OUTER JOIN students ON students.student_id = users.id 
                LEFT OUTER JOIN teachers ON teachers.teacher_id = users.id WHERE users.id = {user_id}; 
                '''

                cur.execute(query)
                resp = cur.fetchone()

                if resp:
                    login = resp['login']
                    full_name = resp['name']

                    roles = []
                    if resp['is_student']:
                        roles.append('student')

                    if resp['is_teacher'] == 2:
                        roles.append('admin')

                    elif resp['is_teacher'] == 1:
                        roles.append('teacher')

                    res = UserBaseSchema(login = login, id = user_id, full_name = full_name, role = roles)

                    return res

                else:
                    return None

    except Exception as exp:
        errors_handler(exp)

        return None


def update_user_password(db: DatabasePool, user_id: int, new_password_hash: str) -> bool:
    try:
        with db.connection() as conn:
            with conn.cursor() as cur:
                query = t'''UPDATE users SET password_hash = {new_password_hash} WHERE id = {user_id};'''

                cur.execute(query)

                return cur.rowcount > 0

    except Exception as exp:
        errors_handler(exp)

        return False


def activate_user_account(db: DatabasePool, user_id: int, password_hash: str) -> bool:
    return update_user_password(db, user_id, password_hash)


def get_student_profile(db: DatabasePool, user_id: int) -> StudentProfileSchema | None:
    try:
        with db.connection() as conn:
            with conn.cursor(row_factory = class_row(StudentProfileSchema)) as cur:
                query = t'''SELECT students.student_id, students.record_book_num, students.actual_group_id, groups.name AS group_name, 
                groups.faculty, students.ed_start_year, students.dorm, CASE WHEN students.admission_type IS NOT NULL 
                THEN students.admission_type ELSE 'общий конкурс' END AS admission_type FROM students JOIN groups ON 
                students.actual_group_id = groups.id WHERE students.student_id = {user_id};
                '''

                cur.execute(query)
                res = cur.fetchone()

                return res

    except Exception as exp:
        errors_handler(exp)

        return None

def get_teacher_profile(db: DatabasePool, user_id: int) -> TeacherProfileSchema | None:
    try:
        with db.connection() as conn:
            with conn.cursor(row_factory = class_row(TeacherProfileSchema)) as cur:
                query = t'''SELECT teacher_id, speciality, role AS position FROM teachers WHERE teacher_id = {user_id};'''

                cur.execute(query)
                res = cur.fetchone()

                return res

    except Exception as exp:
        errors_handler(exp)

        return None


#2'. Работа с JWT-токенами

'''!!! Словари payload должны быть плоскими(из строк)'''

def _set_token(pool: RedisPool, jti: str, payload: dict[str, str], key_type: int) -> bool:
    ttl = 600 if key_type == 0 or key_type == 2 else 604800

    try:
        client = pool.get_client(key_type)

        with client.pipeline(transaction = True) as pipe:
            pipe.hset(name = jti, mapping = payload)
            pipe.expire(name = jti, time = ttl)

            pipe.execute()

        return True

    except Exception as exp:
        errors_handler(exp)

        return False


def _revoke_token(pool: RedisPool, jti: str, key_type: int) -> bool:
    try:
        client = pool.get_client(key_type)
        resp = client.delete(jti)

        return bool(resp)

    except Exception as exp:
        errors_handler(exp)

        return False


def _is_revoked(pool: RedisPool, jti: str, key_type: int) -> bool | None:
    try:
        client = pool.get_client(key_type)
        resp = client.exists(jti)

        return not bool(resp)

    except Exception as exp:
        errors_handler(exp)

        return None


def _return_token_data(pool: RedisPool, jti: str, key_type: int) -> dict[str, str] | None:
    try:
        client = pool.get_client(key_type)
        resp = client.hgetall(name = jti)

        return resp if resp != {} else None

    except Exception as exp:
        errors_handler(exp)

        return None


def set_access_token(pool: RedisPool, jti: str, payload: dict[str, str]) -> bool:
    return _set_token(pool, jti, payload, 0)

def set_refresh_token(pool: RedisPool, jti: str, payload: dict[str, str]) -> bool:
    return _set_token(pool, jti, payload, 1)

def revoke_access_token(pool: RedisPool, jti: str) -> bool:
    return _revoke_token(pool, jti, 0)

def revoke_refresh_token(pool: RedisPool, jti: str) -> bool:
    return _revoke_token(pool, jti, 1)

def is_access_revoked(pool: RedisPool, jti: str) -> bool | None:
    return _is_revoked(pool, jti, 0)

def is_refresh_revoked(pool: RedisPool, jti: str) -> bool | None:
    return _is_revoked(pool, jti, 1)

def return_access_token_data(pool: RedisPool, jti: str) -> dict[str, str] | None:
    return _return_token_data(pool, jti, 0)

def return_refresh_token_data(pool: RedisPool, jti: str) -> dict[str, str] | None:
    return _return_token_data(pool, jti, 1)

def set_temporary_id(pool: RedisPool, jti: str, payload: dict[str, str]) -> bool:    #Сохранение пароля и кода почты до подтверждения авторизации
    return _set_token(pool, jti, payload, 2)

def return_temporary_id_data(pool: RedisPool, jti: str) -> dict[str, str] | None:
    return _return_token_data(pool, jti, 2)


def revive_refresh_token(pool: RedisPool, jti: str) -> bool:     #Обновление TTL существующего refresh-токена
    try:
        client = pool.get_client(1)
        resp = client.expire(jti, 604800)

        return bool(resp)

    except Exception as exp:
        errors_handler(exp)

        return False


#3. Операции для студента

def get_student_available_weeks(db: DatabasePool, student_id: int) -> list[WeekOptionSchema] | None:
    try:
        with db.connection() as conn:
            with conn.cursor(row_factory = class_row(WeekOptionSchema)) as cur:
                query = t'''SELECT DISTINCT year, test_week_num FROM grades WHERE student_id = {student_id} ORDER BY year, test_week_num;'''

                cur.execute(query)
                res = cur.fetchall()

                if len(res) != 0:
                    return res

                else:
                    return None

    except Exception as exp:
        errors_handler(exp)

        return None


def get_student_subjects(db: DatabasePool, student_id: int) -> list[StudentSubjectSchema] | None:
    try:
        with db.connection() as conn:
            with conn.cursor(row_factory = class_row(StudentSubjectSchema)) as cur:
                query = t'''SELECT subjects.id AS subject_id, subjects.name AS subject_name, subjects.category, pairs.type, 
                pairs.hours_per_week, users.name AS teacher_name FROM pairs JOIN subjects ON pairs.subject_id = subjects.id 
                JOIN users ON users.id = pairs.teacher_id WHERE pairs.group_id = 
                (SELECT actual_group_id FROM students WHERE student_id = {student_id} AND ed_end_year IS NULL) ORDER BY subjects.id;
                '''

                cur.execute(query)
                res = cur.fetchall()

                if len(res) != 0:
                    return res

                else:
                    return None

    except Exception as exp:
        errors_handler(exp)

        return None


def _is_editable(year: int, test_week_num: int) -> bool:
    if not 1 <= test_week_num <= 6:
        raise ValueError(f"Номер контрольной недели должен быть от 1 до 6, получено: {test_week_num}")
    return get_attestation_schedule(year)[test_week_num - 1].is_editable


def get_student_grades(db: DatabasePool, student_id: int, year: int, test_week_num: int) -> list[StudentGradeItemSchema] | None:
    try:
        with db.connection() as conn:
            with conn.cursor(row_factory = class_row(StudentGradeItemSchema)) as cur:
                if _is_editable(year, test_week_num):
                    query = t'''
                    WITH cte AS (SELECT id, subject_id, teacher_id FROM pairs WHERE group_id = (SELECT actual_group_id FROM students
                    WHERE student_id = {student_id}))
                    
                    SELECT cte.subject_id, subjects.name AS subject_name, subjects.category, users.name AS teacher_name, grades.grade FROM cte JOIN 
                    subjects ON cte.subject_id = subjects.id JOIN users ON users.id = cte.teacher_id LEFT OUTER JOIN grades ON
                    grades.pair_id = cte.id AND grades.year = {year} AND grades.test_week_num = {test_week_num}
                    AND grades.student_id = {student_id} ORDER BY cte.subject_id;
                    '''

                else:
                    query = t'''SELECT pairs.subject_id, subjects.name AS subject_name, subjects.category, users.name AS teacher_name, 
                    grades.grade FROM grades JOIN pairs ON grades.pair_id = pairs.id JOIN subjects ON subjects.id = pairs.subject_id 
                    JOIN users ON users.id = pairs.teacher_id WHERE grades.year = {year} AND grades.test_week_num = {test_week_num} 
                    AND grades.student_id = {student_id} ORDER BY pairs.subject_id;
                    '''

                cur.execute(query)
                res = cur.fetchall()

                if len(res) != 0:
                    return res

                else:
                    return None

    except Exception as exp:
        errors_handler(exp)

        return None


def get_student_scholarships(db: DatabasePool, student_id: int, year: int, test_week_num: int) -> ScholarshipSummarySchema | None:
    try:
        with db.connection() as conn:
            with conn.cursor(row_factory = dict_row) as cur:
                query = t'''
                WITH cte AS (SELECT COUNT(id) AS pairs_amount FROM pairs WHERE type = 'семинар' AND group_id = (SELECT actual_group_id
                FROM students WHERE student_id = {student_id}) AND actual_to IS NULL), 
                cte_2 AS (SELECT COUNT(grade) FILTER (WHERE grade IN ('3', '2', 'НЕЗАЧЕТ')) AS bad_grades, CASE WHEN 
                COUNT(grade) = (SELECT pairs_amount FROM cte WHERE pairs_amount > 0) THEN 1 ELSE 0 END AS is_actual
                FROM grades WHERE student_id = {student_id} AND year = {year} AND test_week_num = {test_week_num}),
                cte_3 AS (SELECT admission_type FROM students WHERE student_id = {student_id})
                
                SELECT cte_2.is_actual, CASE WHEN cte_2.bad_grades = 0 THEN 1 ELSE 0 END AS standard_scholarship,
                cte_3.admission_type FROM cte_2 CROSS JOIN cte_3;
                '''

                cur.execute(query)
                resp = cur.fetchone()

                if resp:
                    if resp['is_actual']:
                        if resp['standard_scholarship']:
                            standard_scholarship_status = 'assigned'
                            standard_scholarship_reason = 'Все оценки за контрольную неделю >= 4, нет незачетов'
                            standard_scholarship_amount = 3500

                        else:
                            standard_scholarship_status = 'not_assigned'
                            standard_scholarship_reason = 'Есть оценки ниже 4 или незачеты'
                            standard_scholarship_amount = 0

                    else:
                        standard_scholarship_status = 'pending'
                        standard_scholarship_reason = 'Не все оценки выставлены'
                        standard_scholarship_amount = 0


                    if resp['admission_type'] and resp['admission_type'].strip().lower() != 'общий конкурс':
                        special_scholarship_status = 'assigned'
                        special_scholarship_reason = f'Льготная категория поступления: {resp['admission_type']}'
                        special_scholarship_amount = 3000

                    else:
                        special_scholarship_status = 'not_assigned'
                        special_scholarship_reason = 'Отсутствует льготная категория поступления'
                        special_scholarship_amount = 0


                    standard_scholarship = ScholarshipItemSchema(
                        category = 'Государственная академическая стипендия (ГАС)',
                        status = standard_scholarship_status,
                        amount = standard_scholarship_amount,
                        reason = standard_scholarship_reason
                    )

                    special_scholarship = ScholarshipItemSchema(
                        category = 'Государственная социальная стипендия (ГСС)',
                        status = special_scholarship_status,
                        amount = special_scholarship_amount,
                        reason = special_scholarship_reason
                    )

                    items = [standard_scholarship, special_scholarship]

                    res = ScholarshipSummarySchema(
                        total_expected_amount = items[0].amount + items[1].amount,
                        items = items
                    )

                    return res

                else:
                    return None

    except Exception as exp:
        errors_handler(exp)

        return None


#4. Операции для преподавателя

def get_teacher_pairs(db: DatabasePool, teacher_id: int) -> list[TeacherPairSchema] | None:
    try:
        with db.connection() as conn:
            with conn.cursor(row_factory = class_row(TeacherPairSchema)) as cur:
                query = t'''SELECT pairs.id AS pair_id, pairs.group_id, groups.name AS group_name, pairs.subject_id, subjects.name AS subject_name, 
                pairs.type FROM pairs JOIN groups ON groups.id = pairs.group_id JOIN subjects ON subjects.id = pairs.subject_id WHERE 
                pairs.teacher_id = {teacher_id} ORDER BY group_name; 
                '''

                cur.execute(query)
                res = cur.fetchall()

                if len(res) != 0:
                    return res

                else:
                    return None

    except Exception as exp:
        errors_handler(exp)

        return None


def verify_teacher_pair_access(db: DatabasePool, teacher_id: int, pair_id: int) -> bool:
    try:
        with db.connection() as conn:
            with conn.cursor() as cur:
                query = t'''SELECT 1 FROM pairs WHERE id = {pair_id} AND teacher_id = {teacher_id};
                '''

                cur.execute(query)
                res = cur.fetchone()

                return res is not None

    except Exception as exp:
        errors_handler(exp)

        return False


def get_pair_grades_sheet(db: DatabasePool, pair_id: int, year: int, test_week_num: int) -> PairGradesSheetSchema | None:
    try:
        with db.connection() as conn:
            with conn.pipeline() as pipe:
                query1 = t"""SELECT groups.name AS group_name, subjects.name AS subject_name FROM pairs JOIN groups ON 
                pairs.group_id = groups.id JOIN subjects ON pairs.subject_id = subjects.id WHERE pairs.id = {pair_id};
                """

                query2 = t"""
                WITH cte AS (SELECT student_id, grade FROM grades WHERE pair_id = {pair_id} AND grades.year = {year} AND grades.test_week_num = {test_week_num}),
                cte_2 AS (SELECT student_id FROM grades WHERE pair_id = {pair_id} UNION SELECT student_id FROM students WHERE
                actual_group_id = (SELECT group_id FROM pairs WHERE id = {pair_id}) AND ed_end_year IS NULL)
                
                SELECT students.student_id, students.record_book_num, users.name AS full_name, cte.grade FROM students JOIN
                users ON students.student_id = users.id LEFT OUTER JOIN cte USING (student_id) WHERE
                students.student_id IN (SELECT student_id FROM cte_2) ORDER BY full_name;
                """

                cur1 = conn.cursor(row_factory = dict_row)
                cur2 = conn.cursor(row_factory = class_row(StudentRowGradeSchema))
                cur1.execute(query1)
                cur2.execute(query2)

            resp1 = cur1.fetchone()
            resp2 = cur2.fetchall()

        if resp1 and resp2:
            res = PairGradesSheetSchema(
                pair_id = pair_id,
                group_name = resp1['group_name'],
                subject_name = resp1['subject_name'],
                year = year,
                test_week_num = test_week_num,
                students = resp2
            )

            return res

        else:
            return None
    except Exception as exp:
        errors_handler(exp)

        return None


def upsert_pair_grades_bulk(db: DatabasePool, pair_id: int, year: int, test_week_num: int, grades: list[GradeInputItem]) -> int:
    try:
        with db.connection() as conn:
            with conn.cursor() as cur:
                query = '''INSERT INTO grades (student_id, test_week_num, year, pair_id, grade) VALUES (%s, %s, %s, %s, %s) 
                ON CONFLICT ON CONSTRAINT grades_unique_key DO UPDATE SET grade = EXCLUDED.grade;
                '''

                data = [(obj.student_id, test_week_num, year, pair_id, obj.grade) for obj in grades]

                cur.executemany(query, data)
                res = cur.rowcount

                return res

    except Exception as exp:
        errors_handler(exp)

        return 0


def upsert_single_student_grade(db: DatabasePool, pair_id: int, student_id: int, year: int, test_week_num: int, grade: str | None) -> StudentRowGradeSchema | None:
    try:
        with db.connection() as conn:
            with conn.pipeline() as pipe:
                base_query = t'''INSERT INTO grades (student_id, test_week_num, year, pair_id, grade) 
                VALUES ({student_id}, {test_week_num}, {year}, {pair_id}, {grade}) 
                ON CONFLICT ON CONSTRAINT grades_unique_key DO UPDATE SET grade = EXCLUDED.grade;
                '''

                info_query = t"""SELECT students.record_book_num, users.name AS full_name FROM students JOIN users
                ON students.student_id = users.id WHERE students.student_id = {student_id};
                """

                cur1 = conn.cursor()
                cur2 = conn.cursor(row_factory = dict_row)
                cur1.execute(base_query)
                cur2.execute(info_query)

            resp1 = cur1.rowcount
            resp2 = cur2.fetchone()

            if resp1 == 1 and resp2:
                record_book_num = resp2['record_book_num']
                full_name = resp2['full_name']
                res = StudentRowGradeSchema(
                    student_id = student_id,
                    record_book_num = record_book_num,
                    full_name = full_name,
                    grade = grade)

                return res

            else:
                return None

    except Exception as exp:
        errors_handler(exp)

        return None


#5. Операции для администрации НГУ

def get_admin_attestation_results(db: DatabasePool, year: int, test_week_num: int, faculty: str | None = None, ed_start_year: int | None = None, group_id: int | None = None) -> list[AdminResultRowSchema] | None:
    try:
        with db.connection() as conn:
            with conn.cursor(row_factory=class_row(AdminResultRowSchema)) as cur:
                query = t'''SELECT groups.faculty, groups.name AS group_name, subjects.name AS subject_name,
                users1.name AS teacher_name, users2.name AS student_name, students.record_book_num, grades.grade FROM
                grades JOIN pairs ON grades.pair_id = pairs.id JOIN groups ON pairs.group_id = groups.id JOIN subjects ON
                subjects.id = pairs.subject_id JOIN students USING (student_id) JOIN users AS users1 ON users1.id = pairs.teacher_id
                JOIN users AS users2 ON users2.id = grades.student_id WHERE grades.year = {year} AND grades.test_week_num = {test_week_num}
                '''

                if faculty:
                    query = query + t" AND groups.faculty = {faculty}"

                if ed_start_year:
                    query = query + t" AND students.ed_start_year = {ed_start_year}"

                if group_id:
                    query = query + t" AND groups.id = {group_id}"

                query = query + t" ORDER BY groups.faculty, group_name, subject_name, student_name, students.record_book_num;"

                cur.execute(query)
                res = cur.fetchall()

                if len(res) != 0:
                    return res

                else:
                    return None

    except Exception as exp:
        errors_handler(exp)

        return None