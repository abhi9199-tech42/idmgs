from fastapi import FastAPI
from fastapi.responses import PlainTextResponse

from app.api.routes import router as api_router
from app.core.config import settings

app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description="Intelligent Database Management & Governance System (IDMGS)",
)
app.include_router(api_router)


@app.get("/health", tags=["system"])
def health_check() -> dict[str, str]:
    """Return service health status."""
    return {"status": "ok", "service": settings.PROJECT_NAME, "version": settings.VERSION}


@app.get("/metrics", response_class=PlainTextResponse, tags=["observability"])
def prometheus_metrics() -> str:
    """Expose Prometheus-compatible service metrics."""
    return (
        "# HELP idmgs_up Service availability (1 = up)\n"
        "# TYPE idmgs_up gauge\n"
        "idmgs_up 1\n"
    )
