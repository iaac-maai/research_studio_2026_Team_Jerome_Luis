"""D273: an open case on the wall, read in pictures: four tiles (the element, the crack type, the width on its scale, how
sure the model is), the category to pick, and the risk matrix with its points beside what the app read. Same cards,
type and symbols as the wall (wall_look.py). Pictures only: the level comes from triage/score.py (rule 5).
Spec: spec/features/engineer_confirm.md."""

from __future__ import annotations

from html import escape

from app.matrix_view import BANDS, TOP, _bar, gate_of
from app.theme import CATEGORY_HEX, ICONS, said

GATE_WORDS = {"photo": "Photo not usable", "flag": "Danger sign", "steel": "Exposed steel", "material": "Paint or plaster only",
              "element": "Element not clear", "model": "Model not sure"}
WRONG = {"Element": ":material/foundation:", "Crack type": ":material/timeline:", "Width": ":material/straighten:",
         "Not a crack": ":material/block:", "Missed damage": ":material/add_circle:"}  # why a category is corrected
SHORT = {"surface_map": "Fine net", "flexural": "Bending", "diagonal_shear": "Shear", "along_bar": "Along a bar",
         "column_horizontal": "Across a column", "spalling_exposed_bar": "Spalling, bar", "joint": "At the joint"}
TABS = (("matrix", "Risk matrix", ":material/calculate:"), ("element", "Element", ":material/foundation:"),
        ("heat", "Heatmaps", ":material/gradient:"), ("building", "Building", ":material/apartment:"))  # D275: the element beside the crack


def symbol(level: str) -> str:
    return f'<i class="cc-sym" style="color:{CATEGORY_HEX.get(level, "#8b949e")}">{ICONS.get(level, "○")}</i>'


def _element(d: dict) -> tuple[str, str, float | None]:
    """The element's drawing, its short name and the model's probability."""
    from triage import crack_types as ct
    t, e = d.get("triage") or {}, d.get("element") or {}
    key = t.get("element") or e.get("answer")
    name = (t.get("score") or {}).get("element") or t.get("element_name") or e.get("name")
    said = str(name or "").lower()
    draw = next((v for k, v in (("column", ct.COLUMN), ("beam", ct.BEAM), ("slab", ct.BEAM), ("wall", ct.WALL))
                 if key == k or (key is not None and k in said)), None)
    p = t.get("element_probability") if t.get("element_probability") is not None else e.get("probability")
    return (ct._svg(draw) if draw else '<span class="cc-q">?</span>', str(name or "Not known").split(",")[0].capitalize(), p)


def _pattern(d: dict) -> tuple[str, str]:
    from triage import crack_types as ct
    p = (d.get("triage") or {}).get("pattern")
    return (ct._svg(ct.DRAWINGS[p]), SHORT.get(p, p)) if p in ct.DRAWINGS else ('<span class="cc-q">?</span>', "Not clear")


def _width(d: dict) -> tuple[float | None, bool]:
    if d.get("measured") and (d.get("crack") or {}).get("width_max_mm") is not None:
        return d["crack"]["width_max_mm"], False
    return ((d.get("scale_estimate") or {}).get("crack") or {}).get("width_max_mm"), True


def gauge(d: dict) -> str:
    """The width on the bands of its material, blue to red; the edges in mm under it."""
    from triage.matrix import MATERIAL_BANDS
    w, _ = _width(d)
    e = MATERIAL_BANDS[(((d.get("triage") or {}).get("score") or {}).get("materials") or ["concrete"])[-1]]["bands"]
    # each band as wide as the others, so the small ones can be read
    full = [0, *e[:3], e[2] * 2]
    at = None if w is None else next((i + (w - full[i]) / (full[i + 1] - full[i]) for i in range(4) if w <= full[i + 1]), 4) / 4
    return ('<div class="cc-gauge">' + "".join(f'<i style="background:{c}"></i>' for c in ("#86c5ff", "#e5a50a", "#f0883e", "#f85149"))
            + ("" if at is None else f'<b style="left:{min(at, 1) * 100:.0f}%"></b>')
            + "".join(f'<small style="left:{(i + 1) * 25}%">{v:g}</small>' for i, v in enumerate(e[:3])) + "</div>")


