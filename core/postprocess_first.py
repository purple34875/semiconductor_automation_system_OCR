from __future__ import annotations

import re
from datetime import date


NUMERIC_FIELDS = {"number", "process_id", "operator_id"}
TIME_FIELDS = {"start_time", "end_time"}
ALLOWED_EMPTY_FIELD = "remarks"

NUMERIC_TRANSLATION = str.maketrans(
    {
        "O": "0",
        "o": "0",
        "I": "1",
        "l": "1",
        "|": "1",
        "S": "5",
        "B": "8",
        "Z": "2",
    }
)


def normalize_numeric_text(text: str) -> tuple[str, list[str]]:
    reasons: list[str] = []
    compact = re.sub(r"\s+", "", text)
    translated = compact.translate(NUMERIC_TRANSLATION)
    if translated != compact:
        reasons.append("문자 혼동 보정 적용")
    digits_only = re.sub(r"[^0-9]", "", translated)
    if digits_only != translated:
        reasons.append("숫자 이외 문자 제거")
    return digits_only, reasons


def normalize_cassette_text(text: str) -> tuple[str, list[str]]:
    reasons: list[str] = []
    compact = re.sub(r"\s+", "", text).upper()
    alnum = re.sub(r"[^A-Z0-9]", "", compact)
    if alnum != compact:
        reasons.append("카세트 번호 특수문자 제거")

    prefix = alnum[:3]
    suffix = alnum[3:]
    prefix = prefix.replace("5", "S").replace("7", "T").replace("0", "O")
    if prefix.startswith("CS") and len(prefix) == 3:
        prefix = "CST"
        reasons.append("카세트 번호 접두사 보정")
    suffix = suffix.translate(NUMERIC_TRANSLATION)
    digits_only = re.sub(r"[^0-9]", "", suffix)
    if digits_only != suffix:
        reasons.append("카세트 번호 숫자부 정리")
    return f"{prefix}{digits_only}", reasons


def normalize_date_text(text: str) -> tuple[str | None, list[str]]:
    reasons: list[str] = []
    compact = re.sub(r"\s+", "", text)
    translated = compact.translate(NUMERIC_TRANSLATION)
    if translated != compact:
        reasons.append("날짜 숫자 혼동 보정")
    normalized = re.sub(r"[./_]", "-", translated)
    normalized = re.sub(r"-{2,}", "-", normalized)
    parts = re.findall(r"\d+", normalized)

    try:
        if len(parts) == 3 and len(parts[0]) == 4:
            year, month, day = (int(part) for part in parts)
        elif len(parts) == 1 and len(parts[0]) == 8:
            digits = parts[0]
            year, month, day = int(digits[:4]), int(digits[4:6]), int(digits[6:8])
            reasons.append("날짜 형식 자동 분리")
        else:
            return None, reasons
        parsed = date(year, month, day)
        return parsed.isoformat(), reasons
    except ValueError:
        return None, reasons


def normalize_time_text(text: str) -> tuple[str | None, list[str]]:
    reasons: list[str] = []
    compact = re.sub(r"\s+", "", text)
    translated = compact.translate(NUMERIC_TRANSLATION)
    if translated != compact:
        reasons.append("시간 숫자 혼동 보정")
    normalized = translated.replace(";", ":").replace(".", ":").replace(",", ":")
    normalized = re.sub(r"[^0-9:]", "", normalized)

    hour: int
    minute: int

    try:
        if ":" in normalized:
            parts = [part for part in normalized.split(":") if part]
            if len(parts) != 2:
                return None, reasons
            hour, minute = int(parts[0]), int(parts[1])
        else:
            digits = re.sub(r"\D", "", normalized)
            if len(digits) == 3:
                hour, minute = int(digits[0]), int(digits[1:])
                reasons.append("시간 자리수 보정")
            elif len(digits) == 4:
                hour, minute = int(digits[:2]), int(digits[2:])
            else:
                return None, reasons
        if not (0 <= hour <= 23 and 0 <= minute <= 59):
            return None, reasons
        return f"{hour:02d}:{minute:02d}", reasons
    except ValueError:
        return None, reasons


def _status_from_confidence(confidence: float) -> str:
    if confidence >= 0.9:
        return "normal"
    if confidence >= 0.7:
        return "needs_review"
    return "needs_review"


def process_cells(cell_results: list[dict]) -> list[dict]:
    processed_results: list[dict] = []

    for cell in cell_results:
        result = {key: value for key, value in cell.items() if key != "cell_image_array"}
        field_name = result["field_name"]
        raw_text = str(result.get("raw_text") or "").strip()
        confidence = float(result.get("confidence") or 0.0)
        reasons: list[str] = []
        corrected_text = raw_text
        status = _status_from_confidence(confidence)

        if not raw_text:
            if field_name == ALLOWED_EMPTY_FIELD:
                status = "empty_allowed"
                corrected_text = ""
                reasons.append("비고 공란 허용")
            else:
                status = "needs_review"
                corrected_text = ""
                reasons.append("OCR 결과가 비어 있음")
        elif field_name in NUMERIC_FIELDS:
            corrected_text, reasons = normalize_numeric_text(raw_text)
            if not corrected_text:
                status = "invalid"
                reasons.append("숫자 필드로 해석할 수 없음")
            elif corrected_text != raw_text:
                status = "corrected"
        elif field_name == "cassette_id":
            corrected_text, reasons = normalize_cassette_text(raw_text)
            if not re.fullmatch(r"CST\d{3,}", corrected_text):
                status = "invalid"
                reasons.append("카세트 번호 형식 오류")
            elif corrected_text != raw_text:
                status = "corrected"
        elif field_name == "work_date":
            normalized_date, reasons = normalize_date_text(raw_text)
            if normalized_date is None:
                status = "invalid"
                reasons.append("날짜 형식 오류")
                corrected_text = raw_text
            else:
                corrected_text = normalized_date
                if corrected_text != raw_text:
                    status = "corrected"
        elif field_name in TIME_FIELDS:
            normalized_time, reasons = normalize_time_text(raw_text)
            if normalized_time is None:
                status = "invalid"
                reasons.append("시간 형식 오류")
                corrected_text = raw_text
            else:
                corrected_text = normalized_time
                if corrected_text != raw_text:
                    status = "corrected"
        elif field_name == ALLOWED_EMPTY_FIELD:
            corrected_text = re.sub(r"\s+", " ", raw_text).strip()
            if confidence < 0.75:
                status = "needs_review"

        result["corrected_text"] = corrected_text
        result["final_text"] = corrected_text
        result["status"] = status
        result["reason"] = "; ".join(dict.fromkeys(reasons)) if reasons else None
        processed_results.append(result)

    return processed_results
