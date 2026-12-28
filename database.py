import csv
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

BASE_DIR = Path(__file__).parent
CSV_DIR = BASE_DIR / "database"
SQLALCHEMY_DATABASE_URL = f"sqlite:///{BASE_DIR / 'movies.db'}"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def seed_database_from_csv(db) -> None:
    """Ładuje dane z plików CSV, jeśli odpowiednie tabele są puste."""
    from models import LinkModel, MovieModel, RatingModel, TagModel

    if db.query(MovieModel).first() is None:
        movies_csv = CSV_DIR / "movies.csv"
        if movies_csv.exists():
            with movies_csv.open("r", encoding="utf-8", newline="") as f:
                rows = [
                    {
                        "id": int(row["movieId"]),
                        "title": row["title"],
                        "genres": row["genres"],
                    }
                    for row in csv.DictReader(f)
                ]
            db.bulk_insert_mappings(MovieModel, rows)
            db.commit()

    if db.query(LinkModel).first() is None:
        links_csv = CSV_DIR / "links.csv"
        if links_csv.exists():
            with links_csv.open("r", encoding="utf-8", newline="") as f:
                rows = [
                    {
                        "movie_id": int(row["movieId"]),
                        "imdb_id": row["imdbId"],
                        "tmdb_id": int(row["tmdbId"]) if row["tmdbId"] else None,
                    }
                    for row in csv.DictReader(f)
                ]
            db.bulk_insert_mappings(LinkModel, rows)
            db.commit()

    if db.query(RatingModel).first() is None:
        ratings_csv = CSV_DIR / "ratings.csv"
        if ratings_csv.exists():
            with ratings_csv.open("r", encoding="utf-8", newline="") as f:
                rows = [
                    {
                        "user_id": int(row["userId"]),
                        "movie_id": int(row["movieId"]),
                        "rating": float(row["rating"]),
                        "timestamp": int(row["timestamp"]),
                    }
                    for row in csv.DictReader(f)
                ]
            db.bulk_insert_mappings(RatingModel, rows)
            db.commit()

    if db.query(TagModel).first() is None:
        tags_csv = CSV_DIR / "tags.csv"
        if tags_csv.exists():
            with tags_csv.open("r", encoding="utf-8", newline="") as f:
                rows = [
                    {
                        "user_id": int(row["userId"]),
                        "movie_id": int(row["movieId"]),
                        "tag": row["tag"],
                        "timestamp": int(row["timestamp"]),
                    }
                    for row in csv.DictReader(f)
                ]
            db.bulk_insert_mappings(TagModel, rows)
            db.commit()


def init_db() -> None:
    import models  # noqa: F401  (rejestracja modeli w Base.metadata)

    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_database_from_csv(db)
    finally:
        db.close()
