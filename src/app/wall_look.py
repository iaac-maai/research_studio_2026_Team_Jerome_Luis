"""D252: the expert wall's look since 12 Dec 2026, asked by Jerome: the layout, type sizes, spacing and the way to
click of two product pages he chose (a floating white bar, large tight titles with a small label above, white cards with
a thin line and a round arrow, rows that unfold), with Second Look's own name, colours and pictures. Only the look and
the clicks: no level, number or rule is touched here. The colours come from the `--gh-*` variables, so light and dark
both work. Fonts: Inter and JetBrains Mono (SIL Open Font License, in vendor/).
Spec: spec/features/class_demo.md (Look)."""

from __future__ import annotations

import base64
from functools import lru_cache
from pathlib import Path

VENDOR = Path(__file__).parent / "vendor"
SANS = '"Inter Wall", "Segoe UI", Helvetica, Arial, sans-serif'
MONO = '"JetBrains Wall", Consolas, monospace'
ARROW = ("url(\"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' "
         "stroke='black' stroke-width='1.6'%3E%3Cpath d='M5 12h14M13 6l6 6-6 6'/%3E%3C/svg%3E\")")
CHEVRON = ("url(\"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' "
           "stroke='black' stroke-width='1.6'%3E%3Cpath d='M6 9l6 6 6-6'/%3E%3C/svg%3E\")")


@lru_cache(maxsize=1)
def fonts() -> str:
    def face(name: str, file: str, weight: str) -> str:
        data = base64.b64encode((VENDOR / file).read_bytes()).decode()
        return (f'@font-face {{ font-family: "{name}"; font-weight: {weight}; font-display: swap; '
                f'src: url(data:font/woff2;base64,{data}) format("woff2"); }}\n')
    return face("Inter Wall", "inter-latin.woff2", "400 700") + face("JetBrains Wall", "jetbrainsmono-latin.woff2", "600")


