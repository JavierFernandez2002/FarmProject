"""Rutas REST de impresoras: listado, estado puntual y envío de comandos crudos."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException

from ...services.printer_manager import PrinterManager, PrinterNotFound
from ..deps import get_manager
from ..schemas import CommandIn, PrinterStateOut, PrinterSummary

router = APIRouter(prefix="/printers", tags=["printers"])


@router.get("", response_model=list[PrinterSummary])
async def list_printers(manager: PrinterManager = Depends(get_manager)):
    return [
        PrinterSummary(
            serial=c.printer.serial, name=c.printer.name, online=c.online
        )
        for c in manager.all()
    ]


@router.get("/{serial}", response_model=PrinterStateOut)
async def get_printer_state(serial: str, manager: PrinterManager = Depends(get_manager)):
    try:
        client = manager.get(serial)
    except PrinterNotFound as e:
        raise HTTPException(status_code=404, detail=str(e)) from e
    return client.state.to_public_dict(serial)


@router.post("/{serial}/command")
async def send_command(
    serial: str, body: CommandIn, manager: PrinterManager = Depends(get_manager)
):
    try:
        client = manager.get(serial)
    except PrinterNotFound as e:
        raise HTTPException(status_code=404, detail=str(e)) from e
    try:
        await client.send_command(body.payload)
    except ConnectionError as e:
        raise HTTPException(status_code=503, detail=str(e)) from e
    return {"ok": True, "serial": serial}
