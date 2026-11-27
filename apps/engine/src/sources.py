"""License-gated source registry.

A source is metadata only. Ingest is a separate step that must re-check the license
at fetch time and record an exact pointer with every unit.
"""

from __future__ import annotations

import json
from pathlib import Path

_DATA = Path(__file__).resolve().parents[1] / "data" / "sources.json"


def load_sources() -> list[dict]:
    return json.loads(_DATA.read_text(encoding="utf-8"))
