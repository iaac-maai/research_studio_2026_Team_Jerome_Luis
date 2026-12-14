"""The expert's own reading of a case, in Enrique Corres Sojo's order (call of 30 Nov 2026, D158).

Does the crack make sense for the element; which element, and does it carry the building; what damage mode; then two
risks judged apart: for the normal use of the building now, and for the next earthquake. These are the expert's
answers, kept beside the app's level, never in place of it: the app's level still comes only from src/triage/ (rule 5),
and nothing here lowers it. Saved under data/ (never committed), one line per reading, to send the ~30 cases to him.
Spec: spec/features/engineer_reading.md."""

from __future__ import annotations

import csv
import hashlib
import io
import json
import time
from pathlib import Path

FILE = Path(__file__).resolve().parents[2] / "data" / "engineer_readings" / "readings.jsonl"
NOT_SURE = "Cannot tell"

# key, question, options; the order is Enrique's (notes of 30 Nov 2026, section 2)
QUESTIONS: tuple[tuple[str, str, tuple[str, ...]], ...] = (
    ("fits", "Does the crack fit how this element should work?",
     ("Expected, how it should work", "Not expected", NOT_SURE)),
    ("element", "Which element is it on?",
     ("Column", "Beam", "Structural concrete wall", "Core wall (stairs, lift)", "Slab", "Brick or block infill wall",
      "Partition wall", NOT_SURE)),
    ("main", "Does this element carry the building?", ("Yes, a main element", "No, it carries only itself", NOT_SURE)),
    ("mode", "What damage mode does it show?",
     ("Bending", "Shear (brittle)", "Along a bar (corrosion)", "Wall coming away from the beam or column",
      "Settlement", "Shrinkage or surface", "Other", NOT_SURE)),
    ("use_now", "Risk for the normal use of the building now", ("Low", "Medium", "High", NOT_SURE)),
    ("next_quake", "Risk for the next earthquake", ("Low", "Medium", "High", NOT_SURE)),
)
OPTIONS = {k: opts for k, _, opts in QUESTIONS}
WORDS = {k: q for k, q, _ in QUESTIONS}


def case_id(thumb: bytes) -> str:
    """The same photo gets the same id after the app restarts (the wall's numbers start again)."""
    return hashlib.sha1(thumb).hexdigest()[:12]


def clean(answers: dict, note: str = "") -> dict:
    """Only known options get through; an unknown or missing answer counts as 'Cannot tell', never as low."""
    out = {k: answers.get(k) if answers.get(k) in OPTIONS[k] else NOT_SURE for k in OPTIONS}
    out["note"] = str(note or "")[:500]
    return out


def save(case: str, number: int | None, app_level: str | None, answers: dict, note: str = "",
         file: Path = FILE, app_risks: dict | None = None) -> dict:
    """One line per reading; the app's own two risks (D165) beside, so the table compares both."""
    r = app_risks or {}
    row = {"case": case, "wall_number": number, "app_level": app_level, "app_now": r.get("now"),
           "app_quake": r.get("quake"), "at": time.strftime("%Y-%m-%d %H:%M"), **clean(answers, note)}
    file.parent.mkdir(parents=True, exist_ok=True)
    with file.open("a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")
    return row


def stamp(file: Path = FILE) -> float:
    """When the readings last changed: the wall reads the file again only then."""
    return file.stat().st_mtime if file.exists() else 0.0


def latest(file: Path = FILE) -> dict[str, dict]:
    """The newest reading of each case."""
    out: dict[str, dict] = {}
    if file.exists():
        for line in file.read_text(encoding="utf-8").splitlines():
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(row, dict) and row.get("case"):
                out[row["case"]] = row
    return out


def to_csv(rows: dict[str, dict]) -> str:
    """All readings as a table to send: one row per case, the app's level beside the expert's answers."""
    cols = ["case", "wall_number", "app_level", "app_now", "app_quake", *OPTIONS, "note", "at"]
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=cols, extrasaction="ignore")
    w.writeheader()
    for row in rows.values():
        w.writerow(row)
    return buf.getvalue()


def disagrees(row: dict) -> list[str]:
    """Where the expert's reading and Enrique's own rule of thumb part: a main element should be at least medium,
    a shear mode high (notes, section 2). A flag to look at again, not a correction."""
    flags = []
    risks = (row.get("use_now"), row.get("next_quake"))
    if row.get("main", "").startswith("Yes") and "Low" in risks:
        flags.append("a main element read as low risk")
    if row.get("mode", "").startswith("Shear") and any(r in ("Low", "Medium") for r in risks):
        flags.append("a shear crack read below high")
    return flags


ORDER = {"Low": 0, "Medium": 1, "High": 2}


