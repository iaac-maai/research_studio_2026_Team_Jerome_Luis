"""Scene check: is the photo a close-up (P), a whole element (O) or a whole building (S)? Spec: spec/features/scene_gate.md
(D54). The model reads the scale; written rules decide what happens: a crack photo of a whole building is a Retake; one
that looks like a whole element goes to the crack model, and without a crack line it is a Retake, never "No crack
found" (D110); an element photo must not be a close-up.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parents[2]
MODEL_FILE = ROOT / "models" / "scene_convnext_tiny_phinet1.pt"
ARCH = "convnext_tiny"
SCENES = ["object", "close_up", "structure"]  # PHI-Net task 1 order: 0 object (O), 1 pixel (P), 2 structural (S)
NAMES = {"object": "a whole element", "close_up": "a close-up of a surface", "structure": "a whole building"}
TEMPERATURE = 0.76  # fitted on the validation images (D54, data/processed/scene_gate.json, 11 Nov)
CLOSE_UP_MIN = 0.1  # chosen on the validation images (D54): at most 5 % of close-ups sent to retake; illustrative
CLOSE_UP_RETAKE_TARGET = 0.05  # at most this share of real close-ups sent to retake (illustrative)
SIZE = 224
MEAN, STD = np.array([0.485, 0.456, 0.406]), np.array([0.229, 0.224, 0.225])
RETAKE_WIDE = ("This looks like {seen}, not a wall with a crack: go closer, about 1 m or nearer, so the crack and the "
               "wall around it fill most of the photo. With a bank card next to the crack the app also accepts photos "
               "from farther away.")
RETAKE_BUILDING = ("This looks like a whole building, not a wall with a crack: go closer, about 1 m or nearer, so the "
                   "crack and the bank card fill most of the photo.")
RETAKE_CLOSE = "This is a close-up: step back so the whole column, beam or wall is in the photo."
FAR_NOTE = ("The photo looks farther than a close-up ({seen}, {p:.0%}): the crack model reads it, but if it finds no "
            "crack line the answer is a retake, never \"No crack found\" (D110).")
FAR_NO_CRACK = ("No crack line found, but the photo looks farther than a close-up, where thin cracks do not show: go "
                "closer, about 1 m or nearer, so the crack and the wall around it fill most of the photo.")
FAR_CRACK = " The photo is far: for the width, take it again closer, with a bank card next to the crack."


@dataclass
class SceneAnswer:
    scene: str | None  # the most likely scene, or None without a model
    close_up: float | None  # calibrated probability of a close-up
    ok: bool
    reason: str
    far: bool = False  # D110: let through to the crack model, but farther than a close-up

    def to_dict(self) -> dict:
        return {"scene": self.scene, "close_up_probability": None if self.close_up is None else round(self.close_up, 3),
                "ok": self.ok, "far": self.far, "reason": self.reason, "close_up_min": CLOSE_UP_MIN}


def load(path: Path = MODEL_FILE, device: str = "cpu"):
    """The scene network, or None when the file is not on this laptop (then no scene check, as before D54)."""
    if not Path(path).exists():
        return None
    import torch
    from experiments.element_baseline import build_model
    m = build_model(ARCH, pretrained=False, n_classes=len(SCENES))
    m.load_state_dict(torch.load(path, map_location="cpu"))
    return m.to(device).eval()


def calibrate(prob: np.ndarray, temperature: float) -> np.ndarray:
    p = np.clip(prob, 1e-12, 1.0) ** (1.0 / temperature)
    return p / p.sum(axis=-1, keepdims=True)


def probabilities(model, photo: Image.Image, device: str = "cpu") -> dict[str, float]:
    import torch
    img = ImageOps.exif_transpose(photo).convert("RGB").resize((SIZE, SIZE), Image.BILINEAR)
    x = (np.asarray(img, dtype=np.float32) / 255 - MEAN) / STD
    t = torch.from_numpy(x.transpose(2, 0, 1)[None].astype(np.float32)).to(device)
    with torch.no_grad():
        p = (torch.softmax(model(t), 1) + torch.softmax(model(t.flip(3)), 1)) / 2
    return dict(zip(SCENES, map(float, calibrate(p.cpu().numpy()[0], TEMPERATURE))))


CARD_NEAR_SHARE = 0.04  # D279, of the photo's long side: a card this long means at most about 2 m of wall in the photo
HALVES_NEEDED = 2  # with a card found: this many of the photo's four halves read as a close-up are enough (D58)


def crack_photo_check(probs: dict[str, float] | None, close_up_min: float = CLOSE_UP_MIN,
                      card_found: bool = False, halves: list[float] | None = None,
                      card_share: float | None = None) -> SceneAnswer:
    """A crack photo must be a close-up; otherwise Retake (rule 2: an unusable photo means retake).
    With a bank card found in the photo (D68), the photo shows a wall at a known distance: a crack photo from about
    1 m reads as 'a whole element' to this model (trained on very close PHI-Net close-ups), so then only a photo
    that looks most like a whole building is a Retake, unless 2 of its 4 halves read as a close-up (D58): a card and
    the hand holding it, never seen in training, can pull a dark wall's photo to 'a whole building'.
    halves: the close-up probability of the photo's top, bottom, left and right halves (only with a card found)."""
    if probs is None:
        return SceneAnswer(None, None, True, "No scene check (model not installed).")
    best = max(probs, key=probs.get)
    if card_found:
        if best != "structure" or (card_share or 0) >= CARD_NEAR_SHARE:  # D279: so near, it is no whole building
            return SceneAnswer(best, probs["close_up"], True, f"A wall with the bank card ({NAMES[best]}, "
                                                              f"{probs[best]:.0%}): the card shows it is a wall.")
        if halves is not None and sum(h >= close_up_min for h in halves) >= HALVES_NEEDED:
            return SceneAnswer("close_up", max(halves), True, f"A close-up: {sum(h >= close_up_min for h in halves)} "
                               "of the photo's 4 halves read as one (the card and the hand do not count against it).")
        return SceneAnswer(best, probs["close_up"], False, RETAKE_BUILDING)
    if probs["close_up"] >= close_up_min:
        return SceneAnswer(best, probs["close_up"], True, f"A close-up ({probs['close_up']:.0%}).")
    if probs["structure"] >= probs["object"]:  # a whole building: a retake, as before (D54)
        return SceneAnswer(best, probs["close_up"], False, RETAKE_WIDE.format(seen=NAMES["structure"]))
    # D110: a whole element, or a crack close-up this model (trained on very close PHI-Net close-ups) takes for one:
    # the crack model reads it; with no crack line found, the answer is a retake (run_measured), never "No crack found"
    return SceneAnswer(best, probs["close_up"], True, FAR_NOTE.format(seen=NAMES["object"], p=probs["object"]), far=True)


