"""The app's look since 18 Nov (D82): dark and technical, a computer-vision instrument. A dark concrete wall behind
everything (drawn by the browser from noise, no photo), a faint measuring grid, frosted-glass panels, the system font
(SF on Apple devices), one cyan "scan" accent and the scan frame of the logo on what can be clicked.
The class names and `--gh-*` variables are kept from GitHub's look (D76) so the pages did not change shape.
Spec: spec/features/class_demo.md (Look)."""

import json
import html

# one type everywhere, the name's (Second Look): text differs only in size and weight
DISPLAY = '-apple-system, BlinkMacSystemFont, "SF Pro Display", "Segoe UI", "Noto Sans", Helvetica, Arial, sans-serif'
FONT = MONO = DISPLAY

# Colours by role. "accent" is the interface's scan colour (links, focus, the opened tab); Category 1 has its own
# blue ("info") so a level never borrows the interface's colour.
TOKENS = {"fg": "#eef1f5", "muted": "#8b95a3", "canvas": "rgba(18, 21, 26, 0.88)", "solid": "#101318",
          "subtle": "rgba(255, 255, 255, 0.045)", "border": "rgba(255, 255, 255, 0.10)",
          "border-strong": "rgba(255, 255, 255, 0.18)", "accent": "#22d3ee", "info": "#6c8cff",
          "attention": "#ffb224", "severe": "#ff8a3d", "danger": "#ff4d6a", "done": "#b38cff", "tab": "#22d3ee",
          "page": "#0a0c0f"}

# One colour per answer. Never green: green reads as "safe", which the tool never says (rule 1).
TONES = {"Retake": "muted", "Not sure yet": "done", "Category 1": "info", "Category 2": "attention",
         "Category 3": "danger", "Crack found": "done", "No crack found": "muted"}  # D155: a crack without a level is a referral (rule 2), not red
LEVEL_KINDS = ("info", "accent", "attention", "severe", "danger", "done")


# D287: the name people read. "Expert needed" sounded like an emergency; it only means the app is not sure. The rules,
# the saved cases and the tests keep the old word, so no level changes; an expert still checks every one (rule 2).
SHOWN = {"Expert needed": "Not sure yet"}


def said(text) -> str:
    """A level's name, or a sentence with one in it, as people read it on the screen."""
    out = str(text or "")
    for inner, shown in SHOWN.items():
        out = out.replace(inner, shown)
    return out


def tone(text: str) -> str:
    return TONES.get(text, "muted")


def label(text: str, kind: str | None = None) -> str:
    """A small rounded label, tinted with its colour."""
    return f'<span class="Label Label--{kind or tone(text)}">{html.escape(said(text))}</span>'


# D155: a sign for each answer, so a level is never told by its colour alone (colour-blind readers, projectors)
# one colour per category, the same on the tabs, the legend and the map (never green: it reads as "safe")
CATEGORY_HEX = {"Category 3": "#f85149", "Not sure yet": "#b180d7", "Category 2": "#e5a50a", "Category 1": "#86c5ff"}
ICONS = {"Category 3": "▲", "Not sure yet": "?", "Category 2": "◆", "Category 1": "●", "Retake": "↺",
         "Crack found": "◌", "No crack found": "○"}


def state(text: str, kind: str | None = None) -> str:
    """A filled pill with the answer's sign: the main answer of a page."""
    sign = ICONS.get(text)
    mark = f'<i class="sign" aria-hidden="true">{sign}</i>' if sign else ""
    return f'<span class="State State--{kind or tone(text)}{"" if sign else " State--dot"}">{mark}{html.escape(said(text))}</span>'


def _vars() -> str:
    return ":root { " + " ".join(f"--gh-{k}: {v};" for k, v in TOKENS.items()) + " }"


def _hex_rgb(colour: str) -> str:
    c = colour.lstrip("#")
    return ", ".join(str(int(c[i:i + 2], 16)) for i in (0, 2, 4))


# The concrete: fractal noise in dark grey, coarse blotches and fine grain, made once here as a small tileable JPEG
# (no photo). A raster, not an SVG filter: Safari redraws SVG filters behind blurred panels on every frame and hung (D82).
def _concrete(side: int = 512, seed: int = 7) -> str:
    import base64
    import io

    import numpy as np
    from PIL import Image
    rng = np.random.default_rng(seed)
    acc = np.zeros((side, side))
    for cells, weight in ((4, 1.0), (8, 0.6), (16, 0.35), (32, 0.2), (64, 0.12)):
        small = rng.random((cells, cells))
        big = np.asarray(Image.fromarray(np.tile(small, (3, 3)).astype(np.float32), "F")
                         .resize((3 * side, 3 * side), Image.BICUBIC))[side:2 * side, side:2 * side]  # wraps: tiles
        acc += weight * big
    acc = (acc - acc.min()) / (acc.max() - acc.min())
    grain = rng.normal(0, 1, (side, side))
    v = 16 + 16 * acc ** 1.4 + 2.6 * grain  # dark grey 16 to 32, with grain
    rgb = np.clip(np.stack([v, v + 1.5, v + 3.5], axis=2), 0, 255).astype(np.uint8)  # a touch cool
    buf = io.BytesIO()
    Image.fromarray(rgb).save(buf, "JPEG", quality=72)
    return "url(data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode() + ")"


CONCRETE = _concrete()


def scan_frame(colour: str = "var(--gh-accent)", size: str = "14px", width: str = "2px") -> str:
    """Four corner brackets, as the O's of the logo, drawn with gradients (no extra markup)."""
    c, s, w = colour, size, width
    return (f"linear-gradient({c},{c}) top left / {s} {w}, linear-gradient({c},{c}) top left / {w} {s}, "
            f"linear-gradient({c},{c}) top right / {s} {w}, linear-gradient({c},{c}) top right / {w} {s}, "
            f"linear-gradient({c},{c}) bottom left / {s} {w}, linear-gradient({c},{c}) bottom left / {w} {s}, "
            f"linear-gradient({c},{c}) bottom right / {s} {w}, linear-gradient({c},{c}) bottom right / {w} {s}")


GLASS = ""  # no backdrop blur on small panels: Safari hung with many of them (D82); the overlay keeps its own blur

