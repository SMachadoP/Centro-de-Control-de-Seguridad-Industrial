import os

# URL de conexión a RabbitMQ (Docker local con credenciales del compose)
# Puedes ajustar vía variable de entorno RABBITMQ_URL si fuera necesario.
RABBITMQ_URL = os.getenv("RABBITMQ_URL", "amqp://monuser:monpass@localhost:5672/%2F")