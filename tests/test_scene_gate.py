"""Scene check: is the photo a close-up? (spec/features/scene_gate.md, D54). No model file is needed."""

import io

import numpy as np
import pytest
import torch
from PIL import Image

from app.core import PhotoRejected, Wall, analyse_element, run_measured
from quality import scene
from test_app_measure import DEMO_MODEL, _demo
from test_element_predict import FakeElementModel


class FakeScene(torch.nn.Module):
    """Always reads the same scene."""

    def __init__(self, kind):
        super().__init__()
        self.k = scene.SCENES.index(kind)

    def forward(self, x):
        out = torch.zeros(x.shape[0], len(scene.SCENES))
        out[:, self.k] = 6.0
        return out


class Spy(torch.nn.Module):
    """A crack model that records whether it was asked."""

    def __init__(self):
        super().__init__()
        self.called = False

    def forward(self, x):
        self.called = True
        return DEMO_MODEL(x)


def _jpeg(img):
    buf = io.BytesIO()
    img.convert("RGB").save(buf, "JPEG")
    return buf.getvalue()


def test_close_up_passes():
    a = scene.crack_photo_check({"object": 0.1, "close_up": 0.85, "structure": 0.05})
    assert a.ok and a.scene == "close_up"


def test_a_whole_building_is_a_retake_with_a_hint():
    a = scene.crack_photo_check({"object": 0.05, "close_up": 0.02, "structure": 0.93}, close_up_min=0.1)
    assert not a.ok and "building" in a.reason and "about 1 m" in a.reason and not a.far


def test_a_whole_element_goes_on_as_far():
    """D110: real crack close-ups often read as 'a whole element' to this model; the crack model reads them."""
    a = scene.crack_photo_check({"object": 0.9, "close_up": 0.05, "structure": 0.05}, close_up_min=0.1)
    assert a.ok and a.far and "never" in a.reason


def test_element_photo_must_not_be_a_close_up():
    assert not scene.element_photo_check({"object": 0.2, "close_up": 0.7, "structure": 0.1}).ok
    assert scene.element_photo_check({"object": 0.8, "close_up": 0.1, "structure": 0.1}).ok


def test_no_model_checks_nothing(tmp_path):
    assert scene.load(tmp_path / "none.pt") is None
    assert scene.crack_photo_check(None).ok and scene.element_photo_check(None).ok


def test_threshold_is_the_highest_that_keeps_close_up_retakes_under_target():
    p = np.array([0.95, 0.9, 0.8, 0.6, 0.3, 0.12, 0.08, 0.05, 0.02, 0.01])  # probabilities of real close-ups
    is_cu = np.ones(10, bool)
    c = scene.choose_close_up_min(p, is_cu, target=0.2)  # at most 2 of 10 sent to retake
    assert np.mean(p < c) <= 0.2 and np.mean(p < c + 0.05) > 0.2


def test_a_wide_view_never_reaches_the_crack_model():
    spy = Spy()
    r = run_measured(_demo(1.0)[0], spy, scene_model=FakeScene("structure"))  # D279: a near card would show it is a wall
    assert r.statement == "Retake" and not spy.called and "go closer" in r.reason
    assert r.to_dict()["scene"]["ok"] is False


def test_a_close_up_goes_on_to_the_crack_model():
    spy = Spy()
    r = run_measured(_demo(1.0)[0], spy, scene_model=FakeScene("close_up"), card_placed=True)
    assert spy.called and r.statement == "Crack found" and r.to_dict()["scene"]["ok"] is True


def test_without_a_scene_model_the_answer_is_as_before():
    with_none = run_measured(_demo(1.0)[0], DEMO_MODEL, card_placed=True)
    assert with_none.scene is None and with_none.statement == "Crack found"


def test_a_close_up_sent_as_the_element_photo_is_refused():
    r = run_measured(_demo(1.0)[0], DEMO_MODEL, card_placed=True)
    with pytest.raises(PhotoRejected, match="step back"):
        analyse_element(_jpeg(_demo(1.0)[0]), r, Wall(), FakeElementModel("column"), scene_model=FakeScene("close_up"))
    a = analyse_element(_jpeg(_demo(1.0)[0]), r, Wall(), FakeElementModel("column"), scene_model=FakeScene("object"))
    assert a.element == "column"


