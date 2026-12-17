"""FastAPI application entrypoint for AgriSense AI."""

import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from app.api import (
    auth,
    dashboard,
    disease,
    farms,
    history_reports,
    soil,
    weather_rec,
    yield_api,
)
from app.core.config import get_settings
from app.core.rate_limit import limiter
from app.database.session import init_db

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("agrisense")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    settings = get_settings()
    settings.upload_path.mkdir(parents=True, exist_ok=True)
    init_db()
    logger.info("AgriSense AI database initialized.")
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="AgriSense AI API",
        description="Intelligent Smart Farming Automation & Trend Analysis REST API",
        version="1.0.0",
        lifespan=lifespan,
    )

    app.state.limiter = limiter
    app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type"],
    )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(_request: Request, exc: Exception):
        logger.exception("Unhandled server error: %s", exc)
        return JSONResponse(
            status_code=500,
            content={"detail": "An unexpected internal error occurred. Please try again."},
        )

    app.include_router(auth.router, prefix="/api")
    app.include_router(farms.router, prefix="/api")
    app.include_router(disease.router, prefix="/api")
    app.include_router(soil.router, prefix="/api")
    app.include_router(yield_api.router, prefix="/api")
    app.include_router(dashboard.router, prefix="/api")
    app.include_router(weather_rec.router, prefix="/api")
    app.include_router(history_reports.router, prefix="/api")

    settings.upload_path.mkdir(parents=True, exist_ok=True)
    app.mount("/uploads", StaticFiles(directory=str(settings.upload_path)), name="uploads")

    @app.get("/api/health", tags=["System"])
    def health_check():
        return {"status": "ok", "app": settings.APP_NAME}

    return app


app = create_app()
