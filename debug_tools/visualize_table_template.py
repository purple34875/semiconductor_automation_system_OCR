from __future__ import annotations

import argparse
import sys
from pathlib import Path

from PIL import Image

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEBUG_TOOLS_DIR = Path(__file__).resolve().parent
DEFAULT_INPUT_DIR = DEBUG_TOOLS_DIR / "input_images"
DEFAULT_OUTPUT_DIR = DEBUG_TOOLS_DIR / "output_images"
SUPPORTED_SUFFIXES = {".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff", ".webp"}

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from config import table_template
from core.visualizer import draw_table_template_grid_overlay


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Draw table template split lines from config/table_template.py onto an image."
        )
    )
    parser.add_argument(
        "--image",
        help=(
            "Source image path or filename. If omitted, every supported image in "
            "debug_tools/input_images is processed."
        ),
    )
    parser.add_argument(
        "--output",
        help=(
            "Output image path. If omitted, a file named '<stem>_template_grid.png' "
            "is saved in debug_tools/output_images. This option is only used when a "
            "single image is processed."
        ),
    )
    parser.add_argument(
        "--input-dir",
        default=str(DEFAULT_INPUT_DIR),
        help=f"Directory to scan for input images. Default: {DEFAULT_INPUT_DIR}",
    )
    parser.add_argument(
        "--output-dir",
        default=str(DEFAULT_OUTPUT_DIR),
        help=f"Directory to save generated images. Default: {DEFAULT_OUTPUT_DIR}",
    )
    return parser


def resolve_output_path(
    image_path: Path,
    output_arg: str | None,
    output_dir: Path,
) -> Path:
    if output_arg:
        return Path(output_arg).expanduser().resolve()
    return output_dir / f"{image_path.stem}_template_grid.png"


def resolve_input_images(
    image_arg: str | None,
    input_dir: Path,
) -> list[Path]:
    if image_arg:
        candidate = Path(image_arg).expanduser()
        if not candidate.is_absolute():
            candidate = input_dir / candidate
        candidate = candidate.resolve()
        if not candidate.exists():
            raise FileNotFoundError(f"Image not found: {candidate}")
        if candidate.is_dir():
            return sorted(
                path for path in candidate.iterdir() if path.suffix.lower() in SUPPORTED_SUFFIXES
            )
        return [candidate]

    if not input_dir.exists():
        return []

    return sorted(
        path for path in input_dir.iterdir() if path.suffix.lower() in SUPPORTED_SUFFIXES
    )


def process_image(image_path: Path, output_path: Path) -> None:
    image = Image.open(image_path)
    visualized = draw_table_template_grid_overlay(image)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    visualized.save(output_path)

    print(f"Saved template grid image to: {output_path}")
    print(f"Image size: {image.size[0]}x{image.size[1]}")


def main() -> int:
    table_template.validate_template()
    parser = build_parser()
    args = parser.parse_args()

    input_dir = Path(args.input_dir).expanduser().resolve()
    output_dir = Path(args.output_dir).expanduser().resolve()

    try:
        image_paths = resolve_input_images(args.image, input_dir)
    except FileNotFoundError as error:
        parser.error(str(error))

    if not image_paths:
        parser.error(
            f"No supported images found. Checked input directory: {input_dir}"
        )

    if args.output and len(image_paths) > 1:
        parser.error("--output can only be used when processing a single image.")

    for image_path in image_paths:
        output_path = resolve_output_path(image_path, args.output, output_dir)
        process_image(image_path, output_path)

    print(f"Processed {len(image_paths)} image(s).")
    print(f"X split ratios: {table_template.X_RATIOS}")
    print(f"Y split ratios: {table_template.Y_RATIOS}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
