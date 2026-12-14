"""The expert's confirmation of a case (D227, spec/features/engineer_confirm.md)."""

import pytest

from app import confirm


def test_save_newest_wins_and_undo(tmp_path):
    f = tmp_path / "confirmed.jsonl"
    assert confirm.active(f) == {}
    confirm.save("a", 1, "Category 3", "Category 3", file=f)
    confirm.save("b", 2, "Expert needed", "Category 2", "Plaster only, the wall carries nothing.", file=f)
    confirm.save("a", 1, "Category 3", "Category 2", "Thin and old, no offset.", file=f)
    rows = confirm.active(f)
    assert rows["a"]["level"] == "Category 2" and rows["a"]["changed"] and rows["b"]["level"] == "Category 2"
    confirm.undo("a", 1, file=f)
    assert set(confirm.active(f)) == {"b"}


def test_a_changed_level_needs_a_sentence():
    assert confirm.problem("Category 3", "Category 3", "") is None
    assert confirm.problem("Category 3", "Category 1", "  ") is not None
    assert confirm.problem("Expert needed", "Category 2", "") is not None  # the expert decides, with a reason
    assert confirm.problem("Category 3", "Category 1", "Paint only.") is None


@pytest.mark.parametrize("level", ["Safe", "Expert needed", "Retake", None])
def test_only_a_category_is_accepted(level, tmp_path):
    assert confirm.problem("Category 2", level, "why") is not None
    with pytest.raises(ValueError):
        confirm.save("a", 1, "Category 2", level, "why", file=tmp_path / "c.jsonl")


def test_the_two_views_split_the_wall():
    entries = ["a", "b", "c"]
    done = {"b": {"level": "Category 1"}}
    assert confirm.split(entries, str, done, confirm.REVIEW) == ["a", "c"]
    assert confirm.split(entries, str, done, confirm.CONFIRMED) == ["b"]


def test_the_element_label_is_kept_for_training(tmp_path):
    """D228: the expert's element becomes a label; the photo only when it may be used for training; "Not clear"
    is no label; the newest label of a case wins."""
    from element import labels
    assert labels.save("a", "Not clear", b"jpg", tmp_path) is None
    labels.save("a", "Wall that carries only itself", None, tmp_path)  # a resident's photo: the label alone
    assert labels.latest(tmp_path)["a"]["class"] == "wall" and labels.trainable(tmp_path) == 0
    labels.save("b", "Column", b"jpg", tmp_path)
    labels.save("a", "Slab", b"jpg", tmp_path)
    rows = labels.latest(tmp_path)
    assert rows["a"]["class"] == "others" and rows["b"]["class"] == "column" and labels.trainable(tmp_path) == 2
    assert (tmp_path / "b.jpg").read_bytes() == b"jpg"
    assert set(labels.CHOICES.values()) - {None} <= {"beam", "column", "wall", "others"}  # the model's classes
