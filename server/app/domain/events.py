"""
Eventos del dominio. Sirven para desacoplar 'quién produce' de 'quién consume'.
Hoy el TelemetryService los usa internamente; mañana los podés publicar a
RabbitMQ / Mosquitto central sin cambiar los productores.
"""
from __future__ import annotations

from dataclasses import dataclass

from .models import PrinterState


@dataclass(frozen=True)
class TelemetryUpdated:
    """Se emite cada vez que llega un payload que modifica el estado."""
    serial: str
    state: PrinterState


@dataclass(frozen=True)
class PrinterWentOffline:
    serial: str


@dataclass(frozen=True)
class PrinterWentOnline:
    serial: str
