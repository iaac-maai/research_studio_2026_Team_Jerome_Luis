"""D231: the risk matrix of one case as a picture, not words: the four parts E, M, S and C on their scales with the
points the app used lit, the total on the band from Category 1 to Category 3, the gate when a gate decided before the
score, and the level. With the expert's own points, his are lit in blue and the app's are left as outlines.
Shown when the pointer rests on a case on the wall, and in the case window's "Risk matrix" tab, where he can change
the points (app/matrix_edit.py). Drawing only: the level comes from triage/score.py (rule 5)."""

from __future__ import annotations

from html import escape

from app.theme import CATEGORY_HEX, said

PARTS = (("E", "Element"), ("M", "Mechanism"), ("S", "Severity"), ("C", "Change, context"))
SCALE = {"E": (3, 2, 1, 0), "M": (3, 2, 1, 0), "S": (3, 2, 1, 0), "C": (3, 2, 1, 0, -1)}
TOP = 12  # the total's axis, 0 to 12 and over
BANDS = ((0, 3, "Category 1"), (4, 5, "Category 2"), (6, TOP, "Category 3"))
ENGINEER = "#2f81f7"
GATES = (("photo", "Photo"), ("flag", "Red flag"), ("steel", "Steel"), ("material", "Material"),
         ("element", "Element"), ("model", "Model sure"), ("score", "Score"))

