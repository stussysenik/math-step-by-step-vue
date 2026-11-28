"""The shelf: every forged book the reader can open.

A book is a folder holding `book.json` and `pages/`. The shelf root comes from
`LIBRARY_DIR` (default `apps/api/data/library`, outside git). A book exported by
`BOOKFORGE_DIR` is listed too, so an existing working copy opens without copying
155 MB of page images around.

Import writes a new folder and never overwrites one: a second PDF with the same
name lands beside the first.
"""

from __future__ import annotations

import json
import os
import re
import sys
import tempfile
from pathlib import Path

from fastapi import HTTPException

DATA = Path(__file__).resolve().parents[1] / "data"
_SLUG = re.compile(r"[^a-z0-9]+")
_SCAN_TITLE = re.compile(r"\.(?:qxd|indd|pdf|docx?|tex)$", re.I)
MAX_UPLOAD = 300 * 1024 * 1024
_DESCRIBED: dict[str, tuple[tuple[int, int], dict]] = {}


def root() -> Path:
    raw = os.environ.get("LIBRARY_DIR", "").strip()
    path = Path(raw).expanduser() if raw else DATA / "library"
    path.mkdir(parents=True, exist_ok=True)
    return path


def slug(name: str) -> str:
    """One folder-safe id per book; the reader puts it in a query string."""
    base = _SLUG.sub("-", (name or "").lower()).strip("-")[:48]
    return base or "book"


def index(folder: Path) -> dict | None:
    """Read one book.json, cached by mtime and size: the listing runs per page."""
    index = folder / "book.json"
    if not index.is_file():
        return None
    stat = index.stat()
    stamp = (stat.st_mtime_ns, stat.st_size)
    cached = _DESCRIBED.get(str(index))
    if cached and cached[0] == stamp:
        return cached[1]
    try:
        data = json.loads(index.read_text(encoding="utf-8"))
    except ValueError:
        return None
    _DESCRIBED[str(index)] = (stamp, data)
    return data


def _describe(folder: Path, source: str, book_id: str) -> dict | None:
    data = index(folder)
    if data is None:
        return None
    title = str(data.get("title") or "").strip()
    # Scans often carry the layout file name as their title; the shelf is legible.
    if not title or title == "Untitled" or _SCAN_TITLE.search(title):
        title = book_id.replace("-", " ").title()
    return {
        "id": book_id,
        "title": title,
        "page_count": int(data.get("page_count") or 0),
        "section_count": len(data.get("toc") or []),
        "source": source,
    }


def _configured() -> Path | None:
    raw = os.environ.get("BOOKFORGE_DIR", "").strip()
    return Path(raw).expanduser() if raw else None


def entries() -> list[dict]:
    """Every readable book, the configured working copy first."""
    items: list[dict] = []
    configured = _configured()
    if configured:
        entry = _describe(configured, "configured", configured.name)
        if entry:
            items.append(entry)
    for folder in sorted(root().iterdir()):
        if not folder.is_dir():
            continue
        entry = _describe(folder, "library", folder.name)
        if entry and all(item["id"] != entry["id"] for item in items):
            items.append(entry)
    return items


def folder(book_id: str) -> Path:
    """Resolve an id to its folder. Ids are folder names, never paths."""
    for item in entries():
        if item["id"] != book_id:
            continue
        return _configured() if item["source"] == "configured" else root() / book_id
    raise HTTPException(status_code=404, detail="book not found on the shelf")


def resolve(book_id: str | None = None) -> Path:
    if book_id:
        return folder(book_id)  # an unknown id is 404 even when the shelf is empty
    items = entries()
    if not items:
        raise HTTPException(status_code=503, detail="shelf empty; import a PDF")
    return folder(items[0]["id"])


def default_id() -> str | None:
    items = entries()
    return items[0]["id"] if items else None


def forge(data: bytes, name: str, dpi: int = 150) -> dict:
    """Forge a working copy from PDF bytes. Local only; the PDF never enters git."""
    if not data.startswith(b"%PDF"):
        raise HTTPException(status_code=415, detail="not a PDF")
    if len(data) > MAX_UPLOAD:
        raise HTTPException(status_code=413, detail="PDF too large for one import")

    tools = str(Path(__file__).resolve().parents[1] / "tools")
    if tools not in sys.path:
        sys.path.insert(0, tools)
    import bookforge  # lazy: pymupdf only loads when a book is forged
    import pymupdf

    base = slug(Path(name or "book").stem)
    target = root() / base
    counter = 2
    while target.exists():
        target = root() / f"{base}-{counter}"
        counter += 1
    target.mkdir(parents=True)

    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as temp:
        temp.write(data)
        temp_path = Path(temp.name)
    try:
        doc = pymupdf.open(temp_path)
        index = bookforge.build_index(doc)
        if not index["title"] or index["title"] == "Untitled":
            index["title"] = Path(name or "book").stem.strip() or "Untitled"
        (target / "book.json").write_text(
            json.dumps(index, ensure_ascii=False), encoding="utf-8"
        )
        rendered = bookforge.render_pages(doc, target, dpi, 1, doc.page_count)
        bookforge.build_lines(doc, target)
    finally:
        temp_path.unlink(missing_ok=True)

    return {
        "id": target.name,
        "title": index["title"],
        "page_count": index["page_count"],
        "pages_rendered": rendered,
    }