# "W" at the start of a selector is the wall, written so that it wins over the older rules
_CSS = """
html:root { --sl-head: 80px; --sl-view-off: 40px; --r: 12px; }
W, W p, W li, W span:not([data-testid="stIconMaterial"]), W b, W div, W input, W textarea, W label, W small, W summary { font-family: __SANS__; }
W button p, W button span:not([data-testid="stIconMaterial"]) { font-family: __SANS__ !important; }
W { background-image: radial-gradient(60vw 46vw at 104% 4%, rgba(12,154,171,.10), transparent 70%),
    radial-gradient(46vw 40vw at -8% 62%, rgba(12,154,171,.07), transparent 70%) !important; background-attachment: fixed !important; }
W .sl-rail { display: none; }
body .sl-rail { display: none; }
/* a very large, very light green glow behind everything, drifting after the mouse (moved in theme.py) */
W { isolation: isolate; }
W .sl-glow { position: fixed; left: -600px; top: -600px; width: 1200px; height: 1200px; z-index: -1; pointer-events: none; will-change: transform;
    background: radial-gradient(circle, rgba(92,232,190,.075), rgba(92,232,190,.035) 38%, transparent 70%); }

/* the small label above a title, and the titles */
W .b-eye { font: 600 12px/1.3 __MONO__; letter-spacing: .06em; text-transform: uppercase; color: var(--gh-accent); margin: 0 0 12px; }
W .b-eye * { font-family: __MONO__; }
W .b-h1 { font-size: clamp(38px, 4.1vw, 60px); font-weight: 600; line-height: 1.04; letter-spacing: -.048em; color: var(--gh-fg); margin: 0 0 20px; text-wrap: balance; }
W .b-h2 { font-size: clamp(30px, 3vw, 44px); font-weight: 600; line-height: 1.08; letter-spacing: -.042em; color: var(--gh-fg); margin: 0; }
W .b-sub { font-size: 17px; line-height: 1.5; color: var(--gh-muted); max-width: 46ch; margin: 0 0 24px; }
W .b-sec { margin: 72px 0 24px; scroll-margin-top: 100px; }

/* the floating bar */
W [data-testid="stLayoutWrapper"]:has(> .st-key-sl-wallhead) { background: none; height: var(--sl-head); padding: 12px 12px 0;
    margin: 0 calc(-1 * clamp(16px, 3vw, 48px)); pointer-events: none; }
W [data-testid="stLayoutWrapper"]:has(> .st-key-sl-wallhead)::after { display: none; }
W .st-key-sl-wallhead { pointer-events: auto; height: 56px; justify-content: center; background: var(--gh-solid); border-radius: 10px; padding: 0 64px 0 20px;
    box-shadow: 0 1px 2px rgba(17,18,19,.10), 0 8px 24px rgba(17,18,19,.12); border: 1px solid var(--gh-border); }
W [data-testid="stLayoutWrapper"]:has(> .st-key-sl-headrow) { height: 54px; }
W .st-key-sl-headrow { align-items: center; height: 54px; }
W .st-key-sl-headrow > * { align-self: center; }
W .st-key-sl-headrow .gh-header { padding: 0; align-items: center; }
W .st-key-sl-headrow .gh-header .logo { font-size: clamp(30px, 3vw, 40px); line-height: 1; letter-spacing: -.03em; white-space: nowrap; }
/* the mouse on the name: the two frames join into one, in the letters' colour, then part again and turn blue while the
   crack grows in the second. The colour goes through --oo, as theme.py sets the stroke with !important */
@property --oo { syntax: '<color>'; inherits: false; initial-value: #22d3ee; }
W .st-key-sl-headrow .logo .oo-frame { --oo: var(--gh-accent); stroke: var(--oo) !important; }
W .st-key-sl-headrow .logo .oo-a { --join: 27.63px; }  /* half the way between the two frames, in the frame's own units */
W .st-key-sl-headrow .logo .oo-b { --join: -27.63px; }
W .st-key-sl-headrow .logo:hover .oo-frame { animation: sl-frame 2.8s ease-in-out; }
@keyframes sl-frame { 0% { transform: none; } 22%, 36% { transform: translateX(var(--join)); --oo: var(--gh-fg); } 70% { transform: none; } 85% { --oo: var(--gh-accent); } }
W .st-key-sl-headrow .logo .oo-crack { stroke: var(--gh-fg) !important; stroke-width: 5; stroke-dasharray: 60; }  /* always there; under the mouse it grows again */
W .st-key-sl-headrow .logo:hover .oo-crack { animation: sl-crack 2.8s ease-in-out; }
@keyframes sl-crack { 0% { stroke-dashoffset: 0; opacity: 1; } 10%, 58% { stroke-dashoffset: 60; opacity: 0; } 59% { stroke-dashoffset: 58; opacity: 1; } 100% { stroke-dashoffset: 0; opacity: 1; } }
W [data-testid="stLayoutWrapper"]:has(> .st-key-sl-views) { position: static !important; transform: none; padding: 0; }
W .st-key-sl-headrow [data-testid="stVerticalBlock"]:has(.st-key-sl-views) { gap: 0; }
W .st-key-sl-views { gap: 28px; align-items: center; }
W .st-key-sl-views .stButton button { border: 0 !important; border-radius: 0 !important; background: none !important; padding: 0 !important; min-height: 30px; height: 30px; color: var(--gh-muted) !important; }
W .st-key-sl-views .stButton button p { color: var(--gh-muted); }
W .st-key-sl-views [data-testid="stElementContainer"]:has(style) { display: none; }
W .st-key-sl-views .stButton button p { font-size: 14px !important; font-weight: 500; letter-spacing: 0; text-transform: none; }
W .st-key-sl-views .stButton button:hover, W .st-key-sl-views .stButton button:hover * { color: var(--gh-accent) !important; }
W .gh-right { font-size: 13px; letter-spacing: 0; }
W [data-testid="stHeader"] { z-index: 60; top: 12px; right: 18px; left: auto; width: auto; height: 56px; min-height: 0; }

/* opening: words left, the globe right */
W .st-key-b-hero { padding: 20px 0 0; }
W .st-key-b-hero [data-testid="stHorizontalBlock"] { align-items: center; gap: 32px; }
W .map-countries { margin: 28px 0 0; gap: 6px; font-size: 13px; }
W .map-countries b { width: 100%; font-weight: 500; color: var(--gh-muted); }
W .map-countries span { border-radius: 4px; padding: 5px 10px; background: var(--gh-solid); border: 1px solid var(--gh-border-strong); }

/* buttons: small corners, black or white, a double arrow after the words */
W .stButton button, W .stDownloadButton button { border-radius: 4px !important; text-transform: none; letter-spacing: 0; min-height: 40px; padding: 4px 18px;
    border: 1px solid var(--gh-border-strong) !important; background: var(--gh-solid) !important; box-shadow: none !important; transition: background .15s, border-color .15s; }
W .stButton button p { font-size: 14px; font-weight: 500; }
W .stButton button:hover { border-color: var(--gh-fg) !important; }
W .stButton button:focus-visible { outline: 2px solid var(--gh-accent) !important; outline-offset: 2px; }
W .stButton button[kind="primary"] { background: var(--gh-fg) !important; border-color: var(--gh-fg) !important; }
W .stButton button[kind="primary"] p, W .stButton button[kind="primary"] span { color: var(--gh-page) !important; }
W .stButton button[kind="primary"]:hover { opacity: .86; }
W .st-key-b-first button p::after, W [class*="st-key-conf_go_"] button p::after { content: "\\00a0\\00a0\\00bb"; color: #35c9d8; }

/* the numbers under the opening */
W .kpi { display: grid; grid-template-columns: repeat(6, 1fr); gap: 0; margin: 40px 0 0; border-top: 1px solid var(--gh-border-strong); }
W .kpi-cell { flex-direction: column; gap: 2px; padding: 18px 16px 4px 0; align-items: flex-start; }
W .kpi-cell b { font-size: 34px; font-weight: 500; letter-spacing: -.04em; line-height: 1.1; color: var(--gh-fg); }
W .kpi-cell > span { font-size: 14px; color: var(--gh-muted); }
W .kpi-pop { border-radius: 8px; background: var(--gh-solid); }

/* the four categories: cards with a round arrow */
W .st-key-gh-tabs { display: grid !important; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 16px; border: 0; margin: 0 0 40px; }
W .st-key-gh-tabs > * { width: auto !important; min-width: 0; }
W [class*="st-key-gh-tab-"] { min-width: 0; width: 100% !important; }
W [class*="st-key-gh-tab-"] .stButton, W [class*="st-key-gh-tab-"] [data-testid="stElementContainer"] { width: 100% !important; }
W .st-key-gh-tabs .stButton button, W .st-key-gh-tabs .stButton button[kind="primary"] { position: relative; width: 100%; min-height: 148px; padding: 20px !important; margin: 0;
    align-items: stretch; justify-content: flex-start; text-align: left; background: var(--gh-solid) !important; border: 1px solid var(--gh-border-strong) !important; border-radius: var(--r) !important;
    box-shadow: 0 1px 3px rgba(17,18,19,.06) !important; opacity: 1; }
W .st-key-gh-tabs .stButton button > div, W .st-key-gh-tabs .stButton button [data-testid="stMarkdownContainer"] { width: 100%; height: 100%; justify-content: flex-start; text-align: left; }
W .st-key-gh-tabs .stButton button:hover, W .st-key-gh-tabs .stButton button[kind="primary"] { border-color: var(--gh-fg) !important; box-shadow: 0 6px 20px rgba(17,18,19,.10) !important; }
W .st-key-gh-tabs .stButton button[kind="primary"] { box-shadow: inset 0 0 0 1px var(--gh-fg) !important; }
W .st-key-gh-tabs .stButton button p, W .st-key-gh-tabs .stButton button:hover p { font-size: 18px !important; font-weight: 500 !important; letter-spacing: -.02em; color: var(--gh-fg) !important; }
W .st-key-gh-tabs .stButton button p::before { font-size: 14px; margin-right: 8px; }
W .st-key-gh-tabs .stButton button code, W .st-key-gh-tabs .stButton button:hover code { position: absolute; left: 20px; bottom: 16px; margin: 0; padding: 0; border: 0; background: none !important;
    font: 500 44px/1 __SANS__ !important; letter-spacing: -.05em; color: var(--gh-fg) !important; min-width: 0 !important; }

/* the round arrow, the same on every card that opens something */
W .b-go, W .st-key-gh-tabs .stButton button::after { content: ""; flex: none; width: 32px; height: 32px; border-radius: 50%; border: 1px solid var(--gh-muted); display: block; position: relative; box-sizing: border-box; }
W .st-key-gh-tabs .stButton button::after { position: absolute; right: 18px; top: 16px; background: linear-gradient(var(--gh-muted), var(--gh-muted)) center/0 0 no-repeat; }
W .b-go::before { content: ""; position: absolute; inset: 7px; background: var(--gh-muted); -webkit-mask: __ARROW__ center/contain no-repeat; mask: __ARROW__ center/contain no-repeat; transition: transform .2s; }
W .st-key-gh-tabs .stButton button > div::after { content: ""; position: absolute; right: 26px; top: 24px; width: 16px; height: 16px; background: var(--gh-muted);
    -webkit-mask: __ARROW__ center/contain no-repeat; mask: __ARROW__ center/contain no-repeat; transition: transform .2s; }
W .st-key-gh-tabs .stButton button[kind="primary"] > div::after { transform: rotate(90deg); background: var(--gh-accent); }
W .st-key-gh-tabs .stButton button[kind="primary"]::after, W .st-key-gh-tabs .stButton button:hover::after { border-color: var(--gh-accent); }
W .st-key-gh-tabs .stButton button:hover > div::after { background: var(--gh-accent); }
W [class*="st-key-card-"]:hover .b-go { border-color: var(--gh-accent); }
W [class*="st-key-card-"]:hover .b-go::before { background: var(--gh-accent); transform: rotate(-45deg); }

/* inside a category: the priorities as small boxes, then the cases */
W .gh-blank, W .wall-empty { border: 0 !important; background: none !important; box-shadow: none !important; padding: 8px 0 40px; text-align: left; font-size: 16px; }
W .st-key-wo-picks { display: flex !important; flex-wrap: wrap; gap: 8px !important; margin: 0 0 8px; }
W .st-key-wo-picks > * { flex: none; width: auto !important; }
W .wo-stat { display: flex; align-items: baseline; gap: 8px; padding: 8px 14px; border-radius: 4px; border: 1px solid var(--gh-border-strong); background: var(--gh-solid); }
W .wo-stat::before, W .wo-stat small { display: none; }
W .wo-stat b { font-size: 14px; font-weight: 600; color: var(--gh-fg); order: 2; } W .wo-stat span { font-size: 14px; font-weight: 500; margin: 0; }
W .wo-stat.on { border-color: var(--gh-fg); box-shadow: inset 0 0 0 1px var(--gh-fg); }
W .st-key-wo-picks [class*="st-key-card-pick-"]:hover .wo-stat { transform: none; border-color: var(--gh-fg); }
W .wo-head { font-size: 24px; font-weight: 500; letter-spacing: -.03em; text-transform: none; color: var(--gh-fg); margin: 36px 0 16px; align-items: baseline; gap: 10px; }
W .wo-head::before { width: 10px; height: 10px; box-shadow: none; align-self: center; }
W .wo-head span { font-size: 15px; letter-spacing: 0; }

W .wo-row { display: grid; grid-template-columns: 236px minmax(0, 1fr) 32px; gap: 24px; align-items: stretch; padding: 16px; margin: 0 0 12px; border-radius: var(--r) !important;
    border: 1px solid var(--gh-border-strong); background: var(--gh-solid); box-shadow: 0 1px 3px rgba(17,18,19,.06); transition: border-color .15s, box-shadow .15s; }
W [class*="st-key-card-"]:hover .wo-row { transform: none; border-color: var(--gh-fg); box-shadow: 0 6px 20px rgba(17,18,19,.10); }
W .wo-row img { width: 100%; height: 100%; min-height: 156px; max-height: 190px; border-radius: 8px; object-fit: cover; }
W .wo-id, W .wo-id * { font: 600 12px/1.4 __MONO__; } W .wo-id { color: var(--gh-muted); flex-wrap: wrap; }
W .wo-title { font-size: 24px; font-weight: 500; letter-spacing: -.035em; line-height: 1.2; margin: 6px 0 4px; }
W .wo-why { font-size: 15px; line-height: 1.5; color: var(--gh-muted); margin: 0; max-width: 84ch; }
W .wo-facts { display: flex; flex-wrap: wrap; gap: 6px 32px; margin: 14px 0 0; padding: 12px 0 0; border-top: 1px solid var(--gh-border); }
W .wo-facts div { font-size: 14px; color: var(--gh-fg); font-weight: 500; } W .wo-facts small { display: block; font-size: 12px; font-weight: 400; color: var(--gh-muted); }
W .wo-facts .late { color: var(--gh-danger); } W .wo-steel { color: var(--gh-danger); font-weight: 600; }
W .mx { border-radius: var(--r); background: var(--gh-solid); }
/* D285: as wide as the case, below it (above it near the screen's end), with text to read on a shared screen */
W [class*="st-key-card-"]:has(.wo-row) [data-testid="stElementContainer"]:has(.mx-pop) { left: 0 !important; right: 0 !important; width: 100% !important; bottom: calc(100% + 6px) !important; top: auto !important; }
W [class*="st-key-card-"][data-mx-down="1"]:has(.wo-row) [data-testid="stElementContainer"]:has(.mx-pop) { bottom: auto !important; top: calc(100% - 6px - var(--mx-cut, 0px)) !important; }
W [class*="st-key-card-"]:has(.wo-row) .mx-pop, W [class*="st-key-card-"]:has(.wo-row) .mx-pop .mx { display: none; width: 100%; max-width: none; box-sizing: border-box; }
W [class*="st-key-card-"]:has(.wo-row):hover .mx-pop { display: block; } W [class*="st-key-card-"]:has(.wo-row):hover .mx-pop .mx { display: flex; padding: 16px 24px; gap: 12px; border: 2px solid var(--gh-fg); }
W .wo-row ~ *, W .mx-pop { font-size: 16px; }
W [class*="st-key-card-"]:has(.wo-row) .mx-body { display: grid; grid-template-columns: minmax(0, 5fr) minmax(0, 6fr); gap: 36px; } W [class*="st-key-card-"]:has(.wo-row) .mx-proof { grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px; }
W [class*="st-key-card-"]:has(.wo-row) .mx-cols { justify-content: space-between; }
W .mx-pop .mx-gates { justify-content: space-between; } W .mx-pop .mx-gates u { flex: 1; margin-bottom: 26px; } W .mx-pop .mx-gates span { font-size: 16px; gap: 6px; } W .mx-pop .mx-gates span i { width: 18px; height: 18px; }
W .mx-pop .mx-col > b { font-size: 24px; } W .mx-pop .mx-col > small { font-size: 16px; max-width: 150px; } W .mx-pop .mx-cells i { width: 46px; height: 21px; font-size: 15px; } W .mx-pop .mx-op { font-size: 22px; padding-bottom: 56px; } W .mx-pop .mx-sum { font-size: 44px; padding-bottom: 34px; }
W .mx-pop .mx-bar { padding-top: 28px; } W .mx-pop .mx-bar i { height: 16px; } W .mx-pop .mx-bar em { font-size: 16px; } W .mx-pop .mx-out b { font-size: 24px; } W .mx-pop .mx-out small, W .mx-pop .mx-out .rule { font-size: 16px; }
W .mx-pop .mx-card { padding: 9px 14px; gap: 4px; } W .mx-pop .mx-card .mx-h { font-size: 16px; } W .mx-pop .mx-card .mx-h b { font-size: 18px; } W .mx-pop .mx-card .mx-h .mx-pts { font-size: 17px; } W .mx-pop .mx-card .what { font-size: 19px; } W .mx-pop .mx-chips span { font-size: 15px; white-space: normal; border: 0; padding: 0 10px 0 0; background: none; }
W .mx-pop .mx-gauge { height: 34px; } W .mx-pop .mx-gauge .zones { height: 12px; } W .mx-pop .mx-gauge .tick { height: 18px; width: 4px; } W .mx-pop .mx-gauge .edge { font-size: 14px; top: 15px; } W .mx-pop .mx-meter { font-size: 15px; }
W .wo-facts div { font-size: 16px; } W .wo-facts small { font-size: 14px; } W .wo-why { font-size: 17px; } W .wo-id, W .wo-id * { font-size: 13px; }
W [class*="st-key-card-"]:has(.wall-photo) [data-testid="stElementContainer"]:has(.mx-pop) { top: 92px; width: max-content !important; overflow: visible !important; }
W .st-key-gh-cards > *:last-child [data-testid="stElementContainer"]:has(.mx-pop) { left: auto; right: 0; }

/* cards side by side, three at a time, with arrows */
W .st-key-gh-view { align-items: center; margin: 0 0 20px; }
W .st-key-gh-cards { grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 16px !important; }
W .wall-photo { padding: 20px; border-radius: var(--r) !important; border: 1px solid var(--gh-border-strong) !important; box-shadow: 0 1px 3px rgba(17,18,19,.06) !important; background: var(--gh-solid) !important; }
W [class*="st-key-card-"]:hover .wall-photo { transform: none; border-color: var(--gh-fg) !important; box-shadow: 0 6px 20px rgba(17,18,19,.10) !important; }
W .wall-photo .top { display: flex; justify-content: space-between; gap: 12px; min-height: 64px; padding: 0 0 14px; border-bottom: 1px solid var(--gh-border); }
W .wall-photo .name { font-size: 21px; font-weight: 500; letter-spacing: -.035em; line-height: 1.2; }
W .wall-photo .say { font-size: 14px; line-height: 1.5; color: var(--gh-muted); margin: 14px 0; height: 63px; overflow: hidden; display: -webkit-box; -webkit-line-clamp: 3; -webkit-box-orient: vertical; }
W .wall-photo .pic { border-radius: 8px; overflow: hidden; background: var(--gh-subtle); }
W .wall-photo .pic::after { display: none; }
W .wall-photo .pic > img:first-child { aspect-ratio: 4 / 3; object-fit: cover; }
W .wall-photo .meta { border: 0; padding: 12px 0 0; font-size: 13px; }
W .b-dots { display: flex; gap: 8px; align-items: center; font-size: 14px; color: var(--gh-muted); font-variant-numeric: tabular-nums; }
W .st-key-b-prev button, W .st-key-b-next button { width: 40px; min-height: 40px; height: 40px; padding: 0; border-radius: 50% !important; }
W .st-key-b-next button { background: var(--gh-fg) !important; } W .st-key-b-next button * { color: var(--gh-page) !important; }
W .st-key-b-prev button:disabled, W .st-key-b-next button:disabled { opacity: .35; }

/* one open case: the photo left, the answer and the choices right, the rest unfolds */
W .st-key-sl-overlay { background: var(--gh-page) !important; inset: 0; z-index: 999990; }
W .st-key-sl-window { background: none !important; border: 0 !important; border-radius: 0 !important; box-shadow: none; }
W .st-key-sl-close { margin: 0 0 -44px; }
W .st-key-sl-close button { width: 40px; min-height: 40px; height: 40px; border-radius: 50% !important; padding: 0; }
@media (min-width: 801px) {
  W .st-key-sl-overlay { padding: 0 !important; }
  W .st-key-sl-stage { height: 100vh; gap: 0 !important; width: 100%; }
  W .st-key-sl-stage > [data-testid="stElementContainer"] { flex: 0 0 56%; height: 100vh; padding: 20px 0 20px 20px; box-sizing: border-box; }
  W .st-key-sl-stage > [data-testid="stElementContainer"] > div, W .st-key-sl-stage > [data-testid="stElementContainer"] iframe,
  W .st-key-sl-stage .sl-crack { height: calc(100vh - 40px) !important; border-radius: var(--r) !important; overflow: hidden; }
  W .st-key-sl-window { flex: 1 1 44%; height: 100vh; max-height: 100vh; padding: 28px clamp(24px, 3.4vw, 56px) 64px; }
}
W .st-key-sl-casehead { position: static; }
W .st-key-sl-window [data-testid="stLayoutWrapper"]:has(> .st-key-sl-casehead) { position: static; padding-top: 0; background: none; }
W .d-title { font-size: clamp(30px, 2.9vw, 42px) !important; font-weight: 600; letter-spacing: -.045em; line-height: 1.06; margin: 0 48px 14px 0 !important; }
W .d-meta { border: 0; margin: 0; padding: 0; gap: 12px; } W .d-meta p { font-size: 16px; line-height: 1.5; width: 100%; }
W .State { border-radius: 4px !important; font-size: 14px; font-weight: 600; } W .Label { border-radius: 4px !important; }
W .b-facts { margin: 8px 0 4px; } W .b-facts div { display: flex; justify-content: space-between; gap: 20px; padding: 12px 0; border-top: 1px solid var(--gh-border); font-size: 15px; color: var(--gh-muted); }
W .b-facts div:last-child { border-bottom: 1px solid var(--gh-border); } W .b-facts b { font-weight: 600; color: var(--gh-fg); text-align: right; }
W .gh-h, W .gh-h * { font: 600 12px/1.3 __MONO__; } W .gh-h { letter-spacing: .06em; text-transform: uppercase; }
W [class*="st-key-sl-confirm-"] { margin-top: 12px; }
W [class*="st-key-sl-confirm-"] .b-eye { margin: 0; }
W button[data-variant="segmented_control"][aria-checked="true"] { background: var(--gh-fg) !important; border-color: var(--gh-fg) !important; }
W button[data-variant="segmented_control"][aria-checked="true"] * { color: var(--gh-page) !important; }
W .sl-confirmed { border-radius: 8px; background: var(--gh-solid); }
W .Box, W .d-box { border-radius: 8px !important; box-shadow: none !important; }
W details.more { border: 0; border-top: 1px solid var(--gh-border) !important; border-radius: 0 !important; background: none !important; }
W [data-testid="stExpander"] details { border: 0; border-radius: 0 !important; background: none; }
W [class*="st-key-conf-more-"] [data-testid="stExpander"] summary { padding: 10px 0; }

/* the rows that unfold */
W .st-key-b-acc { gap: 0 !important; margin-top: 20px; border-top: 1px solid var(--gh-border-strong); }
W [class*="st-key-acc-btn-"] { width: 100% !important; } W [class*="st-key-acc-btn-"] .stButton { width: 100% !important; }
W [class*="st-key-acc-btn-"] button { position: relative; width: 100%; min-height: 60px; padding: 0 40px 0 0; justify-content: flex-start; text-align: left; border: 0 !important; background: none !important; border-radius: 0 !important; }
W [class*="st-key-acc-btn-"] button > div { justify-content: flex-start; }
W [class*="st-key-acc-btn-"] button p { font-size: 18px; font-weight: 500; letter-spacing: -.02em; }
W [class*="st-key-acc-btn-"] button:hover p { color: var(--gh-accent) !important; }
W [class*="st-key-acc-btn-"] button::after { content: ""; position: absolute; right: 8px; top: 20px; width: 20px; height: 20px; background: var(--gh-fg); -webkit-mask: __CHEVRON__ center/contain no-repeat; mask: __CHEVRON__ center/contain no-repeat; transition: transform .2s; }
W [class*="st-key-acc-btn-"][class*="-on-"] button::after { transform: rotate(180deg); }
W [class*="st-key-acc-row-"] { border-bottom: 1px solid var(--gh-border); gap: 0 !important; }
W [class*="st-key-acc-body-"] { padding: 4px 0 28px; }
W .gh-footer { margin-top: 96px; font-family: __SANS__; }

@media (max-width: 1100px) { W .st-key-gh-tabs { grid-template-columns: repeat(2, minmax(0, 1fr)); } W .kpi { grid-template-columns: repeat(3, 1fr); } W .st-key-gh-cards { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
@media (max-width: 700px) { W .st-key-gh-tabs, W .st-key-gh-cards { grid-template-columns: 1fr; } W .kpi { grid-template-columns: repeat(2, 1fr); } W .wo-row { grid-template-columns: 1fr; } W .b-go { display: none; } W .gh-right { display: none; } }
@media (prefers-reduced-motion: reduce) { W * { transition: none !important; } W .st-key-sl-headrow .logo * { animation: none !important; } }
"""