CSS = """
.mx { --eng: ENG; display: inline-flex; flex-direction: column; gap: 12px; padding: 14px 16px; border-radius: 12px;
  background: var(--gh-solid, var(--gh-canvas, #fff)); border: 1px solid var(--gh-border, #d0d7de);
  color: var(--gh-fg, #1f2328); font-size: 12px; line-height: 1.2; max-width: 760px; }
.mx-cols { display: flex; align-items: flex-end; gap: 8px; }
.mx-col { display: flex; flex-direction: column; align-items: center; gap: 4px; min-width: 46px; }
.mx-col > b { font-size: 18px; font-weight: 700; }
.mx-col > small { font-size: 10.5px; color: var(--gh-muted, #59636e); max-width: 96px; text-align: center;
  white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.mx-col > small.k { font-weight: 700; color: var(--gh-fg, #1f2328); }
.mx-cells { display: flex; flex-direction: column; gap: 3px; }
.mx-cells i { width: 30px; height: 18px; border-radius: 4px; display: grid; place-items: center; font-style: normal;
  font-size: 11px; font-weight: 700; color: var(--gh-muted, #59636e); background: var(--gh-subtle, #f6f8fa);
  border: 1px solid var(--gh-border, #d0d7de); box-sizing: border-box; }
.mx-cells i.on { background: var(--gh-fg, #1f2328); border-color: var(--gh-fg, #1f2328); color: var(--gh-canvas, #fff); }
.mx-cells i.maybe { background: repeating-linear-gradient(135deg, var(--gh-fg, #1f2328) 0 3px, transparent 3px 6px);
  border-color: var(--gh-fg, #1f2328); color: var(--gh-fg, #1f2328); }
.mx-cells i.was { background: none; border: 2px dashed var(--gh-muted, #59636e); }
.mx-cells i.eng { background: var(--eng); border-color: var(--eng); color: #fff; }
.mx-op { font-size: 16px; font-weight: 700; color: var(--gh-muted, #59636e); padding-bottom: 46px; }
.mx-sum { font-size: 30px; font-weight: 700; padding-bottom: 30px; font-variant-numeric: tabular-nums; }
.mx-sum.eng { color: var(--eng); }
.mx-bar { display: grid; grid-template-columns: repeat(13, 1fr); gap: 2px; position: relative; padding-top: 20px; }
.mx-bar i { height: 10px; border-radius: 2px; background: var(--c); opacity: .35; }
.mx-bar i.hit { opacity: 1; outline: 2px solid var(--gh-fg, #1f2328); outline-offset: 1px; }
.mx-bar i.eng { opacity: 1; outline: 2px solid var(--eng); outline-offset: 1px; }
.mx-bar em { position: absolute; top: 0; font-style: normal; font-size: 10px; font-weight: 700; color: var(--c); }
.mx-out { display: flex; align-items: baseline; gap: 10px; flex-wrap: wrap; }
.mx-out b { font-size: 16px; font-weight: 700; display: inline-flex; align-items: center; gap: 6px; }
.mx-out b::before { content: ""; width: 10px; height: 10px; border-radius: 50%; background: var(--c); }
.mx-out small { color: var(--gh-muted, #59636e); font-size: 11.5px; }
.mx-out .rule { font-size: 11px; padding: 1px 6px; border-radius: 999px; border: 1px solid var(--gh-border, #d0d7de); }
.mx-gates { display: flex; align-items: center; gap: 4px; }
.mx-gates span { display: inline-flex; flex-direction: column; align-items: center; gap: 3px; font-size: 10px;
  color: var(--gh-muted, #59636e); }
.mx-gates span i { width: 14px; height: 14px; border-radius: 50%; background: var(--gh-subtle, #f6f8fa);
  border: 1px solid var(--gh-border, #d0d7de); }
.mx-gates span.pass i { background: var(--gh-fg, #1f2328); border-color: var(--gh-fg, #1f2328); }
.mx-gates span.stop i { background: var(--c); border-color: var(--c); box-shadow: 0 0 0 3px rgba(0,0,0,.08); }
.mx-gates span.stop { color: var(--gh-fg, #1f2328); font-weight: 700; }
.mx-body { display: flex; gap: 18px; align-items: flex-start; flex-wrap: wrap; }
.mx-left { display: flex; flex-direction: column; gap: 12px; }
.mx-proof { display: grid; grid-template-columns: repeat(2, minmax(190px, 240px)); gap: 8px; }
.mx-card { border: 1px solid var(--gh-border, #d0d7de); border-radius: 10px; padding: 8px 10px; display: flex;
  flex-direction: column; gap: 5px; background: var(--gh-subtle, #f6f8fa); }
.mx-card .mx-h { margin: 0; display: flex; align-items: center; gap: 6px; font-size: 11px; font-weight: 700;
  color: var(--gh-muted, #59636e); }
.mx-card .mx-h b { font-size: 13px; color: var(--gh-fg, #1f2328); }
.mx-card .mx-h .mx-pts { margin-left: auto; font-style: normal; font-size: 12px; font-weight: 700; padding: 0 7px;
  border-radius: 999px; background: var(--gh-fg, #1f2328); color: var(--gh-canvas, #fff); }
.mx-card .what { font-size: 13px; font-weight: 700; color: var(--gh-fg, #1f2328); }
.mx-card .fig { display: flex; gap: 8px; align-items: center; }
.mx-card .fig svg { width: 64px; height: 48px; flex: none; color: var(--gh-fg, #1f2328); }
.mx-chips { display: flex; flex-wrap: wrap; gap: 4px; }
.mx-chips span { font-size: 10.5px; padding: 1px 7px; border-radius: 999px; border: 1px solid var(--gh-border, #d0d7de);
  background: var(--gh-canvas, #fff); color: var(--gh-fg, #1f2328); white-space: nowrap; }
.mx-chips span.red { border-color: #f85149; color: #f85149; }
.mx-chips span.plus::before { content: "+1 "; font-weight: 700; }
.mx-gauge { position: relative; height: 26px; margin: 2px 4px 0; }
.mx-gauge .zones { display: flex; height: 8px; border-radius: 4px; overflow: hidden; }
.mx-gauge .zones i { flex: 1; opacity: .55; }
.mx-gauge .tick { position: absolute; top: -3px; width: 3px; height: 14px; border-radius: 2px; background: var(--gh-fg, #1f2328); }
.mx-gauge .err { position: absolute; top: 2px; height: 4px; background: var(--gh-fg, #1f2328); opacity: .35; }
.mx-gauge .edge { position: absolute; top: 11px; font-size: 9.5px; color: var(--gh-muted, #59636e); transform: translateX(-50%); }
.mx-meter { display: flex; align-items: center; gap: 6px; font-size: 10.5px; color: var(--gh-muted, #59636e); }
.mx-meter .m { position: relative; flex: 1; height: 6px; border-radius: 3px; background: var(--gh-border, #d0d7de); }
.mx-meter .m i { position: absolute; left: 0; top: 0; bottom: 0; border-radius: 3px; background: var(--gh-fg, #1f2328); }
.mx-meter .m u { position: absolute; top: -3px; bottom: -3px; width: 2px; background: #f85149; }
.mx-gates u { width: 10px; height: 1px; background: var(--gh-border, #d0d7de); margin-bottom: 14px; text-decoration: none; }
""".replace("ENG", ENGINEER)


