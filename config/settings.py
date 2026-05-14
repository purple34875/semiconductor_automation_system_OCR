from __future__ import annotations

import json
import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any
from urllib.parse import quote_plus


ROOT_DIR = Path(__file__).resolve().parents[1]
DEFAULT_ENV_PATH = ROOT_DIR / ".env"
DEFAULT_MODEL_MANIFEST_PATH = ROOT_DIR / "PaddleOCR" / "local_model_manifest.json"


def _parse_bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _parse_int(value: str | None, default: int) -> int:
    if value is None or not value.strip():
        return default
    return int(value.strip())


def _load_env_file(path: Path) -> dict[str, str]:
    data: dict[str, str] = {}
    if not path.exists():
        return data

    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        data[key.strip()] = value.strip()

    return data


def _resolve_path(root_dir: Path, value: str | None) -> Path | None:
    if value is None or not value.strip():
        return None
    path = Path(value)
    if not path.is_absolute():
        path = root_dir / path
    return path.resolve()


def _load_model_manifest(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}


@dataclass(slots=True)
class Settings:
    root_dir: Path
    app_env: str
    debug_mode: bool
    app_host: str
    app_port: int
    upload_dir: Path
    ocr_log_dir: Path
    logs_root_dir: Path
    static_dir: Path
    db_driver: str
    db_host: str
    db_port: int
    db_name: str
    db_user: str
    db_password: str
    db_timezone: str
    db_charset: str
    db_url: str
    ocr_engine: str
    ocr_use_gpu: bool
    ocr_device: str
    ocr_model_source: str
    ocr_skip_host_check: bool
    ocr_manifest_path: Path
    text_detection_model_name: str | None
    text_detection_model_dir: Path | None
    text_recognition_model_name: str | None
    text_recognition_model_dir: Path | None

    @classmethod
    def load(cls, env_path: Path = DEFAULT_ENV_PATH) -> "Settings":
        env_data = _load_env_file(env_path)
        env_data.update({k: v for k, v in os.environ.items() if k in env_data or k.startswith("OCR_") or k.startswith("DB_") or k.startswith("APP_")})

        manifest_path = _resolve_path(ROOT_DIR, env_data.get("OCR_MODEL_MANIFEST_PATH")) or DEFAULT_MODEL_MANIFEST_PATH
        manifest = _load_model_manifest(manifest_path)

        det_model_info = manifest.get("models", {}).get("text_detection", {})
        rec_model_info = manifest.get("models", {}).get("text_recognition", {})

        db_driver = env_data.get("DB_DRIVER", "mysql+pymysql")
        db_host = env_data.get("DB_HOST", "localhost")
        db_port = _parse_int(env_data.get("DB_PORT"), 3306)
        db_name = env_data.get("DB_NAME", "project_DB")
        db_user = env_data.get("DB_USER", "root")
        db_password = env_data.get("DB_PASSWORD", "")
        db_charset = env_data.get("DB_CHARSET", "utf8mb4")
        db_timezone = env_data.get("DB_TIMEZONE", "Asia/Seoul")

        db_url = env_data.get("DB_URL")
        if not db_url:
            quoted_password = quote_plus(db_password)
            db_url = (
                f"{db_driver}://{db_user}:{quoted_password}@{db_host}:{db_port}/"
                f"{db_name}?charset={db_charset}"
            )

        upload_dir = _resolve_path(ROOT_DIR, env_data.get("UPLOAD_DIR", "uploads")) or (ROOT_DIR / "uploads")
        ocr_log_dir = _resolve_path(ROOT_DIR, env_data.get("OCR_LOG_DIR", "logs/ocr_runs")) or (ROOT_DIR / "logs" / "ocr_runs")
        logs_root_dir = ocr_log_dir.parent
        static_dir = ROOT_DIR / "static"

        settings = cls(
            root_dir=ROOT_DIR,
            app_env=env_data.get("APP_ENV", "development"),
            debug_mode=_parse_bool(env_data.get("DEBUG_MODE"), True),
            app_host=env_data.get("APP_HOST", "127.0.0.1"),
            app_port=_parse_int(env_data.get("APP_PORT"), 8000),
            upload_dir=upload_dir,
            ocr_log_dir=ocr_log_dir,
            logs_root_dir=logs_root_dir,
            static_dir=static_dir,
            db_driver=db_driver,
            db_host=db_host,
            db_port=db_port,
            db_name=db_name,
            db_user=db_user,
            db_password=db_password,
            db_timezone=db_timezone,
            db_charset=db_charset,
            db_url=db_url,
            ocr_engine=env_data.get("OCR_ENGINE", "PaddleOCR"),
            ocr_use_gpu=_parse_bool(env_data.get("OCR_USE_GPU"), False),
            ocr_device="gpu:0" if _parse_bool(env_data.get("OCR_USE_GPU"), False) else "cpu",
            ocr_model_source=env_data.get("OCR_MODEL_SOURCE", "BOS"),
            ocr_skip_host_check=_parse_bool(env_data.get("OCR_SKIP_HOST_CHECK"), True),
            ocr_manifest_path=manifest_path,
            text_detection_model_name=env_data.get("OCR_DET_MODEL_NAME") or det_model_info.get("name"),
            text_detection_model_dir=_resolve_path(ROOT_DIR, env_data.get("OCR_DET_MODEL_DIR"))
            or _resolve_path(ROOT_DIR, det_model_info.get("path")),
            text_recognition_model_name=env_data.get("OCR_REC_MODEL_NAME") or rec_model_info.get("name"),
            text_recognition_model_dir=_resolve_path(ROOT_DIR, env_data.get("OCR_REC_MODEL_DIR"))
            or _resolve_path(ROOT_DIR, rec_model_info.get("path")),
        )
        settings.ensure_directories()
        return settings

    def ensure_directories(self) -> None:
        for path in (self.upload_dir, self.ocr_log_dir, self.logs_root_dir, self.static_dir):
            path.mkdir(parents=True, exist_ok=True)

    def to_public_logs_url(self, path: Path) -> str:
        return f"/logs/{path.relative_to(self.logs_root_dir).as_posix()}"

    def to_public_uploads_url(self, path: Path) -> str:
        return f"/uploads/{path.relative_to(self.upload_dir).as_posix()}"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings.load()
