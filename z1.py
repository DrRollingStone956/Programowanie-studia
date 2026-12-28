from contextlib import asynccontextmanager

import pika
from fastapi import Depends, FastAPI, HTTPException, Response, status
from sqlalchemy.orm import Session

from database import get_db, init_db
from models import LinkModel, MovieModel, RatingModel, TagModel
from schemas import (
    LinkCreate,
    LinkResponse,
    LinkUpdate,
    MovieCreate,
    MovieResponse,
    MovieUpdate,
    RatingCreate,
    RatingResponse,
    RatingUpdate,
    TagCreate,
    TagResponse,
    TagUpdate,
)

QUEUE_NAME = "movies"
params = pika.ConnectionParameters(
    host="localhost",
    port=8081,
    credentials=pika.PlainCredentials("guest", "guest"),
    connection_attempts=1,
    socket_timeout=1,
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
    try:
        ensure_movies_queue()
    except pika.exceptions.AMQPError as exc:
        print(f"RabbitMQ niedostępny (pominięto publikację): {exc}")


def serialize_movie(movie: MovieModel) -> dict:
    return {"id": movie.id, "title": movie.title, "genres": movie.genres_list}


def serialize_link(link: LinkModel) -> dict:
    return {
        "movieId": link.movie_id,
        "imdbId": link.imdb_id,
        "tmdbId": link.tmdb_id,
    }


def serialize_rating(rating: RatingModel) -> dict:
    return {
        "id": rating.id,
        "userId": rating.user_id,
        "movieId": rating.movie_id,
        "rating": rating.rating,
        "timestamp": rating.timestamp,
    }


def serialize_tag(tag: TagModel) -> dict:
    return {
        "id": tag.id,
        "userId": tag.user_id,
        "movieId": tag.movie_id,
        "tag": tag.tag,
        "timestamp": tag.timestamp,
    }


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    publish_movies_message()
    yield


app = FastAPI(lifespan=lifespan)


# =====================================================================
# MOVIES (GET list + POST, GET item, PUT, DELETE)
# =====================================================================
@app.get("/movies", response_model=list[MovieResponse])
def get_movies(db: Session = Depends(get_db)):
    publish_movies_message()
    movies = db.query(MovieModel).all()
    return [serialize_movie(movie) for movie in movies]


@app.get("/movies/{movie_id}", response_model=MovieResponse)
def get_movie(movie_id: int, db: Session = Depends(get_db)):
    movie = db.query(MovieModel).filter(MovieModel.id == movie_id).first()
    if movie is None:
        raise HTTPException(status_code=404, detail="Movie not found")
    return serialize_movie(movie)


@app.post("/movies", response_model=MovieResponse, status_code=status.HTTP_201_CREATED)
def create_movie(payload: MovieCreate, db: Session = Depends(get_db)):
    if payload.id is not None:
        existing = db.query(MovieModel).filter(MovieModel.id == payload.id).first()
        if existing is not None:
            raise HTTPException(
                status_code=409,
                detail=f"Movie with id={payload.id} already exists",
            )

    movie = MovieModel(
        id=payload.id,
        title=payload.title,
        genres="|".join(payload.genres),
    )
    db.add(movie)
    db.commit()
    db.refresh(movie)
    return serialize_movie(movie)


@app.put("/movies/{movie_id}", response_model=MovieResponse)
def update_movie(movie_id: int, payload: MovieUpdate, db: Session = Depends(get_db)):
    movie = db.query(MovieModel).filter(MovieModel.id == movie_id).first()
    if movie is None:
        raise HTTPException(status_code=404, detail="Movie not found")

    movie.title = payload.title
    movie.genres = "|".join(payload.genres)
    db.commit()
    db.refresh(movie)
    return serialize_movie(movie)


@app.delete("/movies/{movie_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_movie(movie_id: int, db: Session = Depends(get_db)):
    movie = db.query(MovieModel).filter(MovieModel.id == movie_id).first()
    if movie is None:
        raise HTTPException(status_code=404, detail="Movie not found")

    db.delete(movie)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# =====================================================================
# LINKS (GET list + POST, GET item, PUT, DELETE)
# =====================================================================
@app.get("/links", response_model=list[LinkResponse])
def get_links(db: Session = Depends(get_db)):
    links = db.query(LinkModel).all()
    return [serialize_link(link) for link in links]


@app.get("/links/{movie_id}", response_model=LinkResponse)
def get_link(movie_id: int, db: Session = Depends(get_db)):
    link = db.query(LinkModel).filter(LinkModel.movie_id == movie_id).first()
    if link is None:
        raise HTTPException(status_code=404, detail="Link not found")
    return serialize_link(link)


@app.post("/links", response_model=LinkResponse, status_code=status.HTTP_201_CREATED)
def create_link(payload: LinkCreate, db: Session = Depends(get_db)):
    existing = db.query(LinkModel).filter(LinkModel.movie_id == payload.movieId).first()
    if existing is not None:
        raise HTTPException(
            status_code=409,
            detail=f"Link for movieId={payload.movieId} already exists",
        )

    link = LinkModel(
        movie_id=payload.movieId,
        imdb_id=payload.imdbId,
        tmdb_id=payload.tmdbId,
    )
    db.add(link)
    db.commit()
    db.refresh(link)
    return serialize_link(link)


@app.put("/links/{movie_id}", response_model=LinkResponse)
def update_link(movie_id: int, payload: LinkUpdate, db: Session = Depends(get_db)):
    link = db.query(LinkModel).filter(LinkModel.movie_id == movie_id).first()
    if link is None:
        raise HTTPException(status_code=404, detail="Link not found")

    link.imdb_id = payload.imdbId
    link.tmdb_id = payload.tmdbId
    db.commit()
    db.refresh(link)
    return serialize_link(link)


@app.delete("/links/{movie_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_link(movie_id: int, db: Session = Depends(get_db)):
    link = db.query(LinkModel).filter(LinkModel.movie_id == movie_id).first()
    if link is None:
        raise HTTPException(status_code=404, detail="Link not found")

    db.delete(link)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# =====================================================================
# RATINGS (GET list + POST, GET item, PUT, DELETE)
# =====================================================================
@app.get("/ratings", response_model=list[RatingResponse])
def get_ratings(db: Session = Depends(get_db)):
    ratings = db.query(RatingModel).all()
    return [serialize_rating(rating) for rating in ratings]


@app.get("/ratings/{rating_id}", response_model=RatingResponse)
def get_rating(rating_id: int, db: Session = Depends(get_db)):
    rating = db.query(RatingModel).filter(RatingModel.id == rating_id).first()
    if rating is None:
        raise HTTPException(status_code=404, detail="Rating not found")
    return serialize_rating(rating)


@app.post(
    "/ratings", response_model=RatingResponse, status_code=status.HTTP_201_CREATED
)
def create_rating(payload: RatingCreate, db: Session = Depends(get_db)):
    rating = RatingModel(
        user_id=payload.userId,
        movie_id=payload.movieId,
        rating=payload.rating,
        timestamp=payload.timestamp,
    )
    db.add(rating)
    db.commit()
    db.refresh(rating)
    return serialize_rating(rating)


@app.put("/ratings/{rating_id}", response_model=RatingResponse)
def update_rating(rating_id: int, payload: RatingUpdate, db: Session = Depends(get_db)):
    rating = db.query(RatingModel).filter(RatingModel.id == rating_id).first()
    if rating is None:
        raise HTTPException(status_code=404, detail="Rating not found")

    rating.user_id = payload.userId
    rating.movie_id = payload.movieId
    rating.rating = payload.rating
    rating.timestamp = payload.timestamp
    db.commit()
    db.refresh(rating)
    return serialize_rating(rating)


@app.delete("/ratings/{rating_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_rating(rating_id: int, db: Session = Depends(get_db)):
    rating = db.query(RatingModel).filter(RatingModel.id == rating_id).first()
    if rating is None:
        raise HTTPException(status_code=404, detail="Rating not found")

    db.delete(rating)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# =====================================================================
# TAGS (GET list + POST, GET item, PUT, DELETE)
# =====================================================================
@app.get("/tags", response_model=list[TagResponse])
def get_tags(db: Session = Depends(get_db)):
    tags = db.query(TagModel).all()
    return [serialize_tag(tag) for tag in tags]


@app.get("/tags/{tag_id}", response_model=TagResponse)
def get_tag(tag_id: int, db: Session = Depends(get_db)):
    tag = db.query(TagModel).filter(TagModel.id == tag_id).first()
    if tag is None:
        raise HTTPException(status_code=404, detail="Tag not found")
    return serialize_tag(tag)


@app.post("/tags", response_model=TagResponse, status_code=status.HTTP_201_CREATED)
def create_tag(payload: TagCreate, db: Session = Depends(get_db)):
    tag = TagModel(
        user_id=payload.userId,
        movie_id=payload.movieId,
        tag=payload.tag,
        timestamp=payload.timestamp,
    )
    db.add(tag)
    db.commit()
    db.refresh(tag)
    return serialize_tag(tag)


@app.put("/tags/{tag_id}", response_model=TagResponse)
def update_tag(tag_id: int, payload: TagUpdate, db: Session = Depends(get_db)):
    tag = db.query(TagModel).filter(TagModel.id == tag_id).first()
    if tag is None:
        raise HTTPException(status_code=404, detail="Tag not found")

    tag.user_id = payload.userId
    tag.movie_id = payload.movieId
    tag.tag = payload.tag
    tag.timestamp = payload.timestamp
    db.commit()
    db.refresh(tag)
    return serialize_tag(tag)


@app.delete("/tags/{tag_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_tag(tag_id: int, db: Session = Depends(get_db)):
    tag = db.query(TagModel).filter(TagModel.id == tag_id).first()
    if tag is None:
        raise HTTPException(status_code=404, detail="Tag not found")

    db.delete(tag)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
