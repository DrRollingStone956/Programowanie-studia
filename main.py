from contextlib import asynccontextmanager

import pika
from fastapi import Depends, FastAPI
from sqlalchemy import select
from sqlalchemy.orm import Session

from database import LinkRow, MovieRow, RatingRow, TagRow, get_db

QUEUE_NAME = "movies"
params = pika.ConnectionParameters(
    host="localhost",
    port=8081,
    credentials=pika.PlainCredentials("guest", "guest"),
)


def ensure_movies_queue() -> None:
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


def publish_movies_message() -> None:
    ensure_movies_queue()


@asynccontextmanager
async def lifespan(app: FastAPI):
    ensure_movies_queue()
    yield


app = FastAPI(lifespan=lifespan)


@app.get("/movies")
def get_movies(db: Session = Depends(get_db)):
    publish_movies_message()
    rows = db.scalars(select(MovieRow).order_by(MovieRow.id)).all()
    return [
        {
            "id": row.id,
            "title": row.title,
            "genres": row.genres.split("|") if row.genres else [],
        }
        for row in rows
    ]


@app.get("/links")
def get_links(db: Session = Depends(get_db)):
    rows = db.scalars(select(LinkRow).order_by(LinkRow.movie_id)).all()
    return [
        {
            "movieId": row.movie_id,
            "imdbId": row.imdb_id,
            "tmdbId": row.tmdb_id,
        }
        for row in rows
    ]


@app.get("/ratings")
def get_ratings(db: Session = Depends(get_db)):
    rows = db.scalars(select(RatingRow)).all()
    return [
        {
            "userId": row.user_id,
            "movieId": row.movie_id,
            "rating": row.rating,
            "timestamp": row.timestamp,
        }
        for row in rows
    ]


@app.get("/tags")
def get_tags(db: Session = Depends(get_db)):
    rows = db.scalars(select(TagRow)).all()
    return [
        {
            "userId": row.user_id,
            "movieId": row.movie_id,
            "tag": row.tag,
            "timestamp": row.timestamp,
        }
        for row in rows
    ]
