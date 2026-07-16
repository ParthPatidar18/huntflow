"""
Health check endpoint.

Used by load balancers, orchestrators (e.g. Docker/Kubernetes), and uptime
monitors to verify the service is running.
"""

from fastapi import APIRouter

router = APIRouter(tags=["Health"])


@router.get("/health", summary="Health check")
async def health_check() -> dict[str, str]:
    """Return a simple liveness signal."""
    return {"status": "ok"}
