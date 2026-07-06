"""
Carga la lista de impresoras desde printers.yaml.

Decisión clave de la migración: pasamos de UNA impresora por env var
(BAMBU_PRINTER_IP / BAMBU_ACCESS_CODE / BAMBU_SERIAL_NUMBER) a N impresoras
declaradas en un YAML versionable.

Los access codes NO se versionan: en el YAML se referencia el nombre de la
variable de entorno que los contiene (access_code_env). Así el yaml queda limpio
para el repo y los secretos viven en .env / el secret manager.

Ejemplo de printers.yaml:

    printers:
      - serial: "01P00A000000001"
        ip: "192.168.1.50"
        name: "Impresora 01 - Fila A"
        access_code_env: "PRINTER_01_ACCESS_CODE"
"""
from __future__ import annotations

import os
from pathlib import Path

import yaml

from ..domain.models import Printer


class PrinterConfigError(RuntimeError):
    pass


def load_printers(config_path: Path) -> list[Printer]:
    if not config_path.exists():
        raise PrinterConfigError(f"No existe el archivo de impresoras: {config_path}")

    raw = yaml.safe_load(config_path.read_text(encoding="utf-8")) or {}
    entries = raw.get("printers", [])
    if not entries:
        raise PrinterConfigError("printers.yaml no contiene ninguna impresora.")

    printers: list[Printer] = []
    for i, entry in enumerate(entries):
        try:
            serial = entry["serial"]
            ip = entry["ip"]
            env_var = entry["access_code_env"]
        except KeyError as e:
            raise PrinterConfigError(
                f"Impresora #{i}: falta el campo obligatorio {e}"
            ) from e

        access_code = os.getenv(env_var)
        if not access_code:
            raise PrinterConfigError(
                f"Impresora {serial}: la variable de entorno '{env_var}' "
                f"no está definida (poné el Código de Acceso LAN ahí)."
            )

        printers.append(
            Printer(
                serial=serial,
                ip=ip,
                access_code=access_code,
                name=entry.get("name", serial),
            )
        )

    return printers
