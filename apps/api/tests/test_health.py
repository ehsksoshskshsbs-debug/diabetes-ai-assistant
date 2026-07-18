from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_health_live() -> None:
    response = client.get("/health/live")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_knowledge_stats_exposes_capacity_not_fake_published_count() -> None:
    response = client.get("/api/knowledge/stats")
    payload = response.json()
    assert payload["capacity"] == 500_000
    assert 0 < payload["published"] < payload["capacity"]