THEME_CSS = _vars() + f"""
/* the page: dark concrete, lit from the top, a faint 40 px measuring grid, dark edges */
html, body {{ background: var(--gh-page); }}
.stApp {{ color: var(--gh-fg); background-color: var(--gh-page) !important;
  background-image:
    radial-gradient(120% 70% at 50% -10%, rgba(34, 211, 238, 0.10), transparent 55%),
    radial-gradient(140% 110% at 50% 20%, transparent 40%, rgba(0, 0, 0, 0.55) 100%),
    linear-gradient(rgba(255, 255, 255, 0.025) 1px, transparent 1px),
    linear-gradient(90deg, rgba(255, 255, 255, 0.025) 1px, transparent 1px),
    {CONCRETE} !important;
  background-size: 100% 100vh, 100% 100vh, 40px 40px, 40px 40px, 512px 512px !important;
  background-repeat: no-repeat, no-repeat, repeat, repeat, repeat !important; }}
.stApp [data-testid="stMarkdownContainer"], .stApp button, .stApp label, .stApp input, .stApp textarea,
.stApp [data-testid="stCaptionContainer"] {{ font-family: {FONT} !important; -webkit-font-smoothing: antialiased; }}
[data-testid="stHeader"] {{ background: transparent; }}
[data-testid="stAppDeployButton"], [data-testid="stDecoration"] {{ display: none; }}
.stApp p, .stApp li, .stApp label {{ color: var(--gh-fg); font-size: 15px; line-height: 1.55; }}
.stApp strong, .stApp b {{ color: #ffffff; font-weight: 600; }}
.stApp a {{ color: var(--gh-accent); text-decoration: none; }}
.stApp a:hover {{ text-decoration: underline; text-underline-offset: 3px; }}
.stApp h1, .stApp h2, .stApp h3 {{ color: var(--gh-fg) !important; font-family: {DISPLAY} !important;
  font-weight: 600 !important; letter-spacing: -0.02em; text-transform: none; }}
.stApp code {{ font-family: {MONO}; }}
.stApp ::selection {{ background: rgba(34, 211, 238, 0.35); color: #ffffff; }}
/* the page header: the word mark, a live note on the right */
.gh-header {{ display: flex; align-items: center; column-gap: 16px; row-gap: 8px; flex-wrap: wrap; padding: 4px 0 20px;
              border-bottom: 1px solid var(--gh-border); margin: 0 0 24px; }}
.gh-header .logo {{ font-family: {DISPLAY}; font-size: 24px; font-weight: 700; letter-spacing: -0.01em;
                    color: var(--gh-fg); white-space: nowrap; line-height: 1.1; }}
.gh-header.gh-large .logo {{ font-size: 36px; letter-spacing: -0.02em; }}  /* D208: smaller, was 60px */
.gh-header .gh-right {{ margin-left: auto; font-family: {MONO}; font-size: 12px; letter-spacing: 0.04em;
                        color: var(--gh-muted); }}
.gh-dot {{ display: inline-block; width: 8px; height: 8px; border-radius: 50%; background: var(--gh-accent);
           margin-right: 8px; vertical-align: 0; box-shadow: 0 0 0 0 rgba(34, 211, 238, 0.6);
           animation: sl-pulse 2.4s ease-out infinite; }}
@keyframes sl-pulse {{ 0% {{ box-shadow: 0 0 0 0 rgba(34, 211, 238, 0.55); }}
                       70% {{ box-shadow: 0 0 0 10px rgba(34, 211, 238, 0); }}
                       100% {{ box-shadow: 0 0 0 0 rgba(34, 211, 238, 0); }} }}
.stApp .gh-quote {{ margin: 0 0 16px; padding: 0 1em; color: var(--gh-muted); border-left: 2px solid var(--gh-accent);
                    font-size: 15px; }}
.stApp .note {{ font-size: 12.5px; color: var(--gh-muted); }}
.stApp .reason {{ color: var(--gh-fg); font-size: 16px; }}
.stApp .statement {{ margin: 20px 0 6px; }}
/* labels and state pills: tinted glass, the colour as text; the main answer filled, with a glowing dot */
.Label {{ display: inline-block; padding: 1px 9px; font-size: 12px; font-weight: 600; line-height: 18px;
          letter-spacing: 0.01em; white-space: nowrap; border: 1px solid; border-radius: 2em; }}
.State {{ display: inline-flex; align-items: center; gap: 8px; padding: 6px 14px 6px 12px; font-size: 15px;
          font-weight: 600; line-height: 20px; border-radius: 2em; white-space: nowrap; border: 1px solid; }}
.State--dot::before {{ content: ""; width: 8px; height: 8px; border-radius: 50%; background: currentColor;
                  box-shadow: 0 0 10px currentColor; }}
.State .sign {{ font-style: normal; font-size: 0.95em; line-height: 1; }}
/* D155: the resident's verdict, one card in the level's colour */
.stApp .verdict {{ --v: var(--gh-muted); position: relative; margin: 4px 0 14px; padding: 20px 20px 16px; border-radius: 22px;
    border: 1.5px solid color-mix(in srgb, var(--v) 60%, transparent);
    background: linear-gradient(160deg, color-mix(in srgb, var(--v) 22%, transparent), color-mix(in srgb, var(--v) 6%, transparent));
    box-shadow: 0 14px 40px color-mix(in srgb, var(--v) 18%, transparent); animation: verdict-in .45s cubic-bezier(.2, .8, .2, 1); }}
@keyframes verdict-in {{ from {{ opacity: 0; transform: translateY(10px) scale(.98); }} to {{ opacity: 1; transform: none; }} }}
.stApp .verdict-top {{ display: flex; align-items: center; gap: 10px; margin-bottom: 10px; }}
.stApp .verdict-sign {{ display: inline-flex; align-items: center; justify-content: center; width: 34px; height: 34px;
    border-radius: 50%; background: var(--v); color: #fff; font-size: 17px; font-weight: 700; line-height: 1; }}
.stApp .verdict-level {{ font-size: 13px; font-weight: 700; letter-spacing: .08em; text-transform: uppercase; color: var(--v); }}
.stApp .verdict-head {{ font-size: 30px; font-weight: 700; line-height: 1.12; letter-spacing: -0.02em; margin: 0 0 6px !important;
    color: var(--gh-fg) !important; }}
.stApp .verdict-line {{ font-size: 17px !important; line-height: 1.4 !important; margin: 0 0 12px !important; color: var(--gh-fg) !important; }}
.stApp .verdict-chip {{ display: inline-block; margin: 0 0 12px !important; padding: 5px 14px; border-radius: 999px; font-size: 15px !important;
    font-weight: 600; color: var(--gh-fg) !important; background: color-mix(in srgb, var(--gh-fg) 8%, transparent);
    border: 1px solid color-mix(in srgb, var(--gh-fg) 16%, transparent); }}
.stApp .verdict-confirm {{ font-size: 15px !important; font-weight: 700; color: var(--v) !important; margin: 0 0 10px !important; }}
.stApp .verdict-why {{ font-size: 13.5px !important; line-height: 1.45 !important; color: var(--gh-muted) !important; margin: 0 0 14px !important; }}
.stApp .verdict-why b {{ color: var(--gh-fg) !important; }}
.stApp .verdict-do {{ padding: 14px 16px; border-radius: 16px; background: var(--gh-solid); border: 1px solid var(--gh-border); }}
.stApp .verdict-do span {{ display: block; font-size: 12px; font-weight: 700; letter-spacing: .1em; text-transform: uppercase;
    color: var(--gh-accent); margin-bottom: 4px; }}
.stApp .verdict-do p {{ font-size: 17px !important; line-height: 1.4 !important; font-weight: 600; margin: 0 !important; color: var(--gh-fg) !important; }}
.stApp .verdict-more {{ margin-top: 10px; }}
.stApp .verdict-more summary {{ cursor: pointer; font-size: 15px; font-weight: 600; color: var(--gh-accent); padding: 6px 2px; }}
.stApp .verdict-more ul {{ margin: 6px 0 0; padding-left: 20px; }}
.stApp .verdict-more li {{ font-size: 15px; line-height: 1.45; margin: 0 0 6px; color: var(--gh-fg); }}
.stApp .verdict-element {{ font-size: 22px !important; font-weight: 800; line-height: 1.2 !important; margin: 0 0 8px !important;
    color: var(--gh-fg) !important; letter-spacing: -0.01em; }}
.stApp .verdict-risks {{ display: grid; grid-template-columns: 1fr 1fr; gap: 8px; margin: 0 0 12px; }}
.stApp .verdict-risk {{ min-width: 0; padding: 10px 12px; border-radius: 14px; background: var(--gh-solid); border: 1px solid var(--gh-border);
    border-left: 4px solid var(--r, var(--gh-border)); }}
.stApp .verdict-risk span {{ display: block; font-size: 11.5px; font-weight: 700; letter-spacing: .06em; text-transform: uppercase; color: var(--gh-muted); }}
.stApp .verdict-risk b {{ display: block; font-size: 18px; color: var(--gh-fg); margin: 2px 0; }}
.stApp .verdict-risk small {{ display: block; font-size: 12px; line-height: 1.35; color: var(--gh-muted); }}
.stApp .verdict-risk--high {{ --r: #ef4444; }} .stApp .verdict-risk--medium {{ --r: #f59e0b; }}
.stApp .verdict-risk--low {{ --r: #22d3ee; }} .stApp .verdict-risk--not-known {{ --r: #94a3b8; }}
.stApp .verdict-type {{ display: flex; gap: 12px; align-items: center; margin: 0 0 12px; color: var(--gh-fg); }}
.stApp .verdict-type svg {{ flex: none; width: 84px; height: 63px; }}
.stApp .verdict-type p {{ margin: 0 !important; font-size: 14px !important; line-height: 1.4 !important; color: var(--gh-fg) !important; }}
.stApp .verdict-type--brittle p {{ color: var(--gh-fg) !important; }}
/* Luis, 14 Dec 2026: the answer in pictures: the three categories as one bar, the width on a scale, the risks as bars */
.stApp .vscale {{ position: relative; display: grid; grid-template-columns: repeat(3, 1fr); gap: 4px; margin: 4px 0 14px; }}
.stApp .vs-c {{ display: flex; align-items: baseline; gap: 6px; padding: 8px 10px; border-radius: 10px; opacity: .32;
    background: color-mix(in srgb, var(--c) 22%, transparent); border: 1px solid color-mix(in srgb, var(--c) 45%, transparent); }}
.stApp .vs-c b {{ font-size: 18px; color: var(--c); }} .stApp .vs-c i {{ font-style: normal; font-size: 13px; font-weight: 600; color: var(--gh-fg); }}
.stApp .vs-c.on {{ opacity: 1; background: var(--c); box-shadow: 0 6px 18px color-mix(in srgb, var(--c) 40%, transparent); }}
.stApp .vs-c.on b, .stApp .vs-c.on i {{ color: #fff; }}
.stApp .vs-1 {{ --c: #22a6c8; }} .stApp .vs-2 {{ --c: #f59e0b; }} .stApp .vs-3 {{ --c: #ef4444; }}
.stApp .vs-unsure .vs-c {{ opacity: .22; }}
.stApp .vs-q {{ position: absolute; inset: 0; display: grid; place-items: center; border-radius: 10px; border: 2px dashed var(--v);
    font-size: 14px; font-weight: 700; color: var(--gh-fg); background: color-mix(in srgb, var(--gh-solid) 70%, transparent); }}
.stApp .vgauge {{ display: grid; grid-template-columns: auto 1fr auto auto; align-items: center; gap: 4px 10px; margin: 0 0 18px; }}
.stApp .vg-lab {{ font-size: 11.5px; font-weight: 700; letter-spacing: .06em; text-transform: uppercase; color: var(--gh-muted); }}
.stApp .vg-bar {{ position: relative; height: 8px; border-radius: 4px; background: linear-gradient(90deg, #22a6c8, #f59e0b 60%, #ef4444); }}
.stApp .vg-bar i {{ position: absolute; top: 8px; width: 1px; height: 5px; background: var(--gh-muted); }}
.stApp .vg-bar i em {{ position: absolute; top: 5px; left: 0; transform: translateX(-50%); font-size: 10.5px; font-style: normal; color: var(--gh-muted); }}
.stApp .vg-bar b {{ position: absolute; top: 50%; width: 18px; height: 18px; margin: -9px 0 0 -9px; border-radius: 50%; background: #fff;
    border: 3px solid var(--gh-fg); box-shadow: 0 2px 6px rgba(0,0,0,.25); }}
.stApp .vgauge.est .vg-bar b {{ border-style: dashed; }}
.stApp .vg-val {{ font-size: 18px; font-weight: 800; color: var(--gh-fg); }} .stApp .vg-mm {{ font-size: 12px; color: var(--gh-muted); }}
.stApp .vr-bars {{ display: flex; gap: 3px; margin: 6px 0 4px; }}
.stApp .vr-bars i {{ flex: 1; height: 8px; border-radius: 3px; background: color-mix(in srgb, var(--gh-fg) 12%, transparent); }}
.stApp .vr-bars i.on {{ background: var(--r, var(--gh-muted)); }}
.stApp .verdict-risk--not-known .vr-bars i {{ background: repeating-linear-gradient(45deg, color-mix(in srgb, var(--gh-fg) 14%, transparent) 0 4px, transparent 4px 8px); }}
/* the element, the crack's type and its place: three pictures (classification) */
.stApp .ph-tiles {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(96px, 1fr)); gap: 8px; margin: 6px 0 10px; }}
.stApp .ph-tile {{ display: flex; flex-direction: column; align-items: center; gap: 6px; padding: 12px 8px; border-radius: 14px;
    background: var(--gh-solid); border: 1px solid var(--gh-border); text-align: center; }}
.stApp .ph-tile svg {{ width: 52px; height: 52px; }} .stApp .ph-tile span {{ font-size: 11px; font-weight: 700; letter-spacing: .06em; text-transform: uppercase; color: var(--gh-muted); }}
.stApp .ph-tile b {{ font-size: 15px; color: var(--gh-fg); line-height: 1.2; }} .stApp .ph-tile.red b {{ color: #ef4444; }}
@media (max-width: 480px) {{ .stApp .verdict-head {{ font-size: 26px; }} }}
""" + "".join(
    f".Label--{k} {{ color: var(--gh-{k}); border-color: rgba({_hex_rgb(TOKENS[k])}, .45); "
    f"background: rgba({_hex_rgb(TOKENS[k])}, .10); }} "
    f".State--{k} {{ color: var(--gh-{k}); border-color: rgba({_hex_rgb(TOKENS[k])}, .55); "
    f"background: rgba({_hex_rgb(TOKENS[k])}, .14); box-shadow: 0 0 24px rgba({_hex_rgb(TOKENS[k])}, .18); }} "
    for k in LEVEL_KINDS) + "".join(f".stApp .verdict--{k} {{ --v: var(--gh-{k}); }} " for k in LEVEL_KINDS) + f"""
.Label--muted {{ color: var(--gh-muted); border-color: var(--gh-border-strong); background: var(--gh-subtle); }}
/* D161: DEMO and TEST are not levels: a dashed neutral outline, never a level colour; RATED: the expert's mark */
.Label--demo {{ color: var(--gh-muted); border: 1px dashed var(--gh-border-strong); background: transparent; }}
.Label--rated {{ color: var(--gh-accent); border-color: var(--gh-accent); background: transparent; }}
.wall-empty {{ margin: 14px 0; padding: 28px 24px; border: 1px dashed var(--gh-border-strong); border-radius: 16px; text-align: center; }}
.wall-empty b {{ display: block; font-size: 20px; color: var(--gh-fg); margin-bottom: 6px; }}
.wall-empty span {{ color: var(--gh-muted); font-size: 14px; }}
.State--muted {{ color: var(--gh-fg); border-color: var(--gh-border-strong); background: var(--gh-subtle); }}
/* boxes: frosted-glass panels with a quiet header row */
.Box {{ border: 1px solid var(--gh-border); border-radius: 16px; background: var(--gh-canvas); margin: 0 0 16px;
        overflow: hidden; {GLASS} }}
.Box-header {{ padding: 10px 16px; background: var(--gh-subtle); border-bottom: 1px solid var(--gh-border);
               font-family: {MONO}; font-size: 12px; font-weight: 600; letter-spacing: 0.12em;
               text-transform: uppercase; color: var(--gh-muted); }}
.Box-body {{ padding: 16px; }}
.Box-body > p:last-child {{ margin-bottom: 0; }}
.Box img.d-photo {{ width: 100%; display: block; border-radius: 10px; }}
/* Streamlit's own widgets */
.stApp .stButton button, .stApp .stDownloadButton button {{ border-radius: 999px; border: 1px solid var(--gh-border-strong);
    background: rgba(255, 255, 255, 0.06); color: var(--gh-fg); font-weight: 500; padding: 6px 18px;
    transition: background .18s ease, border-color .18s ease, transform .18s ease, box-shadow .18s ease; {GLASS} }}
.stApp .stButton button:hover, .stApp .stDownloadButton button:hover {{ background: rgba(34, 211, 238, 0.12);
    border-color: rgba(34, 211, 238, 0.6); color: #ffffff; box-shadow: 0 0 24px rgba(34, 211, 238, 0.18); }}
.stApp .stButton button:active, .stApp .stDownloadButton button:active {{ transform: scale(0.97); }}
.stApp button:focus-visible, .stApp input:focus-visible {{ outline: 2px solid var(--gh-accent) !important;
    outline-offset: 2px; }}
/* the upload: a viewfinder with the logo's corner brackets and a scan line that sweeps across */
.stApp [data-testid="stFileUploaderDropzone"] {{ position: relative; overflow: hidden; border-radius: 16px;
    border: 1px solid var(--gh-border); padding: 28px 20px;
    background: {scan_frame(size="22px")}, rgba(255, 255, 255, 0.035) !important;
    background-repeat: no-repeat !important; {GLASS} transition: border-color .2s ease, box-shadow .2s ease; }}
.stApp [data-testid="stFileUploaderDropzone"]::after {{ content: ""; position: absolute; left: 0; right: 0; top: 0;
    height: 40%; pointer-events: none;
    background: linear-gradient(180deg, transparent, rgba(34, 211, 238, 0.10) 85%, rgba(34, 211, 238, 0.7) 100%);
    animation: sl-scan 3.2s cubic-bezier(.45, 0, .55, 1) infinite; }}
@keyframes sl-scan {{ 0% {{ transform: translateY(-100%); }} 100% {{ transform: translateY(250%); }} }}
.stApp [data-testid="stFileUploaderDropzone"]:hover {{ border-color: rgba(34, 211, 238, 0.5);
    box-shadow: 0 0 40px rgba(34, 211, 238, 0.12), inset 0 0 40px rgba(34, 211, 238, 0.05); }}
.stApp [data-testid="stFileUploaderDropzone"] button {{ background: var(--gh-accent) !important; color: #031216 !important;
    border: none !important; font-weight: 600; }}
.stApp [data-testid="stFileUploaderDropzone"] span, .stApp [data-testid="stFileUploaderDropzone"] small,
.stApp [data-testid="stFileUploaderDropzone"] svg {{ color: var(--gh-muted); }}
.stApp [data-testid="stFileUploaderFile"] {{ color: var(--gh-fg); }}
.stApp [data-testid="stCheckbox"] label span:first-child {{ border-radius: 6px; }}
.stApp [data-testid="stExpander"] details {{ border-radius: 16px; border-color: var(--gh-border);
    background: var(--gh-canvas); {GLASS} }}
.stApp [data-testid="stExpander"] summary:hover {{ color: var(--gh-accent); }}
.stApp [data-testid="stImage"] img {{ border-radius: 14px; border: 1px solid var(--gh-border);
    box-shadow: 0 20px 50px rgba(0, 0, 0, 0.45); }}
/* the wall refreshes every few seconds: keep it from dimming or showing "Running" while it does */
[data-stale="true"] {{ opacity: 1 !important; transition: none !important; }}
[data-testid="stStatusWidget"] {{ visibility: hidden; }}
@media (prefers-reduced-motion: reduce) {{
  .stApp *, .stApp *::before, .stApp *::after {{ animation: none !important; transition: none !important; }} }}
"""


