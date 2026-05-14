from __future__ import annotations

from pydantic import BaseModel, Field


class ProcessLogData(BaseModel):
    number: str = ""
    cassette_id: str = ""
    process_id: str = ""
    operator_id: str = ""
    work_date: str = ""
    start_time: str = ""
    end_time: str = ""
    remarks: str = ""


class ValidationErrorItem(BaseModel):
    row_index: int
    field_name: str
    value: str = ""
    reason: str


class NormalizedProcessLogRow(BaseModel):
    row_index: int
    has_issue: bool = False
    data: ProcessLogData


class SaveResult(BaseModel):
    success: bool
    message: str
    saved_count: int = 0
    failed_count: int = 0
    errors: list[ValidationErrorItem] = Field(default_factory=list)
