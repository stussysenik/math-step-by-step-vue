"""Tutor prompt registry.

Prompts shape explanation only. The verified answer still comes from the
engine, and every prompt repeats that constraint.
"""

from __future__ import annotations

import json
from pathlib import Path

_DATA = Path(__file__).resolve().parents[1] / "data" / "prompts.json"


def load_prompts() -> list[dict]:
    return json.loads(_DATA.read_text(encoding="utf-8"))