# ---- The phone page's own look (review 26 Nov 2026): a light, warm concrete wall, friendly and easy ----------------
# Plain light concrete, drawn here (no photo): no joints or tie holes, they read as marks on the wall. White frosted
# cards, dark ink, one indigo accent. Never green (rule 1). The wall and the expert pages keep the dark look.
# The phone page's own look (review 26 Nov 2026): a light, warm concrete wall, white frosted cards, dark ink. The
# details (buttons, ticks, labels, focus) in georoad.ai's light blue. Never green (rule 1).
ACCENT_LIGHT = "#0c9aab"  # light blue for details on light (georoad.ai's teal-blue)
ACCENT_DARK = "#22d3ee"
PHONE_TOKENS = {"fg": "#1f2430", "muted": "#5f6672", "canvas": "rgba(255, 255, 255, 0.86)", "solid": "#ffffff",
                "subtle": "rgba(255, 255, 255, 0.72)", "border": "rgba(31, 36, 48, 0.10)",
                "border-strong": "rgba(31, 36, 48, 0.18)", "accent": ACCENT_LIGHT, "info": "#2563eb",
                "attention": "#b45309", "severe": "#c2410c", "danger": "#d6334f", "done": "#7c3aed", "tab": ACCENT_LIGHT,
                "page": "#cbc6be"}


