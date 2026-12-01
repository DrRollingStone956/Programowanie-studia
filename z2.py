import csv
from contextlib import asynccontextmanager
from pathlib import Path

import pika
from fastapi import FastAPI

from Link import Link
from Movie import Movie
from Rating import Rating
from Tag import Tag


movies = []
links = []
ratings = []
tags = []
database_path = Path(__file__).parent / "database"

with (
    database_path / "movies.csv"
).open("r", encoding="utf-8", newline="") as f:
    reader = csv.DictReader(f)
    for row in reader:
        movie = Movie(
            int(row["movieId"]),
            row["title"],
            row["genres"].split("|"),
        )
        movies.append(movie)

with (
    database_path / "links.csv"
).open("r", encoding="utf-8", newline="") as f:
    reader = csv.DictReader(f)
    for row in reader:
        link = Link(
            int(row["movieId"]),
            row["imdbId"],
            int(row["tmdbId"]) if row["tmdbId"] else None,
        )
        links.append(link)

with (
    database_path / "ratings.csv"
).open("r", encoding="utf-8", newline="") as f:
    reader = csv.DictReader(f)
    for row in reader:
        rating = Rating(
            int(row["userId"]),
            int(row["movieId"]),
            float(row["rating"]),
            int(row["timestamp"]),
        )
        ratings.append(rating)

with (
    database_path / "tags.csv"
).open("r", encoding="utf-8", newline="") as f:
    reader = csv.DictReader(f)
    for row in reader:
        tag = Tag(
            int(row["userId"]),
            int(row["movieId"]),
            row["tag"],
            int(row["timestamp"]),
        )
        tags.append(tag)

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
def get_movies():
    publish_movies_message()
    return [
        {"id": movie.id, "title": movie.title, "genres": movie.genres}
        for movie in movies
    ]


@app.get("/links")
def get_links():
    return [
        {
            "movieId": link.movie_id,
            "imdbId": link.imdb_id,
            "tmdbId": link.tmdb_id,
        }
        for link in links
    ]


@app.get("/ratings")
def get_ratings():
    return [
        {
            "userId": rating.user_id,
            "movieId": rating.movie_id,
            "rating": rating.rating,
            "timestamp": rating.timestamp,
        }
        for rating in ratings
    ]


@app.get("/tags")
def get_tags():
    return [
        {
            "userId": tag.user_id,
            "movieId": tag.movie_id,
            "tag": tag.tag,
            "timestamp": tag.timestamp,
        }
        for tag in tags
    ]
