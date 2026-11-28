"""Deterministic reference resolver for the reader command bar.

Regex grammar first, full-text search last. No model and no network: every hit
carries a page, a section and, when a line map exists, the exact line it matched.
"""

from __future__ import annotations

import re

import book

_PAGE = re.compile(r"^(?:p|page)\s+(\d+)$", re.I)
_SECTION = re.compile(r"^§?\s*(\d+\.\d+)$")
_EQUATION = re.compile(r"^(?:eq\s*)?\((\d+)\)$|^(?:eq\s+)(\d+)$", re.I)
_FIGURE = re.compile(r"^fig\.?\s*(\d+\.\d+)$", re.I)


def _label(data: dict, page: int) -> str | None:
    entry = book.section_for(data["toc"], page)
    return entry["title"] if entry else None


def _hit(data: dict, book_id: str | None, page: int, snippet: str, needle: str) -> dict:
    lines = book.line_map(page, book_id)["lines"]
    key = needle.strip().lower()
    line = next((item for item in lines if key in item["text"].lower()), None) if key else None
    return {"page": page, "section": _label(data, page), "snippet": snippet, "line": line}


def locate(query: str, book_id: str | None = None) -> dict:
    """Resolve one typed reference to anchored hits."""
    text = (query or "").strip()
    data = book.load_book(book_id)

    match = _PAGE.fullmatch(text)
    if match:
        number = int(match.group(1))
        if not 1 <= number <= data["page_count"]:
            return {"kind": "page", "target": text, "hits": []}
        snippet = " ".join(data["pages"][number - 1]["text"].split())[:160]
        return {"kind": "page", "target": text, "hits": [_hit(data, book_id, number, snippet, "")]}

    match = _FIGURE.fullmatch(text)
    if match:
        key = f"Fig. {match.group(1)}"
        hits = [_hit(data, book_id, item["page"], item["snippet"], f"Fig. {match.group(1)}")
                for item in book.search(key, book_id)["items"]]
        return {"kind": "figure", "target": text, "hits": hits}

    match = _EQUATION.fullmatch(text)
    if match:
        number = match.group(1) or match.group(2)
        key = f"({number})"
        hits = [_hit(data, book_id, item["page"], item["snippet"], key)
                for item in book.search(key, book_id)["items"]]
        return {"kind": "equation", "target": text, "hits": hits}

    match = _SECTION.fullmatch(text)
    if match:
        number = match.group(1)
        entry = next((item for item in data["toc"]
                      if re.match(rf"^{re.escape(number)}\b", item["title"])), None)
        if entry is None:
            return {"kind": "section", "target": text, "hits": []}
        hit = _hit(data, book_id, entry["start"], entry["title"], "")
        return {"kind": "section", "target": text, "hits": [hit]}

    hits = [_hit(data, book_id, item["page"], item["snippet"], text)
            for item in book.search(text, book_id)["items"]]
    return {"kind": "text", "target": text, "hits": hits}
