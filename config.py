import os
from pathlib import Path

RABBITMQ_HOST = os.getenv("RABBITMQ_HOST", "localhost")
RABBITMQ_PORT = int(os.getenv("RABBITMQ_PORT", "5672"))
RABBITMQ_USER = os.getenv("RABBITMQ_USER", "guest")
RABBITMQ_PASS = os.getenv("RABBITMQ_PASS", "guest")
QUEUE_NAME = os.getenv("QUEUE_NAME", "messages")

OUTPUT_DIR = Path(os.getenv("OUTPUT_DIR", "analyzed_images"))
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
