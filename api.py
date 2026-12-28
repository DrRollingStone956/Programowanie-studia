import json
import re
import uuid
from urllib.parse import urlparse

import pika
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse

from config import (
    OUTPUT_DIR,
    QUEUE_NAME,
    RABBITMQ_HOST,
    RABBITMQ_PASS,
    RABBITMQ_PORT,
    RABBITMQ_USER,
)

app = FastAPI(title="Image Analysis API (Producer + Check)")

ID_PATTERN = re.compile(r"^[a-zA-Z0-9_-]+$")
RESULT_PATTERN = re.compile(
    r"^(?P<id>[a-zA-Z0-9_-]+)-(?P<count>\d+)\.(?P<ext>[a-zA-Z0-9]+)$"
)


def publish_message(payload: dict) -> None:
    """Publikuje wiadomość {id, url} do kolejki RabbitMQ.

    Tworzy osobne połączenie na każde żądanie, ponieważ pika.BlockingConnection
    nie jest thread-safe (FastAPI obsługuje synchroniczne endpointy w puli wątków).
    """
    credentials = pika.PlainCredentials(RABBITMQ_USER, RABBITMQ_PASS)
    params = pika.ConnectionParameters(
        host=RABBITMQ_HOST,
        port=RABBITMQ_PORT,
        credentials=credentials,
    )
    connection = pika.BlockingConnection(params)
    try:
        channel = connection.channel()
        channel.queue_declare(queue=QUEUE_NAME, durable=True)
        channel.basic_publish(
            exchange="",
            routing_key=QUEUE_NAME,
            body=json.dumps(payload),
            properties=pika.BasicProperties(
                delivery_mode=2,  # trwała wiadomość (przetrwa restart RabbitMQ)
                content_type="application/json",
            ),
        )
    finally:
        connection.close()


@app.get("/analyze_img", status_code=202)
def analyze_img(url: str = Query(..., description="URL zdjęcia do analizy")):
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise HTTPException(status_code=400, detail="Podaj poprawny URL (http/https).")

    job_id = uuid.uuid4().hex[:12]
    message = {"id": job_id, "url": url}

    try:
        publish_message(message)
    except pika.exceptions.AMQPError as exc:
        raise HTTPException(
            status_code=503,
            detail=f"Nie można połączyć z RabbitMQ: {exc}",
        ) from exc

    return {
        "id": job_id,
        "status": "queued",
        "check_url": f"/check?id={job_id}",
    }


@app.get("/check")
def check_result(
    id: str = Query(..., description="ID zadania zwrócone przez /analyze_img")
):
    if not ID_PATTERN.match(id):
        raise HTTPException(status_code=400, detail="Nieprawidłowy format id.")

    matches = sorted(OUTPUT_DIR.glob(f"{id}-*.*"))
    if not matches:
        return {"id": id, "status": "pending"}

    result_file = matches[0]
    match = RESULT_PATTERN.match(result_file.name)
    if not match:
        return {"id": id, "status": "done", "file": result_file.name}

    return {
        "id": id,
        "status": "done",
        "number_of_people": int(match.group("count")),
        "file": result_file.name,
        "image_url": f"/images/{result_file.name}",
    }


@app.get("/images/{filename}")
def get_analyzed_image(filename: str):
    file_path = (OUTPUT_DIR / filename).resolve()
    if file_path.parent != OUTPUT_DIR.resolve() or not file_path.is_file():
        raise HTTPException(status_code=404, detail="Plik nie istnieje.")
    return FileResponse(file_path)
