from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_health():
    res = client.get("/health")
    assert res.status_code == 200
    assert "status" in res.json()

def test_analyze_text_validation():
    res = client.post("/api/v1/analyze-text", json={"transcript": ""})
    assert res.status_code in (400, 422)
