import time
import uuid
import structlog
from starlette.datastructures import MutableHeaders
from metrics import HTTP_REQUEST_DURATION, HTTP_REQUESTS_TOTAL

_ENDPOINT_TO_PATH: dict = {}

KNOWN_METHODS = {"GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS"}
log = structlog.get_logger()

def _request_id(scope) -> str:
  raw = dict(scope["headers"]).get(b"x-request-id", b"")
  try:
    rid = raw.decode("ascii")
  except UnicodeDecodeError:
    rid = ""
  return rid if 0 < len(rid) <= 64 and rid.isidentifier() else str(uuid.uuid4())
def _iter_routes(routes):
    for r in routes:
        if hasattr(r, "endpoint") and hasattr(r, "path"):
            yield r
            continue
        attrs = getattr(r, "__dict__", None)
        if not attrs:
            continue
        for value in attrs.values():
            if isinstance(value, (list, tuple)):
                yield from _iter_routes(value)
            elif hasattr(value, "routes"):
                yield from _iter_routes(value.routes)


def _route_template(scope) -> str:
    endpoint = scope.get("endpoint")
    if endpoint is None:
        return "unmatched"
    if not _ENDPOINT_TO_PATH:
        for r in _iter_routes(scope["app"].routes):
            _ENDPOINT_TO_PATH.setdefault(r.endpoint, r.path)
    return _ENDPOINT_TO_PATH.get(endpoint, "unmatched")

class ObservabilityMiddleware:
  def __init__(self, app):
    self.app = app

  async def __call__(self, scope, receive, send):
    if scope["type"] != "http":
      return await self.app(scope, receive, send)

    rid = _request_id(scope)
    structlog.contextvars.bind_contextvars(request_id=rid)
    start = time.perf_counter()
    status = 500

    async def send_wrapper(message):
      nonlocal status
      if message["type"] == "http.response.start":
        status = message["status"]
        message.setdefault("headers", [])
        MutableHeaders(scope=message)["x-request-id"] = rid
      await send(message)

    try: 
      await self.app(scope, receive, send_wrapper)
    finally:
      duration = time.perf_counter() - start
      route = _route_template(scope)
      method = scope["method"] if scope["method"] in KNOWN_METHODS else "OTHER"
      if scope["path"] != "/metrics":
        HTTP_REQUESTS_TOTAL.labels(method, route, f"{status // 100}xx").inc()
        HTTP_REQUEST_DURATION.labels(method, route).observe(duration)

      level = "error" if status >= 500 else "warning" if status >= 400 else "info"
      client = scope.get("client")
      ua = dict(scope["headers"]).get(b"user-agent", b"").decode("latin-1")
      getattr(log, level) (
        "request.completed",
        route=route,
        status=status,
        duration_ms=round(duration * 1000, 1),
        client_ip=client[0] if client else None,
        user_agent=ua
      )
      structlog.contextvars.clear_contextvars()