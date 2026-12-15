"""D159 to D161: the stairs as one shaft in 3D, the wall's scroll reveal, the clean finish of the three pages."""
import ast
from pathlib import Path

import numpy as np

from app import builder, loading
from app.logo import favicon
from app.theme import REVEAL_CSS, REVEAL_JS, REVEAL_SELECTORS

SRC = Path(__file__).resolve().parents[1] / "src" / "app" / "second_look.py"


def _fn(name: str, **ns):
    tree = ast.parse(SRC.read_text(encoding="utf-8"))
    nodes = [n for n in tree.body if (isinstance(n, ast.FunctionDef) and n.name == name)
             or (isinstance(n, ast.Assign) and any(getattr(t, "id", "") == name for t in n.targets))]
    exec(compile(ast.Module(body=nodes, type_ignores=[]), str(SRC), "exec"), ns)
    return ns[name]


def test_the_stairs_are_one_shaft_drawn_floor_by_floor():  # D159
    js = builder.source()
    assert "solid(stairBox(S), B, ZT" not in js  # the old box in front of the whole building
    assert "stairsIn(i, z0, z1)" in js and "const stairsOn" in js and "S.core === 'box'" in js


def test_the_wall_reveals_pictures_like_the_reference():  # D160
    assert "translateY(40px)" in REVEAL_CSS and "transform 1s ease-in-out" in REVEAL_CSS
    assert "prefers-reduced-motion" in REVEAL_CSS and "prefers-reduced-motion" in REVEAL_JS
    assert "IntersectionObserver" in REVEAL_JS and ".wo-row" in REVEAL_SELECTORS


def test_the_wait_shows_the_apps_steps_and_claims_nothing():  # D161
    assert loading.photo_steps(True) == ["Checking the photo", "Finding the bank card", "Tracing the crack",
                                         "Measuring its width in mm"]
    assert "Finding the bank card" not in loading.photo_steps(False)
    html = loading.panel(["<b>x</b>"], None)
    assert "<b>x</b>" not in html and 'role="status"' in html
    for word in ("Category", "safe", "done", "finished"):
        assert word not in html


def test_the_crack_is_magenta_not_the_category_3_red():  # D161
    from segmentation.predict import RED
    assert list(RED) == [255, 45, 149]


def test_the_step_strip():  # D161
    strip = _fn("step_strip", CRACK="Crack found", UNSURE="Expert needed")

    class R:
        statement, answers, element, triage = "Crack found", {}, None, None
    html = strip(R())
    assert html.count("<li") == 3 and 'class="now"' in html and "Crack photo" in html
    R.statement = "Retake"
    assert strip(R()).count("<li") == 1


def test_the_short_path_keeps_what_the_engineer_needs():  # D161, reviewed in D172
    js = builder.source()
    short = js.split("const SHORT = new Set([")[1].split("]")[0]
    for step in ("floors", "flats", "frame", "stairsn", "level", "end"):
        assert f"'{step}'" in short, step
    for step in ("built", "spot"):  # D172, D174: asked, not on the short path (D294: 'others' is)
        assert f"'{step}'" not in short and f"['{step}'" in js, step
    assert "Tell us more" in js


def test_labels_that_are_not_levels_wear_no_level_colour():  # D161
    src = SRC.read_text(encoding="utf-8")
    assert 'label("TEST", "severe")' not in src and 'label("DEMO PLACE", "done")' not in src


def test_the_tab_icon():
    im = favicon()
    assert im.size == (64, 64) and np.asarray(im)[32, 32, 3] == 255


def test_the_category_waits_for_photo_2_unless_it_cannot_wait():  # D218
    waits = _fn("verdict_waits", CRACK="Crack found", UNSURE="Expert needed")

    class R:
        statement, triage, element = "Crack found", None, None
    assert waits(R())  # photo 1 only: the category is not shown yet
    R.element = object()
    assert not waits(R())  # photo 2 read: now it is
    R.element = None
    for t in ({"red_flag_first": True}, {"steel_first": True}):
        R.triage = t
        assert not waits(R())  # a red flag or exposed steel cannot wait
    R.triage, R.statement = None, "Retake"
    assert not waits(R())  # an unusable photo is said at once
    src = (Path(__file__).parents[1] / "src" / "app" / "second_look.py").read_text()
    i = src.index("classification_block(result, upload.file_id)  # D218")
    assert i < src.index("verdict_block(result)", i) < src.index("blocks.ask(result", i)
