"""Deterministic step engine.

Every returned step is a claim the CAS checked. A refusal is also a full answer:
it carries a reason, zero steps, and no badge. The LLM is never involved.
"""

from __future__ import annotations

import ast

import sympy as sp

MODES = ("clearest", "fastest")
ENGINE_VERSION = "0.1.0"


class Refusal(ValueError):
    """A valid full answer when the engine cannot verify a step."""


_ALLOWED_CALLS = {
    "solve", "Eq", "Abs", "sqrt", "sin", "cos", "tan", "asin", "acos", "atan",
    "exp", "log", "Rational", "floor", "Sign", "Symbol", "Matrix", "And", "Or",
}
_ALLOWED_NAMES = _ALLOWED_CALLS | {
    "x", "y", "z", "t", "n", "i", "k", "m", "a", "b", "c", "d", "yp",
    "pi", "E", "I", "oo",
}
_ALLOWED_BINOPS = (ast.Add, ast.Sub, ast.Mult, ast.Div, ast.Pow, ast.Mod)
_ALLOWED_UNARYOPS = (ast.UAdd, ast.USub)
_ALLOWED_CMPS = (ast.Eq, ast.NotEq, ast.Lt, ast.LtE, ast.Gt, ast.GtE)
_ALLOWED_NODES = (
    ast.Expression, ast.BinOp, ast.UnaryOp, ast.Constant, ast.Name,
    ast.Call, ast.Load, ast.List, ast.Tuple, ast.Compare,
    *_ALLOWED_BINOPS, *_ALLOWED_UNARYOPS, *_ALLOWED_CMPS,
)


def _normalize(src: str) -> str:
    """Students type `^` for a power; Python reads it as XOR."""
    return src.strip().replace("^", "**")


def validate_expression(src: str) -> str:
    """Reject anything outside the arithmetic whitelist before sympify sees it."""
    src = _normalize(src)
    try:
        tree = ast.parse(src, mode="eval")
    except (SyntaxError, ValueError) as exc:
        raise Refusal("unparseable expression") from exc

    for node in ast.walk(tree):
        if not isinstance(node, _ALLOWED_NODES):
            raise Refusal("unsafe expression")
        if isinstance(node, ast.BinOp) and not isinstance(node.op, _ALLOWED_BINOPS):
            raise Refusal("unsafe expression")
        if isinstance(node, ast.UnaryOp) and not isinstance(node.op, _ALLOWED_UNARYOPS):
            raise Refusal("unsafe expression")
        if isinstance(node, ast.Compare) and not all(
            isinstance(op, _ALLOWED_CMPS) for op in node.ops
        ):
            raise Refusal("unsafe expression")
        if isinstance(node, ast.Call):
            if not isinstance(node.func, ast.Name) or node.func.id not in _ALLOWED_CALLS:
                raise Refusal("unsafe expression")
            if node.keywords:
                raise Refusal("unsafe expression")
        if isinstance(node, ast.Name) and node.id not in _ALLOWED_NAMES:
            raise Refusal("unsafe expression")
    return src


# Only names that are variables bind to Symbols. Binding `sin`, `exp` or `pi` here
# shadowed SymPy's own functions and constants, so `exp(-x)` became a call on a
# Symbol and `pi` stopped being a number.
_VARIABLES = {"x", "y", "z", "t", "n", "i", "k", "m", "a", "b", "c", "d", "yp"}


def _sympify_side(side: str) -> sp.Expr:
    locals_ = {name: sp.Symbol(name) for name in _VARIABLES}
    return sp.sympify(side, locals=locals_)


def _refused(problem: str, mode: str, reason: str) -> dict:
    return {
        "problem": problem,
        "mode": mode,
        "answer": None,
        "steps": [],
        "step_count": 0,
        "badge": "refused",
        "reason": reason,
        "engine_version": ENGINE_VERSION,
    }


def solve(problem: str, mode: str = "clearest") -> dict:
    """Return one complete, verified answer — never a partial one."""
    text = (problem or "").strip()
    if mode not in MODES:
        return _refused(text, mode, "unknown mode")
    if not text:
        return _refused(text, mode, "empty problem")

    try:
        sides = text.split("=")
        if len(sides) != 2:
            return _refused(text, mode, "no equation to solve")
        lhs_src, rhs_src = validate_expression(sides[0]), validate_expression(sides[1])
        lhs, rhs = _sympify_side(lhs_src), _sympify_side(rhs_src)
    except Refusal as exc:
        return _refused(text, mode, str(exc))
    except (sp.SympifyError, TypeError, ValueError):
        return _refused(text, mode, "unparseable expression")

    symbols = sorted((lhs - rhs).free_symbols, key=lambda s: s.name)
    if len(symbols) != 1:
        return _refused(text, mode, "ambiguous target")

    symbol = symbols[0]
    try:
        solutions = sp.solve(sp.Eq(lhs, rhs), symbol)
        residuals = [sp.simplify((lhs - rhs).subs(symbol, s)) for s in solutions]
    except (NotImplementedError, TypeError, ValueError):
        return _refused(text, mode, "unsupported problem")

    if not solutions or any(r != 0 for r in residuals):
        return _refused(text, mode, "verification failed")

    answer = ", ".join(str(s) for s in solutions)
    normalized = sp.expand(lhs - rhs)
    if mode == "fastest":
        claims = [
            ("Solve the equation with SymPy", f"{symbol} = {answer}"),
            ("Substitute the solution back", "residual = 0"),
        ]
    else:
        claims = [
            ("Read the equation", f"{lhs} = {rhs}"),
            ("Move all terms to one side", f"0 = {normalized}"),
            ("Solve for the target symbol", f"{symbol} = {answer}"),
            ("Substitute the solution back", "residual = 0"),
        ]

    steps = [
        {
            "index": i,
            "claim": claim,
            "check": check,
            "tool": "sympy",
            "badge": "verified",
        }
        for i, (claim, check) in enumerate(claims, start=1)
    ]
    return {
        "problem": text,
        "mode": mode,
        "answer": answer,
        "steps": steps,
        "step_count": len(steps),
        "badge": "verified",
        "engine_version": ENGINE_VERSION,
    }
