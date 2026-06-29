import asyncio
import json
import ssl
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
import paho.mqtt.client as mqtt
import uvicorn
import contextlib
import os
from dotenv import load_dotenv

load_dotenv()

app = FastAPI()

# Permitir conexiones desde tu frontend de React
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Memoria global del estado de la impresora
estado_impresora = {
    "gcode_state": "DESCONOCIDO",
    "mc_percent": 0,
    "nozzle_temper": 0.0,
    "bed_temper": 0.0,
    "subtask_name": "Esperando datos..."
}

# Lista de navegadores/clientes React conectados por WebSocket
clientes_conectados = set()

async def notificar_clientes():
    """Envía el estado actual a todos los frontends de React en tiempo real"""
    if clientes_conectados:
        mensaje = json.dumps(estado_impresora)
        # Hacemos una copia para evitar errores de concurrencia al iterar
        for cliente in list(clientes_conectados):
            try:
                await cliente.send_text(mensaje)
            except Exception:
                clientes_conectados.remove(cliente)

# --- CONFIGURACIÓN DE TU IMPRESORA (Cargada de forma segura) ---
PRINTER_IP = os.getenv("BAMBU_PRINTER_IP")
ACCESS_CODE = os.getenv("BAMBU_ACCESS_CODE")
SERIAL_NUMBER = os.getenv("BAMBU_SERIAL_NUMBER")
TOPIC_REPORT = f"device/{SERIAL_NUMBER}/report"

def on_connect(client, userdata, flags, rc, properties=None):
    if rc == 0:
        print("¡Conectado exitosamente por MQTT a la Bambu Lab!")
        client.subscribe(TOPIC_REPORT)

def on_message(client, userdata, msg):
    try:
        payload = json.loads(msg.payload.decode('utf-8'))
        if "print" in payload:
            print_data = payload["print"]
            
            # Actualizar memoria global solo con los datos existentes
            if "gcode_state" in print_data:
                estado_impresora["gcode_state"] = print_data["gcode_state"]
            if "mc_percent" in print_data:
                estado_impresora["mc_percent"] = print_data["mc_percent"]
            if "nozzle_temper" in print_data:
                estado_impresora["nozzle_temper"] = print_data["nozzle_temper"]
            if "bed_temper" in print_data:
                estado_impresora["bed_temper"] = print_data["bed_temper"]
            if "subtask_name" in print_data and print_data["subtask_name"]:
                estado_impresora["subtask_name"] = print_data["subtask_name"]
            elif "gcode_file" in print_data and print_data["gcode_file"]:
                estado_impresora["subtask_name"] = print_data["gcode_file"]

            # Notificar al frontend (usando el bucle de eventos de asyncio)
            asyncio.run_coroutine_threadsafe(notificar_clientes(), loop_principal)
    except Exception as e:
        print(f"Error MQTT: {e}")

# Iniciar Cliente MQTT
mqtt_client = mqtt.Client(callback_api_version=mqtt.CallbackAPIVersion.VERSION2)
mqtt_client.username_pw_set(username="bblp", password=ACCESS_CODE)
context = ssl.create_default_context()
context.check_hostname = False
context.verify_mode = ssl.CERT_NONE
mqtt_client.tls_set_context(context)
mqtt_client.on_connect = on_connect
mqtt_client.on_message = on_message

@app.on_event("startup")
def startup_event():
    global loop_principal
    loop_principal = asyncio.get_running_loop()
    mqtt_client.connect_async(PRINTER_IP, 8883, keepalive=60)
    mqtt_client.loop_start() # Corre MQTT en un hilo secundario

@app.on_event("shutdown")
def shutdown_event():
    mqtt_client.loop_stop()

# --- RUTA DEL WEBSOCKET PARA REACT ---
@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    clientes_conectados.add(websocket)
    try:
        # Enviar el último estado conocido inmediatamente al conectar
        await websocket.send_text(json.dumps(estado_impresora))
        while True:
            await websocket.receive_text() # Mantiene viva la conexión
    except WebSocketDisconnect:
        clientes_conectados.remove(websocket)
    except Exception:
        if websocket in clientes_conectados:
            clientes_conectados.remove(websocket)

# --- CONTEXTO LIFESPAN (Reemplaza a los viejos on_event de forma moderna) ---
@contextlib.asynccontextmanager
async def lifespan(app: FastAPI):
    global loop_principal
    loop_principal = asyncio.get_running_loop()
    
    print("Iniciando conexión MQTT con la Bambu Lab...")
    try:
        # Cambiamos a connect() síncrono antes de iniciar el loop para forzar el apretón de manos (handshake)
        mqtt_client.connect(PRINTER_IP, 8883, keepalive=60)
        mqtt_client.loop_start()  # Corre MQTT en un hilo secundario de forma segura
        print("Hilo de escucha MQTT iniciado.")
    except Exception as e:
        print(f"¡ERROR CRÍTICO al conectar al MQTT de la impresora!: {e}")
        print("Verificá que la IP sea correcta y que el 'Modo Solo LAN' esté activo en la pantalla.")
        
    yield  # Aquí es donde FastAPI se queda corriendo de forma normal
    
    print("Cerrando conexiones...")
    mqtt_client.loop_stop()

# Re-inicializamos la app pasando el lifespan corregido
app = FastAPI(lifespan=lifespan)

# Volvé a asegurar el middleware de CORS justo abajo si lo habías borrado:
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- CONFIGURACIÓN E INICIACIÓN DEL CLIENTE MQTT ---
mqtt_client = mqtt.Client(callback_api_version=mqtt.CallbackAPIVersion.VERSION2)
mqtt_client.username_pw_set(username="bblp", password=ACCESS_CODE)

context = ssl.create_default_context()
context.check_hostname = False
context.verify_mode = ssl.CERT_NONE
mqtt_client.tls_set_context(context)

mqtt_client.on_connect = on_connect
mqtt_client.on_message = on_message

# --- RUTA DEL WEBSOCKET PARA REACT (Se mantiene igual) ---
@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    clientes_conectados.add(websocket)
    try:
        await websocket.send_text(json.dumps(estado_impresora))
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        clientes_conectados.remove(websocket)
    except Exception:
        if websocket in clientes_conectados:
            clientes_conectados.remove(websocket)

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
