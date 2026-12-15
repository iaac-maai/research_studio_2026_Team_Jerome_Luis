"""D169: the questions after the photo are asked as drawings before it, and not asked twice."""
from app import builder, questions
from app.questions import DONT_KNOW, BY_KEY, next_question, signs


def test_every_question_after_the_photo_has_a_place_in_the_drawing():
    full = {"level": 1, "floors": 3, "added_said": "no", "room": "living", "part": "post", "start": "joint",
            "nearby": ["damp"], "since": ["quake"]}
    a = builder.answers(full)
    # all but D219's two (the offset and cracking sounds, C5 and C10) answered before the photo; D247: the offset is
    # no longer asked after it, so the cracking sounds come next
    assert next_question(a)["key"] == "sounds"
    assert {k for k in a if k in BY_KEY} == set(BY_KEY) - {"offset", "sounds"}


def test_the_taps_map_to_the_questions_words():
    a = builder.answers({"part": "post", "start": "opening", "nearby": ["sticking", "sags"], "since": []})
    assert a["on"] == "column" and (a["near_opening"], a["near_joint"]) == ("yes", "no")
    assert (a["sticking"], a["water"], a["sagging"]) == ("yes", "no", "yes")
    assert (a["changed"], a["earthquake"]) == ("no", "no")
    assert set(signs(a)) == {"sticking_openings", "sagging"}  # a tapped sign raises the level as before


def test_dont_know_and_not_reached_stay_open():
    a = builder.answers({"part": "unknown", "start": "unknown", "nearby": None})
    assert a["on"] == a["near_opening"] == a["near_joint"] == DONT_KNOW
    assert "sticking" not in a and "changed" not in a  # not reached: asked after the photo
    assert next_question(a)["key"] == "side"


def test_no_for_a_sign_never_raises_or_lowers():
    a = builder.answers({"nearby": [], "since": []})
    assert signs(a) == ()


def test_the_four_steps_left_the_short_path_but_stay_in_tell_us_more():
    """D172 (review of 3 Dec 2026) takes D169's four steps off the short path: they stay in "Tell us more" and, when
    not reached, are asked after the photo (crack_answers leaves them unasked)."""
    js = builder.source()
    assert "nearby()" not in js and "room()" not in js  # D213: deleted, asked after the photo instead
    short = js[js.index("const SHORT = new Set(["):].split("\n", 1)[0]
    for k in ("'part'", "'start'", "'nearby'", "'since'", "'room'", "'spot'"):  # D294: 'others' on the short path
        assert k not in short
    assert "['made']" not in js and "['start'" not in js  # D186: deleted
    for name in ("const NEARBY",):  # the others stay in builder_art.js for older cases
        assert name in js


def test_the_block_after_the_photo_hides_when_the_drawing_answered_all():
    import inspect
    from app import result_blocks
    src = inspect.getsource(result_blocks.ask)
    assert "drawn_keys" in src and "already answered in your drawing" not in src  # Luis, 12 Dec 2026: not shown
    assert len(questions.QUESTIONS) == 14  # D219: + offset (C5), cracking sounds (C10)


def test_after_the_photos_only_six_questions_are_asked_each_in_the_residents_language():
    """D247 (Luis, 11 Dec 2026): after the photos only these six; the others stay for what the drawing says."""
    import json
    import inspect
    from app import result_blocks
    assert [q["key"] for q in questions.ASKED if q["key"] not in ("side", "floor", "floors_above")] == [
        "near_opening", "near_joint", "sticking", "sounds", "water", "changed"]
    a = {q["key"]: DONT_KNOW for q in questions.ASKED}
    assert next_question(a) is None  # the five left out are never asked
    assert signs({"added_floors": "yes", "sagging": "yes"}) == ("added_floors", "sagging")  # from the drawing, still counted
    t = json.loads((builder.HERE / "i18n.json").read_text(encoding="utf-8"))
    texts = {q["text"] for q in questions.QUESTIONS} | {w for q in questions.ASKED for _, w in q["options"]}
    for code in ("es", "fr", "pt", "de", "ar"):
        have = set(t["after"][code]) | set(t[code])
        assert not [x for x in texts if x not in have and not x.isdigit()], code
    src = inspect.getsource(result_blocks.ask) + inspect.getsource(result_blocks.knock)
    assert "(optional)" in src and src.index("tr(q[\"text\"])") and 'dir="rtl"' in inspect.getsource(result_blocks._dir)
