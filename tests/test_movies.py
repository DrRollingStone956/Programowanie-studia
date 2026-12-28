from models import MovieModel


def test_get_movies_list(client, movies_dataset):
    response = client.get("/movies")
    data = response.json()

    assert response.status_code == 200
    assert len(data) == len(movies_dataset)
    assert data[0]["id"] == 1
    assert data[0]["title"] == "Toy Story (1995)"
    assert data[0]["genres"] == ["Adventure", "Animation", "Comedy"]


def test_get_movie_by_id(client, movies_dataset):
    response = client.get("/movies/2")
    data = response.json()

    assert response.status_code == 200
    assert data["id"] == 2
    assert data["title"] == "Jumanji (1995)"
    assert "Fantasy" in data["genres"]


def test_get_movie_not_found(client, movies_dataset):
    response = client.get("/movies/999")

    assert response.status_code == 404
    assert response.json()["detail"] == "Movie not found"


def test_create_movie(client, setup_database, movies_dataset):
    payload = {
        "id": 3,
        "title": "Grumpier Old Men (1995)",
        "genres": ["Comedy", "Romance"],
    }
    response = client.post("/movies", json=payload)
    data = response.json()

    assert response.status_code == 201
    assert data == payload

    movie_in_db = setup_database.query(MovieModel).filter(MovieModel.id == 3).first()
    assert movie_in_db is not None
    assert movie_in_db.title == "Grumpier Old Men (1995)"
    assert movie_in_db.genres == "Comedy|Romance"


def test_create_movie_duplicate_conflict(client, movies_dataset):
    payload = {"id": 1, "title": "Duplicate", "genres": ["Drama"]}
    response = client.post("/movies", json=payload)

    assert response.status_code == 409
    assert "already exists" in response.json()["detail"]


def test_update_movie(client, setup_database, movies_dataset):
    payload = {
        "title": "Toy Story Remastered (1995)",
        "genres": ["Animation", "Family"],
    }
    response = client.put("/movies/1", json=payload)
    data = response.json()

    assert response.status_code == 200
    assert data["id"] == 1
    assert data["title"] == payload["title"]
    assert data["genres"] == payload["genres"]

    setup_database.expire_all()
    updated = setup_database.query(MovieModel).filter(MovieModel.id == 1).first()
    assert updated.title == "Toy Story Remastered (1995)"
    assert updated.genres == "Animation|Family"


def test_update_movie_not_found(client, movies_dataset):
    response = client.put("/movies/999", json={"title": "Ghost", "genres": ["Horror"]})

    assert response.status_code == 404
    assert response.json()["detail"] == "Movie not found"


def test_delete_movie(client, setup_database, movies_dataset):
    response = client.delete("/movies/1")
    assert response.status_code == 204

    assert setup_database.query(MovieModel).filter(MovieModel.id == 1).first() is None
    get_after_delete = client.get("/movies/1")
    assert get_after_delete.status_code == 404
    assert len(client.get("/movies").json()) == len(movies_dataset) - 1


def test_delete_movie_not_found(client, movies_dataset):
    response = client.delete("/movies/999")

    assert response.status_code == 404
    assert response.json()["detail"] == "Movie not found"
