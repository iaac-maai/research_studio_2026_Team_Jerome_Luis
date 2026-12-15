"""Luis, 14 Dec 2026: the way back from the expert to the resident (feedback.py) and the resident's end
(resident_end.py). Never "safe", never a clearance (rule 1); nothing changes a level (rule 5)."""
import inspect
import io
import json
from types import SimpleNamespace as N

from PIL import Image

from app import feedback, resident_end

CRACK = {"statement": "Crack found", "triage": None, "element": None, "measured": False, "answers": None}


def test_a_crack_sent_alone_lacks_photo_2_the_width_and_the_answers():
    assert feedback.missing(CRACK) == ["photo2", "card", "questions"]
    full = {**CRACK, "element": {"element": "column"}, "measured": True, "answers": {"floor": "ground", "side": "inside"}}
    assert feedback.missing(full) == []
    assert feedback.missing({**full, "answers": {"floor": "dont_know", "side": "inside"}}) == ["questions"]
    assert feedback.missing({"statement": "Retake"}) == []  # nothing to ask of a photo without a crack


def test_serious_uses_only_what_the_app_already_read():
    assert not feedback.serious(CRACK)
    assert feedback.serious({**CRACK, "width_band_of_upper_end": "1 to 3 mm"})  # the matrix's own bands
    assert not feedback.serious({**CRACK, "width_band_of_upper_end": "0.3 to 1 mm"})
    assert feedback.serious({**CRACK, "triage": {"level": "Category 3"}})
    assert feedback.serious({**CRACK, "exposed_steel": {"seen": True}})
    assert feedback.thin({**CRACK, "exposed_steel": {"seen": True}})  # serious, and three things missing
    assert not feedback.thin({**CRACK, "exposed_steel": {"seen": True}, "element": {"e": 1}, "measured": True})


def test_asks_are_kept_per_case_and_can_be_taken_back(tmp_path):
    f = tmp_path / "asks.jsonl"
    feedback.ask("abc", 3, "photo2", file=f)
    feedback.ask("abc", 3, "questions", file=f)
    feedback.take_back("abc", "questions", file=f)
    assert list(feedback.active(f)) == ["abc"] and list(feedback.active(f)["abc"]) == ["photo2"]
    f.write_text(f.read_text() + "not json\n" + json.dumps({"case": "x", "kind": "nonsense"}) + "\n")
    assert list(feedback.active(f)) == ["abc"]
    try:
        feedback.ask("abc", 3, "safe", file=f)
        raise AssertionError("an unknown ask was saved")
    except ValueError:
        pass


def test_the_resident_reads_sent_asked_then_looked_at():
    s = feedback.status(CRACK, "abc", {}, {})
    assert s["stage"] == "sent" and [x[1] for x in s["steps"]] == ["ok", "now", ""]
    s = feedback.status(CRACK, "abc", {}, {"abc": {"photo2": {}}})
    assert s["stage"] == "asked" and s["asks"][0][1] == feedback.ASKS["photo2"][1] and not s["asks"][0][2]
    filled = {**CRACK, "element": {"element": "wall"}}  # photo 2 came in: the ask is done
    assert feedback.status(filled, "abc", {}, {"abc": {"photo2": {}}})["stage"] == "sent"
    s = feedback.status(CRACK, "abc", {"abc": {"level": "Category 3", "at": "2026-12-14 18:00"}}, {"abc": {"photo2": {}}})
    assert s["stage"] == "seen" and "get in touch" in s["line"] and s["level"] == "Category 3"
    assert feedback.status(CRACK, None, {}, {}, shared=False)["stage"] == "private"
    words = " ".join(" ".join(v) for v in feedback.SEEN.values()) + " ".join(a[1] for a in feedback.ASKS.values())
    assert "safe" not in words.lower() and "clearance" not in words.lower()  # rule 1


def _result():
    return N(statement="Crack found", triage={"level": "Category 2"}, wall_number=7, received_at=1_765_700_000.0,
             answers={}, exposed_steel=None, steel_element=None, element=None,
             overlay=Image.new("RGB", (800, 600), "grey"))


def test_the_summary_is_a_picture_and_a_pdf_with_the_steps():
    s = resident_end.summary(_result(), feedback.status(CRACK, "abc", {}, {}), "https://x.example/?case=abc")
    assert s["level"] == "Category 2" and s["number"] == 7 and s["todo"]
    jpg = resident_end.picture(s, Image.new("RGB", (800, 600), "grey"))
    im = Image.open(io.BytesIO(jpg))
    assert im.format == "JPEG" and im.width == resident_end.W and 1200 < im.height < 5200
    assert resident_end.pdf(jpg)[:5] == b"%PDF-"
    html_ = resident_end.status_html(s["status"]) + resident_end.todo_html(s["todo"])
    assert 'class="end-steps"' in html_ and "<li" in resident_end.todo_html(s["todo"]) and "safe" not in html_.lower()


def test_the_page_ends_with_it_and_the_expert_can_ask():
    from app import second_look, wall_look
    src = inspect.getsource(second_look)
    assert "end_block(result, upload_key)" in inspect.getsource(second_look.phone_page)
    assert "@st.fragment(run_every=8)\ndef _end_live(" in src  # the expert's answer appears by itself
    assert 'case_page(st.query_params["case"])' in src and 're.fullmatch(r"[0-9a-f]{12}"' in src
    assert src.count("ask_panel(entry)  # Luis, 14 Dec 2026") == 2  # the overlay and the result page
    assert '"SERIOUS · INFO MISSING"' in src
    assert ".end-steps" in wall_look.resident() and ".st-key-ph-end" in wall_look.resident()
