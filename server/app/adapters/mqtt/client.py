"""
PrinterClient: encapsula UNA impresora sobre aiomqtt (async nativo).

Esto reemplaza al mqtt_client global + estado_impresora global + el puente
frágil asyncio.run_coroutine_threadsafe() de paho. Ahora cada impresora es una
task de asyncio limpia: exactamente el modelo mental del worker Docker futuro.
El día que migres, esta clase casi entera se muda al contenedor sin tocar lógica.
"""
from __future__ import annotations

import asyncio
import json
import ssl
from typing import Awaitable, Callable

import aiomqtt

from ...domain.models import Printer, PrinterState
from . import parser

# callback: recibe (serial, state) cada vez que cambia algo
OnUpdate = Callable[[str, PrinterState], Awaitable[None]]


def _bambu_tls_context() -> ssl.SSLContext:
    """
    La Bambu en Modo LAN usa TLS con certificado autofirmado.
    Igual que en el main.py original: sin verificación de hostname ni de cert.
    """
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    return ctx


class PrinterClient:
    def __init__(
        self,
        printer: Printer,
        on_update: OnUpdate,
        reconnect_delay: float = 5.0,
        mqtt_port: int = 8883,
    ):
        self.printer = printer
        self.state = PrinterState()            # estado propio, ya no global
        self._on_update = on_update
        self._reconnect_delay = reconnect_delay
        self._mqtt_port = mqtt_port

        self._task: asyncio.Task | None = None
        self._client: aiomqtt.Client | None = None
        self._connected = asyncio.Event()
        self._stopping = False

    # ---- ciclo de vida --------------------------------------------------

    async def start(self) -> None:
        """Lanza la task de escucha en background (no bloquea)."""
        self._stopping = False
        self._task = asyncio.create_task(
            self._run_forever(), name=f"mqtt-{self.printer.serial}"
        )

    async def stop(self) -> None:
        self._stopping = True
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        self._connected.clear()
        self.state.online = False

    async def _run_forever(self) -> None:
        """Loop de conexión con reconexión automática."""
        while not self._stopping:
            try:
                async with aiomqtt.Client(
                    hostname=self.printer.ip,
                    port=self._mqtt_port,
                    username="bblp",
                    password=self.printer.access_code,
                    tls_context=_bambu_tls_context(),
                    identifier=f"backend-{self.printer.serial}",
                    keepalive=60,
                ) as client:
                    self._client = client
                    self._connected.set()
                    self.state.online = True
                    await self._notify()

                    await client.subscribe(self.printer.report_topic)
                    async for message in client.messages:
                        changed = parser.apply_report(self.state, message.payload)
                        if changed:
                            await self._notify()

            except aiomqtt.MqttError:
                # caída de red de ESTA impresora: no afecta a las otras 49
                self._connected.clear()
                self.state.online = False
                await self._notify()
                if self._stopping:
                    break
                await asyncio.sleep(self._reconnect_delay)
            except asyncio.CancelledError:
                break
            finally:
                self._client = None

    # ---- salida (publicar comandos) -------------------------------------

    async def send_command(self, payload: dict, timeout: float = 10.0) -> None:
        """
        Publica un comando JSON en device/{serial}/request.
        Espera a estar conectado antes de publicar.
        """
        try:
            await asyncio.wait_for(self._connected.wait(), timeout=timeout)
        except asyncio.TimeoutError as e:
            raise ConnectionError(
                f"Impresora {self.printer.serial} no conectada; no se pudo enviar el comando."
            ) from e

        assert self._client is not None
        await self._client.publish(
            self.printer.request_topic, payload=json.dumps(payload)
        )

    @property
    def online(self) -> bool:
        return self._connected.is_set()
