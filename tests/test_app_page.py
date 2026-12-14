from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

PAGE = str(Path(__file__).resolve().parents[1] / "src" / "app" / "second_look.py")
# The wall loads the crack model; its weights live on GitHub Releases, not in git (D39): on GitHub these are skipped
NEEDS_MODEL = pytest.mark.skipif(not (Path(__file__).resolve().parents[1] / "models" / "unet_crack.pt").exists(),
                                 reason="the crack model's weights are not on this computer (D39)")


@pytest.fixture
def page(monkeypatch):
    monkeypatch.setenv("SECOND_LOOK_WALL_KEY", "right-key")
    monkeypatch.setenv("SECOND_LOOK_URL", "https://example.trycloudflare.com")
    return AppTest.from_file(PAGE, default_timeout=60)


def test_phone_page_has_one_tick_and_states_the_consent_terms(page):
    at = page.run()
    assert not at.exception
    labels = [c.label for c in at.checkbox]  # the card tick (D56) and the share tick; consent is the upload (D34)
    assert labels == ["I put a bank or credit card next to the crack", "Share with the experts' wall",
                      "Share where the photo was taken (only experts see it, on their map)"]
    assert not any(c.value for c in at.checkbox)  # all off: no card search, nothing shared, no place, unless ticked
    text = " ".join(m.value for m in at.markdown)
    assert "temporary disguise" not in text  # the quote was removed (D78)
    assert "By confirming you agree" in text and "no faces" in text  # consent is the Confirm button (D34)
    assert not at.get("file_uploader")  # the photo comes only after Confirm


def test_wall_refuses_a_wrong_key(page):
    page.query_params["wall"] = "wrong"
    at = page.run()
    assert at.error and "presenter" in at.error[0].value


@NEEDS_MODEL
def test_wall_shows_version_model_and_call_to_action(page):
    page.query_params["wall"] = "right-key"
    at = page.run()
    text = " ".join(m.value for m in at.markdown)
    assert not at.error and "v1.0" not in text and "Human in the loop" not in text and "U-Net" in text and "your turn" not in text
    assert "temporary disguise" not in text and "Reading cracks" not in text  # no quote (D78); nothing moves (D76)
    assert "data:image/png;base64" not in text  # no QR on the wall: it has its own page (1 Nov)


def test_qr_page_shows_the_qr_alone(page):
    page.query_params["qr"] = ""
    at = page.run()
    text = " ".join(m.value for m in at.markdown)
    assert not at.error and 'class="qr-alone"' in text and "data:image/png;base64" in text
    assert "temporary disguise" not in text and len(at.checkbox) == 0  # nothing else on it


def _entries(spec):
    """Wall entries from (statement, level or None), numbered from 1."""
    import io

    from PIL import Image

    from app.core import WallEntry
    buf = io.BytesIO()
    Image.new("RGB", (40, 30), "grey").save(buf, "JPEG")
    return [WallEntry(i, s, buf.getvalue(), buf.getvalue(),
                      {"statement": s, "reason": f"reason {i}",
                       "triage": None if lv is None else {"level": lv, "element_name": "column"}})
            for i, (s, lv) in enumerate(spec, 1)]


@NEEDS_MODEL
def test_wall_sorts_by_risk_and_shows_photos_only_when_a_tab_is_clicked(page, monkeypatch, tmp_path):
    """D78: tabs by risk, highest first; no Crack found / No crack found / Retake tabs."""
    from app.core import Wall
    fake = _entries([("Crack found", "Category 3")] * 2 + [("Crack found", "Category 2")] * 3
                    + [("Crack found", "Category 1")] + [("Crack found", "Expert needed")]
                    + [("Crack found", None), ("Expert needed", None)]  # no level yet, or unsure: Expert needed
                    + [("Retake", None), ("No crack found", None), ("Crack found", "Retake")])  # not on the tabs
    monkeypatch.setattr(Wall, "entries", lambda self: fake)
    monkeypatch.setattr("app.confirm.FILE", tmp_path / "confirmed.jsonl")  # D227: no confirmed case
    page.query_params["wall"] = "right-key"
    at = page.run()
    assert not at.exception and not at.error
    assert [b.label for b in at.button] == ["To review", "Confirmed", "Open the most urgent",  # D227, D252
                                            "Category 3 `2`", "Expert needed `3`", "Category 2 `3`", "Category 1 `1`"]
    text = " ".join(m.value for m in at.markdown)
    assert "Crack found" not in text and "Retake" not in text
    assert not any("crack-rule" in m.value for m in at.markdown)  # GitHub's tabs, no cracked line (D76)
    assert _photos(at) == 0  # no photo until a tab is clicked
    at.button(key="open_Category 3").click().run()
    assert _photos(at) == 0 and _rows(at) == 2  # Category 3 opened: wide rows by waiting time (D130)
    at.button(key="open_Expert needed").click().run()
    assert _rows(at) == 3 and _photos(at) == 0  # Expert needed replaces it, with the two still waiting for photo 2
    assert sum(m.value.count("Waiting for photo 2") for m in at.markdown) == 2
    at.button(key="view_Cards").click().run()  # D141: the same three as cards
    assert _photos(at) == 3 and _rows(at) == 0
    assert at.session_state["wall_view"] == "Cards"
    assert sum(m.value.count("Waiting for photo 2") for m in at.markdown) == 2
    at.button(key="open_Expert needed").click().run()
    assert _photos(at) == 0  # a second click closes it
    at.button(key="open_Category 3").click().run()
    assert _photos(at) == 2 and _rows(at) == 0  # the choice holds in every tab


