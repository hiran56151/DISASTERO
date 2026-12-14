"""DISASTERO FastAPI Application Entrypoint."""

from __future__ import annotations

import json
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware
from slowapi.util import get_remote_address
from starlette.middleware.base import BaseHTTPMiddleware

from app.api.v1.router_admin import router as admin_router
from app.api.v1.router_public import router as public_router
from app.core.config import get_settings
from app.core.database import Base, ensure_working_engine
from app.core import database as db_module
from app.core.security import redact_sensitive
from app.repositories.data_repository import seed_database_from_csv, sync_model_versions

logger = logging.getLogger("disastero")


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        # Enforce 6MB body cap
        cl = request.headers.get("content-length")
        if cl and int(cl) > 6 * 1024 * 1024:
            return JSONResponse(status_code=413, content={"detail": "Request payload too large."})

        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "geolocation=(self)"
        return response


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    settings.DATA_DIR.mkdir(parents=True, exist_ok=True)
    ensure_working_engine()
    Base.metadata.create_all(bind=db_module.engine)
    db = db_module.SessionLocal()
    try:
        if (settings.DATA_DIR / "locations.csv").exists():
            seed_database_from_csv(db)
        metrics_file = settings.ML_DIR / "evaluation" / "model_metrics.json"
        if metrics_file.exists():
            sync_model_versions(db, json.loads(metrics_file.read_text(encoding="utf-8")))
    finally:
        db.close()
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    limiter = Limiter(key_func=get_remote_address, default_limits=["180/minute"])

    app = FastAPI(
        title="DISASTERO API",
        version="1.0.0",
        description="Explainable historical disaster risk intelligence & preparedness planning platform.",
        lifespan=lifespan,
    )
    app.state.limiter = limiter
    app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

    app.add_middleware(SlowAPIMiddleware)
    app.add_middleware(SecurityHeadersMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_origin_regex=settings.CORS_ORIGIN_REGEX or None,
        allow_credentials=True,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type"],
    )

    @app.exception_handler(Exception)
    async def safe_exception_handler(request: Request, exc: Exception):
        logger.error("Unhandled API exception on %s: %s", request.url.path, redact_sensitive(str(exc)))
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"detail": "An internal processing error occurred."},
        )

    app.include_router(public_router, prefix=settings.API_V1_PREFIX)
    app.include_router(admin_router, prefix=settings.API_V1_PREFIX)

    @app.get("/", tags=["root"])
    def root_index() -> dict[str, str]:
        return {
            "service": f"{settings.APP_NAME} API",
            "status": "running",
            "docs": "/docs",
            "health": f"{settings.API_V1_PREFIX}/health",
            "locations": f"{settings.API_V1_PREFIX}/locations",
            "note": "This is the DISASTERO FastAPI backend. Deploy the frontend/ Next.js app for the web UI.",
        }

    return app


app = create_app()
