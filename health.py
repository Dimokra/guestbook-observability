import psycopg
import structlog
from fastapi import APIRouter
from fastapi.responses import JSONResponse
from db import connect

router = APIRouter()
logger = structlog.get_logger("health")

READY_TIMEOUT_S = 2

@router.get("/health")
async def health() -> dict:
  return {"status": "ok"}

@router.get("/ready")
def ready():
  try:
    with connect(connect_timeout=READY_TIMEOUT_S) as conn:
      conn.execute("SELECT 1").fetchone()
  except psycopg.Error as exc:
    logger.warning("readiness.failed", check="database", error=type(exc).__name__)
    return JSONResponse(
      status_code=503,
      content={"status": "unavailable", "checks": {"database": "down"}}
    )
  return {"status": "ready", "checks": {"database": "ok"}}