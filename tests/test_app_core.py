import io

import numpy as np
import pytest
from PIL import Image

from app.core import (MAX_BYTES, ConsentMissing, PhotoRejected, Wall, analyse, make_qr, tunnel_url,
                      wall_key_ok)


class FakeModel:
    """Stands in for the U-Net: 'sees' a crack wherever the photo is dark."""

    def __call__(self, x):
        return (x.mean(1, keepdim=True) < -1.0).float() * 20 - 10


def _jpeg(crack=True, fmt="JPEG"):
    rng = np.random.default_rng(0)
    a = rng.integers(110, 190, (600, 800, 3)).astype(np.uint8)
    if crack:
        a[298:302, 50:750] = 10
    buf = io.BytesIO()
    Image.fromarray(a).save(buf, fmt)
    return buf.getvalue()


def test_no_consent_no_analysis():
    wall = Wall()
    with pytest.raises(ConsentMissing):
        analyse(_jpeg(), consent=False, share=True, wall=wall, model=FakeModel())
    assert wall.items() == []


def test_only_shared_results_reach_the_wall():
    wall = Wall()
    r = analyse(_jpeg(), consent=True, share=False, wall=wall, model=FakeModel())
    assert r.statement == "Crack found" and wall.items() == []
    analyse(_jpeg(crack=False), consent=True, share=True, wall=wall, model=FakeModel())
    assert [s for s, _ in wall.items()] == ["No crack found"]
    assert wall.counts()["No crack found"] == 1 and wall.counts()["Crack found"] == 0


def test_the_same_photo_read_again_keeps_its_number():
    # D302: an option changed after the photo, so it is read again: one case, one number, not two
    wall = Wall()
    first = analyse(_jpeg(), consent=True, share=True, wall=wall, model=FakeModel())
    again = analyse(_jpeg(), consent=True, share=True, wall=wall, model=FakeModel(), share_location=True,
                    replaces=first.wall_number)
    assert again.wall_number == first.wall_number and len(wall.entries()) == 1
    assert wall.counts()["Crack found"] == 1
    nxt = analyse(_jpeg(crack=False), consent=True, share=True, wall=wall, model=FakeModel())
    assert nxt.wall_number == first.wall_number + 1


def test_a_photo_no_longer_shared_leaves_the_wall():
    wall = Wall()
    first = analyse(_jpeg(), consent=True, share=True, wall=wall, model=FakeModel())
    analyse(_jpeg(), consent=True, share=False, wall=wall, model=FakeModel(), replaces=first.wall_number)
    assert wall.entries() == [] and wall.counts()["Crack found"] == 0


def test_wall_keeps_the_newest_and_small_copies():
    wall = Wall(size=3)
    for i in range(5):
        wall.add(f"s{i}", Image.new("RGB", (2000, 1500)))
    assert [s for s, _ in wall.items()] == ["s4", "s3", "s2"]
    assert max(Image.open(io.BytesIO(wall.items()[0][1])).size) <= 480


@pytest.mark.parametrize("data, why", [
    (b"not an image", "could not be read"),
    (b"x" * (MAX_BYTES + 1), "10 MB"),
], ids=["not_an_image", "too_large"])
def test_bad_uploads_are_refused(data, why):
    with pytest.raises(PhotoRejected, match=why):
        analyse(data, consent=True, share=True, wall=Wall(), model=FakeModel())


def test_other_formats_are_refused():
    with pytest.raises(PhotoRejected, match="JPEG, PNG or HEIC"):
        analyse(_jpeg(fmt="BMP"), consent=True, share=False, wall=Wall(), model=FakeModel())


def test_wall_key():
    assert wall_key_ok("abc", "abc")
    assert not wall_key_ok("abd", "abc") and not wall_key_ok(None, "abc") and not wall_key_ok("", "")


def test_tunnel_link_is_found_in_its_log():
    line = "2026-10-30T10:00:00Z INF |  https://quiet-river-bench-oak.trycloudflare.com                |"
    assert tunnel_url(line) == "https://quiet-river-bench-oak.trycloudflare.com"
    assert tunnel_url("INF Starting tunnel") is None


def test_qr_is_saved(tmp_path):
    img = make_qr("https://example.trycloudflare.com", tmp_path / "qr.png")
    assert (tmp_path / "qr.png").exists() and img.size[0] == img.size[1] > 100


def test_launcher_sees_a_port_already_in_use():
    import socket
    from app.launch import port_in_use
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        s.listen()
        port = s.getsockname()[1]
        assert port_in_use(port)
    assert not port_in_use(port)


def test_edges_of_missing_plaster_are_shown_as_one_dotted_patch():
    """D236: the edges of paint or plaster loss (D233) become one outline, like a spall; small bits are not shown."""
    import numpy as np

    from app.core import EDGE_PATCH_LABEL, edge_patches
    ring = np.zeros((400, 400), bool)
    ring[100:300, 100:104] = ring[100:300, 296:300] = ring[100:104, 100:300] = True
    ring[296:300, 100:285] = True  # the ring nearly closes (a gap of 11 px)
    speck = np.zeros((400, 400), bool)
    speck[20:24, 20:26] = True
    out = edge_patches([ring, speck])
    assert len(out) == 1 and out[0]["label"] == EDGE_PATCH_LABEL and out[0]["kind"] == "spalling"
    assert out[0]["share"] > 0.2  # the patch inside, not only its edge
