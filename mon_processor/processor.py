import json
import threading
import time
from typing import Optional

import pika
import requests

from common.schemas import RawEvent
from common.rules import classify_event
from .config import RABBITMQ_URL, QUEUE_NAME, WS_SERVER_INGEST_URL, ENABLE_HTTP_FORWARD


class AlertProcessor:
    def __init__(self, rabbit_url: str, queue_name: str):
        self.rabbit_url = rabbit_url
        self.queue_name = queue_name
        self._connection: Optional[pika.BlockingConnection] = None
        self._channel: Optional[pika.channel.Channel] = None
        self._stop = threading.Event()

    def _connect(self):
        params = pika.URLParameters(self.rabbit_url)
        self._connection = pika.BlockingConnection(params)
        self._channel = self._connection.channel()
        # QoS: prefetch 10 mensajes para evitar cargar demasiado
        self._channel.basic_qos(prefetch_count=10)

    def start(self):
        self._connect()
        print(f"[Processor] Conectado a RabbitMQ. Consumiendo de cola '{self.queue_name}'...")
        self._channel.basic_consume(
            queue=self.queue_name,
            on_message_callback=self._on_message,
            auto_ack=False,
        )
        try:
            self._channel.start_consuming()
        except KeyboardInterrupt:
            print("[Processor] Interrupción manual, saliendo...")
        finally:
            self.stop()

    def stop(self):
        self._stop.set()
        try:
            if self._channel and self._channel.is_open:
                self._channel.stop_consuming()
        except Exception:
            pass
        try:
            if self._connection and self._connection.is_open:
                self._connection.close()
        except Exception:
            pass
        print("[Processor] Conexión cerrada.")

    def _forward_http(self, alert_json: str):
        if not ENABLE_HTTP_FORWARD:
            return
        try:
            resp = requests.post(
                WS_SERVER_INGEST_URL,
                data=alert_json,
                headers={"Content-Type": "application/json"},
                timeout=2,
            )
            if resp.status_code >= 300:
                print(f"[Processor] Fallo reenviando al WS Server: {resp.status_code} {resp.text}")
        except Exception as e:
            print(f"[Processor] Error HTTP hacia WS Server: {e}")

    def _on_message(self, ch, method, properties, body: bytes):
        try:
            raw_payload = body.decode("utf-8")
            data = json.loads(raw_payload)
            event = RawEvent(**data)
            alert = classify_event(event)
            alert_json = alert.model_dump_json(exclude_none=True)

            # Log local
            print(f"[Processor] EVENTO -> {raw_payload}")
            print(f"[Processor] ALERTA -> {alert_json}")

            # Reenvío (desactivado por defecto hasta tener servidor)
            self._forward_http(alert_json)

            # ACK del mensaje
            ch.basic_ack(delivery_tag=method.delivery_tag)
        except Exception as e:
            print(f"[Processor] Error procesando mensaje: {e}. Mensaje será NACK y requeue.")
            ch.basic_nack(delivery_tag=method.delivery_tag, requeue=True)
            # Pequeña pausa para evitar loops frenéticos
            time.sleep(0.2)