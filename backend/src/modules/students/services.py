#!!! уже не нужен, если никто не против можно удалить, все связал с repositories.py
from .schemas import *
from ...db import DatabasePool


# FIX: новое исключение: роуты превращают его в 404 NotFound по спецификации
class StudentNotFound(Exception):
    pass


def getCurSemester() -> curSemesterSchema:
    return curSemesterSchema(
        name="Осенний семестр",
        year=2026  # хардкод не очень решение, лучше как то в БД потом семестр засунуть
    )

# db: DatabasePool, year: int | None = None, 
def getAttestationSchedule() -> list[attestationScheduleSchema]:
    return [
        attestationScheduleSchema(week=1, dates='6-12 октября'),
        attestationScheduleSchema(week=2, dates='16-22 ноября'), # то же самое про хардкод
        attestationScheduleSchema(week=3, dates='23-29 декабря') # зачётная неделя
    ]


def getCurrUser():
    return None #пока нет авторизации
