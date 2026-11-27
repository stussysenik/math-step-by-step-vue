import json

from fastapi.testclient import TestClient

from app import app
from learner import annotations, context, record, state

client = TestClient(app)

SESSION = "sess-test-0001"


def seed(monkeypatch, tmp_path):
    monkeypatch.setenv("LEARNER_DB", str(tmp_path / "learner.db"))
    return [
        {"verb": "page_view", "page": 28, "section": "1.1 Basic Concepts", "ts": "2026-11-27T10:00:00+00:00"},
        {
            "verb": "solve", "page": 28, "object": "3*x + 5 = 11", "ts": "2026-11-27T10:01:00+00:00",
            "payload": {"badge": "verified", "step_count": 4, "answer": "2"},
        },
        {"verb": "page_view", "page": 29, "section": "1.2 Direction Fields", "ts": "2026-11-27T10:01:30+00:00"},
        {"verb": "reveal", "page": 29, "ts": "2026-11-27T10:02:00+00:00"},
        {"verb": "page_view", "page": 31, "section": "1.3 Separable ODEs", "ts": "2026-11-27T10:03:00+00:00"},
        {
            "verb": "solve", "page": 31, "object": "y' = x*y", "ts": "2026-11-27T10:03:40+00:00",
            "payload": {"badge": "refused", "step_count": 0},
        },
    ]


def test_state_folds_events_into_attention(monkeypatch, tmp_path):
    events = seed(monkeypatch, tmp_path)
    result = record(SESSION, events)
    assert result == {"accepted": 6, "dropped": 0}

    snapshot = state(SESSION)
    assert snapshot["pages_visited"] == 3
    assert snapshot["study_seconds"] == 130
    assert snapshot["solves"] == {"verified": 1, "refused": 1}
    assert snapshot["reveals"] == 1
    assert snapshot["last_page"] == 31
    assert snapshot["next_page"] == 32
    assert [item["page"] for item in snapshot["weak_pages"]] == [31, 29]


def test_unknown_verbs_are_dropped(monkeypatch, tmp_path):
    seed(monkeypatch, tmp_path)
    assert record(SESSION, [{"verb": "telepathy", "page": 1}])["dropped"] == 1
    assert record("", [{"verb": "page_view"}])["accepted"] == 0


def test_context_packet_replaces_the_transcript(monkeypatch, tmp_path):
    record(SESSION, seed(monkeypatch, tmp_path))
    packet = context(SESSION)
    text = packet["text"]
    assert "page 31" in text
    assert "verified" in text and "refused" in text
    assert "Weak:" in text
    assert "Next: page 32" in text
    assert len(text) < 1200


def test_event_and_learner_routes(monkeypatch, tmp_path):
    monkeypatch.setenv("LEARNER_DB", str(tmp_path / "learner.db"))
    batch = {
        "session": SESSION,
        "events": [
            {"verb": "page_view", "page": 28, "section": "1.1 Basic Concepts"},
            {"verb": "solve", "page": 28, "object": "3*x + 5 = 11", "payload": {"badge": "verified", "step_count": 4}},
            {"verb": "nonsense"},
        ],
    }
    response = client.post("/events", json=batch)
    assert response.status_code == 200
    assert response.json() == {"accepted": 2, "dropped": 1}

    snapshot = client.get(f"/learner/{SESSION}/state").json()
    assert snapshot["pages_visited"] == 1
    assert snapshot["solves"]["verified"] == 1

    packet = client.get(f"/learner/{SESSION}/context").json()
    assert "Subject: book" in packet["text"]
    assert json.dumps(packet["state"])  # serializable


def annotation_events() -> list[dict]:
    return [
        {
            "verb": "spot_create", "page": 28, "section": "1.1 Basic Concepts", "object": "s1",
            "payload": {"id": "s1", "x": 0.51, "y": 0.22, "kind": "equation", "book": "kreyszig", "createdAt": 1},
        },
        {
            "verb": "note_edit", "page": 28, "object": "s1",
            "payload": {"id": "s1", "note": "watch the sign", "problem": "3*x + 5 = 11"},
        },
        {
            "verb": "solve", "page": 28, "object": "3*x + 5 = 11",
            "payload": {"spot": "s1", "problem": "3*x + 5 = 11", "kind": "equation", "badge": "verified", "step_count": 4, "answer": "2"},
        },
        {"verb": "spot_create", "page": 30, "object": "s2", "payload": {"id": "s2", "book": "other", "createdAt": 2}},
        {"verb": "spot_delete", "page": 30, "object": "s2"},
    ]


def test_annotations_fold_create_note_solve_delete(monkeypatch, tmp_path):
    monkeypatch.setenv("LEARNER_DB", str(tmp_path / "learner.db"))
    record(SESSION, annotation_events())

    items = annotations(SESSION, "kreyszig")
    assert len(items) == 1
    assert items[0]["id"] == "s1"
    assert items[0]["note"] == "watch the sign"
    assert items[0]["result"]["answer"] == "2"
    assert items[0]["x"] == 0.51
    assert state(SESSION)["spots"] == 1

    assert annotations(SESSION, "other") == []
    assert [item["id"] for item in annotations(SESSION)] == ["s1"]


def test_annotations_route_serves_the_fold(monkeypatch, tmp_path):
    monkeypatch.setenv("LEARNER_DB", str(tmp_path / "learner.db"))
    client.post(
        "/events",
        json={"session": SESSION, "subject": "kreyszig", "events": annotation_events()},
    )
    response = client.get(f"/annotations/{SESSION}", params={"book": "kreyszig"})
    assert response.status_code == 200
    items = response.json()["items"]
    assert [item["id"] for item in items] == ["s1"]
    assert "watch the sign" in context(SESSION)["text"]


def test_note_edit_reaches_the_packet_as_prose(monkeypatch, tmp_path):
    monkeypatch.setenv("LEARNER_DB", str(tmp_path / "learner.db"))
    record(SESSION, annotation_events())
    text = context(SESSION)["text"]
    assert "note watch the sign" in text


def test_own_answer_checks_are_counted(monkeypatch, tmp_path):
    monkeypatch.setenv("LEARNER_DB", str(tmp_path / "learner.db"))
    record(
        SESSION,
        [
            {"verb": "check", "page": 28, "payload": {"correct": True}},
            {"verb": "check", "page": 28, "payload": {"correct": False}},
        ],
    )
    assert state(SESSION)["checks"] == {"total": 2, "correct": 1}
    assert "Own answers: 1 correct of 2 checked" in context(SESSION)["text"]


def test_short_session_is_rejected(monkeypatch, tmp_path):
    monkeypatch.setenv("LEARNER_DB", str(tmp_path / "learner.db"))
    assert client.post("/events", json={"session": "short", "events": []}).status_code == 422