def ring(p: float | None) -> str:
    from triage.matrix import CONFIDENCE_THRESHOLD
    if p is None:
        return '<span class="cc-q">?</span>'
    c = "var(--gh-accent)" if p >= CONFIDENCE_THRESHOLD else CATEGORY_HEX["Not sure yet"]
    n = 2 * 3.1416 * 26
    return (f'<svg viewBox="0 0 64 64" width="64" height="64" fill="none" stroke-width="6"><circle cx="32" cy="32" r="26" '
            f'stroke="var(--gh-border)"/><circle cx="32" cy="32" r="26" stroke="{c}" stroke-linecap="round" '
            f'stroke-dasharray="{min(p, 1) * n:.1f} {n:.1f}" transform="rotate(-90 32 32)"/></svg>')


def head(number: int, shown: str, app_level: str, mine: bool, d: dict) -> str:
    """Pinned on top: the case's number, its category with the wall's symbol, and what the app said when changed."""
    test = " · test" if d.get("test") else ""
    return (f'<p class="b-eye">Case {number:03d}{test}</p><p class="d-title">{symbol(shown)}{escape(said(shown))}</p>'
            + (f'<p class="cc-app">The app said {symbol(app_level)} {escape(said(app_level))}</p>' if mine else
               '<p class="cc-app">The app is not sure, so an expert must check it.</p>' if shown in ("Expert needed", "Not sure yet") else ""))


def tiles(d: dict) -> str:
    """The four things read first, each a drawing, one value and one word."""
    t = d.get("triage") or {}
    e_svg, e_name, e_p = _element(d)
    p_svg, p_name = _pattern(d)
    w, est = _width(d)
    gone = (d.get("edited") or {}).get("left") == 0
    conf = t.get("confidence") if isinstance(t.get("confidence"), (int, float)) else d.get("confidence")

    def tile(pic: str, value: str, word: str) -> str:
        return f'<div class="cc-tile"><div class="pic">{pic}</div><b>{escape(value)}</b><span>{word}</span></div>'
    w_words = "No crack left" if gone else ("Not measured" if d.get("card") else "No card") if w is None else f'{"≈ " if est else ""}{w:.2f} mm'
    note = ""
    was = (d.get("edited") or {}).get("was")
    if was and not (w is not None and f"{was:.2f}" == f"{w:.2f}"):  # only when the expert's change moved the width
        note = f'<span class="was">app read {d["edited"]["was"]:.2f} mm</span>'
    return ('<div class="cc-tiles">'
            + tile(e_svg, e_name, "Element" + (" · told by the team" if (d.get("element") or {}).get("said") else
                                              "" if e_p is None else f" · {e_p:.0%}"))
            + tile(p_svg, p_name, "Crack type")
            + tile(gauge(d), w_words, "Widest point" + note)
            + tile(ring(conf), "—" if conf is None else f"{conf:.0%}", "Model sure") + "</div>")


def signs(d: dict) -> str:
    """What else counts, as short labels; and the one-sentence reason, folded (rule: every output carries one)."""
    t, out = d.get("triage") or {}, []
    steel = (d.get("exposed_steel") or {}).get("seen") or (d.get("exposed_steel_on_element_photo") or {}).get("seen")
    if steel:
        out.append('<span class="red">▲ Exposed steel</span>')
    if (t.get("score") or {}).get("spalling") or d.get("spalling_seen"):
        out.append('<span class="red">Spalling</span>')
    stop = gate_of(t) if t else "model"
    if stop not in ("score", "element") and not (stop == "steel" and steel):  # D285: the element is in the line of what is missing
        word = "Broken cover" if stop == "material" and t.get("level") == "Category 3" else GATE_WORDS.get(stop, "Model not sure")
        out.append(f'<span class="why">{word}</span>')
    pos = (t.get("position_name") or "").split(" (")[0]
    if pos and "not known" not in pos:
        out.append(f"<span>{escape(pos.capitalize())}</span>")
    reason = " ".join(x for x in (str(d.get("reason") or ""), str(t.get("reason") or "")) if x)
    return ('<div class="cc-signs">' + "".join(out)
            + (f'<details><summary>Why?</summary><p>{escape(_plain(reason))}</p></details>' if reason else "") + "</div>")