def test_risk_group_never_puts_doubt_in_a_lower_tab():
    from app.core import risk_group
    assert risk_group({"statement": "Crack found", "triage": {"level": "Category 1"}}) == "Category 1"
    assert risk_group({"statement": "Crack found", "triage": None}) == "Expert needed"  # no level yet (rule 2)
    assert risk_group({"statement": "Expert needed"}) == "Expert needed"
    assert risk_group({"statement": "Retake"}) is None and risk_group({"statement": "No crack found"}) is None
    assert risk_group({"statement": "Crack found", "triage": {"level": "Retake"}}) is None


def _photos(at) -> int:
    """Wall photos in the opened collection, laid out as cards."""
    return sum(m.value.count('class="wall-photo"') for m in at.markdown)


@NEEDS_MODEL
def test_a_card_opens_its_result_over_the_wall_on_the_same_page(page, monkeypatch, tmp_path):
    """D77: a click on a card keeps the wall (blurred behind) and opens the result in a window beside the crack;
    the close button brings the wall back. No new page."""
    import io

    from PIL import Image

    from app.core import Wall, WallEntry
    buf = io.BytesIO()
    Image.new("RGB", (40, 30), "grey").save(buf, "JPEG")
    fake = _entries([("Crack found", None)] * 2)  # no level yet: on the Expert needed tab
    monkeypatch.setattr(Wall, "entries", lambda self: fake)
    monkeypatch.setattr(Wall, "get", lambda self, n: next((e for e in fake if e.number == n), None))
    monkeypatch.setattr("app.confirm.FILE", tmp_path / "confirmed.jsonl")
    shown = []  # D253: every case opens in the viewer that can be drawn on, also without a clean photo
    monkeypatch.setattr("app.result_blocks.viewer", lambda html, key, height: shown.append(key))
    page.query_params["wall"] = "right-key"
    at = page.run()
    at.button(key="open_Expert needed").click().run()
    assert not shown
    at.button(key="open-item-2").click().run()
    assert not at.exception and at.session_state["item"] == 2
    assert shown and set(shown) == {"wall_viewer_2"}  # the clicked crack
    shown.clear()
    assert any("reason 2" in m.value for m in at.markdown)  # its window
    assert _rows(at) == 2 and dict(page.query_params).get("item") is None  # the wall stays; same page
    at.button(key="sl-close").click().run()
    assert not shown and _rows(at) == 2


def test_the_wall_keeps_the_photo_without_the_statement_band():
    """D78: the wall sorts by risk; the "CRACK FOUND" band under the photo stays on the sender's phone only."""
    import io

    import numpy as np
    from PIL import Image

    from app.core import Wall
    from segmentation.predict import draw_overlay
    img = draw_overlay(Image.new("RGB", (200, 100), "grey"), np.zeros((100, 200), bool), "Crack found", "a reason")
    assert img.height > 100
    wall = Wall()
    n = wall.add("Crack found", img, {})
    assert Image.open(io.BytesIO(wall.get(n).large)).size == (200, 100)


def test_phone_page_shows_a_sketch_on_each_tip_and_no_loop_tag(page):
    at = page.run()
    text = " ".join(m.value for m in at.markdown)
    tips = text[text.index('<div class="tips">'):]
    tips = tips[:tips.index('<p class="note">')]
    assert tips.count("<svg") == 3 and tips.count("</svg>") == 3  # one line sketch per tip (D84)
    assert "Human in the loop" not in text  # the tag is gone from the header (D84)


def _rows(at) -> int:
    """The wide rows, by waiting time (D130, D141)."""
    return sum(m.value.count('class="wo-row"') for m in at.markdown)


