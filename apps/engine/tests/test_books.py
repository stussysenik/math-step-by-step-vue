import json

import pymupdf
import pytest
from fastapi.testclient import TestClient

import book
import books
from app import app

client = TestClient(app)


@pytest.fixture(autouse=True)
def local_shelf(monkeypatch, tmp_path):
    """Every test gets an empty shelf under tmp, and no configured working copy."""
    monkeypatch.delenv("BOOKFORGE_DIR", raising=False)
    monkeypatch.setenv("LIBRARY_DIR", str(tmp_path / "shelf"))
    books.root()
    book._CACHE.clear()
    yield
    book._CACHE.clear()


def make_pdf(tmp_path, name: str, text: str) -> bytes:
    pdf = tmp_path / f"{name}.pdf"
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text((72, 72), text)
    doc.set_toc([[1, name, 1]])
    doc.save(pdf)
    return pdf.read_bytes()


def test_import_forges_a_named_book_on_the_shelf(tmp_path):
    response = client.post("/books/import?name=linear algebra.pdf", content=make_pdf(tmp_path, "a", "matrix text"))
    assert response.status_code == 200, response.text
    made = response.json()
    assert made["id"] == "linear-algebra"
    assert made["page_count"] == 1
    assert made["pages_rendered"] == 1
    assert made["title"] == "linear algebra"

    shelf = client.get("/books").json()
    assert shelf["default"] == "linear-algebra"
    assert [item["id"] for item in shelf["items"]] == ["linear-algebra"]


def test_second_import_with_the_same_name_lands_beside_the_first(tmp_path):
    for name in ("notes", "notes"):
        assert client.post(f"/books/import?name={name}.pdf", content=make_pdf(tmp_path, name, "x")).status_code == 200
    assert [item["id"] for item in client.get("/books").json()["items"]] == ["notes", "notes-2"]


def test_import_rejects_non_pdf():
    assert client.post("/books/import?name=notes.pdf", content=b"not a pdf").status_code == 415


def test_book_routes_read_one_book_by_id(tmp_path):
    for name, text in (("alpha", "alpha needle"), ("beta", "beta needle")):
        assert client.post(f"/books/import?name={name}.pdf", content=make_pdf(tmp_path, name, text)).status_code == 200

    alpha = client.get("/book/meta?book=alpha").json()
    assert alpha["id"] == "alpha" and alpha["title"] == "alpha"

    image = client.get("/book/page/1.png?book=alpha")
    assert image.status_code == 200 and image.headers["content-type"] == "image/png"

    assert client.get("/book/search?q=beta&book=beta").json()["items"][0]["page"] == 1
    assert client.get("/book/search?q=beta&book=alpha").json()["items"] == []


def test_scan_artifact_titles_fall_back_to_the_folder_name():
    folder = books.root() / "kreyszig"
    folder.mkdir()
    (folder / "book.json").write_text(
        json.dumps({"title": "fendpaper.qxd", "page_count": 3, "toc": []}), encoding="utf-8"
    )
    assert client.get("/books").json()["items"][0]["title"] == "Kreyszig"
    assert client.get("/book/meta").json()["title"] == "Kreyszig"


def test_unknown_book_is_404():
    assert client.get("/book/meta?book=../../etc").status_code == 404


def test_empty_shelf_is_503_not_a_blank_page():
    response = client.get("/book/meta")
    assert response.status_code == 503
    assert "shelf empty" in response.json()["detail"]
