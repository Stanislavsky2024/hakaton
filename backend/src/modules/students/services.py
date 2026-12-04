from .schemas import curSemesterSchema, attestationScheduleSchema
def getCurSemester() -> curSemesterSchema:
    return curSemesterSchema(
        name="Осенний семестр",
        year=2026  # хардкод не очень решение, лучше как то в БД потом семестр засунуть
    )

def getAttestationSchedule() -> list[attestationScheduleSchema]:
    return [
        attestationScheduleSchema(week=1, dates='6-12 октября'),
        attestationScheduleSchema(week=2, dates='16-22 ноября') # то же самое про хардкод
    ]

def getCurrUser():
    return None #пока нет авторизации
