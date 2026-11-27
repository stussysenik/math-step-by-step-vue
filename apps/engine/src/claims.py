"""Universal claim/check seam.

Every verified domain plugs in here as a claim grammar plus a checker. The
response shape is unchanged from the adapters: steps, step_count, badge, and a
full-answer refusal. Adding a domain never rewrites this pipeline.
"""

from __future__ import annotations

from calculus import compute
from engine import solve
from ode import compute as solve_ode

DOMAINS = ("algebra", "calculus", "ode")


def _refused(domain: str, reason: str) -> dict:
    return {
        "domain": domain,
        "answer": None,
        "steps": [],
        "step_count": 0,
        "badge": "refused",
        "reason": reason,
    }


def check(domain: str, payload: dict, mode: str = "clearest") -> dict:
    """Route one extracted claim to its checker and return one full answer."""
    if domain not in DOMAINS:
        return _refused(domain, "unknown domain")
    if not isinstance(payload, dict):
        return _refused(domain, "invalid claim")

    if domain == "algebra":
        return {**solve(payload.get("problem", ""), mode), "domain": domain}

    if domain == "ode":
        return {
            **solve_ode(payload.get("equation", ""), mode),
            "domain": domain,
        }

    return {
        **compute(
            payload.get("expression", ""),
            payload.get("kind", "diff"),
            payload.get("variable", "x"),
            mode,
        ),
        "domain": domain,
    }
