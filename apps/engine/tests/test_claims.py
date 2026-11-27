from claims import check


def test_algebra_claim_routes_to_the_solver():
    result = check("algebra", {"problem": "3*x + 5 = 11"}, "fastest")
    assert result["badge"] == "verified"
    assert result["domain"] == "algebra"
    assert result["answer"] == "2"
    assert result["step_count"] == 2


def test_calculus_claim_routes_to_the_calculus_adapter():
    result = check("calculus", {"expression": "x**2", "kind": "diff"})
    assert result["badge"] == "verified"
    assert result["domain"] == "calculus"
    assert result["answer"] == "2*x"


def test_unknown_domain_is_a_full_refusal():
    result = check("geometry", {})
    assert result["badge"] == "refused"
    assert result["reason"] == "unknown domain"
    assert result["steps"] == []
    assert result["step_count"] == 0


def test_missing_expression_refuses_instead_of_crashing():
    result = check("calculus", {})
    assert result["badge"] == "refused"
