"""D133: the expert's corrections are saved, become labels, and a retrained model is used only behind the gate."""

import io
import threading
import time
from types import SimpleNamespace

import numpy as np
import pytest
import torch
from PIL import Image

from app import learning
from app import result_blocks as blocks
from app.core import Wall
from app.crack_view import PAGE, viewer_html
from segmentation import learn

CRACK = {"kind": "crack", "pts": [[0.1, 0.52], [0.9, 0.52]]}
SPALL = {"kind": "spalling", "pts": [[0.2, 0.1], [0.5, 0.1], [0.5, 0.3], [0.2, 0.3]]}


def _photo(side=416):
    a = np.full((side, side, 3), 170, np.uint8)
    a[side // 2 - 1:side // 2 + 2] = 40  # a dark horizontal crack, a few px above the drawn line
    buf = io.BytesIO()
    Image.fromarray(a).save(buf, "JPEG", quality=95)
    return Image.fromarray(a), buf.getvalue()


class Blind(torch.nn.Module):
    """Marks only the rows given (as a false crack); sees nothing else."""
    def __init__(self, rows=()):
        super().__init__()
        self.rows = rows

    def forward(self, x):
        z = torch.full((x.shape[0], 1, *x.shape[2:]), -6.0)
        for r in self.rows:
            z[:, :, r] = 6.0
        return z


def test_save_replace_and_empty(tmp_path):
    _, jpeg = _photo()
    cracks = [{"paths": [[[0.1, 0.8, 1.0], [0.9, 0.8, None]]]}]
    d = learn.save(jpeg, {"added": [CRACK], "removed": [0, 7]}, cracks, tmp_path)
    (photo, label), = learn.load(tmp_path)
    assert photo.size == (416, 416) and label["removed"] == [[[[0.1, 0.8], [0.9, 0.8]]]] and len(label["added"]) == 1
    assert learn.recall(jpeg, cracks, tmp_path) == {"added": [CRACK], "removed": [0]}  # the same photo again
    assert learn.recall(b"another", cracks, tmp_path) is None
    learn.save(jpeg, {"added": [CRACK, SPALL], "removed": []}, cracks, tmp_path)
    assert len(learn.load(tmp_path)) == 1 and d.exists()  # the same photo: replaced
    assert learn.save(jpeg, {"added": [], "removed": []}, cracks, tmp_path) is None and not learn.load(tmp_path)


def test_label_follows_the_crack_and_drops_what_was_removed():
    photo, _ = _photo()
    corr = {"added": [CRACK, SPALL], "removed": [[[[0.0, 0.8], [1.0, 0.8]]]]}
    s = learn.make_label(photo, corr, Blind(rows=[333, 80]), "cpu")  # row 333: the removed crack; row 80: in the spalling
    rows = np.nonzero(s["line"][:, 100:300])[0]
    assert abs(rows.mean() - 208) < 2  # snapped from the drawn row 216 to the dark line
    assert s["y"][208, 200] and not s["y"][333].any() and not s["y"][80, 90:200].any() and s["y"][80, 300]
    assert s["w"][216, 200] == 0  # beside the drawn crack: ignored


@pytest.mark.parametrize("new, after, ok", [
    ({"f1": 0.79, "false": 0.02}, {"found": 0.9, "wrong": 0.0}, False),  # forgets the old cracks
    ({"f1": 0.80, "false": 0.05}, {"found": 0.9, "wrong": 0.0}, False),  # more false cracks
    ({"f1": 0.80, "false": 0.02}, {"found": 0.1, "wrong": 0.0}, False),  # drawn crack found less
    ({"f1": 0.80, "false": 0.02}, {"found": 0.3, "wrong": 0.2}, False),  # no gain
    ({"f1": 0.797, "false": 0.025}, {"found": 0.9, "wrong": 0.1}, True)])
def test_gate(new, after, ok):
    base, before = {"f1": 0.80, "false": 0.02}, {"found": 0.3, "wrong": 0.2}
    assert (learn.gate(base, new, before, after) is None) == ok


def test_blend_is_between_the_old_and_the_new():
    m = torch.nn.Linear(2, 1)
    old, new = {k: torch.zeros_like(v) for k, v in m.state_dict().items()}, {k: torch.ones_like(v) for k, v in m.state_dict().items()}
    learn.blend(m, old, new, 0.25)
    assert torch.allclose(m.weight, torch.tensor(0.25))


def test_only_test_photos_are_kept_for_training(tmp_path, monkeypatch):
    """Rule 9: a resident's consent covers the experts' wall, not training."""
    monkeypatch.setattr(blocks, "CORRECTIONS_DIR", tmp_path)
    _, jpeg = _photo()
    wall = Wall()
    for test, n in ((False, 0), (True, 1)):
        e = SimpleNamespace(number=5, stats={"test": test}, zoom=jpeg, marks=None)
        out = blocks.save_entry_corrections(e, {"added": [CRACK], "removed": []}, wall)
        assert len(learn.load(tmp_path)) == n and bool(out.get("learn")) == test


def test_done_saves_and_the_drawing_comes_back():
    done = PAGE[PAGE.index('$("e-done").onclick'):][:400]
    assert "sl-corrections" in done and "e-send" not in PAGE
    html = viewer_html(b"", None, corrected={"added": [CRACK], "removed": []})
    assert '"corrected": {"added"' in html
    assert '"engineer": false' in viewer_html(b"", None, engineer=False)  # no pencil on a phone without a crack line


def test_one_run_at_a_time_and_the_passed_model_is_taken(tmp_path, monkeypatch):
    monkeypatch.setattr(learn, "STATE", tmp_path)
    runs, taken = [], []

    def fake_run(*a, **k):
        runs.append(1)
        time.sleep(0.2)
        learn.status(state="used", text="")
    monkeypatch.setattr(learning.subprocess, "run", fake_run)
    monkeypatch.setattr(learning, "take", lambda *a: taken.append(a[0]))
    monkeypatch.delenv("SECOND_LOOK_NO_RETRAIN", raising=False)
    for _ in range(4):
        assert learning.request("model", "cpu", threading.Lock())
    for _ in range(100):
        if learning._thread is None:
            break
        time.sleep(0.05)
    assert len(runs) <= 2 and taken and set(taken) == {"model"}
    monkeypatch.setenv("SECOND_LOOK_NO_RETRAIN", "1")
    assert not learning.request("model", "cpu", threading.Lock())


def test_take_changes_the_running_model(tmp_path, monkeypatch):
    new, running = torch.nn.Linear(2, 1), torch.nn.Linear(2, 1)
    monkeypatch.setattr(learn, "load_checkpoint", lambda *a: new)
    learning.take(running, "cpu", threading.Lock())
    assert torch.equal(running.weight, new.weight)


def test_v5_can_be_asked_for(tmp_path, monkeypatch):
    (tmp_path / "l.pt").write_bytes(b"x")
    monkeypatch.setattr(learn, "LEARNED", tmp_path / "l.pt")
    monkeypatch.delenv("SECOND_LOOK_BASE_MODEL", raising=False)
    assert learn.current_model() == learn.LEARNED
    monkeypatch.setenv("SECOND_LOOK_BASE_MODEL", "1")
    assert learn.current_model() == learn.BASE
