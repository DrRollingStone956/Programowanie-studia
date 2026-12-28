from models import LinkModel


def test_get_links_list(client, links_dataset):
    response = client.get("/links")
    data = response.json()

    assert response.status_code == 200
    assert len(data) == len(links_dataset)
    assert data[0]["movieId"] == 1
    assert data[0]["imdbId"] == "0114709"
    assert data[0]["tmdbId"] == 862


def test_get_link_by_movie_id(client, links_dataset):
    response = client.get("/links/2")
    data = response.json()

    assert response.status_code == 200
    assert data["movieId"] == 2
    assert data["imdbId"] == "0113497"
    assert data["tmdbId"] == 8844


def test_get_link_not_found(client, links_dataset):
    response = client.get("/links/999")

    assert response.status_code == 404
    assert response.json()["detail"] == "Link not found"


def test_create_link(client, setup_database, links_dataset):
    payload = {"movieId": 3, "imdbId": "0113228", "tmdbId": 15602}
    response = client.post("/links", json=payload)
    data = response.json()

    assert response.status_code == 201
    assert data == payload

    link_in_db = setup_database.query(LinkModel).filter(LinkModel.movie_id == 3).first()
    assert link_in_db is not None
    assert link_in_db.imdb_id == "0113228"
    assert link_in_db.tmdb_id == 15602


def test_create_link_duplicate_conflict(client, links_dataset):
    payload = {"movieId": 1, "imdbId": "0000001", "tmdbId": 1}
    response = client.post("/links", json=payload)

    assert response.status_code == 409
    assert "already exists" in response.json()["detail"]


def test_update_link(client, setup_database, links_dataset):
    payload = {"imdbId": "9999999", "tmdbId": 12345}
    response = client.put("/links/1", json=payload)
    data = response.json()

    assert response.status_code == 200
    assert data["movieId"] == 1
    assert data["imdbId"] == "9999999"
    assert data["tmdbId"] == 12345

    setup_database.expire_all()
    updated = setup_database.query(LinkModel).filter(LinkModel.movie_id == 1).first()
    assert updated.imdb_id == "9999999"
    assert updated.tmdb_id == 12345


def test_update_link_not_found(client, links_dataset):
    response = client.put("/links/999", json={"imdbId": "0000000", "tmdbId": None})

    assert response.status_code == 404
    assert response.json()["detail"] == "Link not found"


def test_delete_link(client, setup_database, links_dataset):
    response = client.delete("/links/1")
    assert response.status_code == 204

    assert (
        setup_database.query(LinkModel).filter(LinkModel.movie_id == 1).first() is None
    )
    assert client.get("/links/1").status_code == 404
    assert len(client.get("/links").json()) == len(links_dataset) - 1


def test_delete_link_not_found(client, links_dataset):
    response = client.delete("/links/999")

    assert response.status_code == 404
    assert response.json()["detail"] == "Link not found"
