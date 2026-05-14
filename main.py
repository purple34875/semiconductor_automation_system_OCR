from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from api.ocr_routes import router as ocr_router
from config.settings import get_settings


settings = get_settings()

app = FastAPI(
    title="PaddleOCR Process Log Saver",
    version="0.1.0",
    description="OCR review and DB save workflow for handwritten semiconductor process tables.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"] if settings.debug_mode else [],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static", StaticFiles(directory=str(settings.static_dir)), name="static")
app.mount("/uploads", StaticFiles(directory=str(settings.upload_dir)), name="uploads")
app.mount("/logs", StaticFiles(directory=str(settings.logs_root_dir)), name="logs")

app.include_router(ocr_router)


@app.get("/", include_in_schema=False)
async def index() -> FileResponse:
    return FileResponse(settings.static_dir / "upload.html")


@app.get("/health", tags=["system"])
async def health() -> dict[str, str]:
    return {"status": "ok", "env": settings.app_env}
