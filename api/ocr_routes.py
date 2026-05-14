from __future__ import annotations

import re
from pathlib import Path

from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.concurrency import run_in_threadpool

from config.settings import get_settings
from core.cell_splitter import split_table_into_cells
from core.image_preprocessor import load_image, preprocess_image
from core.log_manager import (
    append_run_log,
    copy_file,
    create_run_paths,
    get_run_paths,
    load_json,
    save_image,
    save_json,
)
from core.ocr_client import PaddleOCRClient
from core.postprocess_first import process_cells
from core.postprocess_second import validate_rows_for_save
from core.row_assembler import assemble_rows
from core.table_cropper import crop_table_region
from core.visualizer import generate_visualizations, save_table_template_grid_overlay
from db.process_log_repository import save_process_logs
from schemas.ocr_schema import (
    OCRAnalyzeResponse,
    OCRConfirmRequest,
    OCRConfirmResponse,
)


router = APIRouter(prefix="/ocr", tags=["ocr"])
settings = get_settings()
ocr_client = PaddleOCRClient(settings)

ALLOWED_IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff", ".webp"}


def _sanitize_filename(filename: str) -> str:
    safe = re.sub(r"[^\w.\-가-힣]", "_", filename, flags=re.UNICODE)
    return safe or "uploaded_image.png"


def _validate_upload(file: UploadFile) -> None:
    if not file.filename:
        raise HTTPException(status_code=400, detail="업로드한 파일 이름이 비어 있습니다.")
    suffix = Path(file.filename).suffix.lower()
    if suffix not in ALLOWED_IMAGE_EXTENSIONS:
        raise HTTPException(status_code=400, detail="지원하지 않는 이미지 형식입니다.")


def _run_analysis(upload_path: Path, run_filename: str) -> dict:
    run_paths = create_run_paths(settings.ocr_log_dir, run_filename)
    append_run_log(run_paths, "OCR analysis started.")
    save_json(
        run_paths.metadata_path,
        {
            "run_id": run_paths.run_id,
            "uploaded_file_name": run_filename,
            "status": "running",
            "ocr_engine": settings.ocr_engine,
        },
    )

    copy_file(upload_path, run_paths.original_image_path)

    original_image = load_image(upload_path)
    preprocessed_image = preprocess_image(original_image)
    save_image(run_paths.preprocessed_image_path, preprocessed_image)

    table_result = crop_table_region(preprocessed_image)
    save_image(run_paths.table_cropped_image_path, table_result["table_image"])
    save_table_template_grid_overlay(table_result["table_image"], run_paths)

    cells = split_table_into_cells(
        table_image=table_result["table_image"],
        table_bbox=table_result["table_bbox"],
        debug_cells_dir=run_paths.cells_dir if settings.debug_mode else None,
    )

    raw_ocr_cells = ocr_client.predict_cells(cells)
    save_json(run_paths.raw_json_path, raw_ocr_cells)
    append_run_log(run_paths, f"OCR executed for {len(raw_ocr_cells)} cells.")

    processed_cells = process_cells(raw_ocr_cells)
    save_json(run_paths.first_postprocess_path, processed_cells)

    rows, summary = assemble_rows(processed_cells)
    generate_visualizations(original_image, processed_cells, run_paths)

    metadata = {
        "run_id": run_paths.run_id,
        "uploaded_file_name": run_filename,
        "timestamp": run_paths.run_id.split("_")[0],
        "table_template_version": "v1",
        "total_rows": summary["total_rows"],
        "total_cells": summary["total_cells"],
        "ocr_engine": settings.ocr_engine,
        "status": "analyzed",
    }
    save_json(run_paths.metadata_path, metadata)
    append_run_log(run_paths, "OCR analysis finished.")

    response = {
        "run_id": run_paths.run_id,
        "summary": summary,
        "images": {
            "original": settings.to_public_logs_url(run_paths.original_image_path),
            "table_cropped": settings.to_public_logs_url(run_paths.table_grid_overlay_path),
            "table_cropped_raw": settings.to_public_logs_url(run_paths.table_cropped_image_path),
            "bbox_overlay": settings.to_public_logs_url(run_paths.bbox_overlay_path),
            "recognition_overlay": settings.to_public_logs_url(run_paths.recognition_overlay_path),
        },
        "rows": rows,
    }
    return response


