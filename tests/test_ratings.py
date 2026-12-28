from models import RatingModel


def test_get_ratings_list(client, ratings_dataset):
    response = client.get("/ratings")
    data = response.json()

    assert response.status_code == 200
    assert len(data) == len(ratings_dataset)
    assert data[0]["userId"] == 1
    assert data[0]["movieId"] == 1
    assert data[0]["rating"] == 4.0


def test_get_rating_by_id(client, ratings_dataset):
    target = ratings_dataset[1]
    response = client.get(f"/ratings/{target.id}")
    data = response.json()

    assert response.status_code == 200
    assert data["id"] == target.id
    assert data["userId"] == target.user_id
    assert data["movieId"] == target.movie_id
    assert data["rating"] == 3.5


def test_get_rating_not_found(client, ratings_dataset):
    response = client.get("/ratings/999")

    assert response.status_code == 404
    assert response.json()["detail"] == "Rating not found"


def test_create_rating(client, setup_database, ratings_dataset):
    payload = {"userId": 10, "movieId": 5, "rating": 4.5, "timestamp": 1700000000}
    response = client.post("/ratings", json=payload)
    data = response.json()

    assert response.status_code == 201
    assert "id" in data
    assert data["userId"] == 10
    assert data["movieId"] == 5
    assert data["rating"] == 4.5
    assert data["timestamp"] == 1700000000

    rating_in_db = (
        setup_database.query(RatingModel).filter(RatingModel.id == data["id"]).first()
    )
    assert rating_in_db is not None
    assert rating_in_db.rating == 4.5
    assert len(client.get("/ratings").json()) == len(ratings_dataset) + 1


def test_update_rating(client, setup_database, ratings_dataset):
    target = ratings_dataset[0]
    payload = {
        "userId": target.user_id,
        "movieId": target.movie_id,
        "rating": 2.5,
        "timestamp": 1700000123,
    }
    response = client.put(f"/ratings/{target.id}", json=payload)
    data = response.json()

    assert response.status_code == 200
    assert data["id"] == target.id
    assert data["rating"] == 2.5
    assert data["timestamp"] == 1700000123

    setup_database.expire_all()
    updated = (
        setup_database.query(RatingModel).filter(RatingModel.id == target.id).first()
    )
    assert updated.rating == 2.5
    assert updated.timestamp == 1700000123


def test_update_rating_not_found(client, ratings_dataset):
    payload = {"userId": 1, "movieId": 1, "rating": 3.0, "timestamp": 1700000000}
    response = client.put("/ratings/999", json=payload)

    assert response.status_code == 404
    assert response.json()["detail"] == "Rating not found"


def test_delete_rating(client, setup_database, ratings_dataset):
    target_id = ratings_dataset[0].id
    response = client.delete(f"/ratings/{target_id}")
    assert response.status_code == 204

    assert (
        setup_database.query(RatingModel).filter(RatingModel.id == target_id).first()
        is None
    )
    assert client.get(f"/ratings/{target_id}").status_code == 404
    assert len(client.get("/ratings").json()) == len(ratings_dataset) - 1


def test_delete_rating_not_found(client, ratings_dataset):
    response = client.delete("/ratings/999")

    assert response.status_code == 404
    assert response.json()["detail"] == "Rating not found"
