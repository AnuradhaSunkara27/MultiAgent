"""
Integration tests for FastAPI REST API endpoints.
"""

import pytest
from fastapi.testclient import TestClient
from app.api.main import app


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def test_health_endpoint(client):
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert "status" in data
    assert "database" in data
    assert "llm_provider" in data


def test_schema_endpoint(client):
    response = client.get("/schema")
    assert response.status_code == 200
    data = response.json()
    assert "tables" in data
    assert len(data["tables"]) == 6
    assert "products" in data["tables"]
    assert "orders" in data["tables"]


def test_query_endpoint(client):
    payload = {"question": "What are the top 5 best-selling products?"}
    response = client.post("/query", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["question"] == payload["question"]
    assert data["sql_query"] is not None
    assert data["is_valid"] is True
    assert data["row_count"] > 0
    assert len(data["results"]) > 0
    assert data["explanation"] is not None
    assert data["workflow_status"] == "COMPLETED"


def test_history_endpoint(client):
    # After a query, history should have recorded it
    response = client.get("/history")
    assert response.status_code == 200
    history = response.json()
    assert isinstance(history, list)
    assert len(history) >= 1


def test_metrics_endpoint(client):
    response = client.get("/metrics")
    assert response.status_code == 200
    metrics = response.json()
    assert "total_queries" in metrics
    assert "success_rate_percent" in metrics
    assert metrics["total_queries"] >= 1
