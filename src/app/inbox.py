"""Test inbox: simulated residents (D59). Spec: spec/features/class_demo.md, "Simulated residents".

Runs inside the app only when the folder exists. Each case folder holds crack.jpg, optionally element.jpg, and
case.json ({"card_placed": bool, "kind": str}); it goes through the same pipeline as a phone upload, is shared on the
wall, marked TEST, and then moves to done/.

D152: a case.json with "demo" ({"place": {...}, "building": {...}}) is a team photo shown at a place chosen by the team:
not TEST, marked DEMO on the wall, its place and its filled building beside it. Neither changes its level.
"""

from __future__ import annotations

import json
import shutil
import threading
import time
from pathlib import Path

from app.core import PhotoRejected, analyse, analyse_element, say_element

INBOX = Path(__file__).resolve().parents[2] / "data" / "inbox"
POLL_S = 1.0


def process_case(case: Path, wall, model, device, gpu, element_model, scene_model, spalling_model=None,
                 parts_model=None) -> dict:
    """One simulated resident. Returns what happened (for the log); never raises.
    parts_model: SAM 3.1's segmenter (D70), or None."""
    info = {"case": case.name}
    try:
        meta = json.loads((case / "case.json").read_text(encoding="utf-8")) if (case / "case.json").exists() else {}
        demo = meta.get("demo") if isinstance(meta.get("demo"), dict) else None
        r = analyse((case / "crack.jpg").read_bytes(), True, True, wall, model, device, gpu, scene_model,
                    bool(meta.get("card_placed")), test=demo is None or bool(meta.get("simulated")))  # D254
        r.real_photos = str(meta.get("kind", "")).lower().startswith(("real", "field"))  # D113
        if demo is not None:
            demo_answers(r, demo)  # D232: before photo 2, which gives the level
            show_demo(r, demo, wall, (case / "knock.wav").read_bytes() if (case / "knock.wav").exists() else None)
        info.update(number=r.wall_number, statement=r.statement, measured=r.measured)
        if (case / "element.jpg").exists() and r.statement in ("Crack found", "Expert needed"):
            try:
                a = analyse_element((case / "element.jpg").read_bytes(), r, wall, element_model, device, gpu,
                                    scene_model, crack_model=model, spalling_model=spalling_model,
                                    parts_model=parts_model)
                info.update(element=a.element, level=(r.triage or {}).get("level"))
            except PhotoRejected as e:
                info["element_refused"] = str(e)
        elif isinstance(meta.get("element_said"), dict):  # D280
            if say_element(r, meta["element_said"], wall):
                info.update(element=r.element.element, level=(r.triage or {}).get("level"))
    except (OSError, ValueError, PhotoRejected) as e:
        info["error"] = f"{type(e).__name__}: {e}"
    done = case.parent / "done"
    done.mkdir(exist_ok=True)
    shutil.move(str(case), str(done / f"{case.name}_{int(time.time())}"))
    return info


RESIDENT_KEYS = {"earthquake", "changed", "sticking", "sounds", "offset", "sagging", "added_floors"}


def demo_answers(r, demo: dict) -> None:
    """D232: a demo case's building and the team's resident answers reach the rules as a phone's would (the drawing
    through builder.answers, as on the phone page). Before D232 they were shown only, so every question counted as
    "not known"."""
    from app import builder
    r.answers.update(builder.answers(demo.get("building")))
    said = demo.get("answers") if isinstance(demo.get("answers"), dict) else {}
    r.answers.update({k: v for k, v in said.items() if k in RESIDENT_KEYS and v in ("yes", "no", "dont_know",
                                                                                       "little", "clear")})


def show_demo(r, demo: dict, wall, knock_wav: bytes | None = None) -> None:
    """D152: the demo place on the result (source "demo", for the map) and the filled building beside it on the wall;
    with a demo knock made by the team, its numbers on the result and the sound beside it (a resident's own recording is
    never kept)."""
    from app import building_view
    from app.place import valid
    p = demo.get("place") if isinstance(demo.get("place"), dict) else {}
    if r.wall_number is None or not valid(p.get("lat"), p.get("lon")):
        return
    r.place = {"lat": round(float(p["lat"]), 6), "lon": round(float(p["lon"]), 6), "source": "demo", "accuracy_m": None}
    if knock_wav:
        from app.questions import knock
        r.tap = knock(knock_wav)
    wall.update(r.wall_number, r.to_dict())
    entry = wall.get(r.wall_number)
    if entry is not None:
        entry.demo = {k: str(p[k])[:60] for k in ("country", "continent", "city", "area") if p.get(k)}
        entry.building = building_view.for_engineers(demo.get("building"), True)
        entry.knock_wav = knock_wav if r.tap else None


def ready_cases(inbox: Path) -> list[Path]:
    """Case folders whose case.json is written (the simulator writes it last), oldest name first."""
    return sorted(p for p in inbox.iterdir() if p.is_dir() and p.name != "done" and not p.name.endswith(".part")
                  and (p / "case.json").exists())


_RUNNING: dict[str, dict] = {}  # one inbox thread per folder in this process (D131)


def start(wall, model, device, gpu, element_model, scene_model, spalling_model=None,
          inbox: Path = INBOX, parts_loader=None) -> threading.Thread:
    """A background thread that empties the inbox whenever the folder exists (it does nothing while it does not).
    parts_loader: a function giving SAM 3.1 (D70) or None, called when a case arrives (it loads once).
    D131: one thread per inbox folder. When the app reloads and calls this again with a new wall, the running thread
    feeds the new wall (the one the page shows) instead of a second thread splitting the cases between two walls."""
    args = dict(wall=wall, model=model, device=device, gpu=gpu, element_model=element_model,
                scene_model=scene_model, spalling_model=spalling_model, parts_loader=parts_loader)
    key = str(Path(inbox).resolve())
    running = _RUNNING.get(key)
    if running is not None and running["thread"].is_alive():
        running["args"] = args  # the next case goes to the new wall
        return running["thread"]
    state = {"args": args}

    def loop():
        while True:
            for case in (ready_cases(inbox) if inbox.is_dir() else []):
                a = state["args"]
                info = process_case(case, a["wall"], a["model"], a["device"], a["gpu"], a["element_model"],
                                    a["scene_model"], a["spalling_model"],
                                    a["parts_loader"]() if a["parts_loader"] is not None else None)
                print("test inbox:", info, flush=True)
            time.sleep(POLL_S)

    t = threading.Thread(target=loop, name="second-look-test-inbox", daemon=True)
    state["thread"] = t
    _RUNNING[key] = state
    t.start()
    return t
