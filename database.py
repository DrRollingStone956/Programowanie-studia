from pathlib import Path

from sqlalchemy import (
    ForeignKey,
    Index,
    Integer,
    String,
    create_engine,
    event,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker

DATABASE_PATH = Path(__file__).parent / "database" / "movies.db"
DATABASE_URL = f"sqlite:///{DATABASE_PATH}"

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False},
)


@event.listens_for(engine, "connect")
def _set_sqlite_pragma(dbapi_connection, connection_record) -> None:
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


class Base(DeclarativeBase):
    pass


class MovieRow(Base):
    __tablename__ = "movies"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    title: Mapped[str] = mapped_column(String, nullable=False)
    genres: Mapped[str] = mapped_column(String, nullable=False)


class LinkRow(Base):
    __tablename__ = "links"

    movie_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("movies.id"),
        primary_key=True,
    )
    imdb_id: Mapped[str] = mapped_column(String, nullable=False)
    tmdb_id: Mapped[int | None] = mapped_column(Integer, nullable=True)


class RatingRow(Base):
    __tablename__ = "ratings"
    __table_args__ = (Index("ratings_movie_id", "movie_id"),)

    user_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    movie_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("movies.id"),
        primary_key=True,
    )
    rating: Mapped[float] = mapped_column(nullable=False)
    timestamp: Mapped[int] = mapped_column(Integer, nullable=False)


class TagRow(Base):
    __tablename__ = "tags"
    __table_args__ = (
        Index("tags_movie_id", "movie_id"),
        Index("tags_tag", "tag"),
    )

    user_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    movie_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("movies.id"),
        primary_key=True,
    )
    tag: Mapped[str] = mapped_column(String, primary_key=True)
    timestamp: Mapped[int] = mapped_column(Integer, primary_key=True)


def get_db():
    db: Session = SessionLocal()
    try:
        yield db
    finally:
        db.close()
