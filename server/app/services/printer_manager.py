"""
PrinterManager: el registry de todas las impresoras.

Hoy es un dict de PrinterClient corriendo como tasks de asyncio en un solo
proceso. Mañana, cada entrada de este dict se convierte en un worker Docker
aislado: esta clase es EXACTAMENTE la costura por donde se parte la arquitectura.
La interfaz (start_all / get / stop_all) no cambia cuando migres.
"""
from __future__ import annotations

import asyncio

from ..adapters.mqtt.client import OnUpdate, PrinterClient
from ..domain.models import Printer


class PrinterNotFound(KeyError):
    pass


class PrinterManager:
    def __init__(self, reconnect_delay: float = 5.0, mqtt_port: int = 8883):
        self._clients: dict[str, PrinterClient] = {}
        self._reconnect_delay = reconnect_delay
        self._mqtt_port = mqtt_port

    async def start_all(self, printers: list[Printer], on_update: OnUpdate) -> None:
        for printer in printers:
            client = PrinterClient(
                printer=printer,
                on_update=on_update,
                reconnect_delay=self._reconnect_delay,
                mqtt_port=self._mqtt_port,
            )
            self._clients[printer.serial] = client
        # arrancar todas en paralelo
        await asyncio.gather(*(c.start() for c in self._clients.values()))

    def get(self, serial: str) -> PrinterClient:
        try:
            return self._clients[serial]
        except KeyError as e:
            raise PrinterNotFound(f"No hay impresora registrada con serial {serial}") from e

    def all(self) -> list[PrinterClient]:
        return list(self._clients.values())

    def serials(self) -> list[str]:
        return list(self._clients.keys())

    async def stop_all(self) -> None:
        await asyncio.gather(
            *(c.stop() for c in self._clients.values()), return_exceptions=True
        )
        self._clients.clear()
