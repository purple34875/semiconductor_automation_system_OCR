from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from config import table_template
from core.log_manager import RunPaths, save_image


STATUS_COLORS = {
    "normal": (46, 125, 50),
    "corrected": (251, 140, 0),
    "needs_review": (229, 57, 53),
    "invalid": (198, 40, 40),
    "empty_allowed": (117, 117, 117),
}

VERTICAL_LINE_COLOR = (255, 80, 80)
HORIZONTAL_LINE_COLOR = (80, 180, 255)
BORDER_LINE_COLOR = (80, 255, 120)
INNER_LINE_WIDTH = 2
BORDER_LINE_WIDTH = 4
HEADER_LINE_WIDTH = 4


def _find_font_path() -> str | None:
    candidates = [
        Path("C:/Windows/Fonts/malgun.ttf"),
        Path("C:/Windows/Fonts/NanumGothic.ttf"),
        Path("C:/Windows/Fonts/arial.ttf"),
        Path("/usr/share/fonts/truetype/nanum/NanumGothic.ttf"),
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
    ]
    for path in candidates:
        if path.exists():
            return str(path)
    return None


def _load_font(size: int) -> ImageFont.ImageFont:
    font_path = _find_font_path()
    if font_path:
        try:
            return ImageFont.truetype(font_path, size=size)
        except OSError:
            pass
    return ImageFont.load_default()


def _fit_font(draw: ImageDraw.ImageDraw, text: str, box_width: int, box_height: int) -> ImageFont.ImageFont:
    font_size = max(10, min(24, int(box_height * 0.65)))
    while font_size >= 10:
        font = _load_font(font_size)
        bbox = draw.textbbox((0, 0), text, font=font)
        text_width = bbox[2] - bbox[0]
        text_height = bbox[3] - bbox[1]
        if text_width <= max(20, box_width - 6) and text_height <= max(12, box_height - 4):
            return font
        font_size -= 1
    return _load_font(10)


def _ratio_to_x(width: int, ratio: float) -> int:
    pixel = int(round(ratio * width))
    return min(max(pixel, 0), max(width - 1, 0))


def _ratio_to_y(height: int, ratio: float) -> int:
    pixel = int(round(ratio * height))
    return min(max(pixel, 0), max(height - 1, 0))


def draw_table_template_grid_overlay(table_image: Image.Image) -> Image.Image:
    width, height = table_image.size
    canvas = table_image.convert("RGB")
    draw = ImageDraw.Draw(canvas)

    x_positions = [_ratio_to_x(width, ratio) for ratio in table_template.X_RATIOS]
    y_positions = [_ratio_to_y(height, ratio) for ratio in table_template.Y_RATIOS]

    for index, x_pos in enumerate(x_positions):
        is_border = index in (0, len(x_positions) - 1)
        color = BORDER_LINE_COLOR if is_border else VERTICAL_LINE_COLOR
        line_width = BORDER_LINE_WIDTH if is_border else INNER_LINE_WIDTH
        draw.line([(x_pos, 0), (x_pos, height - 1)], fill=color, width=line_width)

    for index, y_pos in enumerate(y_positions):
        is_border = index in (0, len(y_positions) - 1)
        is_header_boundary = index == 1
        color = BORDER_LINE_COLOR if is_border else HORIZONTAL_LINE_COLOR
        line_width = BORDER_LINE_WIDTH if is_border else INNER_LINE_WIDTH
        if is_header_boundary:
            line_width = HEADER_LINE_WIDTH
        draw.line([(0, y_pos), (width - 1, y_pos)], fill=color, width=line_width)

    return canvas


def generate_visualizations(
    original_image: Image.Image,
    cell_results: list[dict],
    run_paths: RunPaths,
) -> None:
    bbox_overlay = original_image.copy()
    bbox_draw = ImageDraw.Draw(bbox_overlay)

    recognition_overlay = Image.new("RGB", original_image.size, (255, 255, 255))
    rec_draw = ImageDraw.Draw(recognition_overlay)
    label_font = _load_font(12)

    for cell in cell_results:
        status = cell.get("status", "needs_review")
        color = STATUS_COLORS.get(status, STATUS_COLORS["needs_review"])
        text_bbox = cell.get("bbox_text_abs") or cell.get("bbox_text") or cell.get("bbox_cell")
        cell_bbox = cell.get("bbox_cell")
        draw_bbox = text_bbox if text_bbox and len(text_bbox) == 4 else cell_bbox
        if not draw_bbox or len(draw_bbox) != 4:
            continue

        x1, y1, x2, y2 = (int(value) for value in draw_bbox)
        bbox_draw.rectangle([x1, y1, x2, y2], outline=color, width=2)
        bbox_draw.text((x1 + 2, max(0, y1 - 14)), cell["cell_id"], fill=color, font=label_font)

        rec_x1, rec_y1, rec_x2, rec_y2 = (int(value) for value in cell_bbox)
        rec_draw.rectangle([rec_x1, rec_y1, rec_x2, rec_y2], outline=(210, 210, 210), width=1)

        text = cell.get("final_text") or cell.get("corrected_text") or cell.get("raw_text") or ""
        if not text:
            continue

        box_width = max(1, rec_x2 - rec_x1)
        box_height = max(1, rec_y2 - rec_y1)
        font = _fit_font(rec_draw, text, box_width, box_height)
        rec_draw.text((rec_x1 + 3, rec_y1 + 2), text, fill=color, font=font)

    save_image(run_paths.bbox_overlay_path, bbox_overlay)
    save_image(run_paths.recognition_overlay_path, recognition_overlay)


def save_table_template_grid_overlay(table_image: Image.Image, run_paths: RunPaths) -> None:
    grid_overlay = draw_table_template_grid_overlay(table_image)
    save_image(run_paths.table_grid_overlay_path, grid_overlay)
