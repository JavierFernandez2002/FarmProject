# (FUTURO) Imagen base del backend / worker.
# Cuando migres a "un worker por impresora", esta misma imagen corre el
# PrinterClient de un solo serial pasado por variable de entorno.
FROM python:3.12-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app
COPY printers.yaml .

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
