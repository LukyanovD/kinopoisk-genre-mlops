import pytest
from fastapi.testclient import TestClient

from app import app
from text_preprocessing import lemmatize, preprocess

GENRES = {"драма", "триллер", "боевик", "фантастика", "мультфильм"}


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as test_client:
        yield test_client


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_predict(client):
    response = client.post(
        "/predict",
        json={"description": "Экипаж корабля летит к далёкой планете."},
    )

    assert response.status_code == 200
    result = response.json()
    assert set(result) == {"genre", "model_version"}
    assert result["genre"] in GENRES
    assert result["model_version"] == client.get("/health").json()["model_version"]


def test_predict_rejects_blank_description(client):
    response = client.post("/predict", json={"description": "   "})
    assert response.status_code == 422


def test_docs(client):
    assert client.get("/docs").status_code == 200


def test_preprocessing():
    cleaned = preprocess("  ГЕРОЙ — в городе!  ")
    assert cleaned == "герой в городе"
    assert lemmatize(cleaned) == ["герой", "город"]
