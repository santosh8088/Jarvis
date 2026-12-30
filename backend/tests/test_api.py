from fastapi.testclient import TestClient
from app.main import app, store

def test_health_endpoint():
    response = TestClient(app).get("/api/v1/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"

def test_conversation_store_round_trip():
    conversation_id = "test-conversation"
    store.add_message(conversation_id, "user", "Hello JARVIS")
    messages = store.get_messages(conversation_id)
    assert messages[-1]["role"] == "user"
    assert messages[-1]["content"] == "Hello JARVIS"

def test_chat_rejects_empty_message():
    response = TestClient(app).post("/api/v1/chat", json={"message": ""})
    assert response.status_code == 422
