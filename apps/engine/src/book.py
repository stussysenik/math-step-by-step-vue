"""Universal book service.

The forged book lives outside the repo. A shelf id selects one; without an id the
configured `BOOKFORGE_DIR` (or the first book on the shelf) answers. A missing
book answers 503 with a reason, never a blank page.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from fastapi import HTTPException
from fastapi.responses import FileResponse, HTMLResponse

import books

_STATIC = Path(__file__).resolve().parents[1] / "static" / "reader.html"
_CACHE: dict[str, dict] = {}
_SECTION = re.compile(r"^(\d+\.\d+)")


def book_dir(book_id: str | None = None) -> Path:
    return books.resolve(book_id)


def load_book(book_id: str | None = None) -> dict:
    path = book_dir(book_id)
    index = path / "book.json"
    stat = index.stat()
    key = f"{path}|{stat.st_mtime_ns}|{stat.st_size}"
    if key not in _CACHE:
        loaded = books.index(path)
        if loaded is None:
            raise HTTPException(status_code=503, detail="book index unreadable")
        _CACHE[key] = loaded
    return _CACHE[key]


def section_for(toc: list[dict], page: int) -> dict | None:
    best = None
    for entry in toc:
        if entry["start"] <= page <= entry["end"]:
            if best is None or entry["level"] >= best["level"]:
                best = entry
    return best


def meta(book_id: str | None = None) -> dict:
    book = load_book(book_id)
    resolved = book_id or books.default_id()
    shelf = next((item["title"] for item in books.entries() if item["id"] == resolved), None)
    return {
        "id": resolved,
        "title": shelf or book.get("title", "Untitled"),
        "page_count": book["page_count"],
        "toc": book["toc"],
    }


def page(number: int, book_id: str | None = None) -> dict:
    book = load_book(book_id)
    if number < 1 or number > book["page_count"]:
        raise HTTPException(status_code=404, detail="page out of range")
    item = book["pages"][number - 1]
    section = section_for(book["toc"], number)
    title = section["title"] if section else None
    found = _SECTION.match(title or "")
    return {
        "book": book_id or books.default_id(),
        "page": number,
        "text": item["text"],
        "section": title,
        "section_id": section["id"] if section else None,
        "section_number": found.group(1) if found else None,
    }


def line_map(number: int, book_id: str | None = None) -> dict:
    """Per-line text and boxes; an old book answers available=false, not a lie."""
    book = load_book(book_id)
    if number < 1 or number > book["page_count"]:
        raise HTTPException(status_code=404, detail="page out of range")
    path = book_dir(book_id) / "lines" / f"{number:04d}.json"
    if not path.is_file():
        return {"page": number, "width": 0, "height": 0, "lines": [], "available": False}
    data = json.loads(path.read_text(encoding="utf-8"))
    return {**data, "available": True}


def page_image(number: int, book_id: str | None = None) -> FileResponse:
    path = book_dir(book_id) / "pages" / f"{number:04d}.png"
    if not path.is_file():
        raise HTTPException(status_code=404, detail="page image not rendered yet")
    return FileResponse(path, media_type="image/png")


def search(query: str, book_id: str | None = None, limit: int = 40) -> dict:
    needle = query.strip().lower()
    if len(needle) < 2:
        return {"items": []}
    book = load_book(book_id)
    items = []
    for item in book["pages"]:
        text = item["text"]
        at = text.lower().find(needle)
        if at < 0:
            continue
        start = max(0, at - 80)
        snippet = " ".join(text[start : at + 160].split())
        section = section_for(book["toc"], item["page"])
        items.append(
            {
                "page": item["page"],
                "section": section["title"] if section else None,
                "snippet": snippet,
            }
        )
        if len(items) >= limit:
            break
    return {"items": items}


def reader() -> HTMLResponse:
    if not _STATIC.is_file():
        raise HTTPException(status_code=503, detail="reader shell missing")
    return HTMLResponse(_STATIC.read_text(encoding="utf-8"))