@NEEDS_MODEL
def test_the_engineer_confirms_a_case_and_it_moves_to_confirmed(page, monkeypatch, tmp_path):
    """D227: a case corrected and confirmed leaves To review and appears in Confirmed under the expert's level;
    Undo sends it back. The app's level is kept beside his."""
    import io

    from PIL import Image

    from app import confirm
    from app.core import Wall, WallEntry
    fake = []
    for i, colour in enumerate(("grey", "white"), 1):  # two different photos: two cases
        buf = io.BytesIO()
        Image.new("RGB", (40, 30), colour).save(buf, "JPEG")
        fake.append(WallEntry(i, "Crack found", buf.getvalue(), buf.getvalue(),
                              {"statement": "Crack found", "reason": f"reason {i}",
                               "triage": {"level": "Category 3", "element_name": "wall"}}))
    monkeypatch.setattr(Wall, "entries", lambda self: fake)
    monkeypatch.setattr(Wall, "get", lambda self, n: next((e for e in fake if e.number == n), None))
    monkeypatch.setattr(confirm, "FILE", tmp_path / "confirmed.jsonl")
    page.query_params["wall"] = "right-key"
    at = page.run()
    at.button(key="open_Category 3").click().run()
    at.button(key="open-item-2").click().run()
    at.button(key="cc_cat_2_2").click().run()  # D273: the card of Category 2
    at.button(key="conf_go_2").click().run()
    assert at.error and not confirm.active()  # a changed level needs a sentence
    at.text_input(key="conf_why_2").input("Plaster only, the infill carries nothing.").run()
    monkeypatch.setattr("element.labels.DIR", tmp_path / "labels")
    at.pills(key="cc_wrong_2").set_value(["Element"]).run()  # D273: what was wrong, tapped
    at.pills(key="conf_element_2").set_value("Wall that carries only itself").run()
    at.button(key="conf_go_2").click().run()
    row = next(iter(confirm.active().values()))
    assert row["level"] == "Category 2" and row["app_level"] == "Category 3" and row["changed"]
    assert row["element"] == "Wall that carries only itself"
    from element import labels
    assert next(iter(labels.latest(tmp_path / "labels").values()))["class"] == "wall"  # D228: a training label
    assert at.session_state["item"] is None  # the window closed: the case left To review
    at.button(key="view_confirmed").click().run()
    assert page.query_params.get("view") == "confirmed"
    at.button(key="open_Category 2").click().run()
    assert _rows(at) == 1
    at.button(key="open-item-2").click().run()
    assert any("Confirmed: Category 2" in m.value for m in at.markdown)
    at.button(key="undo_2").click().run()
    assert confirm.active() == {}


@NEEDS_MODEL
def test_the_engineer_changes_the_risk_matrix_and_his_level_leads(page, monkeypatch, tmp_path):
    """D231: the case window's "Risk matrix" tab shows the app's points; changing one gives the expert's level by the
    written rule, as the case's main level and its tab, with the app's level kept beside it, smaller."""
    import io

    from PIL import Image

    from app import matrix_edit
    from app.core import Wall, WallEntry
    from triage import score
    r = score.assess("diagonal_shear", "column", 0.46, 0.92, True, width_uncertainty_mm=0.11,
                     growing=True)  # D237: C 1, so every part counts
    buf = io.BytesIO()
    Image.new("RGB", (40, 30), "grey").save(buf, "JPEG")
    fake = [WallEntry(1, "Crack found", buf.getvalue(), buf.getvalue(),
                      {"statement": "Crack found", "reason": r.reason,
                       "triage": {"level": r.level, "reason": r.reason, "score": r.score, "element": "column",
                                  "element_name": "column", "pattern": "diagonal_shear",
                                  "pattern_name": "diagonal (shear)", "confidence": 0.92,
                                  "element_probability": 0.88, "position": "middle", "position_name": "middle",
                                  "position_reason": "assumed", "source": "auto", "why": "", "next_step": r.next_step,
                                  "engineer_review": True, "role": "main", "role_name": "main element",
                                  "mode": "brittle", "risks": r.risks()}})]
    assert r.level == "Category 3"
    monkeypatch.setattr(Wall, "entries", lambda self: fake)
    monkeypatch.setattr(Wall, "get", lambda self, n: next((e for e in fake if e.number == n), None))
    monkeypatch.setattr(matrix_edit, "FILE", tmp_path / "matrix.jsonl")
    page.query_params["wall"] = "right-key"
    at = page.run()
    at.button(key="open_Category 3").click().run()
    assert any("mx-pop" in m.value and "Diagonal (shear)" in m.value for m in at.markdown)  # on hover
    at.button(key="open-item-1").click().run()
    assert not at.exception, at.exception[0].value if at.exception else ""
    assert at.session_state["mx_E_1"] == 3 and at.session_state["mx_M_1"] == 3
    at.segmented_control(key="mx_M_1").set_value(0).run()
    row = next(iter(matrix_edit.active().values()))
    assert row["points"] == {"E": 3, "M": 0, "S": 1, "C": 1} and row["level"] == "Category 2"
    head = next(m.value for m in at.markdown if 'class="d-title"' in m.value)
    assert "Category 2" in head and "The app said" in head and "Category 3" in head
    at.button(key="mx_back_1").click().run()
    assert matrix_edit.active() == {}
