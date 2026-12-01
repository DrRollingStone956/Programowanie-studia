from contextlib import asynccontextmanager
from fastapi import FastAPI
import pika

QUEUE_NAME = "hello"
params = pika.ConnectionParameters(
    host="localhost",
    port=8081,
    credentials=pika.PlainCredentials("guest", "guest"),
)


def ensure_hello_queue() -> None:
    connection = pika.BlockingConnection(params)
    try:
        channel = connection.channel()
        channel.queue_declare(
            queue=QUEUE_NAME,
            durable=True,
            arguments={"x-queue-type": "quorum"},
        )
    finally:
        if connection.is_open:
            connection.close()


def publish_hello_message() -> None:
    ensure_hello_queue()


@asynccontextmanager
async def lifespan(app: FastAPI):
    ensure_hello_queue()
    yield


app = FastAPI(lifespan=lifespan)


@app.get("/hello")
def hello_world():
    publish_hello_message()
    return {"hello": "world"}
