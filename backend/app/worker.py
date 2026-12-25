import os

try:
    from celery import Celery
except ImportError:  # pragma: no cover - optional in offline test env
    Celery = None

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")

celery_app = Celery("idmgs_worker", broker=REDIS_URL, backend=REDIS_URL) if Celery else None


def run_scheduled_quality_checks(database_id: int) -> dict[str, object]:
    """Entrypoint for scheduled Layer 3 data quality routines."""
    return {"database_id": database_id, "status": "completed"}