# Luis, 14 Dec 2026: the resident's pages in the same look as the expert wall: white cards with a thin line, the small
# mono label above a tight title, 4px chips and buttons with a black primary, rows that unfold. Only the look.
_RESIDENT = """
W, W p, W li, W span:not([data-testid="stIconMaterial"]), W b, W label, W small, W summary, W button p { font-family: __SANS__; }
W .st-key-ph-intro, W .st-key-ph-photo, W .st-key-ph-options, W .st-key-ph-result, W [class*="st-key-ask_"], W [class*="st-key-ph-step2"], W .st-key-ph-end {
    background: var(--gh-solid) !important; border: 1px solid var(--gh-border-strong) !important; border-radius: 12px !important; padding: 24px 22px 16px !important;
    box-shadow: 0 1px 3px rgba(17,18,19,.06) !important; backdrop-filter: none !important; -webkit-backdrop-filter: none !important; }
W .m-head { font: 600 12px/1.3 __MONO__; letter-spacing: .06em; text-transform: uppercase; color: var(--gh-accent); margin: 0 0 12px; padding: 0; border: 0; }
W .lead { font-size: clamp(26px, 6vw, 34px); font-weight: 600; line-height: 1.08; letter-spacing: -.042em; }
W .lead-sub, W .lead-s { font-size: 16px; line-height: 1.5; } W .lead-sub { color: var(--gh-muted); }
W .note { font-size: 13px; line-height: 1.45; color: var(--gh-muted); }
W .tips > span, W .door { border-radius: 8px !important; border: 1px solid var(--gh-border-strong) !important; box-shadow: none !important; background: var(--gh-solid); }
W .door-main { background: var(--gh-fg) !important; border-color: var(--gh-fg) !important; } W .door-main b, W .door-main span { color: var(--gh-page) !important; }
W .door b { font-weight: 600; letter-spacing: -.02em; }
W .step-n { background: var(--gh-fg); color: var(--gh-page) !important; font: 600 11px/1 __MONO__; }

/* the steps: thin boxes, the one done in black */
W .ph-steps { gap: 4px; } W .ph-steps li { border-radius: 4px; border: 1px solid var(--gh-border-strong); background: var(--gh-solid); font-size: 13px; font-weight: 500; }
W .ph-steps li b { font: 600 11px/1 __MONO__; border-width: 1px; }
W .ph-steps li.ok b { background: var(--gh-fg); border-color: var(--gh-fg); color: var(--gh-page); }
W .ph-steps li.now { border-color: var(--gh-fg); font-weight: 600; }

/* the answer: flat inside its white card, the level as the small label above a tight title */
W .verdict { margin: 0 0 8px; padding: 0; border: 0; border-radius: 0; background: none; box-shadow: none; }
W .verdict-top { gap: 8px; margin-bottom: 12px; }
W .verdict-sign { width: 22px; height: 22px; border-radius: 4px; font-size: 12px; }
W .verdict-level { font: 600 12px/1.3 __MONO__; letter-spacing: .06em; }
W .verdict-element { font-size: 15px !important; font-weight: 500; letter-spacing: 0; color: var(--gh-muted) !important; margin: 0 0 4px !important; }
W .verdict-head { font-size: clamp(30px, 7vw, 40px); font-weight: 600; line-height: 1.06; letter-spacing: -.045em; margin: 0 0 10px !important; }
W .verdict-line { font-size: 16px !important; line-height: 1.5 !important; color: var(--gh-muted) !important; margin: 0 0 20px !important; }
W .verdict-chip { border-radius: 4px; font-size: 14px !important; font-weight: 500; background: var(--gh-solid); border: 1px solid var(--gh-border-strong); }
W .verdict-confirm { font-size: 15px !important; font-weight: 600; margin: 0 0 12px !important; }
W .verdict-do { border-radius: 8px; padding: 16px; border: 1px solid var(--gh-border-strong); background: var(--gh-solid); }
W .verdict-do span { font: 600 12px/1.3 __MONO__; letter-spacing: .06em; margin-bottom: 6px; }
W .verdict-do p { font-size: 18px !important; font-weight: 500; letter-spacing: -.02em; }
W .verdict-more { margin-top: 16px; border-top: 1px solid var(--gh-border); border-bottom: 1px solid var(--gh-border); }
W .verdict-more summary { position: relative; list-style: none; padding: 16px 32px 16px 0; font-size: 17px; font-weight: 500; letter-spacing: -.02em; color: var(--gh-fg); }
W .verdict-more summary::-webkit-details-marker { display: none; }
W .verdict-more summary::after { content: ""; position: absolute; right: 4px; top: 17px; width: 20px; height: 20px; background: var(--gh-fg);
    -webkit-mask: __CHEVRON__ center/contain no-repeat; mask: __CHEVRON__ center/contain no-repeat; transition: transform .2s; }
W .verdict-more[open] summary::after { transform: rotate(180deg); }
W .verdict-more summary:hover { color: var(--gh-accent); } W .verdict-more > :not(summary) { margin-bottom: 12px; }
W .verdict-why { font-size: 15px !important; line-height: 1.5 !important; }

/* the pictures: the scale, the width, the two risks, the three tiles */
W .vscale { gap: 4px; margin: 0 0 16px; } W .vs-c, W .vs-q { border-radius: 4px; } W .vs-c.on { box-shadow: none; }
W .vs-c b { font: 600 15px/1.2 __MONO__; } W .vs-c i { font-weight: 500; }
W .vg-lab, W .verdict-risk span, W .ph-tile span { font: 600 11px/1.3 __MONO__ !important; letter-spacing: .06em; }
W .vg-bar { height: 6px; border-radius: 2px; } W .vg-bar b { border-width: 2px; box-shadow: 0 1px 3px rgba(17,18,19,.25); }
W .vg-val { font-weight: 600; letter-spacing: -.02em; }
W .verdict-risks { gap: 8px; margin: 0 0 16px; }
W .verdict-risk { border-radius: 8px; padding: 12px 14px; border: 1px solid var(--gh-border-strong); }
W .verdict-risk b { font-size: 18px; font-weight: 600; letter-spacing: -.02em; } W .vr-bars i { border-radius: 2px; height: 6px; }
W .ph-tiles { gap: 8px; } W .ph-tile { border-radius: 8px; border: 1px solid var(--gh-border-strong); padding: 14px 8px; }
W .ph-tile b { font-weight: 600; letter-spacing: -.01em; }
W .ph-ask { display: block; padding: 0; cursor: pointer; transition: border-color .15s; } W .ph-ask:hover { border-color: var(--gh-fg); }
W .ph-ask > summary { position: relative; list-style: none; display: flex; flex-direction: column; align-items: center; gap: 6px; padding: 14px 8px; }
W .ph-ask > summary::-webkit-details-marker { display: none; }
W .ph-ask > summary::after { content: ""; position: absolute; right: 10px; top: 12px; width: 16px; height: 16px; background: var(--gh-muted);
    -webkit-mask: __CHEVRON__ center/contain no-repeat; mask: __CHEVRON__ center/contain no-repeat; transition: transform .2s; }
W .ph-ask[open] { grid-column: 1 / -1; } W .ph-ask[open] > summary::after { transform: rotate(180deg); background: var(--gh-fg); }
W .ph-why { padding: 2px 18px 16px; text-align: left; border-top: 1px solid var(--gh-border); }
W .ph-why p { margin: 12px 0 0 !important; font-size: 15px !important; line-height: 1.45 !important; color: var(--gh-fg) !important; }
W .ph-why i { display: block; margin: 0 0 2px; font: 600 11px/1.3 __MONO__; font-style: normal; letter-spacing: .06em; text-transform: uppercase; color: var(--gh-accent); }

/* buttons, the photo button, the rows that unfold */
W .stButton button, W .stDownloadButton button { border-radius: 4px !important; border: 1px solid var(--gh-border-strong) !important; background: var(--gh-solid) !important;
    box-shadow: none !important; min-height: 44px; transition: background .15s, border-color .15s; }
W .stButton button p, W .stDownloadButton button p { font-size: 15px !important; font-weight: 500 !important; color: var(--gh-fg) !important; }
W .stButton button:hover, W .stDownloadButton button:hover { border-color: var(--gh-fg) !important; }
W .stButton button[kind="primary"], W [data-testid="stBaseButton-primary"] { background: var(--gh-fg) !important; border-color: var(--gh-fg) !important; box-shadow: none !important; filter: none !important; }
W .stButton button[kind="primary"] p, W [data-testid="stBaseButton-primary"] p { color: var(--gh-page) !important; font-weight: 500 !important; }
W .stButton button[kind="primary"]:hover { opacity: .86; }
W [data-testid="stFileUploaderDropzone"] { border-radius: 8px !important; border: 1px dashed var(--gh-border-strong) !important; background: var(--gh-solid) !important; box-shadow: none !important; }
W [data-testid="stFileUploaderDropzone"]:hover { border-color: var(--gh-fg) !important; }
W [data-testid="stFileUploader"] > label { font-size: 16px !important; font-weight: 600; }
W [data-testid="stExpander"] details { border: 0 !important; border-top: 1px solid var(--gh-border) !important; border-radius: 0 !important; background: none !important; box-shadow: none !important; }
W [data-testid="stExpander"] summary { padding: 14px 0; } W [data-testid="stExpander"] summary p { font-size: 17px; font-weight: 500; letter-spacing: -.02em; }
W [data-testid="stTextInputRootElement"], W [data-baseweb="input"] { border-radius: 4px !important; }
W [data-testid="stCheckbox"] label > div:first-of-type { border-radius: 4px !important; border-width: 1px !important; }
W [data-testid="stImage"] img { border-radius: 8px; }
W .sl-alert { border-radius: 8px; box-shadow: none; }

/* the end: where the case is (three dots on a line), the expert's answer, what to do now, save, share, done */
W .end-steps { list-style: none; display: grid; grid-template-columns: repeat(3, 1fr); margin: 4px 0 18px; padding: 0; position: relative; }
W .end-steps::before { content: ""; position: absolute; left: 16.6%; right: 16.6%; top: 7px; height: 2px; background: var(--gh-border-strong); }
W .end-steps li { position: relative; display: flex; flex-direction: column; align-items: center; gap: 8px; margin: 0; text-align: center; }
W .end-steps li b { width: 16px; height: 16px; border-radius: 50%; border: 2px solid var(--gh-border-strong); background: var(--gh-solid); box-sizing: border-box; }
W .end-steps li span { font: 600 11px/1.3 __MONO__; letter-spacing: .06em; text-transform: uppercase; color: var(--gh-muted); }
W .end-steps li.ok b { background: var(--gh-fg); border-color: var(--gh-fg); } W .end-steps li.ok span { color: var(--gh-fg); }
W .end-steps li.now b { border-color: var(--gh-accent); box-shadow: 0 0 0 4px color-mix(in srgb, var(--gh-accent) 22%, transparent); animation: end-pulse 1.6s ease-in-out infinite; }
W .end-steps li.now span { color: var(--gh-accent); }
@keyframes end-pulse { 50% { box-shadow: 0 0 0 7px color-mix(in srgb, var(--gh-accent) 10%, transparent); } }
W .end-head { font-size: 22px !important; font-weight: 600; letter-spacing: -.03em; line-height: 1.2 !important; margin: 0 0 6px !important; color: var(--gh-fg) !important; }
W .end-line { font-size: 16px !important; line-height: 1.5 !important; color: var(--gh-muted) !important; margin: 0 0 12px !important; }
W .end-seen .end-head { color: var(--gh-fg) !important; } W .end-asked .end-head { color: var(--gh-attention) !important; }
W .end-asks { list-style: none; margin: 0 0 16px; padding: 0; } W .end-asks li { position: relative; padding: 12px 14px 12px 40px; margin: 0 0 6px; border-radius: 8px;
    border: 1px solid var(--gh-attention); font-size: 16px; line-height: 1.45; color: var(--gh-fg); }
W .end-asks li::before { content: "→"; position: absolute; left: 14px; top: 11px; font-weight: 600; color: var(--gh-attention); }
W .end-asks li.ok { border-color: var(--gh-border-strong); color: var(--gh-muted); } W .end-asks li.ok::before { content: "✓"; color: var(--gh-fg); }
W .end-todo { margin: 0 0 18px; padding: 0; list-style: none; counter-reset: todo; border-top: 1px solid var(--gh-border); }
W .end-todo li { counter-increment: todo; position: relative; padding: 12px 0 12px 40px; margin: 0; border-bottom: 1px solid var(--gh-border); font-size: 16px; line-height: 1.45; color: var(--gh-fg); }
W .end-todo li::before { content: counter(todo); position: absolute; left: 0; top: 12px; width: 24px; height: 24px; border-radius: 4px; background: var(--gh-fg); color: var(--gh-page);
    font: 600 12px/24px __MONO__; text-align: center; }
W .end-done { margin: 0 0 14px !important; padding: 12px 14px; border-radius: 8px; background: var(--gh-fg); color: var(--gh-page) !important; font-size: 16px !important; font-weight: 500; }
W .sl-share { width: 100%; min-height: 44px; margin: 4px 0 8px; border-radius: 4px; border: 1px solid var(--gh-border-strong); background: var(--gh-solid); color: var(--gh-fg);
    font: 500 15px/1 __SANS__; cursor: pointer; } W .sl-share:hover { border-color: var(--gh-fg); }
W .sl-wait { border-radius: 12px; }
/* Luis, 15 Dec 2026: the name at the top moves as on the expert's wall (sl-frame, sl-crack above): the two frames join,
   part and the crack grows again. Once when the page opens, then under the mouse or a tap (a phone has no mouse) */
@property --oo { syntax: '<color>'; inherits: false; initial-value: #22d3ee; }
@keyframes sl-frame { 0% { transform: none; } 22%, 36% { transform: translateX(var(--join)); --oo: var(--gh-fg); } 70% { transform: none; } 85% { --oo: var(--gh-accent); } }
@keyframes sl-crack { 0% { stroke-dashoffset: 0; opacity: 1; } 10%, 58% { stroke-dashoffset: 60; opacity: 0; } 59% { stroke-dashoffset: 58; opacity: 1; } 100% { stroke-dashoffset: 0; opacity: 1; } }
W .gh-header .logo .oo-frame { --oo: var(--gh-accent); stroke: var(--oo) !important; }
W .gh-header .logo .oo-a { --join: 27.63px; }
W .gh-header .logo .oo-b { --join: -27.63px; }
W .gh-header .logo .oo-crack { stroke: var(--gh-fg) !important; stroke-width: 5; stroke-dasharray: 60; }
W .gh-header .logo .oo-frame { animation: sl-frame 2.8s ease-in-out .6s; }
W .gh-header .logo .oo-crack { animation: sl-crack 2.8s ease-in-out .6s; }
W .gh-header .logo:is(:hover, :active) .oo-frame { animation: sl-frame-again 2.8s ease-in-out; }
W .gh-header .logo:is(:hover, :active) .oo-crack { animation: sl-crack-again 2.8s ease-in-out; }
@keyframes sl-frame-again { 0% { transform: none; } 22%, 36% { transform: translateX(var(--join)); --oo: var(--gh-fg); } 70% { transform: none; } 85% { --oo: var(--gh-accent); } }
@keyframes sl-crack-again { 0% { stroke-dashoffset: 0; opacity: 1; } 10%, 58% { stroke-dashoffset: 60; opacity: 0; } 59% { stroke-dashoffset: 58; opacity: 1; } 100% { stroke-dashoffset: 0; opacity: 1; } }
@media (prefers-reduced-motion: reduce) { W .gh-header .logo .oo-frame, W .gh-header .logo .oo-crack { animation: none !important; } }
"""


def _scope(text: str) -> str:
    import re
    body = re.sub(r"(?<![\w-])W(?=[ ,{])", "html:root .stApp.stApp", text)
    for k, v in (("__SANS__", SANS), ("__MONO__", MONO), ("__ARROW__", ARROW), ("__CHEVRON__", CHEVRON)):
        body = body.replace(k, v)
    return body


@lru_cache(maxsize=1)
def css() -> str:
    return fonts() + _scope(_CSS)


@lru_cache(maxsize=1)
def resident() -> str:
    """The resident's pages (the drawing's page and the photo page) in the wall's look; fonts() comes with it."""
    return fonts() + _scope(_RESIDENT)
