from fastapi.testclient import TestClient

from app import app
from grade import check

client = TestClient(app)


def test_correct_linear_answer():
    body = check("3*x + 5 = 11", "2")
    assert body["correct"] is True
    assert body["badge"] == "checked"
    assert body["reason"] is None


def test_answer_for_another_equation_is_wrong():
    body = check("3*x + 5 = 11", "3")
    assert body["correct"] is False
    assert "does not satisfy" in body["reason"]
    assert body["expected"] == "2"


def test_missing_root_is_reported():
    body = check("x**2 - 5*x + 6 = 0", "2")
    assert body["correct"] is False
    assert "2 solutions expected" in body["reason"]


def test_both_roots_in_any_order():
    assert check("x**2 - 5*x + 6 = 0", "3, 2")["correct"] is True


def test_assignment_form_is_accepted():
    assert check("2*x = 8", "x = 4")["correct"] is True


def test_duplicate_root_is_refused():
    body = check("x**2 - 5*x + 6 = 0", "2, 2")
    assert body["correct"] is False
    assert "twice" in body["reason"]


def test_unreadable_answer_is_refused_not_guessed():
    body = check("2*x = 8", "__import__('os')")
    assert body["correct"] is False
    assert body["badge"] == "refused"


def test_ode_answer_is_checked_by_substitution():
    assert check("y' + y = x", "C1*exp(-x) + x - 1")["correct"] is True
    assert check("y' = x*y", "C1*exp(x**2/2)")["correct"] is True


def test_wrong_ode_answer_is_reported():
    body = check("y' + y = x", "x")
    assert body["correct"] is False
    assert "slope" in body["reason"]


def test_check_route():
    response = client.post("/check", json={"problem": "3*x + 5 = 11", "answer": "2"})
    assert response.status_code == 200
    assert response.json()["correct"] is True


def test_section_route_filters():
    items = client.get("/problems", params={"section": "1.3"}).json()["items"]
    assert items and all(item["section"] == "1.3" for item in items)
