from fastapi.testclient import TestClient

from app import app

client = TestClient(app)


def test_health_reports_engine_version():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["ok"] is True
    assert response.json()["engine_version"] == "0.1.0"


def test_solve_returns_one_complete_answer():
    response = client.post("/solve", json={"problem": "3*x + 5 = 11", "mode": "clearest"})
    assert response.status_code == 200
    body = response.json()
    assert body["badge"] == "verified"
    assert body["step_count"] == 4
    assert body["answer"] == "2"


def test_unknown_mode_is_422_not_a_fallback():
    response = client.post("/solve", json={"problem": "3*x + 5 = 11", "mode": "brief"})
    assert response.status_code == 422


def test_problems_route_returns_the_seed_corpus():
    response = client.get("/problems")
    assert response.status_code == 200
    items = response.json()["items"]
    assert len(items) >= 8
    assert items[0]["source"]["pointer"]


def test_unknown_problem_is_404():
    assert client.get("/problems/missing").status_code == 404


def test_sources_route_returns_the_registry():
    response = client.get("/sources")
    assert response.status_code == 200
    items = response.json()["items"]
    assert len(items) >= 8
    assert any(item["decision"] == "blocked" for item in items)


def test_compute_route_differentiates():
    response = client.post(
        "/compute",
        json={"expression": "x**3", "kind": "diff", "variable": "x", "mode": "clearest"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["badge"] == "verified"
    assert body["answer"] == "3*x**2"


def test_compute_rejects_unknown_kind():
    response = client.post("/compute", json={"expression": "x**3", "kind": "limit"})
    assert response.status_code == 422


def test_claim_route_accepts_any_domain():
    response = client.post(
        "/claim",
        json={"domain": "algebra", "payload": {"problem": "2*x = 8"}, "mode": "clearest"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["badge"] == "verified"
    assert body["domain"] == "algebra"
    assert body["step_count"] == 4