def gate_of(t: dict) -> str:
    """Which step decided the level: "score" when the matrix did; else the gate before it (from the reason's words)."""
    if t.get("score"):
        return "score"
    level, r = t.get("level") or "", (t.get("reason") or "").lower()
    if level == "Retake":
        return "photo"
    if "red flag" in r or "flag" in r:
        return "flag"
    if "steel" in r:
        return "steel"
    if "paint or plaster" in r or "broken off" in r:  # D260, D235: no crack, only missing paint or plaster
        return "material"
    if "material" in r:
        return "material"
    if "element" in r:
        return "element"
    if "confiden" in r:
        return "model"
    return "flag" if level == "Category 3" else "model"


def _cells(key: str, app: list | None, mine: int | None) -> str:
    """One part's scale, the highest on top: the app's points lit (a range hatched), the expert's in blue."""
    top, low = SCALE[key][0], SCALE[key][-1]
    clamp = lambda v: None if v is None else min(max(v, low), top)  # noqa: E731  D278: C ends at +3
    lo, hi = (clamp(x) for x in (app or [None, None])[:2])
    mine = clamp(mine)
    out = []
    for v in SCALE[key]:
        inside = lo is not None and lo <= v <= hi
        cls = ("on" if lo == hi else "maybe") if inside else ""
        if mine is not None:
            cls = "eng" if mine == v else "was" if inside else ""
        out.append(f'<i class="{cls}">{f"+{v}" if key == "C" and v > 0 else v}</i>')
    return '<div class="mx-cells">' + "".join(out) + "</div>"


def _bar(app_total: list | None, mine: int | None) -> str:
    def colour(v: int) -> str:
        return next(CATEGORY_HEX[n] for lo, hi, n in BANDS if lo <= min(max(v, 0), TOP) <= hi)
    lo, hi = (app_total or [None, None])[:2]
    cells = []
    for v in range(TOP + 1):
        last = v == TOP
        hit = lo is not None and (lo <= v <= hi or (last and hi > TOP))
        eng = mine is not None and (mine == v or (last and mine > TOP) or (v == 0 and mine < 0))
        cls = "eng" if eng else "hit" if hit and mine is None else ""
        cells.append(f'<i class="{cls}" style="--c:{colour(v)}"></i>')
    marks = "".join(f'<em style="left:{lo_ / (TOP + 1) * 100:.1f}%;--c:{CATEGORY_HEX[n]}">Cat {n[-1]}</em>'
                    for lo_, _, n in BANDS)  # "Cat 1" over where its band starts
    return f'<div class="mx-bar">{marks}{"".join(cells)}</div>'


def _gates(stop: str, colour: str) -> str:
    keys = [k for k, _ in GATES]
    at = keys.index(stop)
    parts = []
    for i, (k, words) in enumerate(GATES):
        cls = "stop" if i == at else "pass" if i < at else ""
        parts.append(f'<span class="{cls}"><i></i>{words}</span>')
    return f'<div class="mx-gates" style="--c:{colour}">' + "<u></u>".join(parts) + "</div>"


