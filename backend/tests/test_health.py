"""Tests for health and examples endpoints."""


def test_root_endpoint(client):
    res = client.get("/")
    assert res.status_code == 200
    data = res.json()
    assert data["name"] == "BriefReady API"
    assert data["health"] == "/api/health"


def test_health_endpoint(client):
    res = client.get("/api/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "ok"
    assert "ai_configured" in data
    assert "gemini_api_key" not in str(data).lower()


def test_examples_endpoint_returns_multiple_categories(client):
    res = client.get("/api/examples")
    assert res.status_code == 200
    items = res.json()
    assert len(items) >= 6
    categories = {item["category"] for item in items}
    assert "Website" in categories
    assert "Mobile App" in categories
    assert "E-commerce" in categories
    assert all(item["request_text"] for item in items)
