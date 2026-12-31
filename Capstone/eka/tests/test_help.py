"""Nothing can be shown on screen without an explanation."""
from src.workbench.help import CARD_PARTS, load_help, parse_help, required_keys
from src.workbench.menu import ALL_METHODS


def test_every_method_setting_and_metric_has_help():
    entries = load_help()
    missing = [k for k in required_keys() if k not in entries]
    assert not missing, f"Add help entries to docs/help/ for: {missing}"


def test_entries_are_complete():
    for key, e in load_help().items():
        assert e.title and e.short, f"{key}: needs a title and a one-line summary"
        assert len(e.short) <= 160, f"{key}: the one-liner is {len(e.short)} characters; keep it to 160"
        assert e.source, f"{key}: say where in the course it comes from"


def test_method_cards_have_the_five_parts():
    entries = load_help()
    for method in ALL_METHODS:
        body = entries[method.key].body
        missing = [part for part in CARD_PARTS if f"**{part}.**" not in body]
        assert not missing, f"{method.key}: card is missing {missing}"


def test_no_orphan_entries():
    """Help for something that no longer exists is misleading; remove it with the method."""
    extra = set(load_help()) - set(required_keys())
    assert not extra, f"Help entries with nothing to explain: {sorted(extra)}"


def test_parse_help():
    (entry,) = parse_help("# File\n\n## a.b — Title here\n> One line\n> continued.\n\nBody **text**.\n\n*Source: Week 6*\n")
    assert (entry.key, entry.title, entry.short) == ("a.b", "Title here", "One line continued.")
    assert entry.body == "Body **text**." and entry.source == "Week 6"
    assert "One line continued." in entry.card and "Week 6" in entry.card
