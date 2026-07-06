"""
DTOs de entrada/salida de la API (Pydantic).
Separan el modelo interno (domain) de lo que viaja por HTTP: nunca exponen
access_code ni credenciales.
"""
from __future__ import annotations

from pydantic import BaseModel


class PrinterSummary(BaseModel):
    serial: str
    name: str
    online: bool


class PrinterStateOut(BaseModel):
    serial: str
    gcode_state: str
    mc_percent: int
    nozzle_temper: float
    bed_temper: float
    subtask_name: str
    online: bool
    updated_at: str


class CommandIn(BaseModel):
    """Comando MQTT crudo a reenviar a device/{serial}/request."""
    payload: dict


class StartPrintIn(BaseModel):
    """Pide subir un archivo ya presente en el server e iniciar impresión."""
    file_name: str


class JobOut(BaseModel):
    serial: str
    file_name: str
    status: str
