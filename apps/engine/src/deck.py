"""Section step decks built from explicit worked examples, cached beside book.json.

Only `EXAMPLE n` blocks with a following `Solution` heading are in scope. A
statement that the engine cannot verify is stored as a refusal with its reason;
nothing is guessed, and coverage counts the refusal.
"""

from __future__ import annotations

import json
import os
import re
import tempfile
from pathlib import Path

from fastapi import HTTPException

import book
from engine import solve

_MARK = re.compile(r"\bE\s*X\s*A\s*M\s*P\s*L\s*E\s*(\d+)\b|\bEXAMPLE\s*(\d+)\b", re.I)
_SOLUTION = re.compile(r"\bSolution\b\.?", re.I)
_EQUATION = re.compile(r"[A-Za-z0-9_+\-*/^().\s=]{3,}")
_CONTROL = re.compile(r"[\x00-\x08\x0b-\x1f]")
_STATEMENT_MAX = 400


def _clean(text: str) -> str:
    return _CONTROL.sub(" ", text).replace("−", "-").replace("–", "-")


def _compact(text: str) -> str:
    """Whitespace-free form, so `E X A M P L E 6` matches `EXAMPLE 6`."""
    return re.sub(r"\s+", "", text).lower()


def _cache_path(book_id: str | None) -> Path:
    return book.book_dir(book_id) / "steps.json"


def _read(book_id: str | None) -> dict:
    path = _cache_path(book_id)
    if not path.is_file():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8")).get("sections", {})
    except (ValueError, OSError):
        return {}


def _write(book_id: str | None, sections: dict) -> None:
    path = _cache_path(book_id)
    fd, tmp = tempfile.mkstemp(dir=path.parent, suffix=".json")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump({"sections": sections}, handle, ensure_ascii=False)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def scan(book_id: str | None) -> tuple[dict, dict]:
    """Group explicit worked examples by section id from the page text layer.

    An example owns only the lines between its marker and its `Solution` line.
    Borrowing a neighbour's equation on the same page would fake a verification.
    """
    data = book.load_book(book_id)
    groups: dict[str, list[dict]] = {}
    for page in data["pages"]:
        section = book.section_for(data["toc"], page["page"])
        if not section:
            continue
        text = _clean(page["text"])
        lines = book.line_map(page["page"], book_id)["lines"]
        compact = [_compact(line["text"]) for line in lines]
        for match in _MARK.finditer(text):
            end = _SOLUTION.search(text, match.end())
            if not end:
                continue
            number = match.group(1) or match.group(2)
            token = f"example{number}"
            start = next((i for i, item in enumerate(compact) if token in item), None)
            stop = (next((i for i in range(start + 1, len(compact))
                          if "solution" in compact[i]), None) if start is not None else None)
            picked = lines[start + 1 : stop] if stop is not None else []
            statement = (
                " ".join(line["text"] for line in picked)
                if picked
                else " ".join(text[match.end() : end.start()].split())
            )[:_STATEMENT_MAX]
            groups.setdefault(section["id"], []).append(
                {
                    "id": f"ex-{page['page']}-{number}",
                    "page": page["page"],
                    "label": f"EXAMPLE {number}",
                    "statement": statement,
                    "lines": picked,
                }
            )
    return data, groups


def _candidates(statement: str, lines: list[dict]) -> list[str]:
    """Bounded, deduplicated equation candidates from lines inside the example."""
    found: list[str] = []
    if statement.count("=") == 1:
        found.append(statement)
    for line in lines:
        text = _clean(line["text"])
        for chunk in _EQUATION.findall(text):
            if "=" in chunk and chunk not in found:
                found.append(chunk)
        if len(found) >= 8:
            break
    return found[:8]


def _solve_item(example: dict) -> dict:
    base = {key: example[key] for key in ("id", "page", "label", "statement")}
    reason = "no equation in example statement"
    for candidate in _candidates(example["statement"], example["lines"]):
        result = solve(candidate, "fastest")
        if result["badge"] == "verified":
            return {
                **base,
                "answer": result["answer"],
                "steps": result["steps"],
                "step_count": result["step_count"],
                "badge": "verified",
                "reason": None,
            }
        reason = result.get("reason") or reason
    return {**base, "answer": None, "steps": [], "step_count": 0,
            "badge": "refused", "reason": reason}


def coverage(book_id: str | None) -> dict:
    """Per-section counts; totals come from a scan, never from a cached guess."""
    data, groups = scan(book_id)
    cached = _read(book_id)
    sections = []
    for entry in data["toc"]:
        examples = groups.get(entry["id"], [])
        if not examples and entry["id"] not in cached:
            continue
        items = cached.get(entry["id"], [])[: len(examples)]
        sections.append(
            {
                "id": entry["id"],
                "title": entry["title"],
                "start": entry["start"],
                "end": entry["end"],
                "total": len(examples),
                "verified": sum(1 for item in items if item["badge"] == "verified"),
                "refused": sum(1 for item in items if item["badge"] == "refused"),
                "pending": max(0, len(examples) - len(items)),
            }
        )
    return {"sections": sections}


def section(book_id: str | None, section_id: str) -> dict:
    """Build a section on first open, then read it from cache."""
    data, groups = scan(book_id)
    entry = next((item for item in data["toc"] if item["id"] == section_id), None)
    if entry is None:
        raise HTTPException(status_code=404, detail="unknown section")
    cached = _read(book_id)
    items = cached.get(section_id)
    if items is None:
        items = [_solve_item(example) for example in groups.get(section_id, [])]
        cached[section_id] = items
        _write(book_id, cached)
    return {"id": section_id, "title": entry["title"], "items": items}


def build(book_id: str | None, section_id: str | None = None) -> dict:
    """Build one section or the whole book; counts are what actually ran."""
    _, groups = scan(book_id)
    cached = _read(book_id)
    keys = [section_id] if section_id else list(groups)
    done = 0
    for key in keys:
        if key not in groups:
            continue
        items = [_solve_item(example) for example in groups[key]]
        cached[key] = items
        done += len(items)
    if not section_id:
        cached = {key: value for key, value in cached.items() if key in groups}
    _write(book_id, cached)
    return {"queued": done, "done": done, "total": done}