def _light_concrete(side: int = 480, seed: int = 11) -> str:
    """Light warm concrete: noise, grain and small air holes; no joints or tie holes (they read as marks)."""
    import base64
    import io

    import numpy as np
    from PIL import Image, ImageFilter
    rng = np.random.default_rng(seed)
    acc = np.zeros((side, side))
    for cells, weight in ((3, 1.0), (6, 0.6), (12, 0.35), (24, 0.2), (60, 0.12)):
        small = rng.random((cells, cells))
        big = np.asarray(Image.fromarray(np.tile(small, (3, 3)).astype(np.float32), "F")
                         .resize((3 * side, 3 * side), Image.BICUBIC))[side:2 * side, side:2 * side]
        acc += weight * big
    acc = (acc - acc.min()) / (acc.max() - acc.min())
    v = 178 + 44 * acc ** 1.2 + 4.0 * rng.normal(0, 1, (side, side))
    pores = rng.random((side, side)) < 0.0018  # small air holes of cast concrete
    v[pores] -= 38
    rgb = np.clip(np.stack([v + 3, v + 1, v - 4], axis=2), 0, 255).astype(np.uint8)  # a touch warm
    im = Image.fromarray(rgb).filter(ImageFilter.GaussianBlur(0.4))
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=74)
    return "url(data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode() + ")"


