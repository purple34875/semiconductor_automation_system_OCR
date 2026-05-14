from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path


SCRIPT_DIR = Path(__file__).resolve().parent
DEFAULT_CACHE_HOME = SCRIPT_DIR / "models" / "paddle_pdx_cache"
DEFAULT_MODEL_SOURCE = "BOS"
DEFAULT_DET_MODEL = "PP-OCRv5_server_det"
DEFAULT_REC_MODEL = "korean_PP-OCRv5_mobile_rec"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Download and pin the PaddleOCR models used by the Korean OCR "
            "notebook into a project-local directory."
        )
    )
    parser.add_argument(
        "--cache-dir",
        type=Path,
        default=DEFAULT_CACHE_HOME,
        help=(
            "Base directory where PaddleOCR/PaddleX should store official "
            "models. Default: %(default)s"
        ),
    )
    parser.add_argument(
        "--model-source",
        default=DEFAULT_MODEL_SOURCE,
        choices=("BOS", "HuggingFace", "ModelScope", "AIStudio"),
        help="Official model host to use during the one-time download.",
    )
    parser.add_argument(
        "--det-model",
        default=DEFAULT_DET_MODEL,
        help="Text detection model name to download.",
    )
    parser.add_argument(
        "--rec-model",
        default=DEFAULT_REC_MODEL,
        help="Text recognition model name to download.",
    )
    parser.add_argument(
        "--device",
        default="cpu",
        help="Inference device used only during initialization. Default: cpu",
    )
    parser.add_argument(
        "--skip-host-check",
        action="store_true",
        help="Set DISABLE_MODEL_SOURCE_CHECK=True before importing PaddleOCR.",
    )
    return parser.parse_args()


def configure_environment(cache_dir: Path, model_source: str, skip_host_check: bool) -> Path:
    cache_dir = cache_dir.resolve()
    cache_dir.mkdir(parents=True, exist_ok=True)

    os.environ["PADDLE_PDX_CACHE_HOME"] = str(cache_dir)
    os.environ["PADDLE_PDX_MODEL_SOURCE"] = model_source
    if skip_host_check:
        os.environ["DISABLE_MODEL_SOURCE_CHECK"] = "True"

    return cache_dir


def ensure_dependencies() -> None:
    try:
        import paddle  # noqa: F401
        import paddleocr  # noqa: F401
    except ImportError as exc:
        raise SystemExit(
            "Missing dependency. Install PaddlePaddle and PaddleOCR first.\n"
            "Example:\n"
            "  pip install paddlepaddle==3.2.2 paddleocr==3.3.2"
        ) from exc


def download_models(det_model: str, rec_model: str, device: str):
    from paddleocr import PaddleOCR

    ocr = PaddleOCR(
        lang="korean",
        ocr_version="PP-OCRv5",
        text_detection_model_name=det_model,
        text_recognition_model_name=rec_model,
        use_doc_orientation_classify=False,
        use_doc_unwarping=False,
        use_textline_orientation=False,
        device=device,
    )
    return ocr


def build_manifest(cache_dir: Path, det_model: str, rec_model: str) -> dict:
    official_models_dir = cache_dir / "official_models"
    manifest = {
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "cache_home": str(cache_dir),
        "official_models_dir": str(official_models_dir),
        "models": {
            "text_detection": {
                "name": det_model,
                "path": str(official_models_dir / det_model),
            },
            "text_recognition": {
                "name": rec_model,
                "path": str(official_models_dir / rec_model),
            },
        },
    }
    return manifest


def validate_model_dirs(manifest: dict) -> None:
    missing_paths = []
    for model_info in manifest["models"].values():
        model_path = Path(model_info["path"])
        if not model_path.exists():
            missing_paths.append(str(model_path))

    if missing_paths:
        joined = "\n".join(f"  - {path}" for path in missing_paths)
        raise SystemExit(
            "Model download finished, but one or more expected directories "
            f"were not found:\n{joined}"
        )


def save_manifest(script_dir: Path, manifest: dict) -> Path:
    manifest_path = script_dir / "local_model_manifest.json"
    manifest_path.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return manifest_path


def main() -> int:
    args = parse_args()

    cache_dir = configure_environment(
        cache_dir=args.cache_dir,
        model_source=args.model_source,
        skip_host_check=args.skip_host_check,
    )

    ensure_dependencies()
    download_models(
        det_model=args.det_model,
        rec_model=args.rec_model,
        device=args.device,
    )

    manifest = build_manifest(
        cache_dir=cache_dir,
        det_model=args.det_model,
        rec_model=args.rec_model,
    )
    validate_model_dirs(manifest)
    manifest_path = save_manifest(SCRIPT_DIR, manifest)

    print("PaddleOCR model download complete.")
    print(f"Cache home           : {cache_dir}")
    print(f"Detection model dir  : {manifest['models']['text_detection']['path']}")
    print(f"Recognition model dir: {manifest['models']['text_recognition']['path']}")
    print(f"Manifest             : {manifest_path}")
    print("")
    print("Use these paths later in your OCR system, for example:")
    print("from paddleocr import PaddleOCR")
    print("ocr = PaddleOCR(")
    print("    lang='korean',")
    print(
        f"    text_detection_model_dir=r\"{manifest['models']['text_detection']['path']}\","
    )
    print(
        f"    text_recognition_model_dir=r\"{manifest['models']['text_recognition']['path']}\","
    )
    print("    use_doc_orientation_classify=False,")
    print("    use_doc_unwarping=False,")
    print("    use_textline_orientation=False,")
    print(")")
    return 0


if __name__ == "__main__":
    sys.exit(main())
