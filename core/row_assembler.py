from __future__ import annotations

from collections import defaultdict

from config import table_template


def assemble_rows(cell_results: list[dict]) -> tuple[list[dict], dict]:
    grouped: dict[int, list[dict]] = defaultdict(list)
    for cell in cell_results:
        grouped[cell["row_index"]].append(cell)

    rows: list[dict] = []
    for row_index in range(1, table_template.DATA_ROW_COUNT + 1):
        cells = sorted(grouped.get(row_index, []), key=lambda item: item["col_index"])
        data = {column: "" for column in table_template.COLUMNS}
        errors: list[str] = []
        row_status = "normal"

        for cell in cells:
            field_name = cell["field_name"]
            data[field_name] = cell.get("final_text") or cell.get("corrected_text") or cell.get("raw_text") or ""

            status = cell.get("status", "needs_review")
            if status in {"invalid", "needs_review"}:
                row_status = "needs_review"
                if cell.get("reason"):
                    errors.append(f"{field_name}: {cell['reason']}")
            elif status == "corrected" and row_status == "normal":
                row_status = "corrected"

        rows.append(
            {
                "row_index": row_index,
                "status": row_status,
                "has_issue": bool(data.get("remarks", "").strip()),
                "data": data,
                "cells": cells,
                "errors": errors,
            }
        )

    summary = {
        "total_rows": len(rows),
        "total_cells": len(cell_results),
        "normal_cells": sum(1 for cell in cell_results if cell.get("status") == "normal"),
        "corrected_cells": sum(1 for cell in cell_results if cell.get("status") == "corrected"),
        "needs_review_cells": sum(1 for cell in cell_results if cell.get("status") == "needs_review"),
        "invalid_cells": sum(1 for cell in cell_results if cell.get("status") == "invalid"),
        "empty_allowed_cells": sum(1 for cell in cell_results if cell.get("status") == "empty_allowed"),
    }

    return rows, summary
