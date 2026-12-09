import time
import psycopg
import structlog
from config import settings
logger = structlog.get_logger("db")

DEFAULT_CONNECT_TIMEOUT_S = 5

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS messages (
    id SERIAL PRIMARY KEY,
    author TEXT,
    text TEXT
)
"""

def connect(**kwargs) -> psycopg.Connection:
  kwargs.setdefault("connect_timeout", DEFAULT_CONNECT_TIMEOUT_S)
  return psycopg.connect(settings.database_url, **kwargs)

def ensure_schema(attempts: int = 10, delay_s: float = 2.0) -> None:
  for attempt in range(1, attempts + 1):
    try:
      with connect(connect_timeout=3) as conn:
        conn.execute(SCHEMA_SQL)
      return
    except psycopg.OperationalError:
      logger.warning("db.schema.retry", attempt=attempt, max_attempts=attempts)
      if attempt == attempts:
        raise
      time.sleep(delay_s)