import json
import mimetypes
import os
import sys
from urllib.parse import urlparse

import cv2
import numpy as np
import pika
import requests

from config import (
    OUTPUT_DIR,
    QUEUE_NAME,
    RABBITMQ_HOST,
    RABBITMQ_PASS,
    RABBITMQ_PORT,
    RABBITMQ_USER,
)

# Model wykrywania osób wbudowany w OpenCV (HOG + SVM) — nie wymaga pobierania plików wag
hog = cv2.HOGDescriptor()
hog.setSVMDetector(cv2.HOGDescriptor_getDefaultPeopleDetector())

ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png", "bmp", "webp"}


def detect_extension(url: str, content_type: str | None) -> str:
    path_ext = os.path.splitext(urlparse(url).path)[1].lstrip(".").lower()
    if path_ext in ALLOWED_EXTENSIONS:
        return path_ext

    if content_type:
        mime = content_type.split(";")[0].strip().lower()
        guessed = mimetypes.guess_extension(mime)
        if guessed:
            ext = guessed.lstrip(".").lower()
            if ext == "jpe":
                return "jpg"
            if ext in ALLOWED_EXTENSIONS:
                return ext

    return "jpg"


def analyze_image_bytes(image_bytes: bytes) -> tuple[np.ndarray, int]:
    np_arr = np.frombuffer(image_bytes, dtype=np.uint8)
    image = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)
    if image is None:
        raise ValueError("Nie udało się zdekodować pliku jako obrazu.")

    # Skalowanie dużych zdjęć przyspiesza detekcję i poprawia skuteczność HOG
    max_width = 1000
    height, width = image.shape[:2]
    if width > max_width:
        scale = max_width / width
        image = cv2.resize(image, (max_width, int(height * scale)))

    boxes, _weights = hog.detectMultiScale(
        image,
        winStride=(4, 4),
        padding=(8, 8),
        scale=1.05,
    )

    for x, y, w, h in boxes:
        cv2.rectangle(image, (x, y), (x + w, y + h), (0, 255, 0), 2)

    return image, len(boxes)


def process_message(ch, method, _properties, body, worker_name: str) -> None:
    try:
        payload = json.loads(body.decode("utf-8"))
        job_id = str(payload["id"])
        url = str(payload["url"])
    except (ValueError, KeyError) as exc:
        print(f"[{worker_name}] Błędny format wiadomości: {exc}", flush=True)
        ch.basic_nack(delivery_tag=method.delivery_tag, requeue=False)
        return

    print(f"[{worker_name}] Start: id={job_id}, url={url}", flush=True)

    try:
        parsed = urlparse(url)
        if parsed.scheme not in ("http", "https"):
            raise ValueError(f"Nieobsługiwany protokół URL: {parsed.scheme}")

        response = requests.get(
            url,
            timeout=15,
            headers={"User-Agent": "Mozilla/5.0 (compatible; ImageAnalyzer/1.0)"},
        )
        response.raise_for_status()

        analyzed_img, people_count = analyze_image_bytes(response.content)
        ext = detect_extension(url, response.headers.get("Content-Type"))

        # Format nazwy pliku zgodny z grafem: {id}-{number-of-people}.{image-extension}
        output_path = OUTPUT_DIR / f"{job_id}-{people_count}.{ext}"
        cv2.imwrite(str(output_path), analyzed_img)

        print(
            f"[{worker_name}] Gotowe: {output_path.name} (wykryto osób: {people_count})",
            flush=True,
        )
        ch.basic_ack(delivery_tag=method.delivery_tag)
    except Exception as exc:
        print(f"[{worker_name}] Błąd dla id={job_id}: {exc}", flush=True)
        ch.basic_nack(delivery_tag=method.delivery_tag, requeue=False)


def main() -> None:
    worker_name = sys.argv[1] if len(sys.argv) > 1 else f"consumer-{os.getpid()}"

    credentials = pika.PlainCredentials(RABBITMQ_USER, RABBITMQ_PASS)
    params = pika.ConnectionParameters(
        host=RABBITMQ_HOST,
        port=RABBITMQ_PORT,
        credentials=credentials,
        heartbeat=60,
    )

    connection = pika.BlockingConnection(params)
    channel = connection.channel()
    channel.queue_declare(queue=QUEUE_NAME, durable=True)

    # Fair dispatch: każdy konsument pobiera po 1 wiadomości na raz
    channel.basic_qos(prefetch_count=1)
    channel.basic_consume(
        queue=QUEUE_NAME,
        on_message_callback=lambda ch, method, props, body: process_message(
            ch, method, props, body, worker_name
        ),
    )

    print(
        f"[{worker_name}] Oczekiwanie na wiadomości z kolejki '{QUEUE_NAME}'...",
        flush=True,
    )
    try:
        channel.start_consuming()
    except KeyboardInterrupt:
        print(f"\n[{worker_name}] Zatrzymywanie...", flush=True)
        channel.stop_consuming()
    finally:
        connection.close()


if __name__ == "__main__":
    main()
