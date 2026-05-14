from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image

from config import table_template


def split_table_into_cells(
    table_image: Image.Image,
    table_bbox: list[int],
    debug_cells_dir: Path | None = None,
) -> list[dict]:
    width, height = table_image.size
    table_x1, table_y1, _, _ = table_bbox
    cells: list[dict] = []

    for row_offset in range(table_template.DATA_ROW_COUNT):
        row_index = row_offset + 1
        y1_ratio = table_template.Y_RATIOS[row_offset + 1]
        y2_ratio = table_template.Y_RATIOS[row_offset + 2]

        for col_offset, field_name in enumerate(table_template.COLUMNS):
            col_index = col_offset + 1
            x1_ratio = table_template.X_RATIOS[col_offset]
            x2_ratio = table_template.X_RATIOS[col_offset + 1]

            raw_x1 = int(round(x1_ratio * width))
            raw_y1 = int(round(y1_ratio * height))
            raw_x2 = int(round(x2_ratio * width))
            raw_y2 = int(round(y2_ratio * height))

            margin = table_template.CELL_MARGIN_PX
            x1 = max(0, raw_x1 + margin)
            y1 = max(0, raw_y1 + margin)
            x2 = min(width, raw_x2 - margin)
            y2 = min(height, raw_y2 - margin)

            if x2 <= x1:
                x1, x2 = raw_x1, raw_x2
            if y2 <= y1:
                y1, y2 = raw_y1, raw_y2

            cell_image = table_image.crop((x1, y1, x2, y2))
            cell_id = f"r{row_index:02d}_c{col_index:02d}"
            cell_path = None

            if debug_cells_dir is not None:
                debug_cells_dir.mkdir(parents=True, exist_ok=True)
                cell_path = debug_cells_dir / f"row{row_index:02d}_col{col_index:02d}.png"
                cell_image.save(cell_path)

            abs_bbox = [table_x1 + x1, table_y1 + y1, table_x1 + x2, table_y1 + y2]

            cells.append(
                {
                    "cell_id": cell_id,
                    "row_index": row_index,
                    "col_index": col_index,
                    "field_name": field_name,
                    "bbox_cell": abs_bbox,
                    "bbox_cell_table": [x1, y1, x2, y2],
                    "cell_image_array": np.array(cell_image),
                    "cell_image_path": str(cell_path) if cell_path else None,
                }
            )

    return cells
