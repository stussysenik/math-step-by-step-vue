from fastapi.testclient import TestClient

from app import app
from ode import compute

client = TestClient(app)


def test_separable_ode_is_verified_by_substitution():
    body = compute("y' = x*y")
    assert body["badge"] == "verified"
    assert "exp(x**2/2)" in body["answer"]
    # A bare y in the answer means dsolve read the unknown as a constant.
    assert "y" not in body["answer"]
    assert body["step_count"] == 4
    assert body["steps"][1]["claim"] == "Separate the variables"


def test_linear_form_is_isolated_before_solving():
    body = compute("y' + y = x")
    assert body["badge"] == "verified"
    assert "exp(-x)" in body["answer"]
    assert body["steps"][0]["check"] == "y' = x - y"
    assert body["steps"][1]["claim"] == "Linear first order"


def test_dy_dx_spelling_is_accepted():
    body = compute("dy/dx = 2*x")
    assert body["badge"] == "verified"
    assert "x**2" in body["answer"]


def test_missing_derivative_refuses_with_a_reason():
    body = compute("3*x + 5 = 11")
    assert body["badge"] == "refused"
    assert body["step_count"] == 0
    assert "derivative" in body["reason"]


def test_claim_route_routes_the_ode_domain():
    response = client.post(
        "/claim",
        json={"domain": "ode", "payload": {"equation": "y' = y"}, "mode": "fastest"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["domain"] == "ode"
    assert body["badge"] == "verified"
    assert body["step_count"] == 2