def _phone_css(t: dict, texture: str, surf: str, surf_hover: str, card_edge: str, shadow: str) -> str:
    a = t["accent"]
    on = "#04222a" if a == ACCENT_DARK else "#ffffff"  # text on the light blue: dark on the bright one
    tints = "".join(
        f".stApp .Label--{k} {{ color: {t[k]}; border-color: rgba({_hex_rgb(t[k])}, .45); background: rgba({_hex_rgb(t[k])}, .10); }} "
        f".stApp .State--{k} {{ color: {t[k]}; border-color: rgba({_hex_rgb(t[k])}, .5); background: rgba({_hex_rgb(t[k])}, .12); "
        f"box-shadow: none; }} " for k in LEVEL_KINDS + ("muted",) if k in t)
    return ("<style>:root { " + " ".join(f"--gh-{k}: {v};" for k, v in t.items()) + " }" + f"""
html, body {{ background: {t['page']}; }}
.stApp {{ color: {t['fg']} !important; background-color: {t['page']} !important;
          background-image: linear-gradient(180deg, rgba(255,255,255,.18), rgba(255,255,255,0) 40%), {texture} !important;
          background-size: 100% 100%, 480px 480px !important; background-repeat: no-repeat, repeat !important;
          background-attachment: fixed, fixed !important; }}
.stApp::before {{ display: none !important; }}
.stApp [data-testid="stHeader"] {{ background: transparent !important; }}
.stApp .block-container {{ padding-top: 28px; padding-bottom: 48px; max-width: 640px; }}
.stApp p, .stApp li, .stApp label, .stApp span, .stApp small, .stApp b, .stApp strong {{ color: inherit; }}
.stApp .gh-header {{ padding: 4px 0 6px; }}
/* D208: the name stays at the top left while the phone page scrolls, on the page's own colour, frosted */
.stApp [data-testid="stElementContainer"]:has(.gh-header) {{ position: sticky; top: 0; z-index: 60;
    background: rgba({_hex_rgb(t['page'])}, .82); backdrop-filter: blur(10px); -webkit-backdrop-filter: blur(10px);
    margin: 0 -12px; padding: 0 12px; width: calc(100% + 24px) !important; }}
.stApp .gh-header .logo, .stApp .gh-header .logo * {{ color: {t['fg']} !important; }}
.stApp .logo-oo .oo-frame {{ stroke: {a} !important; }}
.stApp .st-key-ph-intro, .stApp .st-key-ph-photo, .stApp .st-key-ph-options, .stApp .st-key-ph-result,
.stApp [class*="st-key-ask_"], .stApp [class*="st-key-ph-step2"] {{ background: {t['canvas']}; border: 1px solid {card_edge};
    border-radius: 22px; padding: 18px 18px 10px; box-shadow: 0 10px 30px {shadow}; backdrop-filter: blur(10px);
    -webkit-backdrop-filter: blur(10px); margin: 0 0 4px; }}
.stApp .st-key-ph-photo {{ border: 2px solid rgba({_hex_rgb(a)}, .25); }}
.stApp .lead {{ font-size: 25px; line-height: 1.2; color: {t['fg']}; margin: 0 0 4px; }}
.stApp .lead-sub {{ font-size: 15px; color: {t['muted']}; margin: 0 0 14px; }}
.stApp .tips {{ gap: 10px; margin: 0 0 12px; }}
.stApp .tips > span {{ background: {surf}; border: 1px solid {t['border']}; color: {t['muted']}; border-radius: 16px;
                       box-shadow: 0 2px 8px rgba(40,34,26,.06); }}
.stApp .tips svg {{ color: {a}; }}
.stApp .tips b {{ color: {t['fg']}; display: block !important; margin-bottom: 2px; }}
/* D161: one front door with two ways in; the three steps; the retake pictures */
.stApp .ph-doors {{ display: grid; grid-template-columns: 1.35fr 1fr; gap: 10px; margin: 0 0 16px; }}
.stApp .door {{ display: block; padding: 14px 16px; border-radius: 18px; border: 1px solid {t['border']}; background: {surf};
               color: {t['fg']} !important; text-decoration: none !important; min-height: 44px; }}
.stApp .door b {{ display: block; font-size: 17px; margin-bottom: 3px; }}
.stApp .door span {{ display: block; font-size: 13px; line-height: 1.35; color: {t['muted']}; }}
.stApp .door-main {{ background: {a}; border-color: {a}; }}
.stApp .door-main b, .stApp .door-main span {{ color: {on} !important; }}
.stApp .ph-steps {{ list-style: none; display: flex; gap: 6px; margin: 4px 0 12px; padding: 0; }}
.stApp .ph-steps li {{ flex: 1 1 0; min-width: 0; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; display: flex; align-items: center; gap: 7px; padding: 8px 10px; border-radius: 12px; font-size: 13px;
                       color: {t['muted']}; border: 1px solid {t['border']}; background: {surf}; margin: 0; }}
.stApp .ph-steps li b {{ width: 20px; height: 20px; flex: none; border-radius: 50%; display: inline-flex; align-items: center;
                         justify-content: center; font-size: 11px; border: 1.5px solid currentColor; }}
.stApp .ph-steps li.ok {{ color: {t['fg']}; }}
.stApp .ph-steps li.ok b {{ background: {a}; border-color: {a}; color: {on}; }}
.stApp .ph-steps li.now {{ color: {t['fg']}; border-color: {a}; font-weight: 600; }}
.stApp .tips-retake {{ display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); margin-top: 4px; }}
.stApp .tips-retake > span {{ padding: 10px; font-size: 13px; line-height: 1.35; min-width: 0; }}
.stApp .tips-retake svg {{ width: 100%; height: auto; display: block; margin-bottom: 6px; }}
@media (max-width: 420px) {{ .stApp .ph-doors {{ grid-template-columns: 1fr; }} .stApp .ph-steps li {{ font-size: 12px; padding: 7px; }} }}
.stApp .step-n {{ display: inline-flex; width: 22px; height: 22px; border-radius: 50%; background: {a}; color: {on} !important;
                  font-size: 12px; font-weight: 700; align-items: center; justify-content: center; margin-right: 6px; }}
.stApp .note {{ color: {t['muted']}; }}
.stApp .reason, .stApp .m-line, .stApp .lead-s {{ color: {t['fg']}; }}
.stApp .m-line.m-red, .stApp .m-red {{ color: {t['danger']}; }}
.stApp .m-head {{ color: {a}; }}
.stApp .m-grid {{ background: {t['border']}; border-color: {t['border']}; }}
.stApp .m-grid > div {{ background: {surf}; }}
/* the big photo button */
.stApp [data-testid="stFileUploader"] > label {{ font-size: 17px !important; font-weight: 700; color: {t['fg']} !important; }}
.stApp [data-testid="stFileUploaderDropzone"] {{ background: {surf} !important; border: 2px dashed rgba({_hex_rgb(a)}, .55) !important;
    border-radius: 20px !important; padding: 22px 16px !important; box-shadow: 0 8px 24px rgba({_hex_rgb(a)}, .12); }}
.stApp [data-testid="stFileUploaderDropzone"]::after {{ display: none !important; }}
.stApp [data-testid="stFileUploaderDropzone"]:hover {{ border-color: {a} !important; background: {surf_hover} !important; }}
.stApp [data-testid="stFileUploaderDropzone"] button {{ background: {a} !important; color: {on} !important; border: none !important;
    border-radius: 999px !important; font-weight: 700 !important; padding: 10px 22px !important; font-size: 16px !important; }}
.stApp [data-testid="stFileUploaderDropzone"] span, .stApp [data-testid="stFileUploaderDropzone"] small,
.stApp [data-testid="stFileUploaderDropzone"] svg {{ color: {t['muted']} !important; }}
.stApp [data-testid="stFileUploaderDropzone"] button, .stApp [data-testid="stFileUploaderDropzone"] button * {{ color: {on} !important; }}
.stApp [data-testid="stFileUploaderFile"], .stApp [data-testid="stFileUploaderFile"] * {{ color: {t['fg']} !important; }}
/* options: checkboxes and the earlier number */
.stApp [data-testid="stCheckbox"] label, .stApp [data-testid="stCheckbox"] p {{ color: {t['fg']} !important; font-size: 15px; }}
.stApp [data-testid="stCheckbox"] label > div:first-of-type {{ width: 22px !important; height: 22px !important;
    border: 2px solid {t['muted']} !important; background: {surf} !important; border-radius: 7px !important; }}
.stApp [data-testid="stCheckbox"] label[data-selected] > div:first-of-type {{ background: {a} !important; border-color: {a} !important; }}
.stApp [data-testid="stCheckbox"] label[data-selected] > div:first-of-type svg, .stApp [data-testid="stCheckbox"] label[data-selected] > div:first-of-type * {{ color: {on} !important; fill: {on} !important; }}
.stApp [data-testid="stTextInput"] label, .stApp [data-testid="stTextInput"] p {{ color: {t['fg']} !important; }}
.stApp [data-testid="stTextInputRootElement"], .stApp [data-testid="stTextInputField"],
.stApp [data-baseweb="input"], .stApp [data-baseweb="base-input"], .stApp [data-baseweb="input"] input {{ background: {surf} !important;
    color: {t['fg']} !important; border-color: {t['border-strong']} !important; border-radius: 12px !important; }}
.stApp [data-baseweb="input"] input::placeholder, .stApp [data-testid="stTextInputField"]::placeholder {{ color: #9aa1ab !important; }}
.stApp [data-testid="stTextInputRootElement"] {{ border: 1px solid {t['border-strong']} !important; min-height: 46px; }}
.stApp [data-testid="stTextInputRootElement"]:focus-within {{ border-color: {a} !important; box-shadow: 0 0 0 3px rgba({_hex_rgb(a)}, .2); }}
.stApp [data-testid="stTextInputField"] {{ font-size: 16px !important; }}
/* buttons, expanders, messages */
.stApp .stButton button {{ background: {surf} !important; color: {t['fg']} !important; border: 1px solid {t['border-strong']} !important;
    border-radius: 999px !important; font-weight: 600; min-height: 44px; box-shadow: 0 2px 6px rgba(40,34,26,.06); }}
.stApp .stButton button p {{ color: {t['fg']} !important; }}
.stApp .stButton button:hover {{ border-color: {a} !important; color: {a} !important; }}
.stApp .stButton button[kind="primary"], .stApp [data-testid="stBaseButton-primary"] {{ background: {a} !important;
    border-color: {a} !important; min-height: 52px; font-size: 17px; box-shadow: 0 8px 22px rgba({_hex_rgb(a)}, .35); }}
.stApp .stButton button[kind="primary"] p, .stApp [data-testid="stBaseButton-primary"] p {{ color: {on} !important; font-weight: 700; font-size: 17px; }}
.stApp .stButton button[kind="primary"]:hover {{ filter: brightness(1.08); color: {on} !important; }}
.stApp [data-testid="stExpander"] details {{ background: {t['canvas']} !important; border: 1px solid {card_edge} !important;
    border-radius: 18px !important; box-shadow: 0 6px 18px {shadow}; }}
.stApp [data-testid="stExpander"] summary, .stApp [data-testid="stExpander"] summary * {{ color: {t['fg']} !important; }}
.stApp [data-testid="stAlert"] * {{ color: {t['fg']} !important; }}
.stApp [data-testid="stImageCaption"], .stApp [data-testid="caption"] {{ color: {t['muted']} !important; }}
.stApp [data-testid="stSpinner"] * {{ color: {t['fg']} !important; }}
.stApp .sl-alert {{ color: #ffffff; }} .stApp .sl-alert * {{ color: inherit; }}
.stApp .sl-alert {{ background: #b91c1c; border-color: #7f1d1d; box-shadow: 0 8px 24px rgba(185,28,28,.3); }}
.stApp .sl-alert b {{ color: #ffffff; }}
.stApp .sl-alert.cause {{ background: #c2410c; border-color: #7c2d12; }}
.stApp .sl-alert.cause b {{ color: #ffffff; }}
.stApp iframe {{ box-shadow: 0 12px 30px rgba(40,34,26,.25); }}
/* a tapped step, large in the middle of the screen (the card's blur would hold it inside the card: off meanwhile) */
.stApp .st-key-ph-intro:has(.big) {{ backdrop-filter: none !important; -webkit-backdrop-filter: none !important; }}
.stApp .tips > span {{ cursor: zoom-in; transition: transform .2s ease, box-shadow .2s ease; }}
.stApp .tips > span:active {{ transform: scale(.98); }}
.stApp .tips > span.big {{ position: fixed !important; z-index: 1000001; left: 50%; top: 50%; width: min(440px, calc(100vw - 32px));
    transform: translate(-50%, -50%); display: block !important; padding: 28px 26px !important; cursor: zoom-out;
    font-size: 17px !important; line-height: 1.5 !important; background: {surf} !important; color: {t['fg']} !important;
    border: 2px solid {a} !important; box-shadow: 0 30px 80px rgba(0,0,0,.45) !important; animation: tip-pop .22s ease; }}
.stApp .tips > span.big svg {{ width: 100% !important; height: 170px !important; margin: 0 0 18px !important; flex: none !important; }}
.stApp .tips > span.big b {{ font-size: 24px !important; margin-bottom: 8px; display: block !important; }}
.stApp .tips > span.big .step-n {{ width: 30px; height: 30px; font-size: 15px; }}
@keyframes tip-pop {{ from {{ opacity: 0; transform: translate(-50%, -50%) scale(.85); }} to {{ opacity: 1; transform: translate(-50%, -50%) scale(1); }} }}
{tints}
</style>""")