def element_photo_check(probs: dict[str, float] | None) -> SceneAnswer:
    """An element photo must not be a close-up: a close-up cannot show which element it is."""
    if probs is None:
        return SceneAnswer(None, None, True, "No scene check (model not installed).")
    best = max(probs, key=probs.get)
    if best == "close_up":
        return SceneAnswer(best, probs["close_up"], False, RETAKE_CLOSE)
    return SceneAnswer(best, probs["close_up"], True, f"Shows {NAMES[best]} ({probs[best]:.0%}).")


def choose_close_up_min(p_close_up: np.ndarray, is_close_up: np.ndarray, target: float = CLOSE_UP_RETAKE_TARGET,
                        candidates=tuple(round(0.05 * k, 2) for k in range(1, 20))) -> float:
    """The highest threshold at which at most `target` of the real close-ups are sent to retake. Validation only."""
    real = p_close_up[is_close_up]
    ok = [c for c in candidates if real.size and np.mean(real < c) <= target]
    return max(ok) if ok else min(candidates)


def halves_of(photo: Image.Image) -> list[Image.Image]:
    """Top, bottom, left and right halves."""
    img = ImageOps.exif_transpose(photo)
    w, h = img.size
    return [img.crop((0, 0, w, h // 2)), img.crop((0, h // 2, w, h)), img.crop((0, 0, w // 2, h)),
            img.crop((w // 2, 0, w, h))]


def check(model, photo: Image.Image, device: str = "cpu", kind: str = "crack", card_found: bool = False,
          card_share: float | None = None) -> SceneAnswer:
    probs = None if model is None else probabilities(model, photo, device)
    if kind != "crack":
        return element_photo_check(probs)
    halves = None
    if card_found and probs is not None and max(probs, key=probs.get) == "structure":
        halves = [probabilities(model, h, device)["close_up"] for h in halves_of(photo)]
    return crack_photo_check(probs, card_found=card_found, halves=halves, card_share=card_share)
