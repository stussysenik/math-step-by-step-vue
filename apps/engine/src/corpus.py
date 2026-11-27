"""Seed corpus loader.

Every item carries a source pointer and a license marker. Only authored CC0 items
ship until a license-checked open corpus is ingested (see docs/research/).

`section` anchors an item to a book section number (`1.3`), which is how the
reader offers practice beside the page the student is reading.
"""

from __future__ import annotations

import json
from pathlib import Path

_DATA = Path(__file__).resolve().parents[1] / "data" / "problems.json"


def load_problems() -> list[dict]:
    return json.loads(_DATA.read_text(encoding="utf-8"))


def get_problem(problem_id: str) -> dict | None:
    return next((item for item in load_problems() if item["id"] == problem_id), None)


def problems_for(section: str | None) -> list[dict]:
    if not section:
        return []
    return [item for item in load_problems() if item.get("section") == section]
