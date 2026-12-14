"""D272: the case card says the widest point of the cracks the expert left."""

import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from app import edits, second_look  # noqa: E402

MARKS = {"unit": "mm", "size": [100, 100], "widest": {"x": .5, "y": .1, "w": 1.04}, "cracks": [
    {"paths": [[[.1, .5, .3], [.2, .5, .6]]], "length": 260.0}, {"paths": [[[.5, .1, 1.1], [.5, .2, .9]]], "length": 80.0}]}
STATS = {"measured": True, "crack": {"width_max_mm": 1.04, "width_uncertainty_mm": .11, "length_main_mm": 259.0},
         "reason": "A crack line. Confidence 96%. Widest 1.04 ± 0.11 mm, length 259 mm (bank card)."}


def _entry(**kw):
    return SimpleNamespace(number=3, marks=MARKS, zoom=None, stats={**STATS, **kw})


def test_the_widest_point_is_that_of_the_cracks_left():
    assert edits.left_after(MARKS, []) is None and edits.left_after(None, [0]) is None
    assert edits.left_after(MARKS, [1])["width"] == .6
    assert edits.left_after(MARKS, [0])["width"] == 1.04  # its own crack is still there: the same ring
    assert edits.left_after(MARKS, [0, 1])["left"] == 0


def test_the_card_follows_the_edit_and_the_level_does_not(monkeypatch):
    monkeypatch.setattr(second_look.st, "session_state", {"corr_draft": {3: {"removed": [1], "draft": True}}})
    e = _entry(triage={"level": "Category 3"})
    assert second_look._edited(e)["crack"]["width_max_mm"] == 1.04  # not saved yet: the wall's row waits
    d = second_look._edited(e, live=True)
    assert second_look._width_words(d) == "0.60 mm" and d["triage"] == e.stats["triage"]
    assert "Widest 0.60 mm, length 260 mm after your edits (1 crack taken away)" in d["reason"]
    assert "± 0.11" not in d["reason"] and "read with 1.04 mm" in d["reason"]
    assert e.stats["crack"]["width_max_mm"] == 1.04  # what the app measured is kept
    saved = _entry(corrections=[{"by": "engineer", "removed": [0, 1], "added": []}])
    assert second_look._width_words(second_look._edited(saved)) == "no crack left"
