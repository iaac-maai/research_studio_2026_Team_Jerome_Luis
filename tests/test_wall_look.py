"""D252: the wall's look. D249: the plaster-edge rules need a real scale."""
import inspect

from app import wall_look


def test_every_rule_is_for_the_wall_and_no_mark_is_left():
    css = wall_look.css()
    assert "__" not in css.split("@font-face")[-1].split("}", 1)[1]
    assert "\nW " not in css and "html:root .stApp.stApp .wo-row" in css
    assert css.count("{") == css.count("}")


def test_the_fonts_are_in_the_repo_with_their_licence():
    for name in ("inter", "jetbrainsmono"):
        assert (wall_look.VENDOR / f"{name}-latin.woff2").exists()
        assert "Open Font License" in (wall_look.VENDOR / f"{name}.LICENSE").read_text(encoding="utf-8")


def test_pixel_readings_do_not_use_millimetre_rules():  # D249
    from app import core
    from element import photo2
    from measure.crack import measure
    assert inspect.signature(measure).parameters["scaled"].default is True
    assert "scaled=False" in inspect.getsource(core.pixel_line)
    assert "scaled=False" in inspect.getsource(photo2.measure_px)
