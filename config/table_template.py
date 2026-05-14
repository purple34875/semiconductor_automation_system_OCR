from __future__ import annotations

TEMPLATE_VERSION = "v1"

COLUMNS = [
    "number",
    "cassette_id",
    "process_id",
    "operator_id",
    "work_date",
    "start_time",
    "end_time",
    "remarks",
]

COLUMN_LABELS = {
    "number": "번호",
    "cassette_id": "카세트 번호",
    "process_id": "공정 번호",
    "operator_id": "작업자 번호",
    "work_date": "작업 날짜",
    "start_time": "시작 시간",
    "end_time": "끝나는 시간",
    "remarks": "비고",
}

DATA_ROW_COUNT = 12
COLUMN_COUNT = 8

# Header boundary + 12 data rows = 14 split points
X_RATIOS = [0.030, 0.083, 0.183, 0.266, 0.445, 0.622, 0.741, 0.859, 1.000]
Y_RATIOS = [
    0.070,
    0.140,
    0.208,
    0.275,
    0.338,
    0.405,
    0.467,
    0.535,
    0.600,
    0.665,
    0.730,
    0.795,
    0.860,
    0.925,
]

HEADER_ROW_INDEX = 0
CELL_MARGIN_PX = 3


def validate_template() -> None:
    expected_x_points = COLUMN_COUNT + 1
    expected_y_points = DATA_ROW_COUNT + 2
    if len(X_RATIOS) != expected_x_points:
        raise ValueError(
            f"X_RATIOS must contain {expected_x_points} split points, got {len(X_RATIOS)}."
        )
    if len(Y_RATIOS) != expected_y_points:
        raise ValueError(
            f"Y_RATIOS must contain {expected_y_points} split points, got {len(Y_RATIOS)}."
        )


validate_template()
