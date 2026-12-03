from fastapi.testclient import TestClient

from resumematch_ai.api import app


def test_public_sample(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "gsk_test_key")
    monkeypatch.setenv("PUBLIC_DEMO", "1")

    with TestClient(app) as client:
        response = client.get("/api/v1/sample")

    assert response.status_code == 200
    assert len(response.json()["results"]) == 5
    assert not response.json()["errors"]


def test_live_analysis_requires_token(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "gsk_test_key")
    monkeypatch.setenv("PUBLIC_DEMO", "1")
    monkeypatch.setenv("DEMO_ACCESS_TOKEN", "test-token")

    with TestClient(app) as client:
        response = client.post("/api/v1/analyze")

    assert response.status_code == 401


def test_live_analysis_with_invalid_token(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "gsk_test_key")
    monkeypatch.setenv("PUBLIC_DEMO", "1")
    monkeypatch.setenv("DEMO_ACCESS_TOKEN", "test-token")

    with TestClient(app) as client:
        response = client.post(
            "/api/v1/analyze",
            headers={"X-Demo-Token": "incorrect"},
        )

    assert response.status_code == 401


def test_live_analysis_disabled_without_token(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "gsk_test_key")
    monkeypatch.setenv("PUBLIC_DEMO", "1")
    monkeypatch.setenv("DEMO_ACCESS_TOKEN", "")

    with TestClient(app) as client:
        response = client.post("/api/v1/analyze")

    assert response.status_code == 403
