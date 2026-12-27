"""FastAPI application factory for Unfold."""

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .api.routes import create_router
from .api.evaluation_routes import create_evaluation_router
from .config import CORS_ORIGINS, DATABASE_PATH, EXPORT_DIR, INSPECTION_DIR, MAX_UPLOAD_BYTES, UPLOAD_DIR
from .database.database import Database


def create_app(
    database_path: str | Path = DATABASE_PATH,
    upload_dir: str | Path = UPLOAD_DIR,
    cors_origins: list[str] | None = None,
) -> FastAPI:
    database = Database(database_path)
    database.initialize()
    upload_path = Path(upload_dir)
    upload_path.mkdir(parents=True, exist_ok=True)
    EXPORT_DIR.mkdir(parents=True, exist_ok=True)
    INSPECTION_DIR.mkdir(parents=True, exist_ok=True)

    @asynccontextmanager
    async def lifespan(application: FastAPI):
        database.initialize()
        yield

    application = FastAPI(
        title="Unfold",
        version="1.0",
        description="Local intelligent document processing backend.",
        lifespan=lifespan,
    )
    application.state.database = database
    application.state.upload_dir = upload_path
    application.add_middleware(
        CORSMiddleware,
        allow_origins=cors_origins or CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Accept", "Authorization", "Content-Type", "X-Requested-With"],
    )
    application.include_router(
        create_router(database, upload_path, MAX_UPLOAD_BYTES, INSPECTION_DIR),
        prefix="/api/v1",
    )
    application.include_router(create_evaluation_router(), prefix="/api/v1")
    return application


app = create_app()
