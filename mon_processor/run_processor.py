from .processor import AlertProcessor
from .config import RABBITMQ_URL, QUEUE_NAME

if __name__ == "__main__":
    proc = AlertProcessor(RABBITMQ_URL, QUEUE_NAME)
    proc.start()