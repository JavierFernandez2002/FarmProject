"""
Inyección de dependencias.

Los objetos de larga vida (PrinterManager, ConnectionManager, Orchestrator) se
crean UNA vez en el lifespan y se guardan en app.state. Acá se exponen como
dependencias de FastAPI para que las rutas los reciban sin globals.
"""
from __future__ import annotations

from fastapi import Request

from ..realtime.connection_manager import ConnectionManager
from ..services.orchestrator import Orchestrator
from ..services.printer_manager import PrinterManager


def get_manager(request: Request) -> PrinterManager:
    return request.app.state.manager


def get_connections(request: Request) -> ConnectionManager:
    return request.app.state.connections


def get_orchestrator(request: Request) -> Orchestrator:
    return request.app.state.orchestrator
