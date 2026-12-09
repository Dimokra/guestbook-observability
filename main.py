import asyncio
from contextlib import asynccontextmanager

import structlog
from fastapi import FastAPI
from pydantic import BaseModel

import alerts
import chaos
import health
import metrics
from config import settings
from db import connect, ensure_schema
from logging_config import configure_logging
from middleware import ObservabilityMiddleware

configure_logging(settings.log_level)
logger = structlog.get_logger("app")


@asynccontextmanager
async def lifespan(app: FastAPI):
    await asyncio.to_thread(ensure_schema)
    logger.info("app.started", app_env=settings.app_env, chaos_enabled=settings.chaos_enabled)
    yield
    logger.info("app.stopping")


app = FastAPI(lifespan=lifespan)
app.add_middleware(ObservabilityMiddleware)

app.include_router(health.router) 
app.include_router(metrics.router)
app.include_router(alerts.router) 
if settings.chaos_enabled:
    app.include_router(chaos.router) 


class Message(BaseModel):
    author: str
    text: str


@app.get("/")
def index():
    return {"message": settings.greeting}


@app.get("/messages")
def list_messages():
    with connect() as conn:
        rows = conn.execute(
            "SELECT author, text FROM messages ORDER BY id DESC"
        ).fetchall()
    return [{"author": author, "text": text} for author, text in rows]


@app.post("/messages")
def add_message(message: Message):
    with connect() as conn:
        conn.execute(
            "INSERT INTO messages (author, text) VALUES (%s, %s)",
            (message.author, message.text),
        )
    return {"ok": True}