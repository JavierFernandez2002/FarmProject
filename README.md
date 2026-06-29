# Sistema de Gestión y Trazabilidad para Granjas de Impresión Bambu Lab

Este proyecto es el MVP (Producto Mínimo Viable) de una plataforma de software diseñada para centralizar, monitorear y gestionar la trazabilidad en tiempo real de granjas de impresión 3D a gran escala (40-50 impresoras Bambu Lab).

Actualmente, el sistema cuenta con un backend en **Python (FastAPI + MQTT seguro)** que se conecta localmente a la impresora en Modo LAN, y un frontend en **React (Vite)** que replica los datos de telemetría (temperaturas, estados de G-code y progreso) en tiempo real mediante **WebSockets**.

---

## 🚀 Arquitectura Actual (MVP)

1. **Impresora 3D**: Expone un broker MQTT local (Puerto 8883) en Modo LAN.
2. **Backend (Python/FastAPI)**: Se suscribe al tópico de telemetría mediante TLS/SSL, procesa los mini-mensajes parciales para mantener un estado global y abre un servidor WebSocket.
3. **Frontend (React)**: Conexión persistente bi-direccional para renderizar los datos con latencia menor a 50ms.

---

## 🛠️ Próximos Pasos y Desafíos de Arquitectura

Para escalar la infraestructura hacia la gestión de múltiples dispositivos, se plantean las siguientes etapas de desarrollo:

### 1. Arquitectura de Conexión Masiva (Ingestión de Datos)
- **Problema**: Un solo proceso monolítico no puede mantener 50 conexiones TLS/MQTT persistentes sin riesgo de bloqueos.
- **Solución**: Implementar una arquitectura orientada a microservicios con **Docker**. Cada impresora tendrá un contenedor liviano ("Worker") encargado exclusivamente de su conexión MQTT, aislando las fallas de red individuales.

### 2. Capa de Mensajería Centralizada
- Introducir un broker intermedio como **RabbitMQ** o un **Mosquitto** central. Los Workers de cada impresora reenviarán los datos normalizados hacia este bus central, permitiendo que múltiples aplicaciones consuman la información sin saturar las impresoras.

### 3. Trazabilidad a Largo Plazo (Persistencia)
- **Base de Datos de Telemetría**: Implementar una base de datos para series temporales (**InfluxDB** o **TimescaleDB**) para registrar fluctuaciones de temperatura y tiempos de impresión analíticos.
- **Base de Datos Relacional (PostgreSQL)**: Para la gestión de usuarios, historial de piezas impresas, costos de filamento y asignación de órdenes de trabajo.

### 4. Orquestación y Envío de Archivos (FTP/HTTP)
- Automatizar la carga de archivos `.gcode.3mf` a las tarjetas SD de las impresoras de forma remota utilizando el servidor **FTP interno** de las Bambu Lab (Puerto 21), permitiendo iniciar impresiones programáticamente mediante comandos MQTT.

### 5. Automatización de Envío de Archivos y Arranque (FTP + MQTT)
Para que el sistema pueda cargar archivos de impresión de forma autónoma sin intervención humana en Bambu Studio, se descubrió y validó la siguiente secuencia técnica:

* **Protocolo de Transferencia (FTP Seguro)**: Cada impresora Bambu Lab expone un servidor FTPS en el puerto `21`.
  * **Usuario**: `bblp`
  * **Contraseña**: El mismo Código de Acceso LAN de la pantalla.
  * **Cifrado**: TLS Explícito obligatorio (`ftplib.FTP_TLS` en Python).
  * **Ruta de destino**: Los archivos deben subirse a la carpeta raíz de la tarjeta SD (habitualmente `/` o `/sdcard/`). Los formatos soportados para impresión remota son `.gcode.3mf`.

* **Protocolo de Disparo (MQTT)**: Una vez que el archivo se subió correctamente por FTP, el Backend publica un comando JSON en el tópico `device/SERIAL/request` para ordenarle a la máquina que inicie la impresión de ese archivo específico de la SD de la siguiente manera:

```json
{
  "print": {
    "sequence_id": "2000",
    "command": "project_file",
    "param": "Metadata/slice.gcode",
    "url": "file:///sdcard/tu_modelo.gcode.3mf",
    "subtask_name": "tu_modelo.gcode.3mf"
  },
  "user_id": "0"
}
```

Este flujo de dos etapas (Subida por FTP -> Ejecución por MQTT) será la base del módulo "Orquestador de Trabajo" cuando se migre a la arquitectura de microservicios con Docker.
