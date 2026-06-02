"""In-process pub-sub for WebSocket / SSE fan-out.

Connections register themselves with the manager; the FastAPI streaming router
calls `broadcast(...)` whenever the consumer hands off an enriched event. We
keep a small ring buffer of recent events so newly-connected clients can
hydrate the live feed without waiting for the next event.
"""
from __future__ import annotations

import asyncio
from collections import deque
from typing import Any

from fastapi import WebSocket


class WSManager:
    def __init__(self, history: int = 100) -> None:
        self._connections: set[WebSocket] = set()
        self._lock = asyncio.Lock()
        self.recent: deque[dict[str, Any]] = deque(maxlen=history)

    def size(self) -> int:
        return len(self._connections)

    async def connect(self, ws: WebSocket) -> None:
        await ws.accept()
        async with self._lock:
            self._connections.add(ws)
        # Hydrate connection with recent buffer.
        for ev in list(self.recent):
            try:
                await ws.send_json({"type": "event", "payload": ev})
            except Exception:
                break

    async def disconnect(self, ws: WebSocket) -> None:
        async with self._lock:
            self._connections.discard(ws)

    async def broadcast(self, event: dict[str, Any]) -> None:
        self.recent.append(event)
        async with self._lock:
            dead: list[WebSocket] = []
            for ws in self._connections:
                try:
                    await ws.send_json({"type": "event", "payload": event})
                except Exception:
                    dead.append(ws)
            for ws in dead:
                self._connections.discard(ws)

    async def broadcast_metric(self, metric: dict[str, Any]) -> None:
        async with self._lock:
            dead = []
            for ws in self._connections:
                try:
                    await ws.send_json({"type": "metric", "payload": metric})
                except Exception:
                    dead.append(ws)
            for ws in dead:
                self._connections.discard(ws)


ws_manager = WSManager()
