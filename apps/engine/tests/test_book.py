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
    page.insert_text((72, 108), "EXAMPLE 6")
    page.insert_text((72, 126), "Solve the equation")
    page.insert_text((72, 144), "x^2 - 4 = 0")
    page.insert_text((72, 162), "Solution.")
    page.insert_text((72, 180), "Equation (6) gives the roots")
    page.insert_text((72, 198), "EXAMPLE 7")
    page.insert_text((72, 216), "Describe the weather")
    page.insert_text((72, 234), "Solution.")
    doc.set_toc([[1, "Part One", 1], [2, "Chapter One", 1], [3, "1.1 Section One", 1]])
    doc.save(pdf)

    out = tmp_path / "book"
    out.mkdir()
    source = pymupdf.open(pdf)
    (out / "book.json").write_text(json.dumps(bookforge.build_index(source)), encoding="utf-8")
    bookforge.render_pages(source, out, 72, 1, 1)
    bookforge.build_lines(source, out)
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

    lines = client.get("/book/page/1/lines")
    assert lines.status_code == 200
    data = lines.json()
    assert data["available"] is True
    assert any("needle" in line["text"] for line in data["lines"])
    assert all(0 <= line["x"] < 1 and 0 <= line["y"] < 1 for line in data["lines"])


def test_locate_and_step_deck(tmp_path, monkeypatch):
    out = make_book(tmp_path)
    monkeypatch.setenv("BOOKFORGE_DIR", str(out))
    _CACHE.clear()

    found = client.get("/book/locate", params={"q": "p 1"}).json()
    assert found["kind"] == "page"
    assert found["hits"][0]["page"] == 1
    assert found["hits"][0]["section"] == "1.1 Section One"

    found = client.get("/book/locate", params={"q": "1.1"}).json()
    assert found["kind"] == "section"
    assert found["hits"][0]["page"] == 1

    found = client.get("/book/locate", params={"q": "(6)"}).json()
    assert found["kind"] == "equation"
    assert "(6)" in found["hits"][0]["line"]["text"]

    assert client.get("/book/locate", params={"q": "needle"}).json()["kind"] == "text"

    before = client.get("/book/steps").json()["sections"]
    assert len(before) == 1
    assert (before[0]["total"], before[0]["pending"]) == (2, 2)

    deck = client.get("/book/steps/toc-002").json()
    assert deck["items"][0]["badge"] == "verified"
    assert deck["items"][0]["step_count"] == 2
    assert deck["items"][1]["badge"] == "refused"
    assert deck["items"][1]["reason"]

    after = client.get("/book/steps").json()["sections"][0]
    assert (after["verified"], after["refused"], after["pending"]) == (1, 1, 0)

    built = client.post("/book/steps/build", json={}).json()
    assert (built["queued"], built["done"], built["total"]) == (2, 2, 2)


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
