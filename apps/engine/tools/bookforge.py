"""Forge a legible, ordered working copy from any PDF.

Output (all local, never committed):
  book.json          metadata, TOC with page ranges, per-page text
  pages/NNNN.png     high-DPI grayscale page images

The PDF is the source of truth. Formulas stay legible because pages are
rendered, not re-typeset; the text layer powers search and section mapping.
"""

from __future__ import annotations

import argparse
import json
import re
import time
from pathlib import Path

import pymupdf

_WS = re.compile(r"[ \t]+")


def build_index(doc: pymupdf.Document) -> dict:
    toc = doc.get_toc(simple=True)
    entries = []
    for i, (level, title, page) in enumerate(toc):
        end = doc.page_count
        for later_level, _, later_page in toc[i + 1 :]:
            if later_level <= level:
                end = later_page - 1
                break
        entries.append(
            {
                "id": f"toc-{i:03d}",
                "level": level,
                "title": title.strip(),
                "start": max(1, page),
                "end": max(1, end),
            }
        )

    pages = []
    for number in range(doc.page_count):
        text = doc[number].get_text("text")
        text = "\n".join(_WS.sub(" ", line).strip() for line in text.splitlines())
        pages.append({"page": number + 1, "text": text.strip()})

    return {
        "title": doc.metadata.get("title") or "Untitled",
        "page_count": doc.page_count,
        "toc": entries,
        "pages": pages,
        "forged_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
    }


def render_pages(doc: pymupdf.Document, out: Path, dpi: int, first: int, last: int) -> int:
    target = out / "pages"
    target.mkdir(parents=True, exist_ok=True)
    written = 0
    for number in range(first - 1, min(last, doc.page_count)):
        path = target / f"{number + 1:04d}.png"
        if path.exists():
            continue
        pix = doc[number].get_pixmap(dpi=dpi, colorspace=pymupdf.csGRAY)
        path.write_bytes(pix.tobytes("png"))
        written += 1
    return written


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--pdf", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--dpi", type=int, default=150)
    parser.add_argument("--first", type=int, default=1)
    parser.add_argument("--last", type=int, default=0)
    parser.add_argument("--index-only", action="store_true")
    args = parser.parse_args()

    pdf = Path(args.pdf).expanduser().resolve()
    out = Path(args.out).expanduser().resolve()
    out.mkdir(parents=True, exist_ok=True)

    doc = pymupdf.open(pdf)
    index = build_index(doc)
    (out / "book.json").write_text(json.dumps(index, ensure_ascii=False), encoding="utf-8")
    print(f"index: {index['page_count']} pages, {len(index['toc'])} toc entries -> {out / 'book.json'}")

    if not args.index_only:
        last = args.last or doc.page_count
        written = render_pages(doc, out, args.dpi, args.first, last)
        print(f"rendered: {written} new pages at {args.dpi} dpi -> {out / 'pages'}")


if __name__ == "__main__":
    main()
