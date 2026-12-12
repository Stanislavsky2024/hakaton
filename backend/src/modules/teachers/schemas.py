from typing import Literal

from pydantic import BaseModel, Field

GradeValue = Literal["2", "3", "4", "5", "ЗАЧЕТ", "НЕЗАЧЕТ"]


class TeacherPairSchema(BaseModel):
    pair_id: int
    group_id: int
    group_name: str
    subject_id: int
    subject_name: str
    type: str


class StudentRowGradeSchema(BaseModel):
    student_id: int
    record_book_num: str
    full_name: str
    grade: str | None


class PairGradesSheetSchema(BaseModel):
    pair_id: int
    group_name: str
    subject_name: str
    year: int
    test_week_num: int
    students: list[StudentRowGradeSchema]


class GradeInputItem(BaseModel):
    student_id: int = Field(gt=0)
    grade: GradeValue | None = None


class PairWeekQuerySchema(BaseModel):
    year: int = Field(ge=2000, le=2100)
    test_week_num: int = Field(ge=1, le=6)


class PairGradesBulkSchema(BaseModel):
    year: int = Field(ge=2000, le=2100)
    test_week_num: int = Field(ge=1, le=6)
    grades: list[GradeInputItem]


class PairGradesBulkResponseSchema(BaseModel):
    status: str = "success"
    updated_count: int


class SingleGradePatchSchema(BaseModel):
    year: int = Field(ge=2000, le=2100)
    test_week_num: int = Field(ge=1, le=6)
    grade: GradeValue | None = None
