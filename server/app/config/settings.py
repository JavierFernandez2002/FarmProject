"""
Configuración global de la app (no de cada impresora).
Los secretos (access codes) NO van acá: van por impresora, resueltos desde
variables de entorno en printers.py.
"""
from __future__ import annotations

from pathlib import Path

from dotenv import load_dotenv
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent.parent  # .../server

# Carga el .env a os.environ para que os.getenv() funcione en printers.py
# (pydantic-settings solo llena los campos de Settings, no exporta al entorno)
load_dotenv(BASE_DIR / ".env")


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Servidor
    host: str = "0.0.0.0"
    port: int = 8000
    cors_origins: list[str] = ["*"]

    # Ruta al archivo declarativo de impresoras
    printers_config_path: Path = BASE_DIR / "printers.yaml"

    # MQTT / FTP (valores por defecto; el resto sale por impresora)
    mqtt_port: int = 8883
    ftp_port: int = 21

    # Carpeta local desde donde se suben los .gcode.3mf por FTP
    upload_dir: Path = BASE_DIR / "uploads"

    # Reintento de reconexión MQTT (segundos)
    mqtt_reconnect_delay: float = 5.0


settings = Settings()