@router.post("/analyze", response_model=OCRAnalyzeResponse)
async def analyze_image(file: UploadFile = File(...)) -> dict:
    _validate_upload(file)

    safe_name = _sanitize_filename(file.filename or "uploaded_image.png")
    upload_filename = f"{safe_name}"
    upload_path = settings.upload_dir / upload_filename

    content = await file.read()
    upload_path.write_bytes(content)

    try:
        return await run_in_threadpool(_run_analysis, upload_path, safe_name)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"OCR 분석 중 오류가 발생했습니다: {exc}") from exc


@router.post("/confirm", response_model=OCRConfirmResponse)
async def confirm_ocr_result(payload: OCRConfirmRequest) -> dict:
    try:
        run_paths = get_run_paths(settings.ocr_log_dir, payload.run_id)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    rows_payload = [row.model_dump() for row in payload.rows]
    save_json(run_paths.user_corrected_path, rows_payload)
    append_run_log(run_paths, "User corrected OCR results submitted.")

    validation = validate_rows_for_save(payload.run_id, rows_payload)
    save_json(run_paths.second_postprocess_path, validation["row_results"])

    if validation["errors"]:
        append_run_log(run_paths, f"Validation failed with {len(validation['errors'])} errors.")
        return {
            "success": False,
            "message": "일부 데이터가 저장 전 검증에 실패했습니다.",
            "saved_count": 0,
            "failed_count": len(validation["errors"]),
            "errors": validation["errors"],
        }

    save_json(run_paths.final_for_db_path, validation["normalized_rows"])

    try:
        saved_count = await run_in_threadpool(save_process_logs, validation["records"])
    except Exception as exc:
        append_run_log(run_paths, f"DB save failed: {exc}")
        raise HTTPException(status_code=500, detail=f"DB 저장 중 오류가 발생했습니다: {exc}") from exc

    metadata = load_json(run_paths.metadata_path, default={}) or {}
    metadata.update({"status": "saved", "saved_count": saved_count})
    save_json(run_paths.metadata_path, metadata)
    append_run_log(run_paths, f"Saved {saved_count} rows to DB.")

    return {
        "success": True,
        "message": f"{saved_count}개의 공정 로그가 DB에 저장되었습니다.",
        "saved_count": saved_count,
        "failed_count": 0,
        "errors": [],
    }


@router.get("/runs/{run_id}")
async def get_run_artifacts(run_id: str) -> dict:
    try:
        run_paths = get_run_paths(settings.ocr_log_dir, run_id)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    metadata = load_json(run_paths.metadata_path, default={}) or {}

    return {
        "run_id": run_id,
        "metadata": metadata,
        "images": {
            "original": settings.to_public_logs_url(run_paths.original_image_path),
            "table_cropped": settings.to_public_logs_url(run_paths.table_grid_overlay_path),
            "table_cropped_raw": settings.to_public_logs_url(run_paths.table_cropped_image_path),
            "bbox_overlay": settings.to_public_logs_url(run_paths.bbox_overlay_path),
            "recognition_overlay": settings.to_public_logs_url(run_paths.recognition_overlay_path),
        },
        "json": {
            "ocr_raw": settings.to_public_logs_url(run_paths.raw_json_path),
            "first_postprocess": settings.to_public_logs_url(run_paths.first_postprocess_path),
            "user_corrected": settings.to_public_logs_url(run_paths.user_corrected_path),
            "second_postprocess": settings.to_public_logs_url(run_paths.second_postprocess_path),
            "final_for_db": settings.to_public_logs_url(run_paths.final_for_db_path),
        },
    }
