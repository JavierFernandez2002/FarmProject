# Backend — Granja Bambu Lab

Backend por capas con dependencias en una sola dirección:

```
api  →  services  →  domain
          ↑
       adapters (mqtt, ftp, persistence)  ← implementan lo que services necesita
```

Regla de oro: `domain/` no importa FastAPI, aiomqtt ni ftplib. Toda la
infraestructura (red, protocolos, DB) vive en `adapters/`.

## Estructura

```
app/
├── main.py                      # app factory + lifespan + wiring (sin lógica)
├── config/
│   ├── settings.py              # Pydantic Settings globales
│   └── printers.py              # carga printers.yaml (access codes por env var)
├── domain/                      # núcleo puro
│   ├── models.py                # Printer, PrinterState, PrintJob
│   └── events.py
├── adapters/                    # infraestructura
│   ├── mqtt/
│   │   ├── client.py            # PrinterClient con aiomqtt (1 task async por impresora)
│   │   └── parser.py            # merge de payloads parciales + comando project_file
│   ├── ftp/
│   │   └── uploader.py          # FTPS explícito
│   └── persistence/             # stubs InfluxDB/Timescale + Postgres (futuro)
├── services/                    # casos de uso
│   ├── printer_manager.py       # registry de N impresoras (costura → workers Docker)
│   ├── telemetry_service.py     # reparte updates a WS + persistencia
│   └── orchestrator.py          # flujo FTP → MQTT
├── realtime/
│   └── connection_manager.py    # WebSockets con canal por impresora
└── api/                         # capa de entrada
    ├── deps.py, schemas.py, websocket.py
    └── routes/ (printers.py, jobs.py)
```

## Migración desde el `main.py` monolítico

| Global viejo            | Dónde vive ahora                                  |
|-------------------------|---------------------------------------------------|
| `estado_impresora`      | `PrinterState` dentro de cada `PrinterClient`     |
| `mqtt_client`           | un `PrinterClient` por serial (aiomqtt)           |
| `clientes_conectados`   | `ConnectionManager` con canal por serial          |
| `notificar_clientes()`  | `ConnectionManager.broadcast(serial, ...)`        |
| puente `run_coroutine_threadsafe` (paho) | eliminado: aiomqtt es async nativo |

## Correr

```bash
cd server
python -m venv .venv && source .venv/bin/activate   # o .venv\Scripts\activate en Windows
pip install -r requirements.txt

cp .env.example .env      # completá los PRINTER_XX_ACCESS_CODE
# editá printers.yaml con tus seriales/IPs reales

uvicorn app.main:app --reload
```

- WebSocket por impresora: `ws://localhost:8000/ws/{serial}`
- Listado: `GET /printers`
- Estado: `GET /printers/{serial}`
- Comando crudo: `POST /printers/{serial}/command`
- Subir + imprimir (FTP → MQTT): `POST /jobs/{serial}/start` con `{"file_name": "modelo.gcode.3mf"}`
  (el archivo debe estar en `uploads/`)

## Próximo salto (Docker)

`PrinterManager` es la costura: hoy es un `dict` de tasks; mañana cada entrada
es un contenedor corriendo un solo `PrinterClient`. La interfaz no cambia.
