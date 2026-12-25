from fastapi.testclient import TestClient

from app import main, store


def test_health_is_public_but_agent_api_requires_token(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "DB_PATH", tmp_path / "agent.sqlite3")
    monkeypatch.setattr(main, "AGENT_ACCESS_TOKEN", "test-secret")
    with TestClient(main.app) as client:
        assert client.get("/health").status_code == 200
        assert client.get("/memory").status_code == 401
        assert client.get("/memory", headers={"Authorization": "Bearer test-secret"}).status_code == 200
        assert client.get("/auth/check", headers={"Authorization": "Bearer test-secret"}).json() == {"authenticated": True}


def test_chat_uses_model_and_returns_response(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "DB_PATH", tmp_path / "agent.sqlite3")
    monkeypatch.setattr(main, "AGENT_ACCESS_TOKEN", "test-secret")
    monkeypatch.setattr(main, "chat", lambda messages: "Hello from Deep Dive")
    with TestClient(main.app) as client:
        response = client.post("/agent/chat", json={"message": "Hello"},
                               headers={"Authorization": "Bearer test-secret"})
        assert response.status_code == 200
        assert response.json()["response"] == "Hello from Deep Dive"
