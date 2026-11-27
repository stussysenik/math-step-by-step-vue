from corpus import get_problem, load_problems, problems_for
from engine import solve
from ode import compute


def verify(item: dict) -> dict:
    if item.get("domain") == "ode":
        return compute(item["statement"], "clearest")
    return solve(item["statement"], "clearest")


def test_corpus_ids_are_unique():
    items = load_problems()
    ids = [item["id"] for item in items]
    assert len(ids) >= 17
    assert len(ids) == len(set(ids))


def test_every_corpus_problem_is_verified():
    for item in load_problems():
        result = verify(item)
        assert result["badge"] == "verified", f"{item['id']}: {result.get('reason')}"


def test_sections_carry_verified_practice():
    for section in ("1.1", "1.3", "1.5"):
        items = problems_for(section)
        assert len(items) >= 3, section
        assert all(item["section"] == section for item in items)
    assert problems_for(None) == []
    assert problems_for("99.9") == []


def test_dependency_links_resolve():
    ids = {item["id"] for item in load_problems()}
    for item in load_problems():
        assert set(item["requires"]) <= ids
        assert set(item["next"]) <= ids


def test_every_item_has_a_source_pointer_and_license():
    for item in load_problems():
        source = item["source"]
        assert source["pointer"]
        assert source["license"] == "CC0"


def test_get_problem_returns_none_for_unknown_id():
    assert get_problem("missing") is None
