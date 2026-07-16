"""
Top-level API router.

Aggregates versioned routers (v1, v2, ...) into a single router that gets
mounted onto the FastAPI application in `app.main`.
"""

from fastapi import APIRouter

from app.api.v1.health import router as health_router

api_router = APIRouter()
api_router.include_router(health_router)