PHONE_DARK_TOKENS = {"fg": "#eef1f5", "muted": "#9aa3af", "canvas": "rgba(24, 28, 34, 0.84)", "solid": "#181c22",
                     "subtle": "rgba(255, 255, 255, 0.05)", "border": "rgba(255, 255, 255, 0.10)",
                     "border-strong": "rgba(255, 255, 255, 0.20)", "accent": ACCENT_DARK, "info": "#6c8cff",
                     "attention": "#ffb224", "severe": "#ff8a3d", "danger": "#ff4d6a", "done": "#b38cff",
                     "tab": ACCENT_DARK, "page": "#16181b"}


def _scoped(css: str, scope: str) -> str:
    """The same rules, applied only under `scope` (light or dark mode on the <html> element)."""
    css = css.replace(":root {", scope + " {", 1).replace("html, body {", f"{scope}, {scope} body {{", 1)
    return css.replace(".stApp", scope + " .stApp")


def phone_css() -> str:
    """The phone page in light and in dark mode, as chosen in Streamlit's menu (Settings, top right) or, with
    "System", by the phone itself. mode_watcher sets data-sl-mode on <html>; light is the default."""
    light = _phone_css(PHONE_TOKENS, LIGHT_CONCRETE, "#ffffff", "#f3fbfc", "rgba(255,255,255,.75)", "rgba(40, 34, 26, .14)")
    dark = _phone_css(PHONE_DARK_TOKENS, CONCRETE, "#1f242c", "#22303a", "rgba(255,255,255,.08)", "rgba(0, 0, 0, .45)")
    strip = lambda c: c.replace("<style>", "").replace("</style>", "")  # noqa: E731
    return ("<style>" + _scoped(strip(light), 'html:not([data-sl-mode="dark"])')
            + _scoped(strip(dark), 'html[data-sl-mode="dark"]') + ".stApp .st-key-sl_mode { display: none; }"
            ".tip-back { position: fixed; inset: 0; z-index: 1000000; background: rgba(10, 12, 15, .45);"
            " backdrop-filter: blur(4px); -webkit-backdrop-filter: blur(4px); }</style>")


# Reads the mode chosen in Streamlit's own menu (kept by Streamlit in the browser as "Light", "Dark" or "System") and
# marks <html> with it, checked twice a second, so the page follows a switch at once.
MODE_JS = """
export default function () {
  const root = document.documentElement;
  // D202: light is the default: on the first visit Streamlit's own choice is set to Light once (a browser set to Dark
  // by the earlier default is switched once too); the menu changes it after
  try {
    if (!localStorage.getItem('sl-mode-light')) {
      localStorage.setItem('sl-mode-light', '1');
      const key = Object.keys(localStorage).find(function (k) { return k.indexOf('stActiveTheme') === 0; }) || 'stActiveTheme-/-v2';
      if (JSON.parse(localStorage.getItem(key) || 'null') !== 'Light') {
        localStorage.setItem(key, JSON.stringify('Light'));
        location.reload();
        return;
      }
    }
  } catch (e) {}
  function mode() {
    let v = null;
    try { for (const k of Object.keys(localStorage)) if (k.indexOf('stActiveTheme') === 0) v = JSON.parse(localStorage.getItem(k)); }
    catch (e) {}
    if (v === 'Dark') return 'dark';
    if (v === 'Light') return 'light';
    return window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
  }
  function apply() { const m = mode(); if (root.dataset.slMode !== m) root.dataset.slMode = m; }
  apply();
  if (!window.__slModeTimer) window.__slModeTimer = setInterval(apply, 500);
  // a tapped step opens large; a second tap, a tap elsewhere or a scroll puts it back
  if (!window.__slTips) {
    window.__slTips = true;
    let back = null;
    const close = function () {
      document.querySelectorAll('.tips > span.big').forEach(function (e) { e.classList.remove('big'); });
      if (back) { back.remove(); back = null; }
    };
    document.addEventListener('click', function (e) {
      const tip = e.target.closest && e.target.closest('.tips > span');
      const open = document.querySelector('.tips > span.big');
      close();
      if (tip && tip !== open) {
        back = document.createElement('div'); back.className = 'tip-back'; document.body.appendChild(back);
        tip.classList.add('big');
      }
    }, true);
    document.addEventListener('scroll', function () { if (document.querySelector('.tips > span.big')) close(); }, true);
    window.addEventListener('wheel', function () { if (document.querySelector('.tips > span.big')) close(); }, {passive: true});
    window.addEventListener('touchmove', function () { if (document.querySelector('.tips > span.big')) close(); }, {passive: true});
  }
}
"""


LIGHT_CONCRETE = _light_concrete()


# ---- The expert wall in the phone page's design (review 26 Nov 2026), in VS Code's own colours --------------------
# Dark Modern and Light Modern, VS Code's default themes: their backgrounds, text, borders and blue accent. The levels
# keep their own colours (Category 3 red, Not sure yet violet, Category 2 amber, Category 1 blue), never green.
VSCODE_DARK = {"fg": "#cccccc", "muted": "#9d9d9d", "canvas": "rgba(31, 31, 31, 0.92)", "solid": "#1f1f1f",
               "subtle": "rgba(255, 255, 255, 0.04)", "border": "#2b2b2b", "border-strong": "#3c3c3c",
               "accent": ACCENT_DARK, "info": "#86c5ff", "attention": "#e5a50a", "severe": "#d18616",
               "danger": "#f85149", "done": "#b180d7", "tab": ACCENT_DARK, "page": "#181818"}