def _plain(s: str) -> str:
    import re
    return re.sub(r"\s*\(D\d+[^)]*\)", "", s)


def part(key: str, d: dict, mine: int | None) -> str:
    """One row of the matrix: its drawing, what the app read in a few words, and the app's points when changed."""
    t = d.get("triage") or {}
    sc = t.get("score") or {}
    e_svg, e_name, _ = _element(d)
    p_svg, p_name = _pattern(d)
    w, est = _width(d)
    raised = sc.get("raised_by") if "raised_by" in sc else t.get("raised_by")
    pic, name, read = {
        "E": (e_svg, "Element", e_name),
        "M": (p_svg, "Crack type", p_name),
        "S": (gauge(d), "Width", "Not measured" if w is None else f'{"≈ " if est else ""}{w:.2f} mm'
              + (", spalling" if sc.get("spalling") else "")),
        "C": ('<span class="cc-arrow">↗</span>', "Change, context", ", ".join(map(str, raised or [])) or "Nothing raised it")}[key]
    r = sc.get(key)
    sign = lambda v: f"+{v}" if key == "C" and v > 0 else str(v)  # noqa: E731
    app = "" if not r else sign(r[0]) if r[0] == r[1] else f"{sign(r[0])} to {sign(r[1])}"
    changed = mine is not None and r and not (r[0] == r[1] == mine)
    return (f'<div class="cc-part"><div class="pic">{pic}</div><div><span>{name}</span><b title="{escape(read)}">{escape(read)}</b>'
            + (f"<em>app: {app}</em>" if changed or (r and r[0] != r[1]) else "") + "</div></div>")


def element(d: dict, whole: bytes | None, parts: bytes | None, crack_on: bool = True) -> str:
    """D275: the whole element in large pictures side by side: the crack on it, and its parts with their colours."""
    import base64

    from element.parts import COLOURS
    found = [k for k in COLOURS if k in ((d.get("parts") or {}).get("found") or {})]
    key = "".join(f'<span><i style="background:rgb{COLOURS[k]}"></i>{escape(k.capitalize())}</span>' for k in found)
    cells = [(whole, "The crack on the element" if crack_on else "The whole element", ""), (parts, "Its parts", key)]
    pics = "".join(f'<figure><img class="d-photo" src="data:image/jpeg;base64,{base64.b64encode(b).decode()}" alt="{name}">'
                   f'<figcaption>{name}{f"<div>{k}</div>" if k else ""}</figcaption></figure>' for b, name, k in cells if b)
    return f'<div class="cc-el">{pics}</div>' if pics else '<p class="cc-none">No photo of the whole element.</p>'


SOUND = {"hollow": ("Hollow", "M8 12h48v40H8zM22 22h20v20H22z"), "solid": ("Solid", "M8 12h48v40H8zM8 25h48M8 38h48M24 12v13M40 25v13M24 38v14"),
         "not clear": ("Not clear", "M8 12h48v40H8z")}


def sound(guess: dict | None) -> str:
    """D275: the knock on the element, one drawing and one word. A written guess (questions.knock_guess), shown only."""
    word, path = SOUND[(guess or {}).get("guess", "not clear")]
    return (f'<div class="cc-sound"><svg viewBox="0 0 64 64" width="52" height="52" fill="none" stroke="currentColor" '
            f'stroke-width="2.5" stroke-linejoin="round"><path d="{path}"/></svg>'
            f'<div><b>{word}</b><span>Its sound · demo, a guess</span></div></div>')


