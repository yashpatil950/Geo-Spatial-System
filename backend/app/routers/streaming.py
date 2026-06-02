"""Streaming router — WebSocket fan-out + SSE + internal ingest hook.

Two main client surfaces:
  * GET  /api/streaming/sse        → Server-Sent Events for low-friction clients.
  * WS   /api/streaming/ws         → WebSocket channel for the dashboard.

One internal surface:
  * POST /api/streaming/ingest     → Called by the Kafka consumer to push
                                     enriched events into the in-process bus.
"""
from __future__ import annotations

import asyncio
import json
from typing import Any

from fastapi import APIRouter, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from ..streaming.ws_manager import ws_manager

router = APIRouter(prefix="/api/streaming", tags=["streaming"])


class IngestPayload(BaseModel):
    id: int | None = None
    source_id: str | None = None
    severity: int
    start_time: str
    lat: float
    lon: float
    city: str | None = None
    state: str | None = None
    weather_condition: str | None = None
    risk_score: float | None = None
    risk_band: str | None = None
    h3_r7: str


@router.post("/ingest")
async def ingest(payload: IngestPayload) -> dict[str, Any]:
    await ws_manager.broadcast(payload.model_dump())
    return {"ok": True, "subscribers": ws_manager.size()}


@router.websocket("/ws")
async def ws_endpoint(websocket: WebSocket) -> None:
    await ws_manager.connect(websocket)
    try:
        while True:
            # We don't expect inbound messages, but keep the receive loop alive
            # so client disconnects propagate immediately.
            await websocket.receive_text()
    except WebSocketDisconnect:
        pass
    finally:
        await ws_manager.disconnect(websocket)


@router.get("/sse")
async def sse(request: Request) -> StreamingResponse:
    queue: asyncio.Queue[dict[str, Any]] = asyncio.Queue(maxsize=200)

    async def listener(event: dict[str, Any]) -> None:
        try:
            queue.put_nowait(event)
        except asyncio.QueueFull:
            pass

    # Hydrate from recent buffer, then attach a one-shot listener via broadcast.
    for ev in list(ws_manager.recent):
        await listener(ev)

    # The simplest way to plug into broadcast without modifying ws_manager is
    # to poll the recent deque. We use a small sentinel id to skip duplicates.
    seen_ids: set[Any] = set()

    async def gen():
        # initial hydrate
        for ev in list(ws_manager.recent):
            sid = ev.get("source_id") or ev.get("id")
            if sid in seen_ids:
                continue
            seen_ids.add(sid)
            yield f"data: {json.dumps(ev)}\n\n"

        # tail
        while True:
            if await request.is_disconnected():
                break
            await asyncio.sleep(0.5)
            for ev in list(ws_manager.recent):
                sid = ev.get("source_id") or ev.get("id")
                if sid in seen_ids:
                    continue
                seen_ids.add(sid)
                yield f"data: {json.dumps(ev)}\n\n"

    return StreamingResponse(gen(), media_type="text/event-stream")