VSCODE_LIGHT = {"fg": "#111213", "muted": "#59616a", "canvas": "#ffffff", "solid": "#ffffff",
                "subtle": "#f4f6f7", "border": "#e1e3e6", "border-strong": "#ced1d5",
                "accent": ACCENT_LIGHT, "info": "#4aa3f0", "attention": "#bf8803", "severe": "#c2410c",
                "danger": "#e51400", "done": "#652d90", "tab": ACCENT_LIGHT, "page": "#eaf1f1"}  # D252


def _wall_css(t: dict, texture: str, veil: str, button: str, shadow: str) -> str:
    a = t["accent"]
    tints = "".join(
        f".stApp .Label--{k} {{ color: {t[k]}; border-color: rgba({_hex_rgb(t[k])}, .45); background: rgba({_hex_rgb(t[k])}, .10); }} "
        f".stApp .State--{k} {{ color: {t[k]}; border-color: rgba({_hex_rgb(t[k])}, .5); background: rgba({_hex_rgb(t[k])}, .12); "
        f"box-shadow: none; }} " for k in LEVEL_KINDS + ("muted",) if k in t)
    card = (f"background: {t['canvas']} !important; border: 1px solid {t['border']} !important; border-radius: 14px !important; "
            f"box-shadow: {shadow} !important;")
    return (":root { " + " ".join(f"--gh-{k}: {v};" for k, v in t.items()) + " }" + f"""
html, body {{ background: {t['page']}; }}
.stApp {{ color: {t['fg']} !important; background-color: {t['page']} !important;
          background-image: none !important; }}  /* D196: one plain colour, no pattern, continuous under the name */
.stApp::before {{ display: none !important; }}
.stApp [data-testid="stHeader"] {{ background: transparent !important; }}
.stApp p, .stApp li, .stApp span, .stApp b, .stApp strong {{ color: inherit; }}
.stApp .gh-header .logo, .stApp .gh-header .logo * {{ color: {t['fg']} !important; }}
/* D192, D195: Streamlit's wrapper is the header's own height, so it is the one that sticks. It wears the page's own
   background, fixed like the page's, so no box shows, and what scrolls up goes under it; a soft fade below it. */
.stApp [data-testid="stLayoutWrapper"]:has(> .st-key-sl-wallhead) {{ position: sticky; top: 0; z-index: 50;
    height: var(--sl-head); margin: 0 calc(-1 * clamp(16px, 3vw, 48px)); padding: 0 clamp(16px, 3vw, 48px);
    width: calc(100% + 2 * clamp(16px, 3vw, 48px)) !important; max-width: none !important; box-sizing: border-box;
    background: {t['page']}; }}
.stApp [data-testid="stLayoutWrapper"]:has(> .st-key-sl-wallhead)::after {{ content: ""; position: absolute; left: 0;
    right: 0; top: 100%; height: 28px; pointer-events: none;
    background: linear-gradient({t['page']}, rgba({_hex_rgb(t['page'])}, 0)); }}
.stApp .st-key-sl-wallhead {{ height: 100%; justify-content: flex-end; }}
/* D227: To review and Confirmed on the name's line, in its font but smaller; plain words, blue under the pointer */
.stApp .st-key-sl-headrow {{ align-items: flex-end; position: relative; }}
.stApp .st-key-sl-headrow .gh-header {{ padding: 0 0 14px; }}
.stApp .st-key-sl-headrow .gh-right {{ width: 100%; text-align: right; }}
.stApp [data-testid="stLayoutWrapper"]:has(> .st-key-sl-views) {{ position: absolute !important; left: 50%; bottom: 0; transform: translateX(-50%);
    padding-bottom: 19px; z-index: 2; }}  /* in the middle of the page, on the name's line */
.stApp .st-key-sl-views .stButton button {{ background: none !important; border: 0 !important; box-shadow: none !important;
    padding: 0 !important; min-height: 0 !important; color: {t['muted']} !important; }}
.stApp .st-key-sl-views .stButton button p {{ font-family: {DISPLAY} !important; font-size: 14px !important;
    font-weight: 700; letter-spacing: -0.01em; }}
.stApp .st-key-sl-views .stButton button:hover, .stApp .st-key-sl-views .stButton button:hover * {{ color: #2f81f7 !important; }}
/* the style blocks and hidden helpers before the name take no room, so the name is at the very top from the start */
.stApp [data-testid="stElementContainer"]:has(~ [data-testid="stLayoutWrapper"] > .st-key-sl-wallhead) {{
    position: absolute; }}
.stApp .st-key-sl-wallhead .gh-header {{ padding: 0 0 14px; border: 0 !important; box-shadow: none !important; }}
.stApp .logo-oo .oo-frame {{ stroke: {a} !important; }}
.stApp .gh-right {{ color: {t['muted']} !important; }}
.stApp .gh-dot {{ background: {a} !important; box-shadow: 0 0 10px {a}; }}
.stApp .gh-h {{ color: {a} !important; }}
.stApp .gh-blank {{ {card} color: {t['muted']} !important; border-style: dashed !important; }}
.stApp .st-key-gh-tabs {{ border-bottom-color: {t['border']} !important; }}
.stApp .st-key-gh-tabs .stButton button p {{ color: {t['muted']} !important; }}
.stApp .st-key-gh-tabs .stButton button:hover p {{ color: {t['fg']} !important; }}
.stApp .st-key-gh-tabs .stButton button[kind="primary"], .stApp .st-key-gh-tabs [data-testid="stBaseButton-primary"] {{
    border-bottom-color: {a} !important; box-shadow: 0 10px 18px -12px {a} !important; }}
.stApp .st-key-gh-tabs .stButton button[kind="primary"] p {{ color: {t['fg']} !important; }}
.stApp .st-key-gh-tabs button code {{ color: {t['fg']} !important; background: {t['subtle']} !important; border: 1px solid {t['border']}; }}
.stApp .wall-photo {{ {card} color: {t['fg']} !important; }}
.stApp .wall-photo .meta, .stApp .sl-crack .meta {{ border-top-color: {t['border']} !important; color: {t['muted']} !important; }}
.stApp .wall-photo .num, .stApp .sl-crack .num {{ color: {t['fg']} !important; }}
.stApp [class*="st-key-card-"]:hover .wall-photo {{ border-color: {a} !important; box-shadow: 0 18px 40px rgba(0,0,0,.25), 0 0 0 1px {a} !important; }}
.stApp .st-key-sl-window {{ background: {t['solid']} !important; border: 1px solid {t['border-strong']} !important; border-radius: 16px !important; }}
.stApp .st-key-sl-overlay {{ background: {veil} !important; }}
.stApp .Box, .stApp .d-box, .stApp details.more {{ background: {t['canvas']} !important; border-color: {t['border']} !important; border-radius: 12px !important; }}
.stApp .Box-header, .stApp .d-box > p:first-child {{ border-bottom-color: {t['border']} !important; }}
.stApp details.more > summary {{ color: {t['fg']} !important; }}
.stApp details.more > summary::before {{ color: {a} !important; }}
.stApp .d-title, .stApp .d-val, .stApp .d-line {{ color: {t['fg']} !important; }}
.stApp .d-lab, .stApp .d-sub, .stApp .d-note, .stApp .d-num {{ color: {t['muted']} !important; }}
.stApp .d-red {{ color: {t['danger']} !important; }}
.stApp .d-grid, .stApp .d-grid > div, .stApp .d-cell {{ border-color: {t['border']} !important; }}
.stApp a, .stApp .d-back {{ color: {a} !important; }}
.stApp .stButton button {{ background: {t['solid']} !important; color: {t['fg']} !important; border: 1px solid {t['border-strong']} !important;
    border-radius: 999px !important; }}
.stApp .stButton button p {{ color: {t['fg']} !important; }}
.stApp .stButton button:hover {{ border-color: {a} !important; }}
.stApp .st-key-gh-tabs .stButton button {{ background: transparent !important; border: none !important; border-radius: 0 !important; }}
.stApp .stButton button[kind="primary"]:not(.st-key-gh-tabs *) {{ background: {button} !important; border-color: {button} !important; }}
.stApp .stButton button[kind="primary"]:not(.st-key-gh-tabs *) p {{ color: {"#04222a" if button == ACCENT_DARK else "#ffffff"} !important; }}
.stApp .gh-footer {{ color: {t['muted']} !important; border-top-color: {t['border']} !important; }}
.stApp .sl-alert {{ color: #fff; background: {t['danger']}; border: 1px solid {t['danger']}; border-radius: 12px; }}
.stApp .sl-alert.cause {{ background: {t['severe']}; border-color: {t['severe']}; }}
.stApp iframe {{ border-radius: 14px !important; }}
.stApp [data-testid="stDeckGlJsonChart"], .stApp [data-testid="stDeckGlJsonChart"] > div {{ border-radius: 14px; overflow: hidden; }}
{tints}""")


