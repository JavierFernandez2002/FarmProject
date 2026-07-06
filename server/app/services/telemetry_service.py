"""
TelemetryService: caso de uso 'recibir un update y repartirlo'.

Es el callback que los PrinterClient invocan cuando cambia el estado. Su trabajo:
  1) empujar el estado público al canal WebSocket de esa impresora
  2) (futuro) registrar el punto en la base de series temporales

No toca protocolos: recibe (serial, PrinterState) ya digeridos por el adapter.
"""
from __future__ import annotations

from ..adapters.persistence.timeseries import (
    NullTimeseriesRepository,
    TimeseriesRepository,
)
from ..domain.models import PrinterState
from ..realtime.connection_manager import ConnectionManager


class TelemetryService:
    def __init__(
        self,
        connections: ConnectionManager,
        timeseries: TimeseriesRepository | None = None,
    ):
        self._connections = connections
        self._timeseries = timeseries or NullTimeseriesRepository()

    async def on_update(self, serial: str, state: PrinterState) -> None:
        # 1) tiempo real hacia el frontend (solo el canal de esta impresora)
        await self._connections.broadcast(serial, state.to_public_dict(serial))

        # 2) trazabilidad a largo plazo (no-op en el MVP)
        await self._timeseries.record(serial, state)
