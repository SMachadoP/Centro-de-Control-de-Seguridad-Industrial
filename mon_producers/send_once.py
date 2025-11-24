import argparse
import json
import sys
from datetime import datetime, timezone

import pika

from common.schemas import RawEvent
from .config import RABBITMQ_URL
from .topology import EXCHANGE_NAME

TIPOS = ["temperatura", "puerta", "alarma_manual", "movimiento", "vibracion", "humo"]


def default_valor(tipo: str):
    # Valores por defecto razonables para pruebas rápidas
    if tipo == "temperatura":
        return 42.7
    if tipo == "puerta":
        return "abierta"
    if tipo == "alarma_manual":
        return "desactivada"
    if tipo == "movimiento":
        return "detectado"
    if tipo == "vibracion":
        return 2.5
    if tipo == "humo":
        return 10
    return "n/a"


def main():
    parser = argparse.ArgumentParser(description="Enviar un evento de prueba a RabbitMQ")
    parser.add_argument("--sensor-id", required=False, default="S-100")
    parser.add_argument("--tipo", required=True, choices=TIPOS)
    parser.add_argument("--valor", required=False, help="Valor del evento; si se omite se usa un valor por defecto")
    parser.add_argument("--parque-id", required=False)
    parser.add_argument("--ubicacion", required=False)
    args = parser.parse_args()

    # Si el usuario no pasa valor, generamos uno por defecto
    v = args.valor if args.valor is not None else default_valor(args.tipo)

    # Construimos el evento usando el modelo compartido
    event = RawEvent(
        sensor_id=args.sensor_id,
        tipo=args.tipo,
        valor=v,
        timestamp=datetime.now(timezone.utc),
        parque_id=args.parque_id,
        ubicacion=args.ubicacion,
    )

    body = event.model_dump_json(exclude_none=True)

    routing_key = f"evento.{args.tipo}"

    # Publicamos
    params = pika.URLParameters(RABBITMQ_URL)
    connection = pika.BlockingConnection(params)
    channel = connection.channel()

    # Asegura que el exchange existe (idempotente)
    channel.exchange_declare(exchange=EXCHANGE_NAME, exchange_type="topic", durable=True)

    props = pika.BasicProperties(
        content_type="application/json",
        delivery_mode=2,  # persistente
        type=args.tipo,
        app_id="mon_producers.send_once",
    )

    channel.basic_publish(
        exchange=EXCHANGE_NAME,
        routing_key=routing_key,
        body=body.encode("utf-8"),
        properties=props,
        mandatory=False,
    )

    connection.close()

    # Salida informativa
    print(f"Publicado -> exchange='{EXCHANGE_NAME}' rk='{routing_key}' body={body}")


if __name__ == "__main__":
    try:
        main()
        sys.exit(0)
    except Exception as e:
        print(f"Error publicando: {e}", file=sys.stderr)
        sys.exit(1)