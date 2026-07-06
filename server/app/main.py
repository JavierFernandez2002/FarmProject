"""
Punto de entrada. SOLO arma la app y cablea las piezas (wiring). Nada de lógica.

Compará con el main.py original: acá NO hay estado_impresora global, ni
mqtt_client global, ni set de clientes, ni @app.on_event duplicado, ni dos
'app = FastAPI()'. Todo eso ahora tiene dueño en su capa. El lifespan es el
único lugar donde se arranca el PrinterManager y se corta al cerrar.
"""
from __future__ import annotations

import contextlib

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config.printers import load_printers
from .config.settings import settings
from .adapters.ftp.uploader import FtpUploader
from .api.routes import jobs, printers
from .api.websocket import router as websocket_router
from .realtime.connection_manager import ConnectionManager
from .services.orchestrator import Orchestrator
from .services.printer_manager import PrinterManager
from .services.telemetry_service import TelemetryService


@contextlib.asynccontextmanager
async def lifespan(app: FastAPI):
    # --- construir las piezas de larga vida (una sola vez) ---
    connections = ConnectionManager()
    telemetry = TelemetryService(connections=connections)
    manager = PrinterManager(
        reconnect_delay=settings.mqtt_reconnect_delay,
        mqtt_port=settings.mqtt_port,
    )
    orchestrator = Orchestrator(manager=manager, ftp=FtpUploader(settings.ftp_port))

    # guardarlas en app.state para inyectarlas en las rutas (sin globals)
    app.state.connections = connections
    app.state.manager = manager
    app.state.orchestrator = orchestrator

    # --- arrancar las conexiones MQTT (una task async por impresora) ---
    try:
        printer_list = load_printers(settings.printers_config_path)
        settings.upload_dir.mkdir(parents=True, exist_ok=True)
        await manager.start_all(printer_list, on_update=telemetry.on_update)
        print(f"[startup] {len(printer_list)} impresora(s) en escucha MQTT (aiomqtt).")
    except Exception as e:
        # no tumbamos el server: la API sigue arriba aunque falle una impresora
        print(f"[startup][ERROR] No se pudieron iniciar las impresoras: {e}")

    yield

    print("[shutdown] Cerrando conexiones MQTT...")
    await manager.stop_all()


def create_app() -> FastAPI:
    app = FastAPI(title="Granja Bambu Lab - Backend", lifespan=lifespan)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(printers.router)
    app.include_router(jobs.router)
    app.include_router(websocket_router)

    @app.get("/health", tags=["meta"])
    async def health():
        return {"status": "ok"}

    return app


app = create_app()


if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        reload=True,
    )
