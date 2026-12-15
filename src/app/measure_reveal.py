"""The measuring moment on the resident's phone (D157): over their own photo, a scan line sweeps, the bank card's
corners lock on, the crack is traced along its line and the width counts up to the same rounded number as the
verdict card (verdict.width_words). It only shows what the app already found: no number, no level is made here.
With "reduce motion" the end state is shown at once. Spec: spec/features/two_readers.md."""

from __future__ import annotations

import base64
import html
import json

from app.verdict import width_words

HEIGHT = 380  # px of the frame on the phone page

PAGE = """<!doctype html><html><head><meta charset="utf-8"><style>
html,body{margin:0;height:100%;background:transparent;font:600 15px -apple-system,BlinkMacSystemFont,"SF Pro Display","Segoe UI","Noto Sans",Helvetica,Arial,sans-serif}
#f{position:relative;height:100%;border-radius:12px;overflow:hidden;background:#050607}
canvas{position:absolute;inset:0;width:100%;height:100%}
#tag{position:absolute;left:12px;bottom:12px;max-width:calc(100% - 80px);box-sizing:border-box;display:flex;gap:10px;align-items:center;padding:8px 14px;border-radius:4px;
 background:rgba(8,10,13,.82);color:#eef1f5;border:1px solid rgba(255,255,255,.14);opacity:0;transition:opacity .3s ease}
#tag b{font-size:clamp(15px,5vw,22px);white-space:nowrap;letter-spacing:-.01em;font-variant-numeric:tabular-nums;color:#fff}
#tag small{font-size:12px;font-weight:600;letter-spacing:.08em;text-transform:uppercase;color:#22d3ee}
#again{position:absolute;right:12px;bottom:12px;min-height:40px;padding:0 14px;border-radius:4px;border:1px solid rgba(255,255,255,.2);
 background:rgba(8,10,13,.82);color:#eef1f5;font:inherit;font-size:20px;min-width:44px;cursor:pointer;opacity:0;transition:opacity .3s ease}
</style></head><body><div id="f" role="img" aria-label="__ALT__"><canvas id="c"></canvas>
<div id="tag"><small id="st">Scanning</small><b id="w"></b></div><button id="again" type="button" aria-label="__AGAIN__" title="__AGAIN__">↻</button></div>
<script>
const D = __DATA__;
const cv = document.getElementById('c'), g = cv.getContext('2d'), img = new Image();
const calm = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
const tag = document.getElementById('tag'), wEl = document.getElementById('w'), stEl = document.getElementById('st'), again = document.getElementById('again');
const ease = (t) => t < 0 ? 0 : t > 1 ? 1 : 1 - Math.pow(1 - t, 3);
let t0 = 0, box = null;
function fit() {
  const r = window.devicePixelRatio || 1, W = cv.clientWidth, H = cv.clientHeight;
  cv.width = W * r; cv.height = H * r; g.setTransform(r, 0, 0, r, 0, 0);
  const k = Math.min(W / img.width, H / img.height), w = img.width * k, h = img.height * k;
  box = {x: (W - w) / 2, y: (H - h) / 2, w, h, W, H};
}
const P = (p) => [box.x + p[0] * box.w, box.y + p[1] * box.h];
function frame(now) {
  const t = calm ? 99 : (now - t0) / 1000;
  g.clearRect(0, 0, box.W, box.H);
  g.drawImage(img, box.x, box.y, box.w, box.h);
  g.fillStyle = 'rgba(5,6,7,' + (0.35 * (1 - ease((t - 2.6) / .6))) + ')'; g.fillRect(box.x, box.y, box.w, box.h);
  if (t < 1.3) {  // the scan line
    const y = box.y + ease(t / 1.2) * box.h, grad = g.createLinearGradient(0, y - 70, 0, y);
    grad.addColorStop(0, 'rgba(34,211,238,0)'); grad.addColorStop(1, 'rgba(34,211,238,.35)');
    g.fillStyle = grad; g.fillRect(box.x, y - 70, box.w, 70); g.fillStyle = '#22d3ee'; g.fillRect(box.x, y - 2, box.w, 2);
  }
  if (D.card) {  // the card's corners lock on
    const a = ease((t - .7) / .5); if (a > 0) {
      const c = D.card.map(P), cx = c.reduce((s, p) => s + p[0], 0) / 4, cy = c.reduce((s, p) => s + p[1], 0) / 4, s = 1 + (1 - a) * .6;
      g.strokeStyle = 'rgba(34,211,238,' + a + ')'; g.lineWidth = 3; g.lineCap = 'round';
      c.forEach((p, i) => {
        const x = cx + (p[0] - cx) * s, y = cy + (p[1] - cy) * s, n1 = c[(i + 1) % 4], n0 = c[(i + 3) % 4], arm = 16;
        [n1, n0].forEach((q) => { const dx = q[0] - p[0], dy = q[1] - p[1], L = Math.hypot(dx, dy) || 1; g.beginPath(); g.moveTo(x, y); g.lineTo(x + dx / L * arm, y + dy / L * arm); g.stroke(); });
      });
    }
  }
  const lines = D.lines || [], grow = ease((t - 1.1) / 1.2);
  if (grow > 0) lines.forEach((ln) => {  // the crack, traced along its line
    const n = Math.max(2, Math.round(ln.length * grow)); g.lineJoin = 'round'; g.lineCap = 'round';
    [['rgba(255,255,255,.9)', 6], ['#ff2d95', 3]].forEach(([col, lw]) => {
      g.strokeStyle = col; g.lineWidth = lw; g.beginPath(); ln.slice(0, n).forEach((p, i) => { const q = P(p); i ? g.lineTo(q[0], q[1]) : g.moveTo(q[0], q[1]); }); g.stroke();
    });
    if (grow < 1) { const q = P(ln[n - 1]); g.fillStyle = '#fff'; g.beginPath(); g.arc(q[0], q[1], 5, 0, 7); g.fill(); }
  });
  const shown = t > .2;
  tag.style.opacity = shown ? 1 : 0;
  if (t < 1.1) stEl.textContent = 'Scanning';
  else if (t < 2.3) stEl.textContent = D.card ? 'Card found · tracing' : 'Tracing';
  else stEl.textContent = D.done;
  if (D.width !== null) {
    const v = D.width * ease((t - 2.1) / .8);
    wEl.textContent = t < 2.1 ? '' : (D.approx ? '≈ ' : '') + v.toFixed(D.width < 0.1 ? 2 : 1) + ' mm';
  }
  if (t < 3.2) requestAnimationFrame(frame); else { if (D.width !== null) wEl.textContent = D.words; again.style.opacity = calm ? 0 : 1; }
}
function play() { again.style.opacity = 0; t0 = performance.now(); requestAnimationFrame(frame); }
again.onclick = play;
img.onload = () => { fit(); play(); };
window.addEventListener('resize', () => { if (img.width) { fit(); requestAnimationFrame(frame); } });
img.src = D.photo;
</script></body></html>"""


