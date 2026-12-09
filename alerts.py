import structlog
from fastapi import APIRouter
from pydantic import BaseModel, Field

router = APIRouter()
logger = structlog.get_logger("alerts")

class AlertItem(BaseModel):
  status: str
  labels: dict[str, str] = Field(default_factory=dict)
  annotations: dict[str, str] = Field(default_factory=dict)
  tartsAt: str | None = None
  fingerprint: str | None = None

class AlertmanagerWebhook(BaseModel):
    status: str
    receiver: str | None = None
    alerts: list[AlertItem] = Field(default_factory=list)

@router.post("/alerts")
def receive_alerts(payload: AlertmanagerWebhook) -> dict:
    for alert in payload.alerts:
        log = logger.warning if alert.status == "firing" else logger.info
        log(
            "alert_received",
            alert_status=alert.status,
            alertname=alert.labels.get("alertname"),
            severity=alert.labels.get("severity"),
            summary=alert.annotations.get("summary"),
            description=alert.annotations.get("description"),
            fingerprint=alert.fingerprint,
            receiver=payload.receiver,
        )
    return {"received": len(payload.alerts)}