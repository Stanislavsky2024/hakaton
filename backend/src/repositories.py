import psycopg
from pydantic import BaseModel
from db import DatabasePool
from psycopg.rows import dict_row
from datetime import date, datetime


def errors_handler():           #Реализовать обработчик ошибок
    pass

class CurSemesterSchema(BaseModel):
    name: str
    year: int

class AttestationScheduleSchema(BaseModel):
    week: int
    dates: str
    is_open: bool = False

class UserAuthRecord(BaseModel):
    id: int
    login: str
    password_hash: str | None
    role: list[str]
    full_name: str

class UserBaseSchema(BaseModel):
    id: int
    full_name: str
    login: str
    role: list[str]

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

# 1. Справочники

def get_current_semester() -> CurSemesterSchema:
    today = date.today()

    month = today.month
    year = today.year if month != 1 else today.year - 1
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

        res_obj = AttestationScheduleSchema(week = i, dates = res_dates, is_open = is_open)
        res.append(res_obj)

    return res

#2. Авторизация и профили

def get_user_by_login(db: DatabasePool, login: str) -> UserAuthRecord | None:
    try:
        with db.connection() as conn:
            with conn.cursor(row_factory = dict_row) as cur:
                query = t'''SELECT users.id, users.login, users.password_hash, students.student_id AS is_student, CASE WHEN teachers.role = 'сотрудник деканата' 
                THEN 2 WHEN teachers.role IS NULL THEN 0 ELSE 1 END AS is_teacher, users.name FROM users LEFT OUTER JOIN students ON students.student_id = users.id 
                LEFT OUTER JOIN teachers ON teachers.teacher_id = users.id WHERE users.login = {login}; 
                '''

                cur.execute(query)
                resp = cur.fetchone()

                if resp:
                    login = resp['login']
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


    except Exception:
        errors_handler()

        return None


def get_user_by_id(db: DatabasePool, user_id: int) -> UserBaseSchema | None:
    try:
        with db.connection() as conn:
            with conn.cursor(row_factory = dict_row) as cur:
                query = t'''SELECT users.id, users.login, students.student_id AS is_student, CASE WHEN teachers.role = 'сотрудник деканата' 
                THEN 2 WHEN teachers.role IS NULL THEN 0 ELSE 1 END AS is_teacher, users.name FROM users LEFT OUTER JOIN students ON students.student_id = users.id 
                LEFT OUTER JOIN teachers ON teachers.teacher_id = users.id WHERE users.id = {user_id}; 
                '''

                cur.execute(query)
                resp = cur.fetchone()

                if resp:
                    login = resp['login']
                    id = resp['id']
                    full_name = resp['name']

                    roles = []
                    if resp['is_student']:
                        roles.append('student')

                    if resp['is_teacher'] == 2:
                        roles.append('admin')

                    elif resp['is_teacher'] == 1:
                        roles.append('teacher')

                    res = UserBaseSchema(login = login, id = id, full_name = full_name, role = roles)

                    return res

                else:
                    return None

    except Exception:
        errors_handler()

        return None


def update_user_password(db: DatabasePool, user_id: int, new_password_hash: str) -> bool:
    try:
        with db.connection() as conn:
            with conn.cursor() as cur:
                query = t'''UPDATE users SET password_hash = {new_password_hash} WHERE id = {user_id};'''

                cur.execute(query)

                return cur.rowcount > 0

    except Exception:
        errors_handler()

        return False


def activate_user_account(db: DatabasePool, user_id: int, password_hash: str) -> bool:
    return update_user_password(db, user_id, password_hash)


def get_student_profile(db: DatabasePool, user_id: int) -> StudentProfileSchema | None:
    try:
        with db.connection() as conn:
            with conn.cursor(row_factory = dict_row) as cur:
                query = t'''SELECT students.student_id, students.record_book_num, students.actual_group_id, groups.name AS group_name, 
                groups.faculty, students.ed_start_year, students.dorm, students.admission_type FROM students JOIN groups ON 
                students.actual_group_id = groups.id WHERE students.student_id = {user_id};
                '''

                cur.execute(query)
                resp = cur.fetchone()

                if resp:
                    student_id = resp['student_id']
                    actual_group_id = resp['actual_group_id']
                    group_name = resp['group_name']
                    dorm = resp['dorm']
                    faculty = resp['faculty']
                    admission_type = resp['admission_type'] if resp['admission_type'] else 'general competition'
                    ed_start_year = resp['ed_start_year']
                    record_book_num = resp['record_book_num']

                    res = StudentProfileSchema(
                        student_id = student_id,
                        actual_group_id = actual_group_id,
                        group_name = group_name,
                        dorm = dorm,
                        faculty = faculty,
                        admission_type = admission_type,
                        ed_start_year = ed_start_year,
                        record_book_num = record_book_num
                        )

                    return res

                else:
                    return None

    except Exception:
        errors_handler()

        return None

def get_teacher_profile(db: DatabasePool, user_id: int) -> TeacherProfileSchema | None:
    try:
        with db.connection() as conn:
            with conn.cursor(row_factory = dict_row) as cur:
                query = t'''SELECT teacher_id, speciality, role AS position FROM teachers WHERE teacher_id = {user_id};'''

                cur.execute(query)
                resp = cur.fetchone()

                if resp:
                    teacher_id = resp['teacher_id']
                    position = resp['position']
                    speciality = resp['speciality']

                    res = TeacherProfileSchema(teacher_id = teacher_id, position = position, speciality = speciality)

                    return res

                else:
                    return None

    except Exception:
        errors_handler()

        return None

#3. Операции для студента