def payload(photo_jpeg: bytes, lines: list, card: list | None, width_mm: float | None, estimated: bool = False) -> dict:
    """What the frame draws, in the photo's own coordinates divided by its size (0 to 1)."""
    ok = lambda p: isinstance(p, (list, tuple)) and len(p) >= 2 and all(isinstance(v, (int, float)) for v in p[:2])  # noqa: E731
    clean = [[[round(float(p[0]), 5), round(float(p[1]), 5)] for p in ln if ok(p)] for ln in lines or []]
    words = width_words(width_mm)
    return {"photo": "data:image/jpeg;base64," + base64.b64encode(photo_jpeg).decode(),
            "lines": [ln for ln in clean if len(ln) >= 2],
            "card": [[round(float(p[0]), 5), round(float(p[1]), 5)] for p in card] if card and len(card) == 4 else None,
            "width": None if not words else round(float(width_mm), 2 if width_mm < 0.1 else 1),
            "approx": bool(estimated and words), "words": ("≈ " if estimated and words else "") + words,
            "done": "Measured" if words and not estimated else "Estimated" if words else "Crack traced"}


def page_html(data: dict) -> str:
    alt = "Your photo: the crack traced" + (f", {data['words']}" if data.get("words") else "")
    js = json.dumps(data).replace("</", "<\\/")  # nothing in the data can close the script
    return PAGE.replace("__AGAIN__", html.escape(data.get("again") or "Replay", quote=True)).replace("__ALT__", html.escape(alt, quote=True)).replace("__DATA__", js)


def from_result(result) -> dict | None:
    """The frame's data from an analysed result; None when there is no traced crack to show."""
    from app import crack_view
    photo = getattr(result, "photo", None)
    if photo is None:
        return None
    try:
        vd = crack_view.view_data(result)
    except Exception:  # noqa: BLE001 - the moment is decoration: never break the answer for it
        return None
    if not vd or not vd.get("line"):
        return None
    W, H = photo.size
    card = getattr(result, "card", None)
    corners = None
    if card is not None and getattr(card, "corners_px", None) is not None:
        corners = [[float(x) / W, float(y) / H] for x, y in card.corners_px]
    width, estimated = None, False
    c = getattr(result, "crack", None)
    if getattr(result, "measured", False) and c is not None and getattr(c, "found", False):
        width = c.width_max_mm
    elif ((getattr(result, "scale_estimate", None) or {}).get("crack") or {}).get("width_max_mm") is not None:
        width, estimated = result.scale_estimate["crack"]["width_max_mm"], True
    lines = [[p[0], p[1]] for p in vd["line"]]
    return payload(crack_view.photo_jpeg(photo, 1200), [lines], corners, width, estimated)
