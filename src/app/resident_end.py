"""Luis, 14 Dec 2026: the end of the resident's page. One clear summary, what to do now, the expert's answer as it
comes (feedback.py), the summary to keep as a picture or a PDF, to share, and "Done".

The picture and the PDF are made on this laptop from the resident's own result and go only to the resident's phone
(rule 9: the photo is theirs). The status link carries the case's code only, never the photo or the place. Never
"safe", never a clearance (rule 1); nothing here changes a level (rule 5)."""

from __future__ import annotations

import io
import time
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

VENDOR = Path(__file__).parent / "vendor"
W, PAD = 1080, 72
INK, MUTED, LINE, ACCENT = (31, 36, 48), (95, 102, 114), (225, 227, 230), (12, 154, 171)
NOT_A_CHECK = "Not a safety check. It never says a building is safe. An expert decides."
SHARE_JS = """
export default function (component) {
  const {parentElement: root, data} = component;
  let b = root.querySelector('button');
  if (!b) { b = document.createElement('button'); b.type = 'button'; root.appendChild(b); }
  b.className = 'sl-share'; b.textContent = data.label || 'Share';
  b.onclick = async () => {
    try {
      const bin = atob(data.jpg), u8 = new Uint8Array(bin.length);
      for (let i = 0; i < bin.length; i++) u8[i] = bin.charCodeAt(i);
      const file = new File([u8], data.name || 'second-look.jpg', {type: 'image/jpeg'});
      if (navigator.canShare && navigator.canShare({files: [file]})) { await navigator.share({files: [file], title: data.title, text: data.text}); return; }
      if (navigator.share) { await navigator.share({title: data.title, text: data.text, url: data.url || undefined}); return; }
      const a = document.createElement('a'); a.href = URL.createObjectURL(file); a.download = file.name; a.click();
    } catch (e) { if (e && e.name !== 'AbortError') console.warn('share:', e); }
  };
  return () => {};
}
"""


@lru_cache(maxsize=32)
def _font(px: int, weight: int = 400, mono: bool = False) -> ImageFont.FreeTypeFont:
    f = ImageFont.truetype(str(VENDOR / ("jetbrainsmono-latin.woff2" if mono else "inter-latin.woff2")), px)
    if not mono:
        try:
            f.set_variation_by_axes([weight])
        except (OSError, ValueError):
            pass
    return f


def _rgb(hex_: str) -> tuple[int, int, int]:
    h = hex_.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def _wrap(draw: ImageDraw.ImageDraw, text: str, font, width: int) -> list[str]:
    out, line = [], ""
    for w in str(text).split():
        t = (line + " " + w).strip()
        if draw.textlength(t, font=font) <= width or not line:
            line = t
        else:
            out.append(line)
            line = w
    return out + ([line] if line else [])


def summary(result, status: dict | None = None, link: str | None = None) -> dict:
    """What the end card, the picture and the PDF say: the level in plain words, what to do, the status."""
    from app.core import told
    from app.theme import PHONE_TOKENS
    from app.verdict import PLAIN, answer, expert, tone
    level = (result.triage or {}).get("level")
    key = answer(result.statement, level)
    head, line = PLAIN[key]
    when = time.strftime("%d %b %Y, %H:%M", time.localtime(result.received_at)) if getattr(result, "received_at", None) else time.strftime("%d %b %Y")
    return {"level": key, "head": head, "line": line, "colour": PHONE_TOKENS.get(tone(key), PHONE_TOKENS["muted"]),
            "number": result.wall_number, "when": when, "todo": [expert(t) for t in (told(result) or []) if t],
            "status": status or {}, "link": link}


