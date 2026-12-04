from pydantic import BaseModel
from typing import Literal

class curSemesterSchema(BaseModel):
    name: str
    year: int

class attestationScheduleSchema(BaseModel):
    week: int
    dates: str

class roleSchema(BaseModel):
    role: Literal["student", "teacher", "decan"]
