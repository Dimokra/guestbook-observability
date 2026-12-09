import logging
import re
import sys
import structlog

SENSITIVE_KEY_FRAGMENTS = (
  "password", "passwd", "token", "secret",
  "authorization", "cookie", "api_key", "database_url"
)

URL_CREDENTIALS = re.compile(r"(://[^:/\s]+:)[^@\s]+@")

def _redact(logger, method_name, event_dict):
  for key in list(event_dict):
    if any(fragment in key.lower() for fragment in SENSITIVE_KEY_FRAGMENTS):
      del event_dict[key]
      continue
    value = event_dict[key]
    if isinstance(value, str):
      event_dict[key] = URL_CREDENTIALS.sub(r"\1***@", value)
  return event_dict

def configure_logging(level: str = "INFO") -> None:
  shared = [
    structlog.contextvars.merge_contextvars,
    structlog.stdlib.add_log_level,
    structlog.stdlib.add_logger_name,
    structlog.processors.TimeStamper(fmt="iso", utc=True, key="ts"),
    structlog.processors.format_exc_info,
    _redact
  ]
  structlog.configure(
    processors=[*shared, structlog.stdlib.ProcessorFormatter.wrap_for_formatter],
    logger_factory=structlog.stdlib.LoggerFactory(),
    wrapper_class=structlog.stdlib.BoundLogger,
    cache_logger_on_first_use=True
  )
  formatter = structlog.stdlib.ProcessorFormatter(
    processors=structlog.processors.JSONRenderer(ensure_ascii=False),
    foreign_pre_chain=shared
  )
  handler = logging.StreamHandler(sys.stdout)
  handler.setFormatter(formatter)
  root = logging.getLogger()
  root.handlers[:] = [handler]
  root.setLevel(level.upper())

  for name in ("uvicorn", "uvicorn.error"):
    lg = logging.getLogger(name)
    lg.handlers.clear()
    lg.propagate = True
  logging.getLogger("uvicorn.access").disabled = True