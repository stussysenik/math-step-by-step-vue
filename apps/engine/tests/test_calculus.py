from calculus import compute
from sources import load_sources


def test_differentiate_is_verified_with_constant_term():
    result = compute("x**2 + 1", "diff", "x", "clearest")
    assert result["badge"] == "verified"
    assert result["answer"] == "2*x"
    assert result["step_count"] == 3


def test_integrate_is_verified():
    result = compute("2*x", "integrate", "x", "fastest")
    assert result["badge"] == "verified"
    assert result["answer"] == "x**2"
    assert result["step_count"] == 2


def test_caret_is_read_as_a_power():
    result = compute("x^2 + 1", "diff", "x", "clearest")
    assert result["badge"] == "verified"
    assert result["answer"] == "2*x"


def test_unknown_kind_is_a_full_refusal():
    result = compute("x**2", "limit")
    assert result["badge"] == "refused"
    assert result["steps"] == []
    assert result["step_count"] == 0
    assert result["reason"] == "unknown kind"


def test_unsafe_expression_is_refused():
    result = compute("__import__('os')", "diff")
    assert result["badge"] == "refused"
    assert result["reason"] == "unsafe expression"


def test_source_registry_has_pointer_and_decision():
    items = load_sources()
    assert len(items) >= 8
    assert all(item["pointer"] for item in items)
    assert all(item["decision"] for item in items)
