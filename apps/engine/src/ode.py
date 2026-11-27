"""Third adapter: first-order differential equations.

Two textbook forms arrive as one equation — `y' = f(x, y)` and `y' + p(x)y = q(x)`.
`form()` isolates `y'` once so the solver and the grader share one grammar. The
badge comes from substituting the solution back into the equation, never from the
solver's own claim; a solution that does not check out is refused whole.
"""

from __future__ import annotations

import re

import sympy as sp

from engine import ENGINE_VERSION, Refusal, _sympify_side, validate_expression

_DERIVATIVE = re.compile(r"(?:dy\s*/\s*dx|y\s*')")


def _refused(equation: str, mode: str, reason: str) -> dict:
    return {
        "task": "compute",
        "kind": "ode",
        "equation": equation,
        "mode": mode,
        "answer": None,
        "steps": [],
        "step_count": 0,
        "badge": "refused",
        "reason": reason,
        "engine_version": ENGINE_VERSION,
    }


def _separable(expr: sp.Expr) -> bool:
    """True only when every factor depends on one variable, as x*y does."""
    try:
        parts = sp.Mul.make_args(sp.separatevars(expr, force=True))
    except (TypeError, ValueError):
        return False
    return all(len(factor.free_symbols) <= 1 for factor in parts)


def _normalize(text: str) -> str:
    """`dy/dx` and `y'` both become one token the expression whitelist accepts."""
    text = text.replace("’", "'").replace("′", "'")
    return _DERIVATIVE.sub("yp", text)


def form(equation: str) -> tuple[sp.Symbol, sp.Symbol, sp.Expr]:
    """Parse one equation into `y' = slope`. Raises Refusal, never guesses."""
    normalized = _normalize((equation or "").strip())
    if "yp" not in normalized:
        raise Refusal("no derivative; write y' = ...")
    if normalized.count("=") != 1:
        raise Refusal("no equation to solve")
    left, right = normalized.split("=")
    lhs = _sympify_side(validate_expression(left))
    rhs = _sympify_side(validate_expression(right))

    x, y, yp = sp.symbols("x y yp")
    try:
        slopes = sp.solve(sp.Eq(lhs, rhs), yp)
    except (NotImplementedError, TypeError, ValueError) as exc:
        raise Refusal("unsupported problem") from exc
    if len(slopes) != 1:
        raise Refusal("ambiguous derivative")
    return x, y, sp.simplify(slopes[0])


def compute(equation: str, mode: str = "clearest") -> dict:
    """Return one complete, substitution-checked answer to a first-order ODE."""
    text = (equation or "").strip()
    if mode not in ("clearest", "fastest"):
        return _refused(text, mode, "unknown mode")
    if not text:
        return _refused(text, mode, "empty equation")

    try:
        x, y, slope = form(text)
    except Refusal as exc:
        return _refused(text, mode, str(exc))
    except (sp.SympifyError, TypeError, ValueError):
        return _refused(text, mode, "unparseable equation")

    target = sp.Function("y")(x)
    # The right-hand side must carry y(x), not the bare symbol: a bare symbol is
    # read as a constant, and checkodesol then "verifies" a vacuous solution.
    ode = sp.Eq(target.diff(x), slope.subs(y, target))
    try:
        solution = sp.dsolve(ode, target)
        if isinstance(solution, list):
            if len(solution) != 1:
                return _refused(text, mode, "multiple solution branches")
            solution = solution[0]
        checked, _ = sp.checkodesol(ode, solution)
    except (NotImplementedError, TypeError, ValueError):
        return _refused(text, mode, "unsupported problem")
    if not checked:
        return _refused(text, mode, "verification failed")

    answer = str(sp.simplify(solution.rhs))
    try:
        separable = _separable(slope)
        linear = sp.diff(slope, y, 2) == 0
    except (TypeError, ValueError):
        separable, linear = False, False
    method = (
        "Separate the variables"
        if separable
        else "Linear first order"
        if linear
        else "Solve the first-order equation"
    )

    if mode == "fastest":
        claims = [
            ("Solve with SymPy", f"y = {answer}"),
            ("Substitute the solution back", "residual = 0"),
        ]
    else:
        claims = [
            ("Read the differential equation", f"y' = {slope}"),
            (method, f"{ode}"),
            ("Solve for the unknown function", f"y = {answer}"),
            ("Substitute the solution back", "residual = 0"),
        ]

    steps = [
        {"index": i, "claim": claim, "check": check, "tool": "sympy", "badge": "verified"}
        for i, (claim, check) in enumerate(claims, start=1)
    ]
    return {
        "task": "compute",
        "kind": "ode",
        "equation": text,
        "mode": mode,
        "answer": answer,
        "steps": steps,
        "step_count": len(steps),
        "badge": "verified",
        "engine_version": ENGINE_VERSION,
    }
