"""Tests for the FastAPI app."""

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_index_serves_demo_page():
    response = client.get("/")
    assert response.status_code == 200
    assert "Polynomial Factorization Tutor" in response.text
    assert "Diagnose my attempt" in response.text


def test_factor_endpoint():
    response = client.post("/factor", json={"expression": "x^2 - 5x + 6"})
    assert response.status_code == 200
    data = response.json()
    assert data["factored"] == "(x - 3)*(x - 2)"
    assert data["degree"] == 2


def test_factor_endpoint_rejects_bad_expression():
    response = client.post("/factor", json={"expression": "sin(x)"})
    assert response.status_code == 400


def test_diagnose_endpoint_sign_error():
    response = client.post(
        "/diagnose",
        json={"problem": "x^2 - 5x + 6", "attempt": "(x+2)(x+3)"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["is_correct"] is False
    assert data["misconception"] == "sign_error"
    assert data["correct_factorization"] == "(x - 3)*(x - 2)"


def test_diagnose_endpoint_correct():
    response = client.post(
        "/diagnose",
        json={"problem": "x^2 - 9", "attempt": "(x-3)(x+3)"},
    )
    assert response.status_code == 200
    assert response.json()["is_correct"] is True
