

def test_yes_no_questions_are_asked_together_on_one_screen():  # UX round, 14 Dec 2026
    from app.questions import apply_taps, taps_left
    left = [q["key"] for q in taps_left({"sticking": "no"})]
    assert "sticking" not in left and "water" in left and "side" not in left
    a = {}
    apply_taps(a, ["sticking", "water", "sounds"], ["water"])
    assert a == {"sticking": "no", "water": "yes", "sounds": "no"}


def test_i_dont_know_on_the_tap_screen_stays_i_dont_know():
    from app.questions import DONT_KNOW, apply_taps, signs
    a = {}
    apply_taps(a, ["sticking", "water"], ["water"], dont_know=True)
    assert a == {"sticking": DONT_KNOW, "water": DONT_KNOW} and signs(a) == ()
