"""
(FUTURO) Adapter de series temporales: InfluxDB / TimescaleDB.
Registra fluctuaciones de temperatura y progreso para la trazabilidad analítica.

Se deja como puerto (interfaz) para que services no dependa de una DB concreta.
"""
from __future__ import annotations

from ...domain.models import PrinterState


class TimeseriesRepository:
    async def record(self, serial: str, state: PrinterState) -> None:
        # TODO: escribir un punto en Influx/Timescale.
        # Se llama desde TelemetryService en cada update (con muestreo/downsampling).
        raise NotImplementedError


class NullTimeseriesRepository(TimeseriesRepository):
    """Implementación no-op para el MVP: no persiste nada todavía."""

    async def record(self, serial: str, state: PrinterState) -> None:
        return None
