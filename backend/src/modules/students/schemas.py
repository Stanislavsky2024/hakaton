# !!! думаю, можно удалить после добавления api/me, т.к. все схемы у нас в repositories есть, роуты подвязал под них
# UPD тут есть схемы для api/me (последние 3), если все норм можно забирать
from typing import Literal

from pydantic import BaseModel, Field, model_validator

from ...repositories import Roles


class curSemesterSchema(BaseModel):
    name: str
    year: int

class attestationScheduleSchema(BaseModel):
    week: int
    dates: str

class WeekOptionSchema(BaseModel):
    year: int = Field(..., ge=2000, le=2100)
    test_week_num: int = Field(..., ge=1, le=6)
    label: str

class StudentSubjectSchema(BaseModel):
    pair_id: int = Field(..., ge=1)
    subject_id: int = Field(..., ge=1)
    subject_name: str
    category: str
    type: str
    hours_per_week: int = Field(..., ge=1)
    teacher_name: str

class StudentGradeItemSchema(BaseModel):
    subject_id: int
    subject_name: str
    category: str 
    teacher_name: str
    grade: Literal["2", "3", "4", "5", "ЗАЧЕТ", "НЕЗАЧЕТ"] | None = None

class ScholarshipItemSchema(BaseModel):
    category: str
    status: Literal['assigned', 'not_assigned', 'pending']
    amount: float = Field(..., ge=0)
    reason: str

class ScholarshipSummarySchema(BaseModel):
    total_expected_amount: float = Field(..., ge=0)
    items: list[ScholarshipItemSchema]

    @model_validator(mode="after")
    def validate_total_amount(self) -> "ScholarshipSummarySchema":
        expected = sum(item.amount for item in self.items)
        if abs(self.total_expected_amount - expected) > 1e-6:
            raise ValueError("total_expected_amount не совпадает с суммой items")
        return self


class StudentInfoResponse(BaseModel):
    record_book_num: str
    actual_group_id: int
    group_name: str
    faculty: str
    ed_start_year: int
    ed_end_year: int
    dorm: bool
    admission_type: str


class TeacherInfoResponse(BaseModel):
    speciality: str
    position: str


class MeResponseSchema(BaseModel):
    id: int
    first_name: str
    last_name: str
    middle_name: str | None = None
    login: str
    roles: list[Roles]
    student_info: StudentInfoResponse | None = None
    teacher_info: TeacherInfoResponse | None = None


class WeekParamsSchema(BaseModel):
    year: int = Field(..., ge=2000, le=2100)
    test_week_num: int = Field(..., ge=1, le=6)