def html(d: dict, mine: dict | None = None, with_css: bool = True) -> str:
    """The picture for one case from its record d (stats): the gates, E + M + S + C on their scales with the total
    on the bands, the level, and the proof of each part (the element, the crack type it read, the width on its scale,
    what raised C). mine: the expert's points {E, M, S, C}, lit in blue, or None."""
    from triage import score as rules
    t = d.get("triage") or {}
    sc, level = t.get("score") or None, t.get("level") or "Expert needed"
    stop = gate_of(t)
    app_colour = CATEGORY_HEX.get(level, "#8b949e")
    cols, ops = [], {"E": "+", "M": "+", "S": "+", "C": "="}
    for k, name in PARTS:
        cols.append(f'<div class="mx-col"><b>{k}</b>{_cells(k, (sc or {}).get(k), (mine or {}).get(k))}'
                    f'<small class="k">{name}</small></div><span class="mx-op">{ops[k]}</span>')
    total = (sc or {}).get("total")
    mine_total = sum(mine[k] for k, _ in PARTS) if mine else None
    shown = (str(mine_total) if mine is not None else
             "—" if not total else str(total[0]) if total[0] == total[1] else f"{total[0]}–{total[1]}")
    cols.append(f'<div class="mx-col"><span class="mx-sum{" eng" if mine else ""}">{shown}</span>'
                '<small class="k">Score</small></div>')
    left = '<div class="mx-cols">' + "".join(cols) + "</div>" + _bar(total, mine_total)
    if mine:
        his = rules.level_of(*(mine[k] for k, _ in PARTS))
        rule = rules.overridden(*(mine[k] for k, _ in PARTS))
        left += (f'<div class="mx-out"><b style="--c:{CATEGORY_HEX.get(his, ENGINEER)}">{his}</b>'
                 + ('<span class="rule">set by a rule, not the total</span>' if rule else "")
                 + f'<small>the app decided {escape(said(level))}</small></div>')
    else:
        rule = bool(sc) and sc["total"][0] == sc["total"][1] and level != rules.category(sc["total"][0]) \
            and level in rules.RISK_WORDS
        range_ = bool(sc) and sc.get("best") != sc.get("worst")
        left += (f'<div class="mx-out"><b style="--c:{app_colour}">{escape(said(level))}</b>'
                 + ('<span class="rule">set by a rule, not the total</span>' if rule else "")
                 + (f'<small>best {escape(said(sc["best"]))}, worst {escape(said(sc["worst"]))}</small>' if range_ else "")
                 + ('<small>width estimated</small>' if (sc or {}).get("estimated") else "") + "</div>")
    body = (f'<div class="mx-body"><div class="mx-left">{left}</div>'
            f'<div class="mx-proof">{proof_html(d)}</div></div>')
    out = _gates(stop if not mine else "score", app_colour if not mine else ENGINEER) + body
    return (f"<style>{CSS}</style>" if with_css else "") + f'<div class="mx">{out}</div>'


def _card(key: str, name: str, points, inner: str) -> str:
    pts = "" if not points else (str(points[0]) if points[0] == points[1] else f"{points[0]}–{points[1]}")
    pts = f"+{pts}" if key == "C" and points and points[0] > 0 else pts
    return (f'<div class="mx-card"><div class="mx-h"><b>{key}</b><span>{name}</span>'
            + (f'<span class="mx-pts">{pts}</span>' if pts else "") + f"</div>{inner}</div>")


def _pct(x) -> str:
    return f"{x * 100:.0f}%" if isinstance(x, (int, float)) else "—"


