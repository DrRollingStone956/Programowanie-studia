from models import TagModel


def test_get_tags_list(client, tags_dataset):
    response = client.get("/tags")
    data = response.json()

    assert response.status_code == 200
    assert len(data) == len(tags_dataset)
    assert data[0]["tag"] == "funny"
    assert data[1]["tag"] == "classic"


def test_get_tag_by_id(client, tags_dataset):
    target = tags_dataset[0]
    response = client.get(f"/tags/{target.id}")
    data = response.json()

    assert response.status_code == 200
    assert data["id"] == target.id
    assert data["userId"] == 2
    assert data["movieId"] == 60756
    assert data["tag"] == "funny"


def test_get_tag_not_found(client, tags_dataset):
    response = client.get("/tags/999")

    assert response.status_code == 404
    assert response.json()["detail"] == "Tag not found"


def test_create_tag(client, setup_database, tags_dataset):
    payload = {"userId": 7, "movieId": 1, "tag": "masterpiece", "timestamp": 1700000500}
    response = client.post("/tags", json=payload)
    data = response.json()

    assert response.status_code == 201
    assert "id" in data
    assert data["userId"] == 7
    assert data["movieId"] == 1
    assert data["tag"] == "masterpiece"
    assert data["timestamp"] == 1700000500

    tag_in_db = setup_database.query(TagModel).filter(TagModel.id == data["id"]).first()
    assert tag_in_db is not None
    assert tag_in_db.tag == "masterpiece"
    assert len(client.get("/tags").json()) == len(tags_dataset) + 1


def test_update_tag(client, setup_database, tags_dataset):
    target = tags_dataset[1]
    payload = {
        "userId": target.user_id,
        "movieId": target.movie_id,
        "tag": "cult-classic",
        "timestamp": 1700000999,
    }
    response = client.put(f"/tags/{target.id}", json=payload)
    data = response.json()

    assert response.status_code == 200
    assert data["id"] == target.id
    assert data["tag"] == "cult-classic"
    assert data["timestamp"] == 1700000999

    setup_database.expire_all()
    updated = setup_database.query(TagModel).filter(TagModel.id == target.id).first()
    assert updated.tag == "cult-classic"
    assert updated.timestamp == 1700000999


def test_update_tag_not_found(client, tags_dataset):
    payload = {"userId": 2, "movieId": 1, "tag": "missing", "timestamp": 1700000000}
    response = client.put("/tags/999", json=payload)

    assert response.status_code == 404
    assert response.json()["detail"] == "Tag not found"


def test_delete_tag(client, setup_database, tags_dataset):
    target_id = tags_dataset[0].id
    response = client.delete(f"/tags/{target_id}")
    assert response.status_code == 204

    assert (
        setup_database.query(TagModel).filter(TagModel.id == target_id).first() is None
    )
    assert client.get(f"/tags/{target_id}").status_code == 404
    assert len(client.get("/tags").json()) == len(tags_dataset) - 1


def test_delete_tag_not_found(client, tags_dataset):
    response = client.delete("/tags/999")

    assert response.status_code == 404
    assert response.json()["detail"] == "Tag not found"
