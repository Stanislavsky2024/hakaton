# !!! думаю, можно удалить после добавления api/me, т.к. все схемы у нас в repositories есть, роуты подвязал под них
# UPD тут есть схемы для api/me (последние 3), если все норм можно забирать
from pydantic import BaseModel, Field
from typing import Literal, Optional
'''
class curSemesterSchema(BaseModel):
    name: str
    year: int

class attestationScheduleSchema(BaseModel):
    week: int
    dates: str

class roleSchema(BaseModel):
    role: Literal["student", "teacher", "decan"]

class WeekOptionSchema(BaseModel):
    year: int
    test_week_num: int
    label: str

class StudentSubjectSchema(BaseModel):
    pair_id: int
    subject_id: int
    subject_name: str
    category: str
    type: str
    hours_per_week: int 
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
'''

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
    middle_name: Optional[str] = None
    login: str
    role: str
    student_info: Optional[StudentInfoResponse] = None
    teacher_info: Optional[TeacherInfoResponse] = None