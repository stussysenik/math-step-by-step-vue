"""Append-only learning event store.

One table, one fold. Learner state and the tutor context packet are derived
from the log at read time, so the log stays the only source of truth. The
schema is subject-agnostic: a book, a course, or any future surface writes the
same rows.
"""

from __future__ import annotations

import json
import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

DEFAULT_DB = Path(__file__).resolve().parents[1] / "data" / "learner.db"
VERBS = {
    "page_view", "toc_jump", "search", "mode", "spot_create", "spot_delete",
    "note_edit", "solve", "reveal", "check", "copy_prompt", "copy_notes",
}
DWELL_CAP = 600  # seconds; a page left open overnight is not study time


def _db_path() -> Path:
    return Path(os.environ.get("LEARNER_DB", DEFAULT_DB))


def _connect() -> sqlite3.Connection:
    path = _db_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute(
        """CREATE TABLE IF NOT EXISTS events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ts TEXT NOT NULL,
            session TEXT NOT NULL,
            subject TEXT NOT NULL DEFAULT 'book',
            verb TEXT NOT NULL,
            page INTEGER,
            section TEXT,
            object TEXT,
            payload TEXT NOT NULL DEFAULT '{}'
        )"""
    )
    conn.execute("CREATE INDEX IF NOT EXISTS events_session ON events(session, id)")
    return conn


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def record(session: str, events: list[dict], subject: str = "book") -> dict:
    """Append one batch. Unknown verbs are dropped, never guessed at."""
    session = (session or "").strip()
    if not session:
        return {"accepted": 0, "dropped": len(events), "reason": "missing session"}
    rows = []
    dropped = 0
    for event in events:
        verb = str(event.get("verb") or "")
        if verb not in VERBS:
            dropped += 1
            continue
        rows.append(
            (
                str(event.get("ts") or _now()),
                session,
                (subject or "book")[:40],
                verb,
                event.get("page") if isinstance(event.get("page"), int) else None,
                (str(event["section"])[:120] if event.get("section") else None),
                (str(event["object"])[:200] if event.get("object") else None),
                json.dumps(event.get("payload") or {}, separators=(",", ":")),
            )
        )
    if rows:
        with _connect() as conn:
            conn.executemany(
                "INSERT INTO events (ts, session, subject, verb, page, section, object, payload)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                rows,
            )
    return {"accepted": len(rows), "dropped": dropped}


def _rows(session: str) -> list[sqlite3.Row]:
    with _connect() as conn:
        return conn.execute(
            "SELECT * FROM events WHERE session = ? ORDER BY id", (session,)
        ).fetchall()


def _seconds(value: str) -> float:
    try:
        return datetime.fromisoformat(value).timestamp()
    except ValueError:
        return 0.0


def _payload(row: sqlite3.Row) -> dict:
    try:
        value = json.loads(row["payload"] or "{}")
    except ValueError:
        return {}
    return value if isinstance(value, dict) else {}


def _fold_spots(rows: list[sqlite3.Row]) -> dict[str, dict]:
    """Annotations are a fold, not a table: create, note, solve and delete."""
    spots: dict[str, dict] = {}
    for row in rows:
        payload = _payload(row)
        # A solve names its annotation in the payload; every other verb uses object.
        sid = str(
            (payload.get("spot") or "")
            if row["verb"] == "solve"
            else row["object"] or payload.get("id") or ""
        )
        if row["verb"] == "spot_create":
            if not sid:
                continue
            spots[sid] = {
                "id": sid,
                "page": row["page"],
                "x": float(payload.get("x", 0.5) or 0.5),
                "y": float(payload.get("y", 0.5) or 0.5),
                "note": "",
                "problem": "",
                "kind": payload.get("kind") or "equation",
                "book": payload.get("book"),
                "section": row["section"],
                "result": None,
                "createdAt": int(payload.get("createdAt") or 0),
            }
            continue
        spot = spots.get(sid)
        if spot is None:
            continue
        if row["verb"] == "spot_delete":
            spots.pop(sid, None)
        elif row["verb"] == "note_edit":
            spot["note"] = str(payload.get("note") or "")
            if "problem" in payload:
                spot["problem"] = str(payload.get("problem") or "")
        elif row["verb"] == "solve" and sid:
            spot["problem"] = str(payload.get("problem") or spot["problem"])
            spot["kind"] = payload.get("kind") or spot["kind"]
            spot["result"] = {
                "badge": payload.get("badge"),
                "step_count": payload.get("step_count", 0),
                "answer": payload.get("answer"),
                "reason": payload.get("reason"),
            }
    return spots


def annotations(session: str, book: str | None = None) -> list[dict]:
    """Current marginalia for one book. Untagged spots predate the shelf."""
    items = [
        spot
        for spot in _fold_spots(_rows(session)).values()
        if book is None or spot["book"] in (None, book)
    ]
    return sorted(items, key=lambda spot: (spot["page"] or 0, spot["createdAt"]))


def state(session: str) -> dict:
    """Fold the log into the current learner state."""
    rows = _rows(session)
    pages: dict[int, dict] = {}
    solves = {"verified": 0, "refused": 0}
    reveals: dict[int, int] = {}
    checks = {"total": 0, "correct": 0}
    notes = 0
    last_page = None
    last_section = None
    subject = "book"

    for index, row in enumerate(rows):
        subject = row["subject"] or subject
        page = row["page"]
        if page is not None:
            last_page = page
            if row["section"]:
                last_section = row["section"]
        if row["verb"] == "page_view" and page is not None:
            entry = pages.setdefault(page, {"views": 0, "seconds": 0.0, "section": None})
            entry["views"] += 1
            if row["section"]:
                entry["section"] = row["section"]
            if index + 1 < len(rows):
                gap = _seconds(rows[index + 1]["ts"]) - _seconds(row["ts"])
                entry["seconds"] += max(0.0, min(gap, DWELL_CAP))
        elif row["verb"] == "solve":
            try:
                badge = json.loads(row["payload"]).get("badge")
            except ValueError:
                badge = None
            if badge == "refused":
                solves["refused"] += 1
            else:
                solves["verified"] += 1
        elif row["verb"] == "reveal" and page is not None:
            reveals[page] = reveals.get(page, 0) + 1
        elif row["verb"] == "note_edit":
            notes += 1
        elif row["verb"] == "check":
            checks["total"] += 1
            if _payload(row).get("correct"):
                checks["correct"] += 1

    weak = []
    for page, entry in pages.items():
        score = reveals.get(page, 0) * 2
        if page in reveals:
            weak.append((score, page, entry["section"], "answer revealed"))
    for row in rows:
        if row["verb"] != "solve":
            continue
        try:
            refused = json.loads(row["payload"]).get("badge") == "refused"
        except ValueError:
            refused = False
        if refused and row["page"] is not None:
            section = pages.get(row["page"], {}).get("section")
            weak.append((3, row["page"], section, "refused once"))
    # One row per page: the strongest reason survives, never a duplicate page.
    strongest: dict[int, tuple] = {}
    for item in weak:
        if item[1] not in strongest or item[0] > strongest[item[1]][0]:
            strongest[item[1]] = item
    weak = sorted(strongest.values(), reverse=True)

    return {
        "session": session,
        "subject": subject,
        "pages_visited": len(pages),
        "study_seconds": int(sum(entry["seconds"] for entry in pages.values())),
        "solves": solves,
        "reveals": sum(reveals.values()),
        "spots": len(_fold_spots(rows)),
        "notes": notes,
        "checks": checks,
        "last_page": last_page,
        "last_section": last_section,
        "weak_pages": [
            {"page": page, "section": section, "reason": reason}
            for _, page, section, reason in weak[:5]
        ],
        "next_page": (last_page + 1) if last_page else None,
    }


def context(session: str, limit: int = 5) -> dict:
    """A compact, deterministic packet: the whole session without a transcript."""
    snapshot = state(session)
    rows = [row for row in _rows(session) if row["verb"] in ("solve", "note_edit", "spot_create")]
    lines = [
        f"Subject: {snapshot['subject']}",
        f"Now: page {snapshot['last_page'] or 1}"
        + (f" — {snapshot['last_section']}" if snapshot["last_section"] else ""),
        f"Study time: {snapshot['study_seconds'] // 60} min across {snapshot['pages_visited']}"
        f" page{'' if snapshot['pages_visited'] == 1 else 's'}",
        f"Solves: {snapshot['solves']['verified']} verified, {snapshot['solves']['refused']} refused"
        f" · reveals: {snapshot['reveals']} · spots: {snapshot['spots']}",
    ]
    if snapshot["checks"]["total"]:
        lines.append(
            f"Own answers: {snapshot['checks']['correct']} correct of"
            f" {snapshot['checks']['total']} checked"
        )
    if snapshot["weak_pages"]:
        lines.append(
            "Weak: "
            + "; ".join(
                f"page {item['page']} ({item['reason']})" for item in snapshot["weak_pages"]
            )
        )
    recent = rows[-limit:]
    if recent:
        lines.append("Recent work:")
        for row in recent:
            try:
                payload = json.loads(row["payload"])
            except ValueError:
                payload = {}
            if row["verb"] == "solve":
                answer = payload.get("answer") or payload.get("reason") or ""
                lines.append(
                    f"- p{row['page']}: {row['object'] or 'problem'} → {answer}"
                    f" ({payload.get('badge', '?')}, {payload.get('step_count', 0)} steps)"
                )
            elif row["verb"] == "note_edit":
                note = " ".join(str(payload.get("note") or "").split())[:80]
                lines.append(f"- p{row['page']}: note {note}")
            else:
                lines.append(f"- p{row['page']}: pinned a spot")
    if snapshot["next_page"]:
        lines.append(f"Next: page {snapshot['next_page']}")
    return {"session": session, "state": snapshot, "text": "\n".join(lines)}
