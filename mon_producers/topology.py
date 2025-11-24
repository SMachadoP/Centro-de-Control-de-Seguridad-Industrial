import sys
import pika

from .config import RABBITMQ_URL

EXCHANGE_NAME = "mon.events"
QUEUE_NAME = "mon.raw"
ROUTING_PATTERN = "evento.*"  # Recoge todos los tipos de eventos publicados como evento.<tipo>


def setup_topology():
    params = pika.URLParameters(RABBITMQ_URL)
    connection = pika.BlockingConnection(params)
    channel = connection.channel()

    # Exchange tipo 'topic' y durable
    channel.exchange_declare(exchange=EXCHANGE_NAME, exchange_type="topic", durable=True)

    # Cola durable
    channel.queue_declare(queue=QUEUE_NAME, durable=True)

    # Binding
    channel.queue_bind(queue=QUEUE_NAME, exchange=EXCHANGE_NAME, routing_key=ROUTING_PATTERN)

    connection.close()


if __name__ == "__main__":
    try:
        setup_topology()
        print(f"Topología creada: exchange='{EXCHANGE_NAME}', queue='{QUEUE_NAME}', binding='{ROUTING_PATTERN}'")
        sys.exit(0)
    except Exception as e:
        print(f"Error creando topología: {e}", file=sys.stderr)
        sys.exit(1)