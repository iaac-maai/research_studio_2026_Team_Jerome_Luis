"""Retrain the crack model on the expert's corrections, behind a gate (D133). Spec: spec/features/learn_from_corrections.md.

Usage, from the repository root (the app starts it by itself on "Done"):
    py src/segmentation/learn.py            # all saved corrections
    py src/segmentation/learn.py --steps 20 # a quick check
"""

import argparse
import hashlib
import json
import os
import shutil
import sys
import time
from pathlib import Path

import numpy as np
import torch
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))
from segmentation.predict import probability, working_image  # noqa: E402
from segmentation.train import CrackSet, load_checkpoint, to_tensor  # noqa: E402

CORRECTIONS = ROOT / "data" / "corrections"
DATA = ROOT / "data" / "processed" / "segmentation"
BASE = ROOT / "models" / "unet_crack.pt"
LEARNED = ROOT / "models" / "unet_crack_learned.pt"
STATE = ROOT / "data" / "learning"
SNAP, IGNORE = 8, 10  # px at the working size: a hand-drawn line is moved to the darkest path this near
CROP, N_CORR, N_OLD, N_CLEAN, STEPS, LR = 416, 2, 3, 3, 300, 1e-5
BLENDS = (1.0, 0.75, 0.5, 0.35, 0.2)  # share of the new weights, the largest that passes the gate is used
MAX_F1_DROP, MAX_FALSE_RISE, FALSE_SHARE = 0.005, 0.01, 0.001  # illustrative until calibrated


def photo_id(jpeg: bytes) -> str:
    return hashlib.sha1(jpeg).hexdigest()[:16]


def current_model() -> Path:
    return LEARNED if LEARNED.exists() and not os.environ.get("SECOND_LOOK_BASE_MODEL") else BASE


def save(jpeg: bytes, corr: dict, cracks: list, folder: Path | None = None) -> Path | None:
    """One folder per photo; a correction emptied again is deleted. Returns the folder, or None."""
    d = (folder or CORRECTIONS) / photo_id(jpeg)
    added = [a for a in corr.get("added") or []
             if a.get("kind") in ("crack", "spalling") and len(a.get("pts") or []) > 1]
    removed = [[[q[:2] for q in p] for p in cracks[i]["paths"]]
               for i in corr.get("removed") or [] if 0 <= i < len(cracks)]
    if not added and not removed:
        if d.exists():
            shutil.rmtree(d)
        return None
    d.mkdir(parents=True, exist_ok=True)
    (d / "photo.jpg").write_bytes(jpeg)
    tmp = d / "label.json.tmp"
    tmp.write_text(json.dumps({"added": added, "removed": removed}), encoding="utf-8")
    tmp.replace(d / "label.json")  # last, whole: a training run never reads half of it
    return d


