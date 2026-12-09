from fastapi import APIRouter, Response
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest

HTTP_REQUESTS_TOTAL = Counter(
  "http_requests_total",
  "Total HTTP requests",
  ["method", "route", "status_class"]
)

HTTP_REQUEST_DURATION = Histogram(
  "http_request_duration_seconds",
  "HTTP request latency in seconds",
  ["method", "route"],
  buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0)
)

router = APIRouter()

@router.get("/metrics", include_in_schema=False)
def metrics() -> Response:
  return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)