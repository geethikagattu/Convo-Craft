from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_empty_chat_question():
    response = client.post("/api/chat", json={"question": "  "})
    assert response.status_code == 400