def recall(jpeg: bytes, cracks: list, folder: Path | None = None) -> dict | None:
    """What was corrected on this very photo before, for the viewer: the drawings are never lost, learned or not."""
    try:
        c = json.loads(((folder or CORRECTIONS) / photo_id(jpeg) / "label.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    now = [[[q[:2] for q in p] for p in x["paths"]] for x in cracks]
    return {"added": c["added"], "removed": [i for i, p in enumerate(now) if p in c["removed"]]}


def load(folder: Path | None = None) -> list[tuple[Image.Image, dict]]:
    out = []
    for f in sorted((folder or CORRECTIONS).glob("*/label.json")):
        try:
            with Image.open(f.with_name("photo.jpg")) as im:
                out.append((im.convert("RGB"), json.loads(f.read_text(encoding="utf-8"))))
        except (OSError, ValueError):
            continue
    return out


def _draw(pts, w: int, h: int, width: int = 1, fill: bool = False) -> np.ndarray:
    im = Image.new("1", (w, h))
    xy = [(float(p[0]) * w, float(p[1]) * h) for p in pts]
    d = ImageDraw.Draw(im)
    if fill and len(xy) > 2:
        d.polygon(xy, fill=1)
    else:
        d.line(xy, fill=1, width=width)
    return np.array(im)


def snap(grey: np.ndarray, pts) -> np.ndarray:
    """The darkest path within SNAP px of the drawn line, as a mask one pixel wide."""
    from skimage.graph import route_through_array
    h, w = grey.shape
    band = _draw(pts, w, h, 2 * SNAP + 1)
    rows = np.clip([[float(p[1]) * h, float(p[0]) * w] for p in pts], 0, [h - 1, w - 1]).astype(int)
    band[rows[:, 0], rows[:, 1]] = True
    lo, hi = np.percentile(grey[band], [2, 98])
    cost = np.where(band, 0.05 + np.clip((grey - lo) / max(hi - lo, 1e-6), 0, 1), 1e4)
    path, _ = route_through_array(cost, tuple(rows[0]), tuple(rows[-1]), fully_connected=True, geometric=True)
    out = np.zeros((h, w), bool)
    out[tuple(np.array(path).T)] = True
    return out


def make_label(photo: Image.Image, corr: dict, model, device: str) -> dict:
    """Working image, target, weight (0 = ignored) and the corrected areas."""
    from scipy.ndimage import binary_dilation
    img, (w, h) = working_image(photo)
    work = np.array(img)[:h, :w]
    prob = probability(model, img, device)[:h, :w]
    grey = work.astype(float).mean(2)
    y, wt = prob > 0.5, ((prob < 0.1) | (prob > 0.5)).astype(np.float32)
    off, line = np.zeros((h, w), bool), np.zeros((h, w), bool)
    for paths in corr.get("removed") or []:
        for p in paths:
            off |= _draw(p, w, h, 2 * IGNORE + 1)
    for a in corr.get("added") or []:
        if a["kind"] == "spalling":
            off |= _draw(a["pts"], w, h, fill=True)
        else:
            line |= snap(grey, a["pts"])
    y[off], wt[off] = False, 1.0
    if line.any():  # a drawn crack counts over a removed one or a spalling
        core = binary_dilation(line)
        ring = binary_dilation(line, iterations=IGNORE)
        wt[ring & ~core & ~y] = 0.0
        y, wt[core] = y | core, 1.0
        off &= ~ring
    return {"rgb": work, "y": y, "w": wt, "line": line, "off": off}


def follows(model, labels: list[dict], device: str) -> dict:
    """Found share of the drawn cracks, and marked share of the removed cracks and spalling."""
    from scipy.ndimage import binary_dilation
    found = drawn = wrong = off = 0
    for s in labels:
        h, w = s["y"].shape
        img, _ = working_image(Image.fromarray(s["rgb"]))
        m = probability(model, img, device)[:h, :w] > 0.5
        found += int((s["line"] & binary_dilation(m, iterations=2)).sum())
        drawn += int(s["line"].sum())
        wrong += int((m & s["off"]).sum())
        off += int(s["off"].sum())
    return {"found": round(found / drawn, 4) if drawn else None, "wrong": round(wrong / off, 4) if off else None}


@torch.no_grad()
def check(model, device: str, data: Path | None = None) -> dict:
    """Validation F1 and the share of crack-free tiles with a false mark. The test set is never read."""
    from torch.utils.data import DataLoader
    model.eval()
    tp = fp = fn = clean = false = 0
    for x, y in DataLoader(CrackSet(data or DATA, "val"), 8):
        p = model(x.to(device)) > 0
        t = y.to(device) > 0.5
        tp += (p & t).sum().item()
        fp += (p & ~t).sum().item()
        fn += (~p & t).sum().item()
        empty = ~t.flatten(1).any(1)
        clean += int(empty.sum())
        false += int((p.flatten(1).float().mean(1)[empty] > FALSE_SHARE).sum())
    return {"f1": round(2 * tp / max(1, 2 * tp + fp + fn), 4), "false": round(false / max(1, clean), 4)}


def gate(base: dict, new: dict, before: dict, after: dict) -> str | None:
    """None when the new model may be used, else the reason it is not."""
    if new["f1"] < base["f1"] - MAX_F1_DROP:
        return f"the old cracks are found less well (F1 {new['f1']} against {base['f1']})"
    if new["false"] > base["false"] + MAX_FALSE_RISE:
        return f"more false cracks on clean surfaces ({new['false']:.1%} against {base['false']:.1%})"
    gain = 0.0
    if after["found"] is not None:
        if after["found"] < before["found"] - 0.01:
            return "the drawn cracks are found less well"
        gain += after["found"] - before["found"]
    if after["wrong"] is not None:
        if after["wrong"] > before["wrong"] + 0.01:
            return "more marks where the expert said there is no crack"
        gain += before["wrong"] - after["wrong"]
    return None if gain > 0.001 else "it does not follow the corrections better than the model in use"


def _crop(s: dict, rng) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """A CROP px square around a corrected pixel, padded as the app pads (ignored there), turned and mirrored."""
    has_line, has_off = s["line"].any(), s["off"].any()
    area = s["line"] if has_line and (not has_off or rng.random() < 0.6) else s["off"] if has_off else s["w"] > 0
    rows, cols = np.nonzero(area)
    i = int(rng.integers(len(rows)))
    h, w = s["y"].shape
    r = int(np.clip(rows[i] - rng.integers(CROP), 0, max(0, h - CROP)))
    c = int(np.clip(cols[i] - rng.integers(CROP), 0, max(0, w - CROP)))
    rgb = np.full((CROP, CROP, 3), 127, np.uint8)
    y, wt = np.zeros((CROP, CROP), np.float32), np.zeros((CROP, CROP), np.float32)
    part = s["rgb"][r:r + CROP, c:c + CROP]
    n, m = part.shape[:2]
    rgb[:n, :m], y[:n, :m], wt[:n, :m] = part, s["y"][r:r + n, c:c + m], s["w"][r:r + n, c:c + m]
    k, flip = int(rng.integers(4)), rng.random() < 0.5
    rgb, y, wt = (np.rot90(a, k) for a in (rgb, y, wt))
    if flip:
        rgb, y, wt = rgb[:, ::-1], y[:, ::-1], wt[:, ::-1]
    rgb = np.clip(rgb.astype(np.float32) * rng.uniform(0.8, 1.2) + rng.uniform(-20, 20), 0, 255).astype(np.uint8)
    return rgb, y.copy(), wt.copy()


def clean_tiles(old: CrackSet, data: Path) -> list[int]:
    """Training tiles without a crack (index.csv): shown often, so the model does not start to see cracks everywhere."""
    import csv
    f = data / "index.csv"
    if not f.exists():
        return []
    with open(f, newline="", encoding="utf-8") as h:
        none = {row["file"] for row in csv.DictReader(h) if float(row["crack_fraction"]) == 0}
    return [i for i, t in enumerate(old.files) if t.name in none]


def blend(model, old: dict, new: dict, a: float) -> None:
    """(1 - a) of the model in use plus a of the newly trained one."""
    model.load_state_dict({k: torch.lerp(old[k], new[k], a) if old[k].is_floating_point() else old[k] for k in old})


def fit(model, labels: list[dict], device: str, steps: int, data: Path | None = None, seed: int = 0) -> None:
    import torch.nn.functional as F
    rng = np.random.default_rng(seed)
    old = CrackSet(data or DATA, "train", augment=True)
    clean = clean_tiles(old, data or DATA) or list(range(len(old)))
    model.eval()  # batch statistics frozen: a handful of photos must not change them
    opt = torch.optim.AdamW(model.parameters(), lr=LR, weight_decay=1e-4)
    for _ in range(steps):
        xs, ys, ws = [], [], []
        for _ in range(N_CORR):
            rgb, y, w = _crop(labels[int(rng.integers(len(labels)))], rng)
            xs.append(to_tensor(rgb))
            ys.append(torch.from_numpy(y[None]))
            ws.append(torch.from_numpy(w[None]))
        picks = [int(rng.integers(len(old))) for _ in range(N_OLD)] + [int(rng.choice(clean)) for _ in range(N_CLEAN)]
        for i in picks:
            x, y = old[i]
            xs.append(x)
            ys.append(y)
            ws.append(torch.ones_like(y))
        x, y, w = (torch.stack(a).to(device) for a in (xs, ys, ws))
        with torch.autocast(device, dtype=torch.bfloat16, enabled=device == "cuda"):
            z = model(x)
        z = z.float()
        bce = (F.binary_cross_entropy_with_logits(z, y, reduction="none") * w).sum() / w.sum().clamp(min=1)
        p = torch.sigmoid(z) * w
        dice = 1 - (2 * (p * y).sum((1, 2, 3)) + 1) / (p.sum((1, 2, 3)) + (y * w).sum((1, 2, 3)) + 1)
        loss = bce + dice.mean()
        opt.zero_grad(set_to_none=True)
        loss.backward()
        opt.step()


def status(**kw) -> None:
    STATE.mkdir(parents=True, exist_ok=True)
    tmp = STATE / "status.json.tmp"
    tmp.write_text(json.dumps({"at": round(time.time(), 1), **kw}), encoding="utf-8")
    tmp.replace(STATE / "status.json")


def read_status() -> dict:
    try:
        return json.loads((STATE / "status.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def reference(device: str) -> dict:
    """v5's own numbers, measured once: the gate never slides along with the learned model."""
    ref, st = STATE / "reference.json", BASE.stat()
    key = f"{st.st_size}-{int(st.st_mtime)}"
    try:
        base = json.loads(ref.read_text(encoding="utf-8"))
        if base.get("key") == key:
            return base
    except (OSError, ValueError):
        pass
    base = {"key": key, **check(load_checkpoint(BASE, device), device)}
    ref.write_text(json.dumps(base), encoding="utf-8")
    return base


def run(steps: int = STEPS) -> dict:
    corr = load()
    if not corr:
        status(state="idle", text="No correction with a photo is saved.")
        return {}
    device = "cuda" if torch.cuda.is_available() else "cpu"
    status(state="running", text=f"Learning from {len(corr)} corrected photo(s)...")
    start = time.time()
    model = load_checkpoint(current_model(), device)
    labels = [make_label(p, c, model, device) for p, c in corr]
    before, base = follows(model, labels, device), reference(device)
    was = {k: v.clone() for k, v in model.state_dict().items()}
    fit(model, labels, device, steps)
    trained = {k: v.clone() for k, v in model.state_dict().items()}
    tries = []
    for a in BLENDS:
        blend(model, was, trained, a)
        after, new = follows(model, labels, device), check(model, device)
        why = gate(base, new, before, after)
        tries.append((a, after, new, why))
        if why is None:
            break
    else:
        a, after, new, why = tries[0]  # none passed: say why the full one did not
    row = {"photos": len(corr), "before": before, "after": after, "v5": {k: base[k] for k in ("f1", "false")},
           "new": new, "blend": a, "used": why is None, "why": why, "seconds": round(time.time() - start)}
    if why is None:
        tmp = LEARNED.with_suffix(".tmp")
        torch.save({"model": model.state_dict(), "val_f1": new["f1"], "size": 416}, tmp)
        tmp.replace(LEARNED)
    parts = []
    if after["found"] is not None:
        parts.append(f"drawn cracks found: {before['found']:.0%} before, {after['found']:.0%} now")
    if after["wrong"] is not None:
        parts.append(f"wrongly marked area: {before['wrong']:.1%} before, {after['wrong']:.1%} now")
    text = ("New model in use. " if why is None else f"Old model kept, because {why}. With the new one: ")
    status(state="used" if why is None else "kept", text=text + "; ".join(parts) + ".", **row)
    with open(STATE / "history.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps({"at": round(time.time(), 1), **row}) + "\n")
    return row


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--steps", type=int, default=STEPS)
    args = ap.parse_args(argv)
    try:
        print(json.dumps(run(args.steps), indent=1))
    except Exception as e:  # noqa: BLE001  the app keeps its model, and the wall says why
        status(state="failed", text=f"Learning failed, the old model is kept ({type(e).__name__}: {str(e)[:160]}).")
        raise


if __name__ == "__main__":
    main()
