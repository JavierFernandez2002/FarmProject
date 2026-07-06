"""
Núcleo del dominio. NO importa FastAPI, aiomqtt, ftplib ni nada de infraestructura.
Son objetos puros: si mañana cambiás de framework o de broker, esto no se toca.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum


class GcodeState(str, Enum):
    """Estados posibles que reporta la Bambu en print.gcode_state."""
    UNKNOWN = "DESCONOCIDO"
    IDLE = "IDLE"
    PREPARE = "PREPARE"
    RUNNING = "RUNNING"
    PAUSE = "PAUSE"
    FINISH = "FINISH"
    FAILED = "FAILED"


@dataclass(frozen=True)
class Printer:
    """
    Identidad y credenciales de UNA impresora.
    Inmutable: la config no cambia en runtime. El estado vive en PrinterState.
    """
    serial: str
    ip: str
    access_code: str          # nunca se serializa hacia el frontend
    name: str = ""

    @property
    def report_topic(self) -> str:
        return f"device/{self.serial}/report"

    @property
    def request_topic(self) -> str:
        return f"device/{self.serial}/request"


@dataclass
class PrinterState:
    """
    El estado en vivo de una impresora. Reemplaza al dict global 'estado_impresora'.
    Ahora hay uno por serial, con dueño claro (el PrinterClient).
    """
    gcode_state: str = GcodeState.UNKNOWN.value
    mc_percent: int = 0
    nozzle_temper: float = 0.0
    bed_temper: float = 0.0
    subtask_name: str = "Esperando datos..."
    online: bool = False
    updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def to_public_dict(self, serial: str) -> dict:
        """Lo que ve el frontend. Ojo: NUNCA incluye access_code ni IP."""
        return {
            "serial": serial,
            "gcode_state": self.gcode_state,
            "mc_percent": self.mc_percent,
            "nozzle_temper": self.nozzle_temper,
            "bed_temper": self.bed_temper,
            "subtask_name": self.subtask_name,
            "online": self.online,
            "updated_at": self.updated_at.isoformat(),
        }


@dataclass
class PrintJob:
    """Un trabajo de impresión: qué archivo, en qué impresora, con qué estado."""
    serial: str
    file_name: str
    submitted_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    status: str = "PENDING"   # PENDING -> UPLOADED -> STARTED -> ...