def differs(row: dict, app_risks: dict | None) -> list[str]:
    """D165: where the expert's two risks and the app's part. Shown to look at again; neither is corrected."""
    out = []
    for mine, app, words in (("use_now", "now", "now"), ("next_quake", "quake", "in the next earthquake")):
        a, b = row.get(mine), (app_risks or {}).get(app)
        if a in ORDER and b in ORDER and a != b:
            out.append(f"your risk {words} is {a.lower()}, the app's {b.lower()}")
    return out


def app_risks_of(entry) -> dict:
    """The app's two risks for a case: stored with its level, or worked out from it (older and demo cases)."""
    from triage.two_risks import risks
    t = entry.stats.get("triage") or {}
    return t.get("risks") or risks(t.get("level") or entry.statement, t.get("pattern"), t.get("element"),
                                   (entry.stats.get("answers") or {}).get("building"), entry.stats.get("seismic"))


def app_side_html(entry) -> str:
    """D164, D165, D167 for the expert, first in the Crack tab: the element and its role, the app's two risks, the
    type's failure mode. All from the written rules in src/triage/."""
    import html as h
    from triage.crack_types import PATTERNS, info
    from triage.matrix import ROLE, ROLE_NAMES
    from triage.two_risks import WORDS
    t = entry.stats.get("triage") or {}
    el, pat = t.get("element"), t.get("pattern")
    head = (f'{h.escape((t.get("element_name") or "").capitalize())}: {h.escape(ROLE_NAMES[el])}'
            if el in ROLE else "Element not known: read on the main side")
    r = app_risks_of(entry)
    mode = info(pat)["mode_words"] if pat in PATTERNS else "Type not clear from the photo."
    cell = lambda name, k, why: (f'<div class="ar-cell ar-{h.escape(r[k].lower().replace(" ", "-"))}"><span>{name}</span>'
                                 f'<b>{h.escape(WORDS.get(r[k], r[k]))}</b><small>{h.escape(r[why])}</small></div>')
    return (f'<style>{APP_SIDE_CSS}</style><div class="ar"><p class="ar-el">{head}</p>'
            f'<p class="ar-mode">{h.escape(mode)}</p><div class="ar-two">'
            + cell("App · risk now", "now", "why_now") + cell("App · next earthquake", "quake", "why_quake")
            + '</div><p class="ar-note">Written rules (D164 to D168), illustrative until calibrated; beside the level, '
              'never "safe".</p></div>')


APP_SIDE_CSS = """
.ar{margin:2px 0 12px}
.ar-el{font-size:22px !important;font-weight:800;margin:0 0 2px !important;letter-spacing:-.01em}
.ar-mode{margin:0 0 10px !important;font-size:14px !important;opacity:.85}
.ar-two{display:grid;grid-template-columns:1fr 1fr;gap:8px}
.ar-cell{min-width:0;padding:10px 12px;border-radius:12px;border:1px solid rgba(127,127,127,.25);border-left:4px solid #94a3b8}
.ar-cell span{display:block;font-size:11px;font-weight:700;letter-spacing:.06em;text-transform:uppercase;opacity:.7}
.ar-cell b{display:block;font-size:17px;margin:2px 0}
.ar-cell small{display:block;font-size:12px;line-height:1.35;opacity:.75}
.ar-high{border-left-color:#ef4444}.ar-medium{border-left-color:#f59e0b}.ar-low{border-left-color:#22d3ee}
.ar-note{font-size:11.5px !important;opacity:.6;margin:8px 0 0 !important}
@media (max-width:640px){.ar-two{grid-template-columns:1fr}}
"""


def form(entry, app_level: str | None) -> None:
    """The questions in the case window's own tab (D161), as compact buttons, with the last reading chosen."""
    import streamlit as st
    cid = case_id(entry.thumb)
    last = latest().get(cid, {})
    st.markdown('<p class="d-note">Your answers, beside the app\'s level; they never change it. Saved on this computer '
                'only. Nothing chosen counts as "Cannot tell".</p>', unsafe_allow_html=True)
    with st.form(key=f"reading_{cid}", border=False):
        got = {}
        for k, q, opts in QUESTIONS:
            got[k] = st.segmented_control(q, opts, default=last.get(k) if last.get(k) in opts else None,
                                          key=f"reading_{cid}_{k}")
        note = st.text_input("Note (optional)", value=last.get("note", ""), key=f"reading_{cid}_note")
        if st.form_submit_button("Save my reading", type="primary"):
            app_r = app_risks_of(entry)
            row = save(cid, entry.number, app_level, {k: v for k, v in got.items() if v}, note, app_risks=app_r)
            st.success("Saved.")
            for f in disagrees(row) + differs(row, app_r):
                st.warning(f"Look again: {f}.")
    rows = latest()
    if rows:
        st.download_button(f"All readings as a table ({len(rows)})", to_csv(rows), "engineer_readings.csv",
                           "text/csv", key=f"reading_{cid}_csv", icon=":material/download:")