def total(d: dict, points: dict | None) -> str:
    """The sum on its band and the category it gives."""
    from triage import score as rules
    sc = (d.get("triage") or {}).get("score") or {}
    if points:
        s = sum(points.values())
        level = rules.level_of(*(points[k] for k in "EMSC"))
        rule, shown, rng = level != rules.category(s), str(s), [s, s]
    elif sc.get("total"):
        rng = sc["total"]
        level = (d.get("triage") or {}).get("level") or "Not sure yet"
        shown = str(rng[0]) if rng[0] == rng[1] else f"{rng[0]}–{rng[1]}"
        rule = rng[0] == rng[1] and level in rules.RISK_WORDS and level != rules.category(rng[0])
    else:
        return '<p class="cc-none">No score: the app stopped before it. Tap the four to score it yourself.</p>'
    return (f'<div class="cc-total"><b>{shown}</b>{_bar(rng, None)}<strong>{symbol(level)}{escape(said(level))}</strong></div>'
            + ('<p class="cc-none">A written rule sets the category here, not the sum.</p>' if rule else ""))


CSS = """
html:root { --sl-view-off: 104px !important; --sl-view-bg: #fff; }
html:root[data-sl-mode="dark"] { --sl-view-bg: var(--gh-page); }
W .st-key-sl-window [data-testid="stMarkdownContainer"] { margin-bottom: 0 !important; }
W .st-key-sl-overlay { padding-top: var(--sl-head) !important; }
W [data-testid="stLayoutWrapper"]:has(> .st-key-sl-wallhead) { z-index: 999995 !important; }
W [data-testid="stHeader"] { z-index: 999996 !important; }
@media (min-width: 801px) {
  W .st-key-sl-stage { height: calc(100vh - var(--sl-head)) !important; }
  W .st-key-sl-stage > [data-testid="stElementContainer"] { height: calc(100vh - var(--sl-head)) !important; padding: 12px 0 12px 12px !important; }
  W .st-key-sl-stage > [data-testid="stElementContainer"] > div, W .st-key-sl-stage > [data-testid="stElementContainer"] iframe,
  W .st-key-sl-stage .sl-crack { height: calc(100vh - var(--sl-head) - 24px) !important; }
  W .st-key-sl-window { height: calc(100vh - var(--sl-head)) !important; max-height: calc(100vh - var(--sl-head)) !important; padding: 0 clamp(20px, 2.6vw, 44px) 64px !important; }
}
W .st-key-sl-window { gap: 20px; }
W .st-key-sl-window [data-testid="stLayoutWrapper"]:has(> .st-key-sl-casehead) { position: sticky !important; top: 0 !important; z-index: 8; padding: 18px 0 12px;
  background: var(--gh-page) !important; border-bottom: 1px solid var(--gh-border-strong); box-shadow: 12px 0 0 var(--gh-page), -12px 0 0 var(--gh-page); }
W .st-key-sl-casehead .b-eye { margin: 0 0 4px; }
W .st-key-sl-casehead .d-title { font-size: clamp(28px, 2.5vw, 38px) !important; margin: 0 56px 0 0 !important; display: flex; align-items: center; gap: 12px; }
W .cc-sym { font-style: normal; font-size: .62em; line-height: 1; }
W .cc-app { font-size: 14px; color: var(--gh-muted); margin: 4px 0 0; } W .cc-app .cc-sym { font-size: 12px; }
W .st-key-sl-close { position: sticky !important; top: 22px; z-index: 9; margin: 0 0 -60px !important; align-self: flex-end; }

W .cc-tiles { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 12px; }
W .cc-tile { display: flex; flex-direction: column; gap: 2px; padding: 14px 14px 12px; border-radius: var(--r); border: 1px solid var(--gh-border-strong); background: var(--gh-solid); box-shadow: 0 1px 3px rgba(17,18,19,.06); }
W .cc-tile .pic { height: 66px; display: flex; align-items: center; justify-content: center; margin-bottom: 8px; color: var(--gh-fg); } W .cc-tile .pic > svg { height: 64px; width: auto; max-width: 100%; }
W .cc-tile b { font-size: 17px; font-weight: 500; letter-spacing: -.025em; line-height: 1.2; color: var(--gh-fg); }
W .cc-tile span { font-size: 13px; color: var(--gh-muted); } W .cc-tile .was { display: block; color: var(--gh-accent); }
W .cc-q { font-size: 44px !important; font-weight: 500; color: #b180d7 !important; line-height: 1; }
W .cc-gauge { position: relative; display: flex; gap: 2px; width: 100%; height: 10px; } W .cc-gauge i { flex: 1; border-radius: 2px; }
W .cc-gauge b { position: absolute; top: -7px; width: 4px; height: 24px; margin-left: -2px; border-radius: 2px; background: var(--gh-fg); box-shadow: 0 0 0 2px var(--gh-solid); }
W .cc-gauge small { position: absolute; top: 18px; transform: translateX(-50%); font-size: 11px; color: var(--gh-muted); }

W .cc-signs { margin-top: 14px; display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }
W .cc-signs > span { font-size: 14px; font-weight: 500; padding: 5px 10px; border-radius: 4px; border: 1px solid var(--gh-border-strong); background: var(--gh-solid); color: var(--gh-fg); }
W .cc-signs > .red { border-color: #f85149; color: var(--gh-danger); } W .cc-signs > .why { border-color: #b180d7; }
W .cc-signs details { font-size: 14px; } W .cc-signs summary { cursor: pointer; color: var(--gh-muted); padding: 5px 4px; } W .cc-signs details[open] { flex: 1 1 100%; order: 9; }
W .cc-signs details p { font-size: 15px; line-height: 1.5; color: var(--gh-fg); margin: 4px 0 0; }

W .cc-ask { font-size: 22px; font-weight: 500; letter-spacing: -.03em; color: var(--gh-fg); margin: 0; }
W [class*="st-key-sl-confirm-"] { margin-top: 4px; gap: 12px; }
W [class*="st-key-cc-cats-"] { display: grid !important; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 12px !important; }
W [class*="st-key-cc-cats-"] > *, W [class*="st-key-cc-cat-"], W [class*="st-key-cc-cat-"] .stButton, W [class*="st-key-cc-cat-"] [data-testid="stElementContainer"] { width: 100% !important; min-width: 0; }
W [class*="st-key-cc-cat-"] button { position: relative; width: 100%; min-height: 76px !important; border-radius: var(--r) !important; padding: 10px 14px 24px !important; justify-content: flex-start; box-shadow: 0 1px 3px rgba(17,18,19,.06) !important; }
W [class*="st-key-cc-cat-"] button > div { justify-content: flex-start; }
W [class*="st-key-cc-cat-"] button p { text-align: left; font-size: 17px !important; font-weight: 500 !important; letter-spacing: -.02em; }
W [class*="st-key-cc-cat-"] button p::before { margin-right: 8px; font-size: 13px; }
W [class*="st-key-cc-cat-3"] button p::before { content: "▲"; color: #f85149; } W [class*="st-key-cc-cat-2"] button p::before { content: "◆"; color: #e5a50a; }
W [class*="st-key-cc-cat-1"] button p::before { content: "●"; color: #86c5ff; }
W [class*="st-key-cc-cat-"][class*="-app-"] button::after { content: "the app's answer"; position: absolute; left: 15px; bottom: 10px; font: 400 12px/1.3 __SANS__; color: var(--gh-muted); }
W [class*="st-key-cc-cat-"][class*="-on-"] button { border-color: var(--gh-fg) !important; box-shadow: inset 0 0 0 1px var(--gh-fg), 0 6px 20px rgba(17,18,19,.10) !important; }
W [class*="st-key-conf_go_"] button { min-height: 48px; width: 100%; } W [class*="st-key-conf_go_"] button:disabled { opacity: .3 !important; } W [class*="st-key-conf_go_"] button p { font-size: 16px !important; }

W [class*="st-key-cc-tabs-"] { display: grid !important; grid-template-columns: repeat(auto-fit, minmax(96px, 1fr)); gap: 8px !important; border-top: 1px solid var(--gh-border-strong); padding-top: 20px; margin-top: 8px; }
W [class*="st-key-cc-tabs-"] > *, W [class*="st-key-cc-tab-"], W [class*="st-key-cc-tab-"] .stButton, W [class*="st-key-cc-tab-"] [data-testid="stElementContainer"] { width: 100% !important; min-width: 0; }
W [class*="st-key-cc-tab-"] button { width: 100%; min-height: 72px !important; padding: 8px !important; border-radius: var(--r) !important; }
W [class*="st-key-cc-tab-"] button > div, W [class*="st-key-cc-tab-"] button > span { flex-direction: column; gap: 4px; }
W [class*="st-key-cc-tab-"] button [data-testid="stIconMaterial"] { font-size: 24px; }
W [class*="st-key-cc-tab-"][class*="-on-"] button { border-color: var(--gh-fg) !important; box-shadow: inset 0 0 0 1px var(--gh-fg) !important; }
W [class*="st-key-cc-tab-"][class*="-on-"] button [data-testid="stIconMaterial"] { color: var(--gh-accent) !important; }

W .st-key-cc-matrix { gap: 0 !important; border: 1px solid var(--gh-border-strong); border-radius: var(--r); background: var(--gh-solid); padding: 4px 16px 16px; box-shadow: 0 1px 3px rgba(17,18,19,.06); }
W [class*="st-key-cc-row-"] { align-items: center; gap: 12px !important; padding: 10px 0; border-bottom: 1px solid var(--gh-border); flex-wrap: nowrap !important; }
W [class*="st-key-cc-row-"] > *:first-child { flex: 1 1 0 !important; min-width: 0; width: auto !important; }
W [class*="st-key-cc-row-"] > *:last-child { flex: none; width: auto !important; }
W .cc-part { display: grid; grid-template-columns: 64px minmax(0, 1fr); gap: 14px; align-items: center; }
W .cc-part .pic { height: 46px; display: flex; align-items: center; justify-content: center; color: var(--gh-fg); } W .cc-part .pic svg { height: 46px; width: auto; max-width: 64px; }
W .cc-part .pic small { display: none; } W .cc-part .cc-q { font-size: 30px !important; } W .cc-part .pic .cc-arrow { font-size: 30px; line-height: 1; color: var(--gh-fg); }
W .cc-part span { display: block; font-size: 13px; color: var(--gh-muted); } W .cc-part .pic .cc-q { display: inline; }
W .cc-part b { display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; font-size: 15px; font-weight: 500; letter-spacing: -.015em; line-height: 1.25; color: var(--gh-fg); }
W .cc-part em { font-style: normal; font-size: 12px; color: var(--gh-accent); }
W .cc-total { display: grid; grid-template-columns: auto minmax(0, 1fr) auto; gap: 18px; align-items: center; padding: 22px 0 0; }
W .cc-total > b { font-size: 44px; font-weight: 500; letter-spacing: -.05em; line-height: 1; color: var(--gh-fg); } W .cc-total strong { font-size: 17px; font-weight: 500; letter-spacing: -.02em; display: flex; gap: 8px; align-items: center; }
W .cc-total .cc-sym { font-size: 13px; } W .cc-none { font-size: 14px; color: var(--gh-muted); margin: 12px 0 0; }
W .sl-heat .Box { border: 0 !important; background: none !important; } W .sl-heat .Box-header { display: none; } W .sl-heat .Box-body { padding: 0 !important; }
W .sl-heat .d-views { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px; } W .sl-heat .d-views img { border-radius: 8px; } W .sl-heat .d-lab { font-size: 13px; text-transform: none; letter-spacing: 0; color: var(--gh-muted); margin: 0 0 6px; }
W .cc-el { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px; align-items: start; } W .cc-el figure { margin: 0; }
W .cc-el figure:only-child { grid-column: 1 / -1; } W .cc-el img { width: 100%; height: auto; max-height: none; display: block; border-radius: 8px; }
W .cc-el figcaption { font-size: 15px; font-weight: 500; color: var(--gh-fg); margin-top: 8px; } W .cc-el figcaption div { display: flex; flex-wrap: wrap; gap: 4px 14px; margin-top: 4px; }
W .cc-el figcaption span { display: inline-flex; align-items: center; gap: 6px; font-size: 13px; font-weight: 400; color: var(--gh-muted); } W .cc-el figcaption i { width: 12px; height: 12px; border-radius: 3px; }
W [class*="st-key-cc-knock-"] { display: grid !important; grid-template-columns: auto minmax(0, 1fr); gap: 20px !important; align-items: center; padding: 14px 16px; border: 1px solid var(--gh-border-strong); border-radius: var(--r); background: var(--gh-solid); }
W .cc-sound { display: flex; gap: 14px; align-items: center; color: var(--gh-fg); } W .cc-sound b { display: block; font-size: 20px; font-weight: 500; letter-spacing: -.025em; } W .cc-sound span { font-size: 13px; color: var(--gh-muted); }
W [class*="st-key-cct_more_"] button { color: var(--gh-muted) !important; padding: 0 !important; min-height: 0 !important; } W [class*="st-key-cct_more_"] button p { font-size: 13px !important; }

/* D285: information is plain, no box; a box with an icon can be clicked; one colour for what can be clicked or is chosen */
html:root { --go: #0a7f8e; --on-go: #fff; --sure: #8250b8; } html:root[data-sl-mode="dark"] { --go: #22d3ee; --on-go: #04161a; --sure: #c297e8; }
W .cc-miss { display: flex; flex-wrap: wrap; gap: 8px 14px; align-items: center; padding: 12px 16px; margin: 0 0 18px; border-radius: 8px; border-left: 5px solid var(--sure); background: color-mix(in srgb, var(--sure) 13%, transparent); }
W .cc-miss b { font-size: 18px; font-weight: 600; letter-spacing: -.02em; color: var(--gh-fg); display: flex; align-items: center; gap: 9px; }
W .cc-miss i, W .wo-miss i { flex: none; width: 24px; height: 24px; border-radius: 50%; background: var(--sure); color: var(--gh-page); display: inline-grid; place-items: center; font: 700 16px/1 __SANS__; }
W .cc-miss div { display: flex; flex-wrap: wrap; gap: 4px 0; } W .cc-miss span { font-size: 16px; color: var(--gh-fg); cursor: help; } W .cc-miss span + span::before { content: "·"; margin: 0 8px; color: var(--gh-muted); }
W .wo-miss { display: inline-flex; align-items: center; gap: 7px; font: 600 14px/1.3 __SANS__ !important; color: var(--gh-fg); margin-left: 4px; } W .wo-miss i { width: 20px; height: 20px; font-size: 13px !important; }
W .cc-tiles { gap: 0; } W .cc-tile { border: 0; background: none; box-shadow: none; border-radius: 0; padding: 4px 16px; } W .cc-tile + .cc-tile { border-left: 1px solid var(--gh-border-strong); } W .cc-tile:first-child { padding-left: 0; }
W .cc-tile b { font-size: 20px; } W .cc-tile span { font-size: 15px; } W .cc-gauge small { font-size: 13px; }
W .cc-signs > span { border: 0 !important; background: none; padding: 5px 14px 5px 0; font-size: 16px; } W .cc-signs > .why::before { content: "?"; font-weight: 700; margin-right: 7px; color: var(--sure); }
W .cc-signs details { font-size: 16px; } W .cc-signs summary { list-style: none; display: inline-flex; align-items: center; gap: 8px; padding: 7px 13px; border: 1px solid var(--gh-border-strong); border-radius: 8px; background: var(--gh-solid); color: var(--gh-fg); font-weight: 500; }
W .cc-signs summary::-webkit-details-marker { display: none; } W .cc-signs summary::after { content: ""; width: 9px; height: 9px; border: solid var(--go); border-width: 0 2.5px 2.5px 0; transform: translateY(-2px) rotate(45deg); } W .cc-signs details[open] summary::after { transform: translateY(2px) rotate(-135deg); }
W .cc-signs summary:hover { border-color: var(--go); } W .cc-signs details p { font-size: 17px; margin-top: 10px; }
W .cc-ask { font-size: 24px; } W .cc-ask small { font-size: 16px; font-weight: 400; letter-spacing: 0; color: var(--gh-muted); margin-left: 6px; } W .cc-hint { font-size: 16px; color: var(--gh-muted); margin: 0; }
W [class*="st-key-cc-cat-"] button { padding-right: 46px !important; } W [class*="st-key-cc-cat-"] button p { font-size: 19px !important; } W [class*="st-key-cc-cat-"] button:hover, W [class*="st-key-cc-tab-"] button:hover { border-color: var(--go) !important; }
W [class*="st-key-cc-cat-"] button::before { content: ""; position: absolute; right: 14px; top: 14px; width: 22px; height: 22px; border-radius: 50%; border: 2px solid var(--gh-muted); box-sizing: border-box; }
W [class*="st-key-cc-cat-"][class*="-on-"] button::before { border: 7px solid var(--go); } W [class*="st-key-cc-cat-"][class*="-on-"] button { border-color: var(--go) !important; box-shadow: inset 0 0 0 2px var(--go) !important; }
W [class*="st-key-cc-cat-"][class*="-app-"] button::after { font-size: 14px; bottom: 8px; }
W [class*="st-key-conf_go_"] button { min-height: 60px; border-radius: 10px !important; } W [class*="st-key-conf_go_"] button p { font-size: 20px !important; font-weight: 600 !important; } W [class*="st-key-conf_go_"] button [data-testid="stIconMaterial"] { font-size: 26px; }
W [class*="st-key-conf_go_"] button:not(:disabled) { background: var(--go) !important; border-color: var(--go) !important; } W [class*="st-key-conf_go_"] button[kind="primary"]:not(:disabled) p, W [class*="st-key-conf_go_"] button[kind="primary"]:not(:disabled) span { color: var(--on-go) !important; } W [class*="st-key-conf_go_"] button p::after { content: "" !important; }
W [class*="st-key-conf_go_"] button:disabled { opacity: 1 !important; background: none !important; border: 2px dashed var(--gh-border-strong) !important; } W [class*="st-key-conf_go_"] button[kind="primary"]:disabled p, W [class*="st-key-conf_go_"] button[kind="primary"]:disabled span { color: var(--gh-muted) !important; }
W [class*="st-key-cc-tab-"] button p { font-size: 16px !important; margin-left: 5px; } W [class*="st-key-cc-tab-"] button [data-testid="stIconMaterial"] { font-size: 28px; color: var(--go) !important; }
W [class*="st-key-cc-tab-"][class*="-on-"] button { border-color: var(--go) !important; background: color-mix(in srgb, var(--go) 14%, var(--gh-solid)) !important; box-shadow: inset 0 0 0 2px var(--go) !important; }
W .cc-part span { font-size: 15px; } W .cc-part b { font-size: 18px; } W .cc-part em { font-size: 15px; color: var(--go); } W .cc-total strong { font-size: 20px; } W .cc-none, W .cc-app { font-size: 16px; }
W .st-key-cc-matrix button[data-variant="segmented_control"] { min-width: 44px; min-height: 44px; } W .st-key-cc-matrix button[data-variant="segmented_control"] p { font-size: 18px !important; font-weight: 600; }
W .st-key-cc-matrix button[data-variant="segmented_control"]:hover { border-color: var(--go) !important; } W .st-key-cc-matrix button[data-variant="segmented_control"][aria-checked="true"] { background: var(--go) !important; border-color: var(--go) !important; } W .st-key-cc-matrix button[data-variant="segmented_control"][aria-checked="true"] * { color: var(--on-go) !important; }
W .cc-el figcaption { font-size: 18px; } W .cc-el figcaption span { font-size: 15px; } W .cc-sound b { font-size: 22px; } W .cc-sound span { font-size: 15px; } W .sl-heat .d-lab { font-size: 16px; }
W [class*="st-key-cct_more_"] button { padding: 8px 16px !important; color: var(--gh-fg) !important; } W [class*="st-key-cct_more_"] button p { font-size: 16px !important; } W [class*="st-key-cct_more_"] button [data-testid="stIconMaterial"] { color: var(--go); }
@media (max-width: 1250px) { W .cc-tiles { grid-template-columns: repeat(2, minmax(0, 1fr)); } W .cc-part { grid-template-columns: 52px minmax(0, 1fr); } }
@media (max-width: 1640px) { W [class*="st-key-cc-row-C-"] { flex-wrap: wrap !important; } W [class*="st-key-cc-row-C-"] > *:first-child { flex: 1 1 100% !important; } W [class*="st-key-cc-row-C-"] > *:last-child { margin-left: auto; } }
"""


def css() -> str:
    import re

    from app.wall_look import SANS
    return re.sub(r"(?<![\w-])W(?=[ ,{])", "html:root .stApp.stApp", CSS).replace("__SANS__", SANS)
