import json
import sys
from pathlib import Path

import pymupdf
from fastapi.testclient import TestClient

from app import app
from book import _CACHE
from prompts import load_prompts

_TOOLS = Path(__file__).resolve().parents[1] / "tools"
sys.path.insert(0, str(_TOOLS))
import bookforge  # noqa: E402

client = TestClient(app)


def make_book(tmp_path: Path) -> Path:
    pdf = tmp_path / "fixture.pdf"
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text((72, 72), "Fixture chapter text with a needle.")
    doc.set_toc([[1, "Part One", 1], [2, "Chapter One", 1], [3, "1.1 Section One", 1]])
    doc.save(pdf)

    out = tmp_path / "book"
    out.mkdir()
    source = pymupdf.open(pdf)
    (out / "book.json").write_text(json.dumps(bookforge.build_index(source)), encoding="utf-8")
    bookforge.render_pages(source, out, 72, 1, 1)
    return out


def test_book_meta_page_image_and_search(tmp_path, monkeypatch):
    out = make_book(tmp_path)
    monkeypatch.setenv("BOOKFORGE_DIR", str(out))
    _CACHE.clear()

    meta = client.get("/book/meta")
    assert meta.status_code == 200
    assert meta.json()["page_count"] == 1

    page = client.get("/book/page/1")
    assert page.status_code == 200
    assert page.json()["section"] == "1.1 Section One"
    assert page.json()["section_number"] == "1.1"

    image = client.get("/book/page/1.png")
    assert image.status_code == 200
    assert image.headers["content-type"] == "image/png"

    search = client.get("/book/search", params={"q": "needle"})
    assert search.status_code == 200
    assert search.json()["items"][0]["page"] == 1


def test_book_without_config_is_503(tmp_path, monkeypatch):
    # Isolate the shelf: a forged local book lives in the default library and
    # would otherwise make "no config" resolve to a real book (200, not 503).
    monkeypatch.setenv("LIBRARY_DIR", str(tmp_path / "empty-library"))
    monkeypatch.delenv("BOOKFORGE_DIR", raising=False)
    _CACHE.clear()
    assert client.get("/book/meta").status_code == 503


def test_prompt_registry_keeps_the_engine_guardrail():
    items = load_prompts()
    assert len(items) >= 5
    for item in items:
        assert "{answer}" in item["system"]
        assert "engine" in item["system"].lower()


def test_prompts_route_serves_the_registry():
    response = client.get("/prompts")
    assert response.status_code == 200
    assert len(response.json()["items"]) >= 5
