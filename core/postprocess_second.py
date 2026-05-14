from __future__ import annotations

import re
from datetime import date

from db.models import ProcessLogRecord


def _is_blank(value: str | None) -> bool:
    return value is None or not str(value).strip()


def _normalize_user_int(value: str) -> str | None:
    compact = re.sub(r"\s+", "", value)
    if compact.isdigit():
        return compact
    return None


def _normalize_user_cassette(value: str) -> str | None:
    compact = re.sub(r"\s+", "", value).upper()
    if re.fullmatch(r"CST\d{3,}", compact):
        return compact
    return None


def _normalize_user_date(value: str) -> str | None:
    compact = re.sub(r"\s+", "", value)
    normalized = re.sub(r"[./_]", "-", compact)
    parts = re.findall(r"\d+", normalized)

    try:
        if len(parts) == 3 and len(parts[0]) == 4:
            year, month, day = (int(part) for part in parts)
        else:
            return None
        parsed = date(year, month, day)
        return parsed.isoformat()
    except ValueError:
        return None


def _normalize_user_time(value: str) -> str | None:
    compact = re.sub(r"\s+", "", value)
    normalized = compact.replace(";", ":").replace(".", ":")
    normalized = re.sub(r"[^0-9:]", "", normalized)

    try:
        if ":" in normalized:
            parts = [part for part in normalized.split(":") if part]
            if len(parts) != 2:
                return None
            hour, minute = int(parts[0]), int(parts[1])
        else:
            digits = re.sub(r"\D", "", normalized)
            if len(digits) == 4:
                hour, minute = int(digits[:2]), int(digits[2:])
            else:
                return None
        if not (0 <= hour <= 23 and 0 <= minute <= 59):
            return None
        return f"{hour:02d}:{minute:02d}"
    except ValueError:
        return None


def validate_rows_for_save(run_id: str, rows: list[dict]) -> dict:
    errors: list[dict] = []
    normalized_rows: list[dict] = []
    row_results: list[dict] = []

    for row in rows:
        row_index = int(row["row_index"])
        data = dict(row["data"])
        remarks = str(data.get("remarks", "") or "").strip()

        all_required_blank = all(
            _is_blank(data.get(field_name))
            for field_name in (
                "number",
                "cassette_id",
                "process_id",
                "operator_id",
                "work_date",
                "start_time",
                "end_time",
            )
        )

        if all_required_blank and not remarks:
            row_results.append(
                {
                    "row_index": row_index,
                    "status": "skipped",
                    "data": data,
                    "errors": [],
                }
            )
            continue

        normalized_number = _normalize_user_int(str(data.get("number", "")))
        normalized_process_id = _normalize_user_int(str(data.get("process_id", "")))
        normalized_operator_id = _normalize_user_int(str(data.get("operator_id", "")))
        normalized_cassette = _normalize_user_cassette(str(data.get("cassette_id", "")))
        normalized_date = _normalize_user_date(str(data.get("work_date", "")))
        normalized_start = _normalize_user_time(str(data.get("start_time", "")))
        normalized_end = _normalize_user_time(str(data.get("end_time", "")))

        row_errors: list[dict] = []

        if normalized_number is None:
            row_errors.append(
                {
                    "row_index": row_index,
                    "field_name": "number",
                    "value": str(data.get("number", "")),
                    "reason": "번호는 정수여야 합니다.",
                }
            )
        if normalized_cassette is None:
            row_errors.append(
                {
                    "row_index": row_index,
                    "field_name": "cassette_id",
                    "value": str(data.get("cassette_id", "")),
                    "reason": "카세트 번호는 CST001 형식이어야 합니다.",
                }
            )
        if normalized_process_id is None:
            row_errors.append(
                {
                    "row_index": row_index,
                    "field_name": "process_id",
                    "value": str(data.get("process_id", "")),
                    "reason": "공정 번호는 정수여야 합니다.",
                }
            )
        if normalized_operator_id is None:
            row_errors.append(
                {
                    "row_index": row_index,
                    "field_name": "operator_id",
                    "value": str(data.get("operator_id", "")),
                    "reason": "작업자 번호는 정수여야 합니다.",
                }
            )
        if normalized_date is None:
            row_errors.append(
                {
                    "row_index": row_index,
                    "field_name": "work_date",
                    "value": str(data.get("work_date", "")),
                    "reason": "작업 날짜는 YYYY-MM-DD 형식이어야 합니다.",
                }
            )
        if normalized_start is None:
            row_errors.append(
                {
                    "row_index": row_index,
                    "field_name": "start_time",
                    "value": str(data.get("start_time", "")),
                    "reason": "시작 시간은 HH:MM 형식이어야 합니다.",
                }
            )
        if normalized_end is None:
            row_errors.append(
                {
                    "row_index": row_index,
                    "field_name": "end_time",
                    "value": str(data.get("end_time", "")),
                    "reason": "끝나는 시간은 HH:MM 형식이어야 합니다.",
                }
            )

        if normalized_start and normalized_end:
            start_minutes = int(normalized_start[:2]) * 60 + int(normalized_start[3:])
            end_minutes = int(normalized_end[:2]) * 60 + int(normalized_end[3:])
            if end_minutes < start_minutes:
                row_errors.append(
                    {
                        "row_index": row_index,
                        "field_name": "end_time",
                        "value": normalized_end,
                        "reason": "끝나는 시간이 시작 시간보다 빠를 수 없습니다.",
                    }
                )

        if row_errors:
            errors.extend(row_errors)
            row_results.append(
                {
                    "row_index": row_index,
                    "status": "invalid",
                    "data": data,
                    "errors": row_errors,
                }
            )
            continue

        normalized_data = {
            "number": normalized_number,
            "cassette_id": normalized_cassette,
            "process_id": normalized_process_id,
            "operator_id": normalized_operator_id,
            "work_date": normalized_date,
            "start_time": normalized_start,
            "end_time": normalized_end,
            "remarks": remarks,
        }

        normalized_rows.append(
            {
                "row_index": row_index,
                "has_issue": bool(remarks),
                "data": normalized_data,
            }
        )
        row_results.append(
            {
                "row_index": row_index,
                "status": "valid",
                "data": normalized_data,
                "errors": [],
            }
        )

    records = [
        ProcessLogRecord(
            run_id=run_id,
            row_index=row["row_index"],
            entry_number=int(row["data"]["number"]),
            cassette_id=row["data"]["cassette_id"],
            process_id=int(row["data"]["process_id"]),
            operator_id=int(row["data"]["operator_id"]),
            work_date=row["data"]["work_date"],
            start_time=row["data"]["start_time"],
            end_time=row["data"]["end_time"],
            remarks=row["data"]["remarks"],
            has_issue=row["has_issue"],
        )
        for row in normalized_rows
    ]

    return {
        "normalized_rows": normalized_rows,
        "records": records,
        "errors": errors,
        "row_results": row_results,
    }
