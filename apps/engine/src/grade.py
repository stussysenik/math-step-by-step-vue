"""Grade a student's answer against the engine's verified solution.

The grader checks mathematics, never form: an algebra value has to zero the
equation and account for every root; an ODE answer has to differentiate into the
slope. Answers are untrusted input and go through the same expression whitelist
as problems. Nothing here grants a badge — the expected answer still comes from
the engine adapter that proved it.
"""

from __future__ import annotations

import re

import sympy as sp

from engine import Refusal, _sympify_side, validate_expression
from ode import compute as solve_ode
from ode import form

_SPLIT = re.compile(r"[,;]|\bor\b")
_LEAD = re.compile(r"^\s*[A-Za-z]\w*\s*=\s*")
_CONSTANT = re.compile(r"\bC_?1\b")


def _refused(reason: str) -> dict:
    return {
        "correct": False,
        "expected": None,
        "reason": reason,
        "badge": "refused",
    }


def _parse_answer(text: str) -> sp.Expr:
    """Read one answer expression; `C1` is the one constant a student may type."""
    src = _CONSTANT.sub("c", (text or "").strip())
    return _sympify_side(validate_expression(src))


def _values(text: str) -> list[sp.Expr] | None:
    parts = [part.strip() for part in _SPLIT.split(text or "") if part.strip()]
    if not parts:
        return None
    values = []
    for part in parts:
        try:
            values.append(_parse_answer(_LEAD.sub("", part)))
        except (Refusal, sp.SympifyError, TypeError, ValueError):
            return None
    return values


def _algebra(problem: str, answer: str) -> dict:
    sides = problem.split("=")
    if len(sides) != 2:
        return _refused("no equation to solve")
    try:
        expr = _sympify_side(validate_expression(sides[0])) - _sympify_side(
            validate_expression(sides[1])
        )
    except (Refusal, sp.SympifyError, TypeError, ValueError) as exc:
        return _refused(str(exc) if isinstance(exc, Refusal) else "unparseable problem")

    symbols = sorted(expr.free_symbols, key=lambda item: item.name)
    if len(symbols) != 1:
        return _refused("ambiguous target")
    symbol = symbols[0]
    try:
        expected = sp.solve(sp.Eq(expr, 0), symbol)
    except (NotImplementedError, TypeError, ValueError):
        return _refused("unsupported problem")
    if not expected:
        return _refused("the engine has no verified solution")

    values = _values(answer)
    if values is None:
        return _refused("unreadable answer")
    distinct = {str(sp.simplify(value)) for value in values}
    if len(distinct) != len(values):
        return _refused("the same solution was given twice")
    for value in values:
        try:
            residual = sp.simplify(expr.subs(symbol, value))
        except (TypeError, ValueError):
            return _refused("unreadable answer")
        if residual != 0:
            return {
                "correct": False,
                "expected": ", ".join(str(item) for item in expected),
                "reason": f"{symbol} = {value} does not satisfy the equation",
                "badge": "checked",
            }
    if len(values) != len(expected):
        return {
            "correct": False,
            "expected": ", ".join(str(item) for item in expected),
            "reason": f"{len(expected)} solution{'' if len(expected) == 1 else 's'} expected,"
            f" {len(values)} given",
            "badge": "checked",
        }
    return {
        "correct": True,
        "expected": ", ".join(str(item) for item in expected),
        "reason": None,
        "badge": "checked",
    }


def _ode(problem: str, answer: str) -> dict:
    solved = solve_ode(problem)
    if solved["badge"] != "verified":
        return _refused(solved.get("reason") or "the engine has no verified solution")
    try:
        x, y, slope = form(problem)
        candidate = _parse_answer(answer)
    except (Refusal, sp.SympifyError, TypeError, ValueError) as exc:
        return _refused(str(exc) if isinstance(exc, Refusal) else "unreadable answer")
    try:
        residual = sp.simplify(sp.diff(candidate, x) - slope.subs(y, candidate))
    except (TypeError, ValueError):
        return _refused("unreadable answer")
    if residual != 0:
        return {
            "correct": False,
            "expected": solved["answer"],
            "reason": "substituting the answer back does not reproduce the slope",
            "badge": "checked",
        }
    return {"correct": True, "expected": solved["answer"], "reason": None, "badge": "checked"}


def check(problem: str, answer: str) -> dict:
    """One full verdict: correct, the engine's answer, and a reason when wrong."""
    text = (problem or "").strip()
    if not text:
        return _refused("empty problem")
    if not (answer or "").strip():
        return _refused("empty answer")
    differential = re.search(r"dy\s*/\s*dx|y\s*'", text) is not None
    verdict = _ode(text, answer) if differential else _algebra(text, answer)
    return {"problem": text, "answer": (answer or "").strip(), **verdict}
