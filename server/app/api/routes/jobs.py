"""
Rutas REST de trabajos de impresión.

POST /jobs/{serial}/start dispara el flujo del Orchestrator: sube el archivo por
FTPS y luego ordena imprimir por MQTT. El archivo debe existir en settings.upload_dir.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException

from ...config.settings import settings
from ...services.orchestrator import Orchestrator
from ...services.printer_manager import PrinterNotFound
from ..deps import get_orchestrator
from ..schemas import JobOut, StartPrintIn

router = APIRouter(prefix="/jobs", tags=["jobs"])


@router.post("/{serial}/start", response_model=JobOut)
async def start_print(
    serial: str,
    body: StartPrintIn,
    orchestrator: Orchestrator = Depends(get_orchestrator),
):
    local_file = settings.upload_dir / body.file_name
    if not local_file.exists():
        raise HTTPException(
            status_code=404,
            detail=f"No existe {body.file_name} en {settings.upload_dir}",
        )
    try:
        job = await orchestrator.start_remote_print(serial, local_file)
    except PrinterNotFound as e:
        raise HTTPException(status_code=404, detail=str(e)) from e
    except ConnectionError as e:
        raise HTTPException(status_code=503, detail=str(e)) from e
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Fallo el trabajo: {e}") from e

    return JobOut(serial=job.serial, file_name=job.file_name, status=job.status)
