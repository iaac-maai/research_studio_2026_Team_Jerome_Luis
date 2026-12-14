"""D155: the resident's verdict in plain words, the engineer's numbers in full. Spec: spec/features/two_readers.md."""
import ast
import re
from pathlib import Path

import pytest

from app.theme import ICONS, TONES, state
from app.verdict import CONFIRM, PLAIN, answer, card_html, width_words

FORBIDDEN = re.compile(r"\b(safe|safety clearance|clearance|permit|cleared|no risk|no danger)\b", re.I)
SRC = Path(__file__).resolve().parents[1] / "src" / "app" / "second_look.py"


def test_every_answer_has_words_a_sign_and_a_colour():
    for key in ("Category 3", "Expert needed", "Category 2", "Category 1", "Retake", "Crack found", "No crack found"):
        head, line = PLAIN[key]
        assert head and line and key in ICONS and key in TONES


def test_no_text_says_safe_or_clearance():  # rule 1; "not a safety check" is the one allowed use of the word
    for head, line in PLAIN.values():
        assert not FORBIDDEN.search(head)
        assert not FORBIDDEN.search(line.replace("not a safety check", ""))


def test_width_in_words_has_one_decimal_at_most():
    assert width_words(0.458) == "about 0.5 mm wide"
    assert width_words(2.0) == "about 2 mm wide"
    assert width_words(1.26) == "about 1.3 mm wide"
    assert width_words(0.04) == "under 0.1 mm wide"
    assert width_words(None) == "" and width_words(float("nan")) == "" and width_words(0) == ""


def test_an_engineer_must_confirm_category_3_and_every_referral():  # rule 4
    assert CONFIRM == {"Category 3", "Expert needed"}
    for statement, level in (("Crack found", "Category 3"), ("Expert needed", None), ("Crack found", "Expert needed")):
        assert "An expert must confirm" in card_html(statement, level, "a reason")
    for statement, level in (("Crack found", "Category 1"), ("Crack found", "Category 2"), ("Retake", None)):
        assert "An expert must confirm" not in card_html(statement, level, "a reason")


def test_doubt_never_reads_as_category_1():  # rule 2
    assert answer("Expert needed", None) == "Expert needed"
    assert answer("Crack found", None) == "Crack found"  # no level yet: one more photo, never Category 1
    assert answer("something new", None) == "Expert needed"
    assert PLAIN["Category 1"][0] not in card_html("Expert needed", None, "unsure")


def test_the_level_from_the_rules_wins_over_the_statement():  # rule 5: the card only words the level
    html = card_html("Crack found", "Category 2", "thin crack in a wall")
    assert PLAIN["Category 2"][0] in html and "verdict--attention" in html


def test_every_card_carries_the_rules_reason():  # AGENTS.md: every output carries a one-sentence reason
    assert "<b>Why:</b> thin crack in a wall" in card_html("Crack found", "Category 2", "thin crack in a wall")


def test_one_thing_to_do_first_the_rest_folded():
    html = card_html("Crack found", "Category 3", "r", ["first", "second", "third"])
    assert html.index("Do this now") < html.index("first") < html.index("More advice (2)") < html.index("second")
    assert "More advice" not in card_html("Crack found", "Category 3", "r", ["only one"])


def test_an_estimated_width_says_so():
    assert "roughly 0.5 mm wide (estimated)" in card_html("Crack found", "Category 2", "r", width_mm=0.46, estimated=True)


def test_text_is_escaped():
    html = card_html("Crack found", "Category 2", "<script>x</script>", ["<b>do</b>"])
    assert "<script>" not in html and "<b>do</b>" not in html


def test_level_pills_carry_a_sign_as_well_as_a_colour():
    assert "▲" in state("Category 3") and "?" in state("Expert needed") and "◆" in state("Category 2")
    assert "State--dot" in state("Something else")


def test_a_crack_without_a_level_is_not_painted_as_category_3():  # a referral (rule 2), not red
    assert TONES["Crack found"] != TONES["Category 3"]


def _wall_function(name: str):
    """One function of second_look.py, run on its own (the page itself loads the models)."""
    tree = ast.parse(SRC.read_text(encoding="utf-8"))
    fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == name)
    ns: dict = {}
    exec(compile(ast.Module(body=[fn], type_ignores=[]), str(SRC), "exec"), ns)
    return ns[name]


def test_the_engineer_gets_every_number_and_a_dash_where_none():
    tech = _wall_function("tech_line")
    full = tech({"measured": True, "confidence": 0.92, "card": {"tilt_deg": 4.0},
                 "crack": {"found": True, "width_max_mm": 0.458, "width_uncertainty_mm": 0.11, "width_median_mm": 0.3,
                           "length_main_mm": 400.0, "shape": {"angle_to_vertical_deg": 28.0}},
                 "triage": {"element_probability": 0.81}})
    for part in ("0.46 ± 0.11 mm", "0.30 mm", "L 400 mm", "θ 28°", "p 92%", "cam 86°", "81% element"):
        assert part in full, part
    empty = tech({})
    assert "no card" in empty and "θ —°" in empty and "p —" in empty and "cam —°" in empty


@pytest.mark.parametrize("words", ["Crack found", "Retake"])
def test_the_status_strip_names_no_statement(words):  # the wall shows risk tabs only (D78)
    assert words not in SRC.read_text(encoding="utf-8").split("def status_strip")[1].split("def tech_line")[0]


def test_the_answer_and_what_to_do_stay_open_the_why_folds_away():  # UX round, 14 Dec 2026
    html = card_html("Crack found", "Category 2", "thin crack in a wall", ["first", "second"])
    fold = html.index('<details class="verdict-more">')
    assert html.index("Do this now") < fold < html.index("<b>Why:</b>")


def test_expert_needed_is_not_worded_as_a_failure():
    head, line = PLAIN["Expert needed"]
    assert "expert" in head and "not a bad sign" in line.lower()  # Luis, 14 Dec 2026: "expert" for the resident


def test_the_answer_shows_pictures_and_says_expert():  # Luis, 14 Dec 2026
    from app.verdict import expert, gauge_html, scale_html
    html = card_html("Crack found", "Category 2", "an engineer reads it", ["Tell the engineer"], width_mm=0.46,
                     risks={"now": "Low", "quake": "High", "why_now": "w1", "why_quake": "w2"})
    assert 'vs-c vs-2 on' in html and 'class="vgauge"' in html and 'class="vr-bars"' in html
    assert "engineer" not in html.lower() and "Tell the expert" in html  # the resident reads "expert"
    assert html.index("Why, and more") < html.index("w1")  # the reasons fold away
    assert "An expert decides" in scale_html("Expert needed") and scale_html("Retake") == ""
    assert gauge_html(None) == "" and expert("Engineers and an engineer") == "Experts and an expert"


def test_the_residents_page_keeps_the_technical_details_out():  # Luis, 14 Dec 2026
    src = (Path(__file__).parents[1] / "src" / "app" / "second_look.py").read_text(encoding="utf-8")
    page = src.split("    upload_key = key\n    result = done[upload_key]")[1].split("\ndef verdict_waits")[0]
    assert "measurement_block(" not in page and "how_sure(" not in page
    assert 'st.expander("Details for the engineer")' not in src and 'st.expander("How it was read")' not in src
