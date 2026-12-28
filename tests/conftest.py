import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

# Zapewnia import modułów z katalogu głównego projektu
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import z1
from database import Base, get_db
from models import LinkModel, MovieModel, RatingModel, TagModel


@pytest.fixture(scope="function")
def setup_database():
    """Tworzy czystą bazę SQLite w pamięci dla każdego testu."""
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


@pytest.fixture(scope="function")
def client(setup_database, monkeypatch):
    """Zwraca TestClient FastAPI podpięty pod testową bazę SQLite w pamięci."""
    # Wyłącza połączenie z RabbitMQ podczas testów integracyjnych API
    monkeypatch.setattr(z1, "publish_movies_message", lambda: None)

    def override_get_db():
        yield setup_database

    z1.app.dependency_overrides[get_db] = override_get_db
    try:
        yield TestClient(z1.app)
    finally:
        z1.app.dependency_overrides.clear()


@pytest.fixture(scope="function")
def movies_dataset(setup_database):
    items = [
        MovieModel(id=1, title="Toy Story (1995)", genres="Adventure|Animation|Comedy"),
        MovieModel(id=2, title="Jumanji (1995)", genres="Adventure|Children|Fantasy"),
    ]
    setup_database.add_all(items)
    setup_database.commit()
    return items


@pytest.fixture(scope="function")
def links_dataset(setup_database):
    items = [
        LinkModel(movie_id=1, imdb_id="0114709", tmdb_id=862),
        LinkModel(movie_id=2, imdb_id="0113497", tmdb_id=8844),
    ]
    setup_database.add_all(items)
    setup_database.commit()
    return items


@pytest.fixture(scope="function")
def ratings_dataset(setup_database):
    items = [
        RatingModel(user_id=1, movie_id=1, rating=4.0, timestamp=964982703),
        RatingModel(user_id=1, movie_id=2, rating=3.5, timestamp=964982800),
        RatingModel(user_id=2, movie_id=1, rating=5.0, timestamp=964982900),
    ]
    setup_database.add_all(items)
    setup_database.commit()
    for item in items:
        setup_database.refresh(item)
    return items


@pytest.fixture(scope="function")
def tags_dataset(setup_database):
    items = [
        TagModel(user_id=2, movie_id=60756, tag="funny", timestamp=1445714994),
        TagModel(user_id=2, movie_id=60756, tag="classic", timestamp=1445714996),
    ]
    setup_database.add_all(items)
    setup_database.commit()
    for item in items:
        setup_database.refresh(item)
    return items
