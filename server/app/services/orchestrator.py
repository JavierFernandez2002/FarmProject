"""
Orchestrator: el módulo 'Orquestador de Trabajo' del README.

Coordina el flujo de dos etapas para imprimir de forma autónoma (sin Bambu Studio):
    1) subir el .gcode.3mf por FTPS  (adapter ftp)
    2) disparar la impresión por MQTT (adapter mqtt, comando project_file)

No conoce los protocolos: delega en los adapters y en el PrinterManager.
"""
from __future__ import annotations

from pathlib import Path

from ..adapters.ftp.uploader import FtpUploader
from ..adapters.mqtt.parser import build_project_file_command
from ..adapters.persistence.relational import JobRepository, NullJobRepository
from ..domain.models import PrintJob
from .printer_manager import PrinterManager


class Orchestrator:
    def __init__(
        self,
        manager: PrinterManager,
        ftp: FtpUploader,
        jobs: JobRepository | None = None,
    ):
        self._manager = manager
        self._ftp = ftp
        self._jobs = jobs or NullJobRepository()

    async def start_remote_print(self, serial: str, local_file: Path) -> PrintJob:
        client = self._manager.get(serial)          # valida que exista
        printer = client.printer
        job = PrintJob(serial=serial, file_name=local_file.name)

        # ---- etapa 1: subir por FTPS ----
        remote_name = await self._ftp.upload(printer, local_file)
        job.status = "UPLOADED"
        await self._jobs.save(job)

        # ---- etapa 2: disparar por MQTT ----
        command = build_project_file_command(remote_name)
        await client.send_command(command)
        job.status = "STARTED"
        await self._jobs.save(job)

        return job
