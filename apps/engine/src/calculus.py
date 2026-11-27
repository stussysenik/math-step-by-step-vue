"""Second domain adapter: calculus claims.

Shows the universal seam — a different checker and different claim language, but the
same full-answer shape as the algebra adapter.
"""

from __future__ import annotations

import sympy as sp

from engine import ENGINE_VERSION, Refusal, _sympify_side, validate_expression

KINDS = ("diff", "integrate")


def _refused(expression: str, kind: str, mode: str, reason: str) -> dict:
    return {
        "task": "compute",
        "kind": kind,
        "expression": expression,
        "mode": mode,
        "answer": None,
        "steps": [],
        "step_count": 0,
        "badge": "refused",
        "reason": reason,
        "engine_version": ENGINE_VERSION,
    }


def compute(expression: str, kind: str = "diff", variable: str = "x", mode: str = "clearest") -> dict:
    """Return one complete, cross-checked calculus answer."""
    text = (expression or "").strip()
    if kind not in KINDS:
        return _refused(text, kind, mode, "unknown kind")
    if mode not in ("clearest", "fastest"):
        return _refused(text, kind, mode, "unknown mode")
    if not text:
        return _refused(text, kind, mode, "empty expression")
    if variable not in ("x", "y", "t"):
        return _refused(text, kind, mode, "unsupported variable")
    try:
        expr = _sympify_side(validate_expression(text))
    except Refusal as exc:
        return _refused(text, kind, mode, str(exc))
    except (sp.SympifyError, TypeError, ValueError):
        return _refused(text, kind, mode, "unparseable expression")

    symbol = sp.Symbol(variable)
    try:
        if kind == "diff":
            result = sp.diff(expr, symbol)
            # Inverse operation; an antiderivative may differ by a constant, so
            # the residual only has to be constant (its derivative is zero).
            residual = sp.simplify(sp.integrate(result, symbol) - expr)
            verified = getattr(sp.diff(residual, symbol), "is_zero", False)
        else:
            result = sp.integrate(expr, symbol)
            # Differentiating the antiderivative must return the integrand exactly.
            residual = sp.simplify(sp.diff(result, symbol) - expr)
            verified = getattr(residual, "is_zero", False)
    except (NotImplementedError, TypeError, ValueError):
        return _refused(text, kind, mode, "unsupported problem")

    if not verified:
        return _refused(text, kind, mode, "verification failed")

    verb = "Differentiate" if kind == "diff" else "Integrate"
    noun = "derivative" if kind == "diff" else "antiderivative"
    claims = (
        [(f"{verb} with SymPy", f"{noun} = {result}"), ("Differentiate the inverse to check", "residual = 0")]
        if mode == "fastest"
        else [
            (f"Read the expression", f"{expr}"),
            (f"Apply the {noun} rule", f"{noun} = {result}"),
            ("Run the inverse check", "residual = 0"),
        ]
    )
    steps = [
        {"index": i, "claim": claim, "check": check, "tool": "sympy", "badge": "verified"}
        for i, (claim, check) in enumerate(claims, start=1)
    ]
    return {
        "task": "compute",
        "kind": kind,
        "expression": text,
        "mode": mode,
        "answer": str(result),
        "steps": steps,
        "step_count": len(steps),
        "badge": "verified",
        "engine_version": ENGINE_VERSION,
    }
