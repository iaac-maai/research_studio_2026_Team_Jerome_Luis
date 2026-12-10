"""Population C (D152): the team's own photos measured with a bank card, each shown at a real building on another
continent, chosen by the team, with the building's answers filled by the team. A preparation for real cases: the
engineer's wall shows how a case looks with its place, its building and its country. Sent alone.

Usage, from the repository root, with the app running (py src/app/launch.py):
    py src/app/simulate_c.py           # the cases, one every 3 seconds
    py src/app/simulate_c.py --list    # print them, send nothing
Then open the wall with &set=real.

The list is data/inbox_cases/population_c.json (local, never committed: it points to local photos and real
buildings, rule 9): each case names a field pair (data/field/team/) and carries "place" (a real building's centre,
its country and continent, from OpenStreetMap through src/mcp_osm/) and "building" (what the resident's drawing
would hold: the outline, floors and neighbours from the map; the rest filled by the team, an assumption) and "knock"
("hollow" or "solid": a made-up knock sound is sent with it, to show the engineer's page) and "answers" (what a
resident would say: earthquake, changed, sticking, sounds, offset; filled by the team). D232: the building and the
answers reach the rules as a phone's would; the place stays context only.
"""

import argparse
import io
import json
import wave
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))
from app.simulate import FIELD, INBOX, _write  # noqa: E402
from app.simulate_b import _open  # noqa: E402
import numpy as np  # noqa: E402

POPULATION_C = ROOT / "data" / "inbox_cases" / "population_c.json"


def load(path: Path = POPULATION_C) -> list[dict]:
    if not path.exists():
        sys.exit(f"No population C yet ({path}).")
    return json.loads(path.read_text(encoding="utf-8"))["cases"]


def knock_wav(kind: str, seed: int = 0, rate: int = 22050) -> bytes:
    """A made-up knock for the demo (two taps): "hollow" rings low and long, "solid" is short and high. Made by the
    team to show the engineer's page, never a recording."""
    rng = np.random.default_rng(seed)
    n = int(rate * 1.2)
    x = rng.normal(0, .004, n)
    tones = ((620, 1080), .035) if kind == "hollow" else ((2600, 4100), .004)
    for start in (.2, .7):
        t = np.arange(int(rate * .3)) / rate
        hit = sum(np.sin(2 * np.pi * f * t + rng.uniform(0, 6)) for f in tones[0]) * np.exp(-t / tones[1])
        hit[:int(rate * .002)] += rng.normal(0, .6, int(rate * .002))  # the click of the knuckle
        i = int(rate * start)
        x[i:i + len(t)] += hit
    pcm = (x / np.abs(x).max() * 0.8 * 32767).astype(np.int16)
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(pcm.tobytes())
    return buf.getvalue()


def cases(spec: list[dict], field: Path = FIELD):
    """(photo 1, photo 2, case.json) for each case, in order; a missing photo is skipped, said so."""
    for i, c in enumerate(spec, 1):
        hits = sorted(field.glob(f"*/{c['field']}_crack.jpg")) + sorted(field.glob(f"{c['field']}_crack.jpg"))
        if not hits:
            print(f"  skipped C{i}: no field photo {c['field']}", flush=True)
            continue
        element = hits[0].with_name(f"{c['field']}_element.jpg")
        p = c["place"]
        yield (_open(hits[0]), _open(element) if element.exists() else None,
               {"card_placed": True, "kind": f"FIELD: DEMO C{i} at {p['city']}, {p['country']} (team photo with a bank "
                                             "card, place chosen by the team, local only)",
                "demo": {"place": p, "building": c["building"], "answers": c.get("answers") or {}}},
               {"knock.wav": knock_wav(c["knock"], i)} if c.get("knock") in ("hollow", "solid") else {})


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--delay", type=float, default=3.0, help="seconds between cases")
    ap.add_argument("--list", action="store_true", help="print the cases, send nothing")
    args = ap.parse_args(argv)
    spec = load()
    if args.list:
        for i, c in enumerate(spec, 1):
            print(f"C{i}: {c['field']} at {c['place']['area']}, {c['place']['city']}, {c['place']['country']}")
        return
    INBOX.mkdir(parents=True, exist_ok=True)
    print(f"Population C: {len(spec)} demo cases, alone, into {INBOX}.")
    stamp = time.strftime("%H%M%S")
    for i, (crack, element, meta, extra) in enumerate(cases(spec), 1):
        _write(INBOX / f"{stamp}_C{i:02d}", crack, element, meta, extra)
        print(f"  sent C{i}: {meta['kind']}", flush=True)
        time.sleep(args.delay)


if __name__ == "__main__":
    main()