def proof_html(d: dict) -> str:
    """What the app read for each part, as small figures: the element, the crack type with its drawing, the width
    on its scale, what raised C; and the model's confidence against its threshold."""
    from triage import crack_types
    from triage.matrix import CONFIDENCE_THRESHOLD, MATERIAL_BANDS, MODES
    t, c = d.get("triage") or {}, d.get("crack") or {}
    sc = t.get("score") or {}
    # E: the element
    el = sc.get("element") or t.get("element_name") or "not known"
    draw = {"column": crack_types.COLUMN, "beam": crack_types.BEAM}.get(t.get("element"), crack_types.WALL)
    e_in = (f'<div class="fig">{crack_types._svg(draw)}<div><div class="what">{escape(str(el).capitalize())}</div>'
            f'<div class="mx-chips"><span>model {_pct(t.get("element_probability"))}</span>'
            + (f'<span>{escape(str(t["role_name"]))}</span>' if t.get("role_name") else "")
            + (f'<span>{escape(str(t["position_name"]).split(" (")[0])}</span>' if t.get("position_name") else "")
            + "</div></div></div>")
    # M: the crack type it read
    pat = t.get("pattern")
    if pat in crack_types.DRAWINGS:
        mode = MODES.get(pat)
        m_in = (f'<div class="fig">{crack_types._svg(crack_types.DRAWINGS[pat])}<div><div class="what">'
                f'{escape(str(t.get("pattern_name") or pat).capitalize())}</div><div class="mx-chips">'
                + (f'<span class="{"red" if mode == "brittle" else ""}">{mode}</span>' if mode else "")
                + ('<span>suggested by the pattern rules</span>' if t.get("pattern_suggested") == pat else "")
                + "</div></div></div>")
    else:
        m_in = '<div class="what">Type not clear</div><div class="mx-chips"><span>no match: read 0 to 3</span></div>'
    # S: the width on its scale
    mats = sc.get("materials") or ["concrete"]
    edges = MATERIAL_BANDS[mats[-1]]["bands"]
    w = c.get("width_max_mm") if d.get("measured") else ((d.get("scale_estimate") or {}).get("crack") or {}).get("width_max_mm")
    u = ((c.get("width_uncertainty_mm") if d.get("measured") else
          ((d.get("scale_estimate") or {}).get("crack") or {}).get("uncertainty_mm")) or 0.0)
    top = edges[-1] * 1.35

    def x(v):
        return min(max(v / top * 100, 0), 100)
    widths = [edges[0], edges[1] - edges[0], edges[2] - edges[1], top - edges[2]]
    zones = "".join(f'<i style="flex:{wd};background:{col}"></i>'
                    for wd, col in zip(widths, ("#86c5ff", "#e5a50a", "#f0883e", "#f85149")))
    gauge = (f'<div class="mx-gauge"><div class="zones">{zones}</div>'
             + "".join(f'<span class="edge" style="left:{x(e):.1f}%">{e:g}</span>' for e in edges)
             + (f'<span class="err" style="left:{x(max(w - u, 0)):.1f}%;width:{x(w + u) - x(max(w - u, 0)):.1f}%"></span>'
                f'<span class="tick" style="left:calc({x(w):.1f}% - 1px)"></span>' if isinstance(w, (int, float)) else "")
             + "</div>")
    s_what = (f"{w:.2f} ± {u:.2f} mm" if isinstance(w, (int, float)) else "Width not measured")
    s_in = (f'<div class="what">{s_what}</div>{gauge}<div class="mx-chips"><span>{" or ".join(mats)} scale, mm</span>'
            + ('<span class="red">estimated</span>' if sc.get("estimated") else "")
            + ('<span class="red">spalling: S ≥ 2</span>' if sc.get("spalling") else "")
            + (f'<span>offset: {escape(str(sc["offset"]))}</span>' if sc.get("offset") else "") + "</div>")
    # C: what raised it
    raised = sc.get("raised_by") if "raised_by" in sc else t.get("raised_by")
    if raised is None:
        r = said(t.get("reason"))
        raised = [w.strip() for w in r.split("raised by:")[1].rstrip(").").split(",")] if "raised by:" in r else []
    c_in = ('<div class="mx-chips">' + "".join(
        f'<span class="{"" if "(-1)" in w else "plus"}">{escape(w)}</span>' for w in raised) + "</div>"
            if raised else '<div class="mx-chips"><span>nothing raised it</span></div>')
    if sc.get("C_change") or sc.get("C_context"):
        cc, cx = sc.get("C_change") or [0, 0], sc.get("C_context") or [0, 0]
        c_in += (f'<div class="mx-chips"><span>change {cc[0]}' + (f"–{cc[1]}" if cc[0] != cc[1] else "")
                 + f'</span><span>context {cx[0]}' + (f"–{cx[1]}" if cx[0] != cx[1] else "") + " (max +2)</span></div>")
    conf = t.get("confidence")
    meter = (f'<div class="mx-meter">model sure <span class="m"><i style="width:{min(conf, 1) * 100:.0f}%"></i>'
             f'<u style="left:{CONFIDENCE_THRESHOLD * 100:.0f}%"></u></span>{_pct(conf)}</div>'
             if isinstance(conf, (int, float)) else "")
    return (_card("E", "Element", sc.get("E"), e_in) + _card("M", "Crack type read", sc.get("M"), m_in)
            + _card("S", "Width", sc.get("S"), s_in) + _card("C", "Change + context", sc.get("C"), c_in + meter))
