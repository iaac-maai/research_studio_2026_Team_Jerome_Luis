"""The checking set and its fair levels (D222). Spec: spec/features/fair_levels.md.

    py src/experiments/fair_levels.py page                  the local page to give the fair levels
    py src/experiments/fair_levels.py run --label before [--sam]   the app's own levels on every case, saved
    py src/experiments/fair_levels.py score --label before          those levels against the fair ones

Everything stays in data/private/fair_levels/ (ignored by git): photos are never committed (rule 9). The fair levels are
the team's reading, not an expert's.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from triage.evaluate import OUTPUTS, TRUTH, confusion, metrics  # noqa: E402

OUT = ROOT / "data" / "private" / "fair_levels"
FIELD = ROOT / "data" / "field" / "team"
POP_B = ROOT / "data" / "inbox_cases" / "population_b.json"
TEST_SET = ROOT / "data" / "inbox_cases" / "test_set.json"
LEVELS = OUTPUTS  # Category 1, 2, 3, Expert needed, Retake: the five outputs (AGENTS.md)
SEEN = {"crack": "a real crack", "plaster": "fallen plaster or paint, no concrete",
        "spalling": "broken concrete (spalling)", "steel": "steel bars showing", "rust": "rust stains",
        "damp": "damp, stains or peeling paint", "joint": "a crack along a joint (column and wall, wall and slab)",
        "several": "several cracks"}
ELEMENTS = {"column": "column", "beam": "beam", "wall_main": "wall that carries the building",
            "wall_own": "wall that carries only itself", "slab": "slab", "unclear": "not clear"}
ORDER = {"Category 1": 1, "Category 2": 2, "Category 3": 3}


# ---------- the set ----------

def case_id(source: str, key: str) -> str:
    """A fixed id: F-pair_3 for a field pair, H-<8 hex> for a survey close-up (its photo and crop)."""
    return f"F-{key}" if source == "field" else "H-" + hashlib.sha1(key.encode("utf-8")).hexdigest()[:8]


def half(cid: str) -> str:
    """'fix' or 'check', by a hash of the id: set once, never changed (spec: fixes are judged on the other half)."""
    return "fix" if int(hashlib.sha1(("half:" + cid).encode("utf-8")).hexdigest(), 16) % 2 == 0 else "check"


def collect(field: Path = FIELD, pop_b: Path = POP_B, test_set: Path = TEST_SET, root: Path = ROOT) -> list[dict]:
    """Every case of the checking set, field pairs first, each with its id, half and photos (paths, crop)."""
    cases = []
    for crack in sorted(field.glob("pair_*_crack.jpg"), key=lambda p: int(p.stem.split("_")[1])):
        key = crack.stem.removesuffix("_crack")
        element = crack.with_name(f"{key}_element.jpg")
        cases.append({"id": case_id("field", key), "source": "field", "card": True, "crack": str(crack),
                      "element": str(element) if element.exists() else None, "crop": None})
    seen, questions = {}, {}
    if pop_b.exists():
        for c in json.loads(pop_b.read_text(encoding="utf-8"))["cases"]:
            if c.get("photo"):
                k = f'{c["photo"]}|{",".join(map(str, c["crop"]))}'
                seen.setdefault(k, c)
                questions[k] = c.get("question")
    if test_set.exists():
        for c in json.loads(test_set.read_text(encoding="utf-8"))["cases"]:
            seen.setdefault(f'{c["photo"]}|{",".join(map(str, c["crop"]))}', c)
    for k, c in seen.items():
        photo = root / c["photo"]
        if photo.exists():
            cases.append({"id": case_id("survey", k), "source": "haiti2010", "card": False, "crack": str(photo),
                          "element": str(photo), "crop": list(c["crop"]), "question": questions.get(k)})
    for c in cases:
        c["half"] = half(c["id"])
    return cases


# ---------- the page ----------

def _images(case: dict, folder: Path) -> tuple[str, str | None]:
    from PIL import Image, ImageOps
    folder.mkdir(parents=True, exist_ok=True)
    names = []
    for which, path, size in (("1", case["crack"], 1400), ("2", case["element"], 1200)):
        if not path:
            names.append(None)
            continue
        out = folder / f'{case["id"]}_{which}.jpg'
        if not out.exists():
            with Image.open(path) as im:
                im = ImageOps.exif_transpose(im).convert("RGB")
                if which == "1" and case.get("crop"):
                    im = im.crop(tuple(case["crop"]))
                im.thumbnail((size, size))
                im.save(out, quality=86)
        names.append(f"img/{out.name}")
    return names[0], names[1]


def _inline(path: Path) -> str:
    import base64
    return "data:image/jpeg;base64," + base64.b64encode(path.read_bytes()).decode("ascii")


def page(cases: list[dict], out: Path = OUT, one_file: bool = False) -> Path:
    """The local page: blind (the app's output is never shown), answers kept in the browser and downloaded as JSON.
    one_file: the photos inside the page itself (fair_levels_one_file.html), to send to a teammate as a single file."""
    rows = []
    for c in cases:
        p1, p2 = _images(c, out / "img")
        if one_file:
            p1, p2 = (_inline(out / x) if x else None for x in (p1, p2))
        rows.append({"id": c["id"], "p1": p1, "p2": p2, "card": c["card"], "q": c.get("question")})
    html = PAGE.replace("__CASES__", json.dumps(rows)).replace("__LEVELS__", json.dumps(LEVELS)) \
        .replace("__SEEN__", json.dumps(SEEN)).replace("__ELEMENTS__", json.dumps(ELEMENTS))
    out.mkdir(parents=True, exist_ok=True)
    if one_file:
        (out / "fair_levels_one_file.html").write_text(html, encoding="utf-8")
        return out / "fair_levels_one_file.html"
    (out / "index.html").write_text(html, encoding="utf-8")
    (out / "cases.json").write_text(json.dumps(cases, indent=1), encoding="utf-8")
    return out / "index.html"


# ---------- merging the team's answers ----------

def merge(answer_sets: list[dict]) -> dict[str, dict]:
    """{id: {"level", "agree", "by", "seen", "element"}} from each person's downloaded file ({"name", "answers": {id:
    {"level", "seen", "element", "note"}}}). Two different levels: level None, agree False, left out of the score
    until the team agrees."""
    out: dict[str, dict] = {}
    for s in answer_sets:
        for cid, a in (s.get("answers") or {}).items():
            if a.get("level") not in LEVELS:
                continue
            e = out.setdefault(cid, {"by": {}, "seen": set(), "element": set()})
            e["by"][s.get("name", "?")] = a["level"]
            e["seen"] |= set(a.get("seen") or [])
            if a.get("element"):
                e["element"].add(a["element"])
    for e in out.values():
        levels = set(e["by"].values())
        e["agree"] = len(levels) == 1
        e["level"] = levels.pop() if e["agree"] else None
        e["seen"], e["element"] = sorted(e["seen"]), sorted(e["element"])
    return out


# ---------- the score ----------

def score(app: dict[str, str | None], fair: dict[str, dict], ids: list[str] | None = None) -> dict:
    """The app's level against the fair level on the agreed cases (of ids, when given). Rated cases (fair Category 1 to
    3) go into the confusion table and the safety metrics of evaluate.py; a fair Expert needed or Retake is counted
    apart. 'none': the app gave no level at all (a fault)."""
    keep = [i for i in (ids if ids is not None else fair) if i in fair and fair[i]["agree"] and i in app]
    rated = [i for i in keep if fair[i]["level"] in TRUTH]
    truth = [fair[i]["level"] for i in rated]
    pred = [app[i] if app[i] in OUTPUTS else "Expert needed" for i in rated]  # no level: sent to a person
    out = {"cases": len(keep), "rated": len(rated), "none": sum(app[i] not in OUTPUTS for i in keep),
           "same": sum(app[i] == fair[i]["level"] for i in keep)}
    out["same_share"] = round(out["same"] / len(keep), 3) if keep else None
    out["over"] = sum(ORDER.get(p, 0) > ORDER[t] for t, p in zip(truth, pred))  # higher than fair (1 to 3 only)
    out["under"] = sum(0 < ORDER.get(p, 0) < ORDER[t] for t, p in zip(truth, pred))
    out["missed_high"] = sum(t == "Category 3" and p in ("Category 1", "Category 2") for t, p in zip(truth, pred))
    if rated:
        out["confusion"] = confusion(truth, pred)
        out["metrics"] = {k: (None if v is None else round(v, 3)) for k, v in metrics(truth, pred).items()}
    return out


FRAME_OF = {"wall_own": "infill"}  # D224: a wall that carries only itself is a resident's "frame with block infill"


def run_app(cases: list[dict], sam: bool = False, frames: dict[str, str] | None = None) -> dict[str, dict]:
    """Every case through the app's own pipeline, as a resident's case in the test inbox (inbox.process_case).
    frames: {id: answer to "What carries it?"} as a resident would give it (D224); none: not answered."""
    import threading
    import torch
    from PIL import Image, ImageOps
    from app import inbox
    from app.core import Wall
    from app.simulate import _write
    from element.predict import load as load_element_model
    from element.spalling import load as load_spalling_model
    from quality.scene import load as load_scene_model
    from segmentation.learn import current_model
    from segmentation.train import load_checkpoint
    device = "cuda" if torch.cuda.is_available() else "cpu"
    model = load_checkpoint(current_model(), device)
    element_model, scene_model = load_element_model(device=device), load_scene_model(device=device)
    spalling_model = load_spalling_model(device=device)
    parts = None
    if sam:
        from element.parts import load_parts_model
        parts = load_parts_model()
    wall, gpu, results = Wall(size=10_000), threading.Lock(), {}
    analyse, current = inbox.analyse, {}
    if frames:  # the resident's answer, set on the result before photo 2 is read (the drawing comes first, D147)
        def _answered(*args, **kwargs):
            r = analyse(*args, **kwargs)
            if current.get("frame"):
                r.answers = {**(r.answers or {}), "building": {**((r.answers or {}).get("building") or {}),
                                                               "frame": current["frame"]}}
            return r
        inbox.analyse = _answered
    with tempfile.TemporaryDirectory() as tmp:
        for n, c in enumerate(cases, 1):
            with Image.open(c["crack"]) as im:
                full = ImageOps.exif_transpose(im).convert("RGB")
            crack = full.crop(tuple(c["crop"])) if c.get("crop") else full
            element = None
            if c.get("element"):
                with Image.open(c["element"]) as im:
                    element = ImageOps.exif_transpose(im).convert("RGB")
                element.thumbnail((2400, 2400))
            kind = ("FIELD: CHECK" if c["card"] else "REAL: CHECK") + f' {c["id"]} (local only)'
            current["frame"] = (frames or {}).get(c["id"])
            folder = Path(tmp) / c["id"]
            _write(folder, crack, element, {"card_placed": bool(c["card"]), "kind": kind})
            info = inbox.process_case(folder, wall, model, device, gpu, element_model, scene_model,
                                      spalling_model, parts_model=parts)
            e = wall.get(info["number"]) if info.get("number") else None
            stats = e.stats if e is not None else {}
            level = (stats.get("triage") or {}).get("level") or (info.get("statement") if info.get("statement")
                                                                  in ("Retake",) else None)
            results[c["id"]] = {"level": level, "statement": info.get("statement"), "error": info.get("error"),
                                "reason": (stats.get("triage") or {}).get("reason") or stats.get("reason"),
                                "width_max_mm": (stats.get("crack") or {}).get("width_max_mm"),
                                "element": (stats.get("element") or {}).get("answer"),
                                "element_p": (stats.get("element") or {}).get("probability"),
                                "steel": (stats.get("exposed_steel") or {}).get("seen"),
                                "steel_score": (stats.get("exposed_steel") or {}).get("score"),
                                "steel_photo2": (stats.get("exposed_steel_on_element_photo") or {}).get("seen"),
                                "spalling": (stats.get("spalling_on_close_up") or {}).get("seen"),
                                "spalling_photo2": stats.get("spalling_on_element_photo"),
                                "parts": (stats.get("parts") or {}).get("reason")}
            print(f"  {n}/{len(cases)} {c['id']}: {level or info.get('statement') or info.get('error')}", flush=True)
    inbox.analyse = analyse
    return results


def _load_answers(folder: Path = OUT) -> list[dict]:
    return [json.loads(p.read_text(encoding="utf-8")) for p in sorted(folder.glob("fair_levels_*.json"))]


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("what", choices=["page", "run", "score"])
    ap.add_argument("--one-file", action="store_true", help="page: the photos inside the page, to send as one file")
    ap.add_argument("--sam", action="store_true", help="also run SAM 3.1 (slow; as the app with its weights)")
    ap.add_argument("--only", default="", help="run: only these ids, comma separated (to look at a few cases)")
    ap.add_argument("--frames", action="store_true", help="run: answer \"What carries it?\" as a resident would, "
                    "from the team's element on the page (a wall that carries only itself: infill, D224)")
    ap.add_argument("--label", default="now", help="a name for this score, e.g. before or after-d207")
    args = ap.parse_args(argv)
    cases = collect()
    if args.what == "page":
        path = page(cases, one_file=args.one_file)
        print(f"{len(cases)} cases ({sum(c['card'] for c in cases)} with a bank card). Open: {path}")
        print("Each person downloads fair_levels_<name>.json into that folder.")
        return
    saved = OUT / f"app_{args.label}.json"
    if args.what == "run":
        only = set(filter(None, args.only.split(",")))
        frames = None
        if args.frames:
            frames = {k: FRAME_OF[v["element"][0]] for k, v in merge(_load_answers()).items()
                      if len(v["element"]) == 1 and v["element"][0] in FRAME_OF}
        app = run_app([c for c in cases if not only or c["id"] in only], sam=args.sam, frames=frames)
        saved.write_text(json.dumps({"label": args.label, "sam": args.sam, "frames": bool(frames), "app": app}, indent=1), encoding="utf-8")
        print(f"Saved {saved}")
        return
    fair = merge(_load_answers())
    if not fair:
        sys.exit(f"No answers yet: put fair_levels_<name>.json in {OUT}.")
    app = (json.loads(saved.read_text(encoding="utf-8"))["app"] if saved.exists()
           else run_app([c for c in cases if c["id"] in fair], sam=args.sam))
    levels = {k: v["level"] for k, v in app.items()}
    groups = {"all": None, "fix": [c["id"] for c in cases if c["half"] == "fix"],
              "check": [c["id"] for c in cases if c["half"] == "check"],
              "with a card": [c["id"] for c in cases if c["card"]]}
    report = {"label": args.label, "note": "fair levels: the team's reading, not an expert's (D222)",
              "disagree": sorted(k for k, v in fair.items() if not v["agree"]),
              "scores": {g: score(levels, fair, ids) for g, ids in groups.items()}, "app": app}
    path = OUT / f"score_{args.label}.json"
    path.write_text(json.dumps(report, indent=1, default=list), encoding="utf-8")
    for g, s in report["scores"].items():
        print(f"{g:12s} cases {s['cases']:3d}  same {s['same']:3d} ({s['same_share']})  over {s['over']}  "
              f"under {s['under']}  missed Cat 3 {s['missed_high']}  no level {s['none']}")
    print(f"Disagreements: {len(report['disagree'])}. Saved {path}")


PAGE = r"""<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Second Look · fair levels</title>
<style>
body{margin:0;font:15px/1.45 system-ui,-apple-system,Segoe UI,sans-serif;background:#f6f7f8;color:#111}
header{position:sticky;top:0;z-index:2;background:#fff;border-bottom:1px solid #ddd;padding:10px 18px;display:flex;gap:14px;align-items:center;flex-wrap:wrap}
header b{font-size:17px} header input{padding:6px 8px;border:1px solid #bbb;border-radius:6px}
button{font:inherit;padding:6px 12px;border:1px solid #bbb;border-radius:6px;background:#fff;cursor:pointer}
button.on{background:#111;color:#fff;border-color:#111}
main{display:grid;grid-template-columns:minmax(0,1.3fr) minmax(0,1fr) 380px;gap:16px;padding:16px 18px}
figure{margin:0;background:#fff;border:1px solid #ddd;border-radius:8px;padding:8px}
figure img{width:100%;max-height:72vh;object-fit:contain;display:block;cursor:zoom-in}
figcaption{font-size:12px;color:#555;margin-top:6px}
section{background:#fff;border:1px solid #ddd;border-radius:8px;padding:12px 14px}
h3{margin:12px 0 6px;font-size:13px;letter-spacing:.06em;text-transform:uppercase;color:#555}
.lv button{display:block;width:100%;text-align:left;margin:4px 0}
label{display:block;margin:3px 0} textarea{width:100%;min-height:60px;box-sizing:border-box}
.bar{height:6px;background:#e5e5e5;border-radius:3px;flex:1;min-width:120px}.bar i{display:block;height:100%;background:#111;border-radius:3px}
.dots{display:flex;flex-wrap:wrap;gap:3px;padding:0 18px 18px}.dots span{width:14px;height:14px;border-radius:3px;background:#ddd;cursor:pointer}
.dots span.done{background:#111}.dots span.here{outline:2px solid #22d3ee}
.zoom{position:fixed;inset:0;background:rgba(0,0,0,.92);display:none;z-index:9;cursor:zoom-out}.zoom img{width:100%;height:100%;object-fit:contain}
</style></head><body>
<header><b>Fair levels</b><span>the team's reading, not an expert's · the app's answer is hidden</span>
<input id="who" placeholder="your name, then Enter"><span id="count"></span><div class="bar"><i id="prog"></i></div>
<button id="prev">&larr;</button><button id="next">&rarr;</button><button id="dl">Download my answers</button></header>
<main><figure><img id="p1"><figcaption id="c1"></figcaption></figure>
<figure><img id="p2"><figcaption>Photo 2: the whole element</figcaption></figure>
<section><div id="q" style="font-size:13px;color:#555"></div>
<h3>Fair level (keys 1 to 5)</h3><div class="lv" id="lv"></div>
<h3>What is on it</h3><div id="seen"></div>
<h3>The element</h3><div id="el"></div>
<h3>Note</h3><textarea id="note"></textarea></section></main>
<div class="dots" id="dots"></div><div class="zoom" id="zoom"><img></div>
<script>
const CASES = __CASES__, LEVELS = __LEVELS__, SEEN = __SEEN__, ELEMENTS = __ELEMENTS__;
const $ = id => document.getElementById(id);
let who = localStorage.getItem('fl-who') || '', at = +(localStorage.getItem('fl-at') || 0);
$('who').value = who;
const key = () => 'fl-answers-' + (who || 'anonymous');
let A = JSON.parse(localStorage.getItem(key()) || '{}');
const save = () => { localStorage.setItem(key(), JSON.stringify(A)); localStorage.setItem('fl-at', at); dots(); };
$('who').onkeydown = e => { if (e.key === 'Enter') e.target.blur(); };  // then keys 1 to 5 pick the level
$('who').oninput = e => { who = e.target.value.trim(); localStorage.setItem('fl-who', who); A = JSON.parse(localStorage.getItem(key()) || '{}'); show(); };
LEVELS.forEach((l, i) => { const b = document.createElement('button'); b.textContent = (i + 1) + '  ' + l; b.onclick = () => pick(l); $('lv').appendChild(b); });
Object.entries(SEEN).forEach(([k, t]) => $('seen').insertAdjacentHTML('beforeend', `<label><input type="checkbox" value="${k}"> ${t}</label>`));
Object.entries(ELEMENTS).forEach(([k, t]) => $('el').insertAdjacentHTML('beforeend', `<label><input type="radio" name="el" value="${k}"> ${t}</label>`));
const cur = () => (A[CASES[at].id] = A[CASES[at].id] || {seen: []});
function pick(l) { cur().level = l; save(); show(); }
$('seen').onchange = () => { cur().seen = [...$('seen').querySelectorAll('input:checked')].map(x => x.value); save(); };
$('el').onchange = () => { const x = $('el').querySelector('input:checked'); cur().element = x ? x.value : null; save(); };
$('note').oninput = e => { cur().note = e.target.value; save(); };
function show() {
  const c = CASES[at], a = A[c.id] || {seen: []};
  $('p1').src = c.p1; $('p2').src = c.p2 || ''; $('p2').parentElement.style.visibility = c.p2 ? 'visible' : 'hidden';
  $('c1').textContent = 'Photo 1: the close-up' + (c.card ? ', with a bank card' : ', no bank card (no width)');
  $('q').textContent = `Case ${at + 1} of ${CASES.length} · ${c.id}`;
  [...$('lv').children].forEach((b, i) => b.classList.toggle('on', a.level === LEVELS[i]));
  $('seen').querySelectorAll('input').forEach(x => x.checked = (a.seen || []).includes(x.value));
  $('el').querySelectorAll('input').forEach(x => x.checked = a.element === x.value);
  $('note').value = a.note || ''; dots();
}
function dots() {
  const n = CASES.filter(c => A[c.id] && A[c.id].level).length;
  $('count').textContent = `${n} / ${CASES.length} done`; $('prog').style.width = (100 * n / CASES.length) + '%';
  $('dots').innerHTML = CASES.map((c, i) => `<span title="${i + 1}" class="${A[c.id] && A[c.id].level ? 'done' : ''} ${i === at ? 'here' : ''}" data-i="${i}"></span>`).join('');
}
$('dots').onclick = e => { if (e.target.dataset.i) { at = +e.target.dataset.i; save(); show(); } };
const go = d => { at = Math.max(0, Math.min(CASES.length - 1, at + d)); save(); show(); };
$('prev').onclick = () => go(-1); $('next').onclick = () => go(1);
document.onkeydown = e => { if (e.target.tagName === 'TEXTAREA' || e.target.tagName === 'INPUT' && e.target.type === 'text') return;
  if (e.key >= '1' && e.key <= '5') { pick(LEVELS[+e.key - 1]); } else if (e.key === 'ArrowRight') go(1); else if (e.key === 'ArrowLeft') go(-1); };
[$('p1'), $('p2')].forEach(im => im.onclick = () => { $('zoom').firstChild.src = im.src; $('zoom').style.display = 'block'; });
$('zoom').onclick = () => $('zoom').style.display = 'none';
$('dl').onclick = () => { if (!who) { alert('Type your name first.'); return; }
  const blob = new Blob([JSON.stringify({name: who, answers: A}, null, 1)], {type: 'application/json'});
  const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = 'fair_levels_' + who.toLowerCase().replace(/[^a-z0-9]+/g, '_') + '.json'; a.click(); };
show();
</script></body></html>"""


if __name__ == "__main__":
    main()