@pytest.mark.skipif(not scene.MODEL_FILE.exists(), reason="the trained scene model is not on this computer")
def test_the_trained_scene_model_loads():
    m = scene.load()
    p = scene.probabilities(m, _demo(1.0)[0])
    assert set(p) == set(scene.SCENES) and abs(sum(p.values()) - 1) < 1e-5


# ---------- with a card found and a 'whole building', the halves of the photo count too (D58) ----------

def test_with_a_card_two_wall_halves_are_enough():
    probs = {"object": 0.17, "close_up": 0.05, "structure": 0.78}  # the card and the hand pull the whole photo away
    assert not scene.crack_photo_check(probs).ok
    assert not scene.crack_photo_check(probs, card_found=True).ok  # D68 alone: a 'whole building' is refused
    a = scene.crack_photo_check(probs, card_found=True, halves=[0.98, 0.08, 0.98, 0.08])
    assert a.ok and "halves" in a.reason


def test_with_a_card_one_wall_half_is_not_enough():
    probs = {"object": 0.2, "close_up": 0.05, "structure": 0.75}
    assert not scene.crack_photo_check(probs, card_found=True, halves=[0.9, 0.02, 0.03, 0.01]).ok


class HalfScene(torch.nn.Module):
    """Reads a close-up only where the picture is bright (a wall), a building where it is dark (the card and hand)."""

    def forward(self, x):
        bright = (x.mean((1, 2, 3)) > 1.0).float()  # mostly wall (the card and hand pull the mean down)
        out = torch.zeros(x.shape[0], len(scene.SCENES))
        out[:, scene.SCENES.index("close_up")] = 8 * bright
        out[:, scene.SCENES.index("structure")] = 8 * (1 - bright)
        return out


def _wall_with_a_dark_corner():
    a = np.full((800, 600, 3), 220, np.uint8)
    a[300:, 250:] = 10  # the card and the hand, darker than the wall, over a quarter and more
    return Image.fromarray(a)


def test_halves_are_used_only_when_a_card_was_found():
    photo = _wall_with_a_dark_corner()
    assert not scene.check(HalfScene(), photo, kind="crack").ok
    assert scene.check(HalfScene(), photo, kind="crack", card_found=True).ok


def test_with_the_card_a_photo_from_about_a_metre_is_not_a_retake():
    """Field test of 11 Nov (D68): a crack and the card from about 50 cm read as 'a whole element'; the card shows it
    is a wall, so only a whole building is a retake then."""
    element_like = {"object": 0.8, "close_up": 0.05, "structure": 0.15}
    assert scene.crack_photo_check(element_like).far  # without a card: read, but far (D110)
    assert scene.crack_photo_check(element_like, card_found=True).ok
    building = {"object": 0.2, "close_up": 0.02, "structure": 0.78}
    a = scene.crack_photo_check(building, card_found=True)
    assert not a.ok and "building" in a.reason


def test_through_the_app_the_card_lets_an_element_like_photo_through():
    spy = Spy()
    r = run_measured(_demo(1.0)[0], spy, scene_model=FakeScene("object"), card_placed=True)
    assert spy.called and r.card is not None and r.statement == "Crack found"
    spy2 = Spy()
    r2 = run_measured(_demo(1.0)[0], spy2, scene_model=FakeScene("object"), card_placed=False)
    assert spy2.called and r2.statement == "Crack found" and "far" in r2.reason  # D110: read, and told to go closer


def test_a_far_photo_without_a_crack_line_is_a_retake_never_no_crack_found():
    """D110: thin cracks do not show on a far photo, so no crack line there is never 'No crack found'."""
    rng = np.random.default_rng(0)
    wall = Image.fromarray(rng.integers(110, 190, (480, 640, 3), dtype=np.uint8))
    assert run_measured(wall, DEMO_MODEL, scene_model=FakeScene("close_up")).statement == "No crack found"
    r = run_measured(wall, DEMO_MODEL, scene_model=FakeScene("object"))
    assert r.statement == "Retake" and "go closer" in r.reason
