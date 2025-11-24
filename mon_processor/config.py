import os

RABBITMQ_URL = os.getenv("RABBITMQ_URL", "amqp://monuser:monpass@localhost:5672/%2F")
QUEUE_NAME = os.getenv("MON_QUEUE_NAME", "mon.raw")

# URL del futuro servidor WebSocket (FastAPI) para el endpoint /ingest
WS_SERVER_INGEST_URL = os.getenv("WS_SERVER_INGEST_URL", "http://localhost:9000/ingest")

# Activar/desactivar envío HTTP (lo activaremos después de crear el servidor)
ENABLE_HTTP_FORWARD = os.getenv("ENABLE_HTTP_FORWARD", "0") in ("1", "true", "True")