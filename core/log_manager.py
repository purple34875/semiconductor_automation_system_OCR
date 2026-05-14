from __future__ import annotations

import json
import shutil
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

from PIL import Image


def _json_default(value: Any):
    if isinstance(value, Path):
        return value.as_posix()
    raise TypeError(f"Object of type {type(value).__name__} is not JSON serializable")


@dataclass(slots=True)
class RunPaths:
    run_id: str
    root_dir: Path
    images_dir: Path
    cells_dir: Path
    json_dir: Path
    logs_dir: Path
    original_image_path: Path
    preprocessed_image_path: Path
    table_cropped_image_path: Path
    table_grid_overlay_path: Path
    bbox_overlay_path: Path
    recognition_overlay_path: Path
    raw_json_path: Path
    first_postprocess_path: Path
    user_corrected_path: Path
    second_postprocess_path: Path
    final_for_db_path: Path
    metadata_path: Path
    run_log_path: Path


def generate_run_id() -> str:
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    return f"{timestamp}_{uuid4().hex[:6]}"


def create_run_paths(base_dir: Path, upload_filename: str) -> RunPaths:
    run_id = generate_run_id()
    return build_run_paths(base_dir, run_id, upload_filename)


def build_run_paths(base_dir: Path, run_id: str, upload_filename: str = "original.png") -> RunPaths:
    root_dir = base_dir / run_id
    images_dir = root_dir / "images"
    cells_dir = images_dir / "cells"
    json_dir = root_dir / "json"
    logs_dir = root_dir / "logs"

    suffix = Path(upload_filename).suffix.lower() or ".png"
    original_image_path = images_dir / f"original{suffix}"

    for path in (images_dir, cells_dir, json_dir, logs_dir):
        path.mkdir(parents=True, exist_ok=True)

    return RunPaths(
        run_id=run_id,
        root_dir=root_dir,
        images_dir=images_dir,
        cells_dir=cells_dir,
        json_dir=json_dir,
        logs_dir=logs_dir,
        original_image_path=original_image_path,
        preprocessed_image_path=images_dir / "preprocessed.png",
        table_cropped_image_path=images_dir / "table_cropped.png",
        table_grid_overlay_path=images_dir / "table_grid_overlay.png",
        bbox_overlay_path=images_dir / "bbox_overlay.png",
        recognition_overlay_path=images_dir / "recognition_overlay.png",
        raw_json_path=json_dir / "ocr_raw.json",
        first_postprocess_path=json_dir / "first_postprocess.json",
        user_corrected_path=json_dir / "user_corrected.json",
        second_postprocess_path=json_dir / "second_postprocess.json",
        final_for_db_path=json_dir / "final_for_db.json",
        metadata_path=logs_dir / "metadata.json",
        run_log_path=logs_dir / "run.log",
    )


def get_run_paths(base_dir: Path, run_id: str) -> RunPaths:
    root_dir = base_dir / run_id
    if not root_dir.exists():
        raise FileNotFoundError(f"OCR run not found: {run_id}")

    images_dir = root_dir / "images"
    candidates = sorted(images_dir.glob("original.*"))
    original_name = candidates[0].name if candidates else "original.png"
    return build_run_paths(base_dir, run_id, original_name)


def save_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2, default=_json_default),
        encoding="utf-8",
    )


def load_json(path: Path, default: Any = None) -> Any:
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def save_image(path: Path, image: Image.Image) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)


def copy_file(source: Path, destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, destination)


def append_run_log(run_paths: RunPaths, message: str) -> None:
    timestamp = datetime.now().isoformat(timespec="seconds")
    run_paths.run_log_path.parent.mkdir(parents=True, exist_ok=True)
    with run_paths.run_log_path.open("a", encoding="utf-8") as file:
        file.write(f"[{timestamp}] {message}\n")
