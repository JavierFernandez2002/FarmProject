"""
Endpoint WebSocket por impresora: /ws/{serial}

Reemplaza al /ws único del main.py original. Al conectar, manda el último estado
conocido de ESA impresora y después solo recibe sus updates (canal aislado).
"""
from __future__ import annotations

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from ..services.printer_manager import PrinterManager, PrinterNotFound
from ..realtime.connection_manager import ConnectionManager

router = APIRouter()


@router.websocket("/ws/{serial}")
async def websocket_endpoint(websocket: WebSocket, serial: str):
    app = websocket.app
    connections: ConnectionManager = app.state.connections
    manager: PrinterManager = app.state.manager

    await connections.connect(serial, websocket)
    try:
        # snapshot inmediato del último estado conocido
        try:
            client = manager.get(serial)
            await websocket.send_json(client.state.to_public_dict(serial))
        except PrinterNotFound:
            await websocket.send_json({"error": f"serial desconocido: {serial}"})

        # mantener viva la conexión (el push sale por el ConnectionManager)
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        await connections.disconnect(serial, websocket)
    except Exception:
        await connections.disconnect(serial, websocket)
