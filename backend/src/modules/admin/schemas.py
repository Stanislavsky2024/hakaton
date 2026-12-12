from typing import Optional
from pydantic import BaseModel, Field, ConfigDict


class AttestationResultsQuery(BaseModel):
    model_config = ConfigDict(extra="forbid")
    year: int = Field(ge=2000, le=2100)
    test_week_num: int = Field(ge=1, le=53)
    faculty: str = Field(min_length=1, max_length=100)
    ed_start_year: int = Field(ge=2000, le=2100)
    group_id: int = Field(gt=0)