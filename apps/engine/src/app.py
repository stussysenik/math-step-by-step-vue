"""HTTP front for the deterministic step engine."""

from __future__ import annotations

from typing import Literal

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse
from pydantic import BaseModel, Field

import books
from book import line_map as book_lines
from book import meta as book_meta
from book import page as book_page
from book import page_image as book_page_image
from book import reader as book_reader
from book import search as book_search
from calculus import compute
from claims import check
from deck import build as deck_build
from deck import coverage as deck_coverage
from deck import section as deck_section
from corpus import get_problem, load_problems, problems_for
from engine import ENGINE_VERSION, solve
from grade import check as grade_answer
from learner import annotations as learner_annotations
from learner import context as learner_context
from learner import record as record_events
from learner import state as learner_state
from locator import locate as book_locate
from prompts import load_prompts
from sources import load_sources

app = FastAPI(title="math-step-by-step", version=ENGINE_VERSION)

# Local development only; tighten origins before any hosted deployment.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["POST", "GET"],
    allow_headers=["*"],
)


class SolveRequest(BaseModel):
    problem: str = Field(min_length=1)
    mode: Literal["clearest", "fastest"] = "clearest"


@app.get("/health")
def health() -> dict:
    return {"ok": True, "engine_version": ENGINE_VERSION}


@app.post("/solve")
def solve_route(request: SolveRequest) -> dict:
    return solve(request.problem, request.mode)


@app.get("/problems")
def problems_route(section: str | None = None) -> dict:
    return {"items": problems_for(section) if section else load_problems()}


@app.get("/problems/{problem_id}")
def problem_route(problem_id: str) -> dict:
    item = get_problem(problem_id)
    if item is None:
        raise HTTPException(status_code=404, detail="unknown problem")
    return item


@app.get("/sources")
def sources_route() -> dict:
    return {"items": load_sources()}


class ComputeRequest(BaseModel):
    expression: str = Field(min_length=1)
    kind: Literal["diff", "integrate"] = "diff"
    variable: Literal["x", "y", "t"] = "x"
    mode: Literal["clearest", "fastest"] = "clearest"


@app.post("/compute")
def compute_route(request: ComputeRequest) -> dict:
    return compute(request.expression, request.kind, request.variable, request.mode)


class ClaimRequest(BaseModel):
    domain: str = Field(min_length=1)
    payload: dict = Field(default_factory=dict)
    mode: Literal["clearest", "fastest"] = "clearest"


@app.post("/claim")
def claim_route(request: ClaimRequest) -> dict:
    """One intake for any extracted claim, regardless of source format."""
    return check(request.domain, request.payload, request.mode)


class CheckRequest(BaseModel):
    problem: str = Field(min_length=1)
    answer: str = Field(min_length=1)


@app.post("/check")
def check_route(request: CheckRequest) -> dict:
    """Grade the student's answer by substitution, never by string match."""
    return grade_answer(request.problem, request.answer)


@app.get("/prompts")
def prompts_route() -> dict:
    return {"items": load_prompts()}


class EventItem(BaseModel):
    verb: str = Field(min_length=1)
    page: int | None = None
    section: str | None = None
    object: str | None = None
    payload: dict = Field(default_factory=dict)


class EventBatch(BaseModel):
    session: str = Field(min_length=8, max_length=64)
    subject: str = "book"
    events: list[EventItem] = Field(default_factory=list, max_length=200)


@app.post("/events")
def events_route(batch: EventBatch) -> dict:
    """Append-only learning log: one batch, unknown verbs dropped."""
    return record_events(
        batch.session,
        [event.model_dump() for event in batch.events],
        batch.subject,
    )


@app.get("/learner/{session}/state")
def learner_state_route(session: str) -> dict:
    return learner_state(session)


@app.get("/learner/{session}/context")
def learner_context_route(session: str) -> dict:
    """The deterministic session packet a tutor reads instead of a transcript."""
    return learner_context(session)


@app.get("/annotations/{session}")
def annotations_route(session: str, book: str | None = None) -> dict:
    """Marginalia folded from the log, so a cleared browser still reads them."""
    return {"items": learner_annotations(session, book)}


@app.get("/books")
def books_route() -> dict:
    return {"items": books.entries(), "default": books.default_id()}


@app.post("/books/import")
async def books_import_route(request: Request, name: str = "book.pdf") -> dict:
    """Forge a working copy from a PDF the reader uploads. Local only."""
    return books.forge(await request.body(), name)


@app.get("/book")
def book_reader_route() -> HTMLResponse:
    return book_reader()


@app.get("/book/meta")
def book_meta_route(book: str | None = None) -> dict:
    return book_meta(book)


@app.get("/book/page/{number}/lines")
def book_lines_route(number: int, book: str | None = None) -> dict:
    return book_lines(number, book)


@app.get("/book/page/{number}.png")
def book_page_image_route(number: int, book: str | None = None) -> FileResponse:
    return book_page_image(number, book)


@app.get("/book/page/{number}")
def book_page_route(number: int, book: str | None = None) -> dict:
    return book_page(number, book)


@app.get("/book/search")
def book_search_route(q: str = "", book: str | None = None) -> dict:
    return book_search(q, book)


@app.get("/book/locate")
def book_locate_route(q: str = "", book: str | None = None) -> dict:
    return book_locate(q, book)


@app.get("/book/steps")
def deck_coverage_route(book: str | None = None) -> dict:
    return deck_coverage(book)


@app.get("/book/steps/{section}")
def deck_section_route(section: str, book: str | None = None) -> dict:
    return deck_section(book, section)


class DeckBuildRequest(BaseModel):
    book: str | None = None
    section: str | None = None


@app.post("/book/steps/build")
def deck_build_route(request: DeckBuildRequest) -> dict:
    return deck_build(request.book, request.section)
