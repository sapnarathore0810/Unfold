"""Local application settings."""

import os
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATABASE_PATH = Path(os.getenv("UNFOLD_DATABASE_PATH", PROJECT_ROOT / "data" / "unfold.db"))
UPLOAD_DIR = Path(os.getenv("UNFOLD_UPLOAD_DIR", PROJECT_ROOT / "data" / "uploads"))
EXPORT_DIR = Path(os.getenv("UNFOLD_EXPORT_DIR", PROJECT_ROOT / "data" / "exports"))
INSPECTION_DIR = Path(os.getenv("UNFOLD_INSPECTION_DIR", PROJECT_ROOT / "data" / "inspection"))
MAX_UPLOAD_BYTES = int(os.getenv("UNFOLD_MAX_UPLOAD_BYTES", 25 * 1024 * 1024))
CORS_ORIGINS = [
    origin.strip()
    for origin in os.getenv(
        "UNFOLD_CORS_ORIGINS",
        "http://127.0.0.1:5173,http://localhost:5173",
    ).split(",")
    if origin.strip()
]
