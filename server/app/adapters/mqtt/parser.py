"""
Traduce los payloads MQTT crudos de Bambu a cambios sobre PrinterState.

La Bambu manda 'mini-mensajes parciales': cada report trae SOLO los campos que
cambiaron. Por eso el merge es incremental (igual que hacías en on_message del
main.py original), nunca se reemplaza el estado entero.

Esta función es pura: recibe estado + payload y devuelve el estado mutado.
No sabe nada de red ni de asyncio -> trivial de testear.
"""
from __future__ import annotations

import json

from ...domain.models import PrinterState


def apply_report(state: PrinterState, raw_payload: bytes) -> bool:
    """
    Aplica un report crudo sobre 'state' in-place.
    Devuelve True si algún campo cambió (para no notificar de gusto).
    """
    try:
        payload = json.loads(raw_payload.decode("utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError):
        return False

    print_data = payload.get("print")
    if not isinstance(print_data, dict):
        return False

    changed = False

    if "gcode_state" in print_data:
        state.gcode_state = print_data["gcode_state"]
        changed = True
    if "mc_percent" in print_data:
        state.mc_percent = print_data["mc_percent"]
        changed = True
    if "nozzle_temper" in print_data:
        state.nozzle_temper = print_data["nozzle_temper"]
        changed = True
    if "bed_temper" in print_data:
        state.bed_temper = print_data["bed_temper"]
        changed = True

    # Nombre del trabajo: preferir subtask_name; si viene vacío, caer a gcode_file
    if print_data.get("subtask_name"):
        state.subtask_name = print_data["subtask_name"]
        changed = True
    elif print_data.get("gcode_file"):
        state.subtask_name = print_data["gcode_file"]
        changed = True

    if changed:
        from datetime import datetime, timezone
        state.updated_at = datetime.now(timezone.utc)

    return changed


def build_project_file_command(file_name: str, sequence_id: str = "2000") -> dict:
    """
    Construye el comando MQTT de disparo (etapa 2 del flujo FTP -> MQTT).
    Es el JSON 'project_file' del README: ordena imprimir un archivo ya subido a la SD.
    """
    return {
        "print": {
            "sequence_id": sequence_id,
            "command": "project_file",
            "param": "Metadata/slice.gcode",
            "url": f"file:///sdcard/{file_name}",
            "subtask_name": file_name,
        },
        "user_id": "0",
    }
