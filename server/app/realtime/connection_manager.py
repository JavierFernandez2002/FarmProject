"""
Gestión de WebSockets con CANAL POR IMPRESORA.

Reemplaza al 'clientes_conectados = set()' global y a notificar_clientes().
Diferencia clave: un navegador suscripto a la impresora 12 NO recibe el tráfico
de las otras 49. Con 50 impresoras eso es la diferencia entre un frontend usable
y uno saturado.
"""
from __future__ import annotations

import asyncio
import json

from fastapi import WebSocket


class ConnectionManager:
    def __init__(self):
        # serial -> conjunto de websockets mirando esa impresora
        self._channels: dict[str, set[WebSocket]] = {}
        self._lock = asyncio.Lock()

    async def connect(self, serial: str, websocket: WebSocket) -> None:
        await websocket.accept()
        async with self._lock:
            self._channels.setdefault(serial, set()).add(websocket)

    async def disconnect(self, serial: str, websocket: WebSocket) -> None:
        async with self._lock:
            channel = self._channels.get(serial)
            if channel:
                channel.discard(websocket)
                if not channel:
                    self._channels.pop(serial, None)

    async def broadcast(self, serial: str, message: dict) -> None:
        """Envía 'message' solo a los clientes suscriptos a ESE serial."""
        async with self._lock:
            targets = list(self._channels.get(serial, set()))

        if not targets:
            return

        payload = json.dumps(message)
        dead: list[WebSocket] = []
        for ws in targets:
            try:
                await ws.send_text(payload)
            except Exception:
                dead.append(ws)

        if dead:
            async with self._lock:
                channel = self._channels.get(serial)
                if channel:
                    for ws in dead:
                        channel.discard(ws)
