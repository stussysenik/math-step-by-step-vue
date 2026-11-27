from engine import solve


def test_empty_problem_is_a_full_refusal():
    result = solve("", "clearest")
    assert result["badge"] == "refused"
    assert result["reason"] == "empty problem"
    assert result["steps"] == []
    assert result["step_count"] == 0


def test_unsafe_expression_is_rejected_before_eval():
    result = solve("__import__('os').system('echo hi') = 1", "clearest")
    assert result["badge"] == "refused"
    assert result["reason"] == "unsafe expression"


def test_two_symbols_refuse_instead_of_guessing_a_target():
    result = solve("x + y = 3", "clearest")
    assert result["badge"] == "refused"
    assert result["reason"] == "ambiguous target"


def test_full_answer_has_verified_steps_and_a_step_count():
    result = solve("3*x + 5 = 11", "clearest")
    assert result["badge"] == "verified"
    assert result["answer"] == "2"
    assert result["step_count"] == len(result["steps"]) == 4
    assert [step["badge"] for step in result["steps"]] == ["verified"] * 4
    assert [step["index"] for step in result["steps"]] == [1, 2, 3, 4]


def test_fastest_has_no_more_steps_than_clearest():
    fastest = solve("3*x + 5 = 11", "fastest")
    clearest = solve("3*x + 5 = 11", "clearest")
    assert fastest["badge"] == clearest["badge"] == "verified"
    assert fastest["step_count"] == 2
    assert fastest["step_count"] <= clearest["step_count"]


def test_caret_is_read_as_a_power_not_xor():
    result = solve("x^2 - 5*x + 6 = 0", "clearest")
    assert result["badge"] == "verified"
    assert result["answer"] == "2, 3"


def test_unknown_mode_is_a_refusal_not_a_silent_fallback():
    result = solve("3*x + 5 = 11", "short")
    assert result["badge"] == "refused"
    assert result["reason"] == "unknown mode"