def wall_css() -> str:
    """The expert wall in light and dark mode (menu, top right); its look is wall_look.py since D252."""
    from app import wall_look
    light = _wall_css(VSCODE_LIGHT, LIGHT_CONCRETE, "rgba(248, 248, 248, .35)", ACCENT_LIGHT,  # D162: the phone's blue
                        "0 8px 24px rgba(0, 0, 0, .10)")
    dark = _wall_css(VSCODE_DARK, CONCRETE, "rgba(24, 24, 24, .25)", ACCENT_DARK, "0 12px 32px rgba(0, 0, 0, .45)")
    return ("<style>" + _scoped(light, 'html:not([data-sl-mode="dark"])') + _scoped(dark, 'html[data-sl-mode="dark"]')
            + ".stApp .st-key-sl_mode { display: none; }" + wall_look.css() + "</style>")


# D160: pictures on the expert's wall come in as they scroll into view, like the reference portfolio's "scroll
# transition fade" (nachomonereo.com, Cargo): below the screen a picture waits 40 px lower and clear; in view it rises
# and fades in (transform 1 s, opacity 0.8 s, ease-in-out). What is on screen at load never waits; "reduce motion" turns
# it off; a picture once shown stays shown when the wall refreshes (it is remembered by its own key).
REVEAL_CSS = """
.sl-rail { position: fixed; right: 16px; top: 22vh; height: 56vh; width: 0; border-left: 2px dotted rgba(160,170,184,.5);
  z-index: 60; pointer-events: none; }
.sl-rail i { position: absolute; left: -8px; top: 0; width: 14px; height: 14px; background: #eef1f5;
  transform: translateY(-50%); transition: top .12s linear; }
html:not([data-sl-mode="dark"]) .sl-rail { border-left-color: rgba(40,48,58,.35); }
html:not([data-sl-mode="dark"]) .sl-rail i { background: #14181d; }
@media (max-width: 640px) { .sl-rail { right: 6px; } }
.sl-rv { transition: transform 1s ease-in-out, opacity .8s ease-in-out; }
.sl-rv.sl-below { opacity: 0; transform: translateY(40px); }
@media (prefers-reduced-motion: reduce) { .sl-rv, .sl-rv.sl-below { transition: none; opacity: 1; transform: none; } }
"""
REVEAL_SELECTORS = ('.st-key-gh-cards [class*="st-key-card-"]', ".wo-row", "img.d-photo", ".sl-crack",
                    '.st-key-sl-window [data-testid="stElementContainer"]',
                    '.st-key-sl-window [data-testid="stExpander"]')
REVEAL_JS = """
export default function () {
  if (window.__slReveal) return;
  window.__slReveal = true;
  // D170: a dotted rail at the right with a square that follows the scroll, as on sui.io
  const rail = document.createElement('div'); rail.className = 'sl-rail'; rail.setAttribute('aria-hidden', 'true');
  rail.innerHTML = '<i></i>'; document.body.appendChild(rail);
  const dot = rail.firstChild;
  const follow = (e) => {
    const t = e && e.target && e.target.scrollHeight ? e.target : (document.querySelector('[data-testid="stMain"]') || document.scrollingElement);
    if (!t || t.scrollHeight <= t.clientHeight + 4) return;
    dot.style.top = Math.round(100 * t.scrollTop / (t.scrollHeight - t.clientHeight)) + '%';
  };
  document.addEventListener('scroll', follow, true); follow();
  // D195: an opened case keeps its title, level and tab names at the top of its panel; the tabs sit just under the
  // title, so the panel learns the title's height and its own colour (the pinned parts wear it, nothing shows through)
  const pin = () => {
    const win = document.querySelector('.st-key-sl-window'), head = document.querySelector('.st-key-sl-casehead');
    if (!win || !head || head.__slPinned) return;
    head.__slPinned = true;
    const bg = getComputedStyle(win).backgroundColor;
    win.style.setProperty('--sl-win-bg', bg && bg !== 'rgba(0, 0, 0, 0)' ? bg : '#000');
    win.style.setProperty('--sl-pad', getComputedStyle(win).paddingTop);
    const size = () => win.style.setProperty('--sl-ch', head.parentElement.offsetHeight + 'px');
    new ResizeObserver(size).observe(head); size();
  };
  pin(); new MutationObserver(pin).observe(document.body, {childList: true, subtree: true});
  // D252: the risk matrix under the pointer opens downward when its row is near the top, so it is never cut
  document.addEventListener('pointerover', (e) => {
    const row = e.target.closest && e.target.closest('[class*="st-key-card-"]');
    if (!row) return;
    const b = row.getBoundingClientRect(), pop = row.querySelector('.mx-pop'), h = (pop && pop.offsetHeight) || 430;  // D285: as wide as the case, never cut
    const down = window.innerHeight - b.bottom >= Math.min(h, b.top - 90) || b.top - 90 < h;
    row.dataset.mxDown = down ? '1' : '0';
    row.style.setProperty('--mx-cut', Math.max(0, Math.round(b.bottom + h + 4 - window.innerHeight)) + 'px');
  }, {passive: true});
  if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  // D252: a very large, very light green glow behind the page that drifts slowly after the mouse
  const glow = document.createElement('div'); glow.className = 'sl-glow'; glow.setAttribute('aria-hidden', 'true');
  let gx = null, gy = 0, tx = 0, ty = 0, moving = false;
  const drift = () => {
    const app = document.querySelector('.stApp');
    if (app && glow.parentNode !== app) app.appendChild(glow);
    gx += (tx - gx) * 0.05; gy += (ty - gy) * 0.05;
    glow.style.transform = 'translate(' + gx.toFixed(1) + 'px,' + gy.toFixed(1) + 'px)';
    moving = Math.abs(tx - gx) + Math.abs(ty - gy) > 0.5;
    if (moving) requestAnimationFrame(drift);
  };
  document.addEventListener('pointermove', (e) => {
    if (e.pointerType === 'touch') return;
    tx = e.clientX; ty = e.clientY;
    if (gx === null) { gx = tx; gy = ty; }
    if (!moving) { moving = true; requestAnimationFrame(drift); }
  }, {passive: true});
  const SEL = __SEL__, seen = new Set();
  const keyOf = (el) => {
    const k = [...el.classList].find((c) => c.indexOf('st-key-') === 0);
    if (k) return k;
    const img = el.tagName === 'IMG' ? el : el.querySelector('img');
    if (img && img.src) return 'img:' + img.src.length + ':' + img.src.slice(-48);
    return 'txt:' + (el.textContent || '').trim().slice(0, 80);
  };
  const io = new IntersectionObserver((list) => list.forEach((en) => {
    if (!en.isIntersecting) return;
    en.target.classList.remove('sl-below'); seen.add(en.target.__slKey); io.unobserve(en.target);
  }), {rootMargin: '0px 0px -8% 0px', threshold: 0.05});
  const scan = () => document.querySelectorAll(SEL).forEach((el) => {
    if (el.__slKey) return;
    el.__slKey = keyOf(el); el.classList.add('sl-rv');
    if (seen.has(el.__slKey)) return;
    const r = el.getBoundingClientRect();
    if (r.top < window.innerHeight * 0.92 && r.bottom > 0) { seen.add(el.__slKey); return; }  // on screen at load
    el.classList.add('sl-below'); io.observe(el);
  });
  scan();
  new MutationObserver(scan).observe(document.body, {childList: true, subtree: true});
}
""".replace("__SEL__", json.dumps(", ".join(REVEAL_SELECTORS)))
