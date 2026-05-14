from __future__ import annotations

from pydantic import BaseModel, Field

from schemas.process_log_schema import ProcessLogData, ValidationErrorItem


class OCRCellResult(BaseModel):
    cell_id: str
    row_index: int
    col_index: int
    field_name: str
    bbox_cell: list[int]
    bbox_text: list[int] | None = None
    raw_text: str = ""
    corrected_text: str = ""
    final_text: str = ""
    confidence: float = 0.0
    status: str = "needs_review"
    reason: str | None = None


class OCRRowResult(BaseModel):
    row_index: int
    status: str
    has_issue: bool = False
    data: ProcessLogData
    cells: list[OCRCellResult] = Field(default_factory=list)
    errors: list[str] = Field(default_factory=list)


class AnalyzeSummary(BaseModel):
    total_rows: int
    total_cells: int
    normal_cells: int = 0
    corrected_cells: int = 0
    needs_review_cells: int = 0
    invalid_cells: int = 0
    empty_allowed_cells: int = 0


class AnalyzeImages(BaseModel):
    original: str
    table_cropped: str
    table_cropped_raw: str | None = None
    bbox_overlay: str
    recognition_overlay: str


class OCRAnalyzeResponse(BaseModel):
    run_id: str
    summary: AnalyzeSummary
    images: AnalyzeImages
    rows: list[OCRRowResult]


class OCRConfirmRowInput(BaseModel):
    row_index: int
    data: ProcessLogData


class OCRConfirmRequest(BaseModel):
    run_id: str
    rows: list[OCRConfirmRowInput]


class OCRConfirmResponse(BaseModel):
    success: bool
    message: str
    saved_count: int = 0
    failed_count: int = 0
    errors: list[ValidationErrorItem] = Field(default_factory=list)
