import asyncio

from fastapi import APIRouter, HTTPException, Query

router = APIRouter(prefix="/_chaos", tags=["chaos"])

@router.get("/error")
def chaos_error():
    raise HTTPException(status_code=500, detail="chaos: injected failure")


@router.get("/slow")
async def chaos_slow(ms: int = Query(default=300, ge=0, le=10_000)):
    await asyncio.sleep(ms / 1000)
    return {"slept_ms": ms}