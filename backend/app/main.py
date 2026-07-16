"""
FastAPI application entrypoint.

This wires together configuration and routers only. No business logic,
CRUD, or authentication lives here.
"""

from fastapi import FastAPI

from app.api.router import api_router
from app.core.config import settings


def create_app() -> FastAPI:
    """Application factory."""
    app = FastAPI(
        title=settings.APP_NAME,
        debug=settings.APP_DEBUG,
    )

    app.include_router(api_router, prefix=settings.API_V1_PREFIX)

    # Root-level health endpoint (in addition to the versioned one) so
    # infra checks (`GET /health`) work without knowing the API prefix.
    app.include_router(api_router, prefix="")

    return app


app = create_app()
