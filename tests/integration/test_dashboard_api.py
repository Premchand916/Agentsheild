import pytest
from fastapi.testclient import TestClient
from agentshield.main import app

client = TestClient(app)

def test_dashboard_health_endpoint():
    response = client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "operational"
    assert "components" in data
    assert "disk_free_gb" in data

def test_dashboard_stats_endpoint():
    response = client.get("/api/stats")
    assert response.status_code == 200
    data = response.json()
    assert "total_validations" in data
    assert "allowed" in data
    assert "denied" in data
    assert "escalated" in data
    assert "avg_latency_ms" in data
    assert "uptime_seconds" in data

def test_dashboard_events_endpoint():
    response = client.get("/api/events?page=1&page_size=5")
    assert response.status_code == 200
    data = response.json()
    assert "events" in data
    assert "total_count" in data
    assert data["page"] == 1
    assert data["page_size"] == 5

def test_dashboard_threats_endpoint():
    response = client.get("/api/threats")
    assert response.status_code == 200
    data = response.json()
    assert "prompt_injection" in data
    assert "tool_misuse" in data

def test_dashboard_timeseries_endpoint():
    response = client.get("/api/timeseries?buckets=12")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    if len(data) > 0:
        assert "timestamp" in data[0]
        assert "allowed" in data[0]
        assert "denied" in data[0]
        assert "escalated" in data[0]

def test_dashboard_policies_endpoint():
    response = client.get("/api/policies")
    assert response.status_code == 200
    data = response.json()
    assert "content" in data
    assert "path" in data