def picture(s: dict, photo: Image.Image | None = None) -> bytes:
    """The summary as one tall JPEG, to keep on the phone or to show someone."""
    img = Image.new("RGB", (W, 5200), "white")
    d = ImageDraw.Draw(img)
    x, y, w = PAD, PAD, W - 2 * PAD
    d.text((x, y), "Second Look", font=_font(40, 700), fill=INK)
    d.text((W - PAD, y + 10), s["when"], font=_font(26, mono=True), fill=MUTED, anchor="ra")
    y += 100
    c = _rgb(s["colour"])
    d.rectangle((x, y + 4, x + 26, y + 30), fill=c)
    d.text((x + 42, y), s["level"].upper(), font=_font(30, mono=True), fill=c)
    y += 64
    for t in _wrap(d, s["head"], _font(68, 600), w):
        d.text((x, y), t, font=_font(68, 600), fill=INK)
        y += 78
    y += 8
    for t in _wrap(d, s["line"], _font(36), w):
        d.text((x, y), t, font=_font(36), fill=MUTED)
        y += 50
    y += 28
    if photo is not None:
        p = photo.convert("RGB")
        p.thumbnail((w, 760))
        img.paste(p, (x + (w - p.width) // 2, y))
        d.rectangle((x + (w - p.width) // 2, y, x + (w + p.width) // 2 - 1, y + p.height - 1), outline=LINE, width=2)
        y += p.height + 44

    def eyebrow(t):
        nonlocal y
        d.line((x, y, W - PAD, y), fill=LINE, width=2)
        y += 26
        d.text((x, y), t.upper(), font=_font(26, mono=True), fill=ACCENT)
        y += 52
    st_ = s.get("status") or {}
    if st_.get("head"):
        eyebrow("Status")
        for t in _wrap(d, st_["head"], _font(40, 600), w):
            d.text((x, y), t, font=_font(40, 600), fill=INK)
            y += 50
        for t in _wrap(d, st_.get("line", ""), _font(32), w):
            d.text((x, y), t, font=_font(32), fill=MUTED)
            y += 44
        for _, words, done in st_.get("asks") or []:
            for i, t in enumerate(_wrap(d, ("✓ " if done else "→ ") + words, _font(32), w - 20)):
                d.text((x + 20, y), t, font=_font(32), fill=INK)
                y += 44
        y += 24
    if s["todo"]:
        eyebrow("What you can do now")
        for n, step in enumerate(s["todo"], 1):
            d.text((x, y), f"{n}", font=_font(32, mono=True), fill=ACCENT)
            for t in _wrap(d, step, _font(34), w - 56):
                d.text((x + 56, y), t, font=_font(34), fill=INK)
                y += 46
            y += 14
        y += 12
    eyebrow("Your case")
    code = f"Case #{s['number']:03d}" if s.get("number") else "Not shared"
    d.text((x, y), code, font=_font(34, 600), fill=INK)
    y += 50
    if s.get("link"):
        from app.core import make_qr
        q = make_qr(s["link"]).convert("RGB")
        q.thumbnail((220, 220))
        img.paste(q, (W - PAD - q.width, y - 60))
        for t in _wrap(d, "The expert's answer, when it comes: scan the code, or open " + s["link"], _font(28), w - 260):
            d.text((x, y), t, font=_font(28), fill=MUTED)
            y += 40
        y = max(y, y + 0)
        y += 120
    for t in _wrap(d, NOT_A_CHECK, _font(26), w):
        d.text((x, y), t, font=_font(26), fill=MUTED)
        y += 38
    y += PAD
    buf = io.BytesIO()
    img.crop((0, 0, W, min(y, img.height))).save(buf, "JPEG", quality=88)
    return buf.getvalue()


def pdf(jpg: bytes) -> bytes:
    """The same summary as a one-page PDF."""
    buf = io.BytesIO()
    Image.open(io.BytesIO(jpg)).convert("RGB").save(buf, "PDF", resolution=130)
    return buf.getvalue()


def steps_html(steps: list) -> str:
    """The way of a case as three dots on a line: done, now, still to come."""
    import html
    return '<ol class="end-steps">' + "".join(
        f'<li class="{html.escape(state)}"><b></b><span>{html.escape(name)}</span></li>' for name, state in steps) + "</ol>"


def status_html(st_: dict) -> str:
    import html
    esc = html.escape
    asks = "".join(f'<li class="{"ok" if done else ""}">{esc(words)}</li>' for _, words, done in st_.get("asks") or [])
    return (f'<div class="end-status end-{esc(st_.get("stage", ""))}">' + steps_html(st_.get("steps") or [])
            + f'<p class="end-head">{esc(st_.get("head", ""))}</p><p class="end-line">{esc(st_.get("line", ""))}</p>'
            + (f'<ul class="end-asks">{asks}</ul>' if asks else "") + "</div>")


def todo_html(todo: list[str]) -> str:
    import html
    if not todo:
        return ""
    return ('<p class="m-head">What you can do now</p><ol class="end-todo">'
            + "".join(f"<li>{html.escape(t)}</li>" for t in todo) + "</ol>")
