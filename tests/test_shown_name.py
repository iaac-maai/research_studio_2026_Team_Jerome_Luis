"""D287: the screen says "Not sure yet"; the rules keep their own word, so no level moves."""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from app import case_panel, matrix_view, verdict  # noqa: E402
from app.theme import label, said, state  # noqa: E402
from triage.matrix import NEEDS_ENGINEER  # noqa: E402

OLD = "Expert needed"


def _seen(html: str) -> str:
    return re.sub(r"<style>.*?</style>|<[^>]+>", " ", html, flags=re.S)


def test_said_changes_only_this_name():
    assert said(OLD) == "Not sure yet" and said("Category 3") == "Category 3" and said(None) == ""
    assert said("best Category 2, worst Expert needed") == "best Category 2, worst Not sure yet"


def test_nothing_on_the_screen_says_the_old_name():
    d = {"triage": {"level": OLD, "reason": "Model not confident enough (0.40)."}}
    for html in (label(OLD), state(OLD), verdict.card_html(OLD, OLD, "why"), matrix_view.html(d),
                 case_panel.head(7, OLD, OLD, False, d), case_panel.head(7, "Category 2", OLD, True, d)):
        assert OLD not in _seen(html) and "Not sure yet" in _seen(html)


def test_the_rules_still_send_it_to_an_expert():
    assert "Not sure yet" in NEEDS_ENGINEER and "Not sure yet" in verdict.CONFIRM  # D300: the level is now named "Not sure yet" in the rules too
    words = _seen(verdict.card_html(OLD, OLD))
    assert "An expert will look at it" in words and "An expert must confirm this result." in words


def test_the_map_filter_says_the_new_name():
    js = (Path(__file__).resolve().parents[1] / "src/app/world_map.py").read_text(encoding="utf-8")
    assert "l === 'Expert needed' ? 'Not sure yet'" in js
