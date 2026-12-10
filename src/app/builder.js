// The building, drawn tap by tap (spec/features/building_builder.md). No library, no network: one canvas and SVG.
// The drawings are in builder_art.js (joined to this file by builder.py).
// The resident only shows what they see. Sizes are never asked; the drawing is not to scale.
const FLOOR_M = 3;  // drawing only
const MAX_FLOORS = 30, MAX_UNDER = 6;

// the app's own font and colours (theme.py): the --gh- values follow the page, so light and dark both fit
const CSS = `
.bb{--fg:var(--gh-fg,#eef1f5);--mut:var(--gh-muted,#9aa3af);--bd:var(--gh-border-strong,rgba(255,255,255,.2));--ac:var(--gh-accent,#22d3ee);--on:#04222a;--tile:#1f242c;--pic:#161d26;
font-family:-apple-system,BlinkMacSystemFont,"SF Pro Display","Segoe UI","Noto Sans",Helvetica,Arial,sans-serif;color:var(--fg);background:var(--gh-canvas,rgba(24,28,34,.84));border:1px solid rgba(255,255,255,.08);border-radius:22px;overflow:hidden;box-shadow:0 10px 30px rgba(0,0,0,.3);-webkit-user-select:none;user-select:none}
.bb.lite{--on:#fff;--tile:#fff;--pic:#eaf1f6;border-color:rgba(255,255,255,.75)}
.bb *{box-sizing:border-box}
.bb .stage{display:grid;grid-template-columns:1.25fr 1fr;border-bottom:1px solid var(--bd);background:var(--pic)}
.bb .pane{position:relative;height:250px}
.bb .pane+.pane{border-left:1px solid var(--bd)}
.bb .pane canvas{width:100%;height:100%;display:block;touch-action:none}
.bb .tag{position:absolute;left:10px;top:7px;font-size:13px;font-weight:600;color:var(--mut);pointer-events:none}
.bb .chap{display:grid;grid-template-columns:repeat(5,1fr);gap:6px;padding:14px 18px 0}
.bb .chap span{font-size:12px;font-weight:600;color:var(--mut);text-align:center}
.bb .chap i{display:block;height:6px;border-radius:4px;background:var(--bd);overflow:hidden;margin-bottom:4px}
.bb .chap i b{display:block;height:100%;background:var(--ac)}
.bb .chap .now{color:var(--ac)}
.bb .q{padding:14px 18px 18px}
.bb .head{display:flex;align-items:center;gap:10px;margin-bottom:12px}
.bb h2{font-family:inherit;font-size:25px;line-height:1.2;letter-spacing:-.015em;margin:0;flex:1;font-weight:600;color:var(--fg);padding:0}
.bb .say,.bb .back{width:48px;height:48px;flex:none;border-radius:50%;border:1px solid var(--bd);background:var(--tile);color:var(--fg);cursor:pointer;display:grid;place-items:center}
.bb .grid{display:grid;grid-template-columns:1fr 1fr;gap:10px}
.bb .pic{border-radius:16px;border:2px solid var(--bd);background:var(--tile);color:var(--fg);font-family:inherit;font-size:16px;line-height:1.2;font-weight:600;cursor:pointer;padding:0 0 10px;display:flex;flex-direction:column;align-items:center;gap:9px;text-align:center;overflow:hidden}
.bb .pic:active,.bb .pic.on{border-color:var(--ac)}
.bb .pic svg{width:100%;height:auto;display:block}
.bb .pic span{padding:0 7px}
.bb .pic.on{position:relative}
.bb .pic.on::after{content:"✓";position:absolute;right:8px;top:8px;width:34px;height:34px;border-radius:50%;background:var(--ac);color:var(--on);font-size:22px;line-height:34px}
.bb .go{width:100%;min-height:58px;border-radius:999px;border:0;background:var(--ac);color:var(--on);font-family:inherit;font-size:18px;font-weight:700;cursor:pointer;margin-top:12px}
.bb .go:disabled{opacity:.3}
.bb .plain{width:100%;min-height:52px;border-radius:999px;border:1px solid var(--bd);background:var(--tile);color:var(--fg);font-family:inherit;font-size:16px;font-weight:600;cursor:pointer;margin-top:10px}
.bb .skip{width:100%;min-height:48px;border:0;background:none;color:var(--ac);font-family:inherit;font-size:16px;font-weight:600;cursor:pointer;margin-top:6px}
.bb .chips{display:grid;grid-template-columns:repeat(4,1fr);gap:8px;margin-bottom:10px}
.bb .chips button{min-height:56px;border:3px solid transparent;border-radius:14px;font-family:inherit;font-size:14px;font-weight:700;color:#14181d;cursor:pointer;padding:4px}
.bb .frommap{margin:0 0 10px;padding:8px 10px;border-left:3px solid var(--ac);background:var(--tile);font-size:14px;color:var(--fg)}.bb .sv{margin:0 0 12px}.bb .sv img{display:block;width:100%;aspect-ratio:16/10;object-fit:cover;border:1px solid var(--bd)}.bb .sv figcaption{font-size:12px;color:var(--mut);margin-top:4px}
.bb .chips .on{border-color:var(--fg);box-shadow:0 0 0 2px var(--ac)}
.bb .small{font-size:13px;line-height:1.45;color:var(--mut);margin:12px 0 0}
.bb .size{display:flex;align-items:center;gap:12px;margin:12px 2px 0;font-size:16px;font-weight:700;color:var(--fg)}
.bb .size input{flex:1;height:44px;margin:0;padding:0;border:0;background:none;accent-color:var(--ac)}
.bb input{width:100%;height:54px;border-radius:12px;border:1px solid var(--bd);background:var(--tile);color:var(--fg);font-family:inherit;font-size:17px;padding:0 14px;margin-top:10px}
.bb .draw{display:block;width:100%;border-radius:16px;background:var(--pic);touch-action:manipulation;border:1px solid var(--bd)}
.bb canvas.draw{height:330px;touch-action:none}
.bb .num{font-size:18px;font-weight:600;text-align:center;margin:0 0 8px}
.bb .num b{font-size:34px;color:var(--ac);margin:0 4px 0 12px}
.bb .chain{display:grid;gap:10px}
.bb .card{display:grid;gap:8px;border:1px solid var(--bd);background:var(--tile);border-radius:16px;padding:10px}
.bb .card canvas,.bb .card svg{width:100%;height:190px;border-radius:10px;background:var(--pic)}
.bb .card b{display:block;font-size:18px;font-weight:600;margin-bottom:3px}.bb .card span{display:block;font-size:15px;color:var(--fg);line-height:1.45}
.bb .card i{font-style:normal;color:var(--mut);font-size:13px;display:inline-block;min-width:78px}
.bb .one{display:grid;grid-template-columns:120px 1fr;gap:12px;align-items:center;margin-bottom:10px;font-size:18px}.bb .one svg{width:100%;border-radius:12px;border:1px solid var(--bd)}
.bb .card em{font-style:normal;color:var(--ac);font-size:13px}
.bb .msg{color:var(--gh-attention,#ffb224);font-size:16px;font-weight:600;margin-top:10px;min-height:20px}
.bb button:focus-visible{outline:3px solid var(--ac);outline-offset:2px}
@media (max-width:360px){.bb .pane{height:210px}.bb h2{font-size:21px}}
/* D170: after sui.io: square boxes, thin rules, a numbered head in mono, line drawings on the page's own ground */
.bb{--mono:-apple-system,BlinkMacSystemFont,"SF Pro Display","Segoe UI","Noto Sans",Helvetica,Arial,sans-serif;--tile:#0b0d11;--pic:#0b0d11;background:#07080b;border:1px solid rgba(255,255,255,.16);border-radius:4px;box-shadow:none}
.bb.lite{--tile:#fbfcfd;--pic:#fbfcfd;--fg:var(--gh-fg,#14181d);--mut:var(--gh-muted,#5b6573);--bd:rgba(20,24,30,.18);background:#fff;border-color:rgba(20,24,30,.18)}
.bb .stage{background:var(--pic)}
.bb .chap{gap:4px}
.bb .chap span{font-family:var(--mono);font-size:10.5px;letter-spacing:.08em;text-transform:uppercase;font-weight:500}
.bb .chap i{height:2px;border-radius:0}
.bb .q{position:relative;padding:16px 18px 18px 18px}
.bb .head{gap:12px;padding-bottom:14px;margin-bottom:14px;border-bottom:1px solid var(--bd)}
.bb .head .no{flex:none;min-width:44px;height:44px;display:grid;place-items:center;border:1px solid var(--bd);font-family:var(--mono);font-size:17px;letter-spacing:.04em;color:var(--fg)}
.bb h2{font-family:var(--mono);font-size:19px;line-height:1.35;letter-spacing:.04em;font-weight:500}
.bb .say,.bb .back{border-radius:2px;width:44px;height:44px;background:transparent}
.bb .grid{gap:8px}
.bb .pic{border-radius:2px;border:1px solid var(--bd);background:var(--tile);font-size:14.5px;font-weight:500;gap:0;padding:0;align-items:stretch;text-align:left}
.bb .pic svg{border-bottom:1px solid var(--bd)}
.bb .pic span{padding:9px 10px 10px;line-height:1.3}
.bb .pic.on{border-color:var(--ac);box-shadow:0 0 0 1px var(--ac) inset}
.bb .pic.on::after{content:"";right:8px;top:8px;width:14px;height:14px;border-radius:0;background:var(--ac)}
.bb .go{border-radius:2px;min-height:54px;font-family:var(--mono);font-size:15px;letter-spacing:.06em;text-transform:uppercase;font-weight:600}
.bb .plain{border-radius:2px;min-height:48px;background:transparent;font-size:15px}
.bb .skip{font-family:var(--mono);font-size:13px;letter-spacing:.05em}
.bb .card,.bb .draw,.bb input,.bb .one svg,.bb .chips button{border-radius:2px}
.bb .card canvas,.bb .card svg{border-radius:0}
.bb .one3d{position:relative;gap:14px}.bb .one3d canvas.c-all{height:min(70vh,440px);touch-action:none;cursor:grab}.bb .one3d>.tag{position:absolute;top:18px;left:18px}.bb .one3d>div{border-top:1px solid var(--bd);padding-top:10px}
/* D174: a number, typed with buttons: homes, stairs */
.bb .count{display:grid;grid-template-columns:52px 52px 1fr 52px 52px;gap:6px;margin:4px 0 2px}
.bb .count button{min-height:72px;border:1px solid var(--bd);background:var(--tile);color:var(--fg);font-family:var(--mono);font-size:20px;cursor:pointer;border-radius:2px;padding:0}
.bb .count button:active{border-color:var(--ac)}
.bb .count output{display:flex;flex-direction:column;align-items:center;justify-content:center;border:1px solid var(--ac);min-height:72px;gap:4px}
.bb .count output b{font-family:var(--mono);font-size:42px;font-weight:500;color:var(--ac);line-height:1}
.bb .count output span{font-family:var(--mono);font-size:11px;letter-spacing:.08em;text-transform:uppercase;color:var(--mut)}
`;
const I = {
  here: pic0(rc(0, 0, 160, 120, '#e6f0ff', 'stroke="none"') + `<path d="M80 12c-20 0-34 15-34 33 0 25 34 63 34 63s34-38 34-63c0-18-14-33-34-33z" fill="${C.red}"/><circle cx="80" cy="46" r="13" fill="#fff"/>`),
  type: pic0(rc(0, 0, 160, 120, '#e6f0ff', 'stroke="none"') + rc(14, 34, 132, 52, '#fff', 'rx="9"') + [30, 48, 66, 84, 102, 120].map((x) => rc(x, 44, 10, 10, K.d) + rc(x, 58, 10, 10, K.d)).join('') + rc(48, 72, 64, 8, K.d)),
};
const FORMS = {
  block: [[[-6, -5], [6, -5], [6, 5], [-6, 5]]],
  long: [[[-12, -4], [12, -4], [12, 4], [-12, 4]]],
  ell: [[[-8, -7], [8, -7], [8, 0], [0, 0], [0, 7], [-8, 7]]],
  tee: [[[-9, -7], [9, -7], [9, -1], [3, -1], [3, 8], [-3, 8], [-3, -1], [-9, -1]]],
  you: [[[-9, -7], [9, -7], [9, 7], [4, 7], [4, -1], [-4, -1], [-4, 7], [-9, 7]]],
  court: [[[-9, -8], [9, -8], [9, 8], [-9, 8]], [[-4, -3.5], [4, -3.5], [4, 3.5], [-4, 3.5]]],
  wedge: [[[-8, -7], [8, -7], [8, 1], [-1, 7], [-8, 7]]],
  round: [Array.from({length: 16}, (_, i) => [8 * Math.cos(i * Math.PI / 8 + .2), 8 * Math.sin(i * Math.PI / 8 + .2)])],
};
const FORM_WORDS = {block: 'Block', long: 'Long', ell: 'L', tee: 'T', you: 'U', court: 'With a yard in the middle', wedge: 'Cut corner', round: 'Round'};
const ON_SIDE = Object.keys(NEAR_TONE);
// the order of the questions; a second entry says when one is asked
const FLOW = [['City', [['where'], ['pick'], ['others']]],
  ['Around', [['ground']]],  // D212, D217: the street side and the sides that touch are not asked; OpenStreetMap gives them
  // D180: 'kind' (which one looks most like it) and 'deep' (the side in steps) are no longer asked; D182: nor 'use'; D183: nor 'blocks'; D184: nor 'front'; D185: nor 'uses', nor 'tall'; D186: nor soil, base, roof, stairs, core, start, made; D187: nor nexts; D188: 'added' and 'has' merged into 'past', soil into 'ground'; D189: nor near, nearside, stairsn, part, since, posts; 'others' first. All deleted, not hidden
  // D213: 'room' and 'nearby' are no longer asked; 'side' (inside or outside) instead. What nearby asked (the element, an opening, a joint, sticking, damp, sagging) is asked after the photo (D169)
  // D216: the red flags first (one question, any one is Category 3)
  ['Building', [['alarm'], ['age'], ['built'], ['floors'], ['flats'], ['upper', (S) => S.floors > 1], ['frame'], ['past'], ['state']]],  // D219: 'short' and 'shaking' deleted; the earthquake comes from the place and the date (D215)
  ['Floor', [['level'], ['side'], ['spot', (S) => typeof S.level === 'number']]],
  ['Photo', [['end']]]];
const STEPS = FLOW.flatMap(([, st]) => st);
const chapterOf = (step) => FLOW.findIndex(([, st]) => st.some(([k]) => k === step));
// D161: the short path asks only these; "Tell us more" (S.full) asks everything
// D172: the photo from above answers which building and its street; the map gives the floors when it has them
const SHORT = new Set(['where', 'pick', 'alarm', 'floors', 'flats', 'frame', 'stairsn', 'past', 'state', 'level', 'end']);  // D174: what it is made of, off it
const asked = (S, k) => !(k === 'floors' && S.mapFloors) && (S.full || SHORT.has(k));  // D186: the map's floors are not asked again
const UNNUMBERED = new Set(['pick']);  // D172: the photo from above is part of question 1
// D170: the question's number on the path the resident is on, as the numbered boxes of sui.io
const stepNo = (S) => { let n = 0; for (const [k, ok] of STEPS) { if ((!ok || ok(S)) && asked(S, k) && !UNNUMBERED.has(k)) n++; if (k === S.step) return n; } return n; };
function after(S, step) { for (let i = STEPS.findIndex(([k]) => k === step) + 1; i < STEPS.length; i++) if ((!STEPS[i][1] || STEPS[i][1](S)) && asked(S, STEPS[i][0])) return STEPS[i][0]; return 'end'; }
const PLACED = () => ({street: null, near: [], nearSaid: false, nearAt: {}, touch: [], touchSaid: false, nexts: null, stairs: null, level: null, posts: [], postsSaid: false, spot: null});
const fresh = () => ({step: 'where', trail: [], fromMap: null, outline: null, hole: null, around: [], lat: null, lon: null, from: null, mapFloors: null, mapYear: null, formFrom: null, ground: null, soil: null,
  use: null, blocks: null, age: null, floors: 1, floorsSaid: false, under: 0, floorUse: {}, tall: [], tallSaid: false, added: [], addedSaid: null, base: null, upper: null, roof: null, frame: null,
  has: [], hasSaid: false, past: [], pastSaid: false, alarm: [], alarmSaid: false, state: [], stateSaid: false, room: null,
  kind: null, built: null, front: null, deep: null, people: null, core: null, made: null, dunno: [], others: [], othersSaid: false, full: true,
  flats: null, stairsn: null, hh: null, floorsFrom: null, part: null, start: null, nearby: [], nearbySaid: false, side: null, since: [], sinceSaid: false, ...PLACED()});  // D169  // D158, D161

function centre(poly) {
  let a = 0, x = 0, y = 0;
  poly.forEach((p, i) => { const q = poly[(i + 1) % poly.length], k = p[0] * q[1] - q[0] * p[1]; a += k; x += (p[0] + q[0]) * k; y += (p[1] + q[1]) * k; });
  if (Math.abs(a) < 1e-6) { poly.forEach((p) => { x += p[0]; y += p[1]; }); return [x / poly.length, y / poly.length]; }
  return [x / (3 * a), y / (3 * a)];
}
const radius = (poly) => Math.max(...poly.map((p) => Math.hypot(p[0], p[1])), 1);
// D156: the stairs' size, as the resident drew it: w across, l along, in the plan's units; a small square until resized
const STAIR = {def: .3, min: .12, max: 1.6};  // full width or length, times the building's radius
const stairHalf = (S) => { const r = radius(S.outline), s = S.stairs || {}, d = STAIR.def * r / 2, ok = (v) => typeof v === 'number' && isFinite(v) && v > 0;
  return [ok(s.w) ? s.w / 2 : d, ok(s.l) ? s.l / 2 : d]; };
const stairBox = (S) => { const [a, b] = stairHalf(S), x = S.stairs.x, y = S.stairs.y; return [[x - a, y - b], [x + a, y - b], [x + a, y + b], [x - a, y + b]]; };
// D159: the stairs are one shaft; a floor holds them when their middle is inside it, or when they were placed outside
const stairsOn = (S, i) => !within(S.stairs.x, S.stairs.y, S.outline) || within(S.stairs.x, S.stairs.y, floorPoly(S, i, S.outline));
function within(x, y, poly) {
  let r = false;
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    const [a, b] = poly[i], [c, d] = poly[j];
    if ((b > y) !== (d > y) && x < (c - a) * (y - b) / (d - b) + a) r = !r;
  }
  return r;
}
function nearEdge(x, y, poly, skip = []) {  // skip: sides not to land on (D214: the sides that touch)
  let best = null;
  poly.forEach((p, i) => {
    if (skip.includes(i) && skip.length < poly.length) return;
    const q = poly[(i + 1) % poly.length], dx = q[0] - p[0], dy = q[1] - p[1], L = dx * dx + dy * dy || 1e-9;
    const t = Math.max(0, Math.min(1, ((x - p[0]) * dx + (y - p[1]) * dy) / L)), X = p[0] + t * dx, Y = p[1] + t * dy, d = Math.hypot(x - X, y - Y);
    if (!best || d < best.d) best = {d, x: X, y: Y, i, t};
  });
  return best;
}
// fewer corners, so that one tap takes a whole side: drop a corner that lies nearly on the line of its neighbours
function simple(poly) {
  let p = poly.slice(); const tol = Math.max(.5, radius(poly) * .07);
  for (;;) {
    if (p.length <= 4) return p;
    let best = -1, d = tol;
    p.forEach((c, i) => {
      const a = p[(i + p.length - 1) % p.length], b = p[(i + 1) % p.length], dx = b[0] - a[0], dy = b[1] - a[1], L = dx * dx + dy * dy || 1e-9;
      const s = Math.max(0, Math.min(1, ((c[0] - a[0]) * dx + (c[1] - a[1]) * dy) / L)), e = Math.hypot(c[0] - a[0] - s * dx, c[1] - a[1] - s * dy);
      if (e < d) { d = e; best = i; }
    });
    if (best < 0) return p;
    p.splice(best, 1);
  }
}
// the angle that turns the plan so that the street side is at the bottom of the picture (north up until it is known)
// D175: the direction of the outline's longest side, in radians: the grid under the building follows it
function axisOf(poly) {
  let best = 0, ang = 0;
  (poly || []).forEach((p, i) => { const q = poly[(i + 1) % poly.length], L = Math.hypot(q[0] - p[0], q[1] - p[1]); if (L > best) { best = L; ang = Math.atan2(q[1] - p[1], q[0] - p[0]); } });
  return ang;
}
function turn(S) {
  if (S.street === null || !S.outline) return 0;
  const p = S.outline[S.street], q = S.outline[(S.street + 1) % S.outline.length];
  const dx = q[0] - p[0], dy = q[1] - p[1], m = [(p[0] + q[0]) / 2, (p[1] + q[1]) / 2], L = Math.hypot(dx, dy) || 1;
  let n = [dy / L, -dx / L];
  if (within(m[0] + n[0] * 0.3, m[1] + n[1] * 0.3, S.outline)) n = [-n[0], -n[1]];
  return -Math.PI / 2 - Math.atan2(n[1], n[0]);
}
const rot = (p, a) => [p[0] * Math.cos(a) - p[1] * Math.sin(a), p[0] * Math.sin(a) + p[1] * Math.cos(a)];

const FONT = '-apple-system, "Segoe UI", "Noto Sans", Helvetica, Arial, sans-serif';
// the canvas in the colours of the page
const pen = (g) => (isDark() ? new Proxy(g, {get: (o, k) => (typeof o[k] === 'function' ? o[k].bind(o) : o[k]), set: (o, k, v) => { o[k] = k === 'fillStyle' || k === 'strokeStyle' ? tint(v) : v; return true; }}) : g);
function ctxOf(cv) {
  const r = window.devicePixelRatio || 1, w = cv.clientWidth || 100, h = cv.clientHeight || 100;
  if (cv.width !== Math.round(w * r) || cv.height !== Math.round(h * r)) { cv.width = Math.round(w * r); cv.height = Math.round(h * r); }
  const g = cv.getContext('2d'); g.setTransform(r, 0, 0, r, 0, 0); g.clearRect(0, 0, w, h); return [pen(g), w, h];
}
const path = (g, pts) => { g.beginPath(); pts.forEach((p, i) => (i ? g.lineTo(p[0], p[1]) : g.moveTo(p[0], p[1]))); g.closePath(); };

// how big a floor is, next to the outline of the ground floor, and how far it is moved (the upper form: a sign, not a size)
function sizeOf(S, i) {
  const n = S.floors || 1;
  if (i < 0 || !S.upper || S.upper === 'same' || S.upper === 'unknown') return [1, 0];
  if (S.upper === 'less') return [n > 1 && i >= Math.ceil(n / 2) ? .72 : 1, 0];
  if (S.upper === 'out') return [1, i >= 1 ? .14 : 0];
  if (S.upper === 'tower') return [i >= Math.min(2, n - 1) && i > 0 ? .5 : 1, 0];
  if (S.upper === 'steps') return [1 - .5 * i / Math.max(n - 1, 1), -.3 * i / Math.max(n - 1, 1)];
  return [1, 0];
}
// the direction of the street (unit), or south on the drawing while it is not known
function streetDir(S) { return rot([0, -1], -turn(S)); }
function floorPoly(S, i, poly) {
  const [s, m] = sizeOf(S, i), R = radius(S.outline), d = streetDir(S);
  return poly.map((p) => [p[0] * s + d[0] * m * R, p[1] * s + d[1] * m * R]);
}

// the height of a floor's bottom on the drawing; a floor told higher than the others is drawn higher
function zOf(S, i) { const f = (j) => FLOOR_M * (S.tall.includes(j) ? 1.6 : 1); let z = 0; for (let j = 0; j < i; j++) z += f(j); for (let j = -1; j >= i; j--) z -= f(j); return z; }
// the way out of a side
function outOf(poly, j) {
  const p = poly[j], q = poly[(j + 1) % poly.length], L = Math.hypot(q[0] - p[0], q[1] - p[1]) || 1, m = [(p[0] + q[0]) / 2, (p[1] + q[1]) / 2];
  let n = [(q[1] - p[1]) / L, -(q[0] - p[0]) / L]; if (within(m[0] + n[0] * .3, m[1] + n[1] * .3, poly)) n = [-n[0], -n[1]];
  return {m, n};
}
const hex = (c) => [1, 3, 5].map((i) => parseInt(c.slice(i, i + 2), 16)).join(',');

function draw3d(cv, S, view) {
  const [g, w, h] = ctxOf(cv);
  if (!S.outline) {
    g.strokeStyle = '#9aa4ad'; g.lineWidth = 2; g.setLineDash([6, 6]); const x = w / 2, y = h / 2 + 18;
    path(g, [[x - 46, y + 10], [x - 46, y - 44], [x, y - 66], [x + 46, y - 44], [x + 46, y + 10], [x, y + 32]]); g.stroke();
    g.beginPath(); g.moveTo(x - 46, y - 44); g.lineTo(x, y - 22); g.lineTo(x + 46, y - 44); g.moveTo(x, y - 22); g.lineTo(x, y + 32); g.stroke(); g.setLineDash([]);
    return [];
  }
  const n = S.floors, u = S.under, ZT = zOf(S, n), H = (S.nexts === 'taller' ? ZT * 1.4 : ZT) + 2.5, B = zOf(S, -u), R = radius(S.outline) * 1.14, a0 = turn(S) + view.yaw, sp = Math.sin(view.pitch), cp = Math.cos(view.pitch);
  const tall = (H - B) * cp + 2 * R * sp, k = Math.min((w - 26) / (2 * R), (h - 46) / Math.max(tall, 1)), mid = (H + B) / 2, d = streetDir(S);
  const P = (x, y, z) => { const [X, Y] = rot([x, y], a0); return [w / 2 + X * k, h / 2 + 8 - (Y * sp + (z - mid) * cp) * k, Y]; };
  const line = (p, q, c, lw) => { g.strokeStyle = c; g.lineWidth = lw; g.beginPath(); g.moveTo(p[0], p[1]); g.lineTo(q[0], q[1]); g.stroke(); };
  const hits = [];
  const label = (t, p) => { g.font = '700 13px ' + FONT; g.textAlign = 'center'; g.lineWidth = 3; g.strokeStyle = '#fffffe'; const x = Math.max(24, Math.min(w - 24, p[0])); g.strokeText(t, x, p[1] + 4); g.fillStyle = '#23282d'; g.fillText(t, x, p[1] + 4); };
  const ground = () => {
    const r = R * 1.5, sl = S.ground === 'slope' || S.ground === 'cut' ? .14 : 0, zg = (x, y) => -sl * (x * d[0] + y * d[1]);
    // D175: the ground and its grid follow the building's longest wall, not north, and reach under the neighbours;
    // 5 m a cell when the outline is the map's (in metres), else a third of the building
    const ax = axisOf(S.outline), U = [Math.cos(ax), Math.sin(ax)], V = [-U[1], U[0]], at = (s, t) => [U[0] * s + V[0] * t, U[1] * s + V[1] * t];
    const G = r * 1.9, cell = S.formFrom === 'map' ? Math.max(5, G / 12) : R / 3, m = Math.min(24, Math.ceil(G / cell));
    const c = [[-r, -r], [r, -r], [r, r], [-r, r]].map(([s0, t0]) => { const q = at(s0, t0); return P(q[0], q[1], zg(q[0], q[1])); });
    path(g, c); g.fillStyle = S.base === 'stilts' ? 'rgba(74,140,190,.16)' : 'rgba(130,150,165,.05)'; g.fill();
    g.save(); g.setLineDash([2, 4]); g.lineWidth = .8; g.strokeStyle = 'rgba(130,150,165,.45)'; g.beginPath();
    for (let i = -m; i <= m; i++) {
      const t = i * cell;
      [[at(t, -m * cell), at(t, m * cell)], [at(-m * cell, t), at(m * cell, t)]].forEach(([a, b]) => { const p = P(a[0], a[1], zg(a[0], a[1])), q = P(b[0], b[1], zg(b[0], b[1])); g.moveTo(p[0], p[1]); g.lineTo(q[0], q[1]); });
    }
    g.stroke(); g.restore();
    const back = (s0, s1, tone) => { const q = [-d[1], d[0]], f = (s, t) => P(-d[0] * R * s + q[0] * R * t, -d[1] * R * s + q[1] * R * t, 0); path(g, [f(s0, -1.4), f(s1, -1.4), f(s1, 1.4), f(s0, 1.4)]); g.fillStyle = tone; g.fill(); };
    if (S.near.includes('river')) back(1.2, 1.5, 'rgba(91,147,184,.8)');
    if (S.street !== null) {  // the street: a grey band in front
      const q = [-d[1], d[0]], f = (s, t) => { const x = d[0] * R * s + q[0] * R * t, y = d[1] * R * s + q[1] * R * t; return P(x, y, zg(x, y)); };
      path(g, [f(1.12, -1.4), f(1.5, -1.4), f(1.5, 1.4), f(1.12, 1.4)]); g.fillStyle = 'rgba(89,99,107,.75)'; g.fill();
      const t = f(1.31, 0); label('street', t);
    }
    const stack = {};
    S.near.forEach((key) => {  // what is around, on the side where it was shown
      const j = S.nearAt[key]; if (typeof j !== 'number' || !S.outline[j]) return;
      const o = outOf(S.outline, j).n, q = [-o[1], o[0]], s0 = (j === S.street ? 1.56 : 1.16) + .4 * (stack[j] || 0); stack[j] = (stack[j] || 0) + 1;
      const f = (s, t) => P(o[0] * R * s + q[0] * R * t, o[1] * R * s + q[1] * R * t, 0);
      path(g, [f(s0, -1), f(s0 + .34, -1), f(s0 + .34, 1), f(s0, 1)]); g.fillStyle = `rgba(${NEAR_TONE[key]},.75)`; g.fill(); label(NEAR_SHORT[key], f(s0 + .17, 0));
    });
    (S.around || []).filter((o) => o.some((p) => Math.hypot(p[0], p[1]) < r * 1.2)).forEach((o) => { path(g, o.map((p) => P(p[0], p[1], 0))); g.fillStyle = 'rgba(255,255,255,.35)'; g.fill(); g.strokeStyle = 'rgba(35,40,45,.18)'; g.lineWidth = 1; g.stroke(); });
  };
  const solid = (poly, z0, z1, tone, aF, aS, opt = {}) => {
    const b = poly.map((p) => P(p[0], p[1], z0)), t = poly.map((p) => P(p[0], p[1], z1));
    const faces = poly.map((_, j) => { const q = (j + 1) % poly.length; return {pts: [b[j], b[q], t[q], t[j]], d: b[j][2] + b[q][2], j}; }).sort((x, y) => y.d - x.d);
    path(g, b); g.fillStyle = `rgba(${tone},${aF})`; g.fill();
    faces.forEach((f) => {
      path(g, f.pts); if (!opt.open) { g.fillStyle = `rgba(${opt.face && opt.face(f.j) || tone},${opt.face && opt.face(f.j) ? .5 : aF})`; g.fill(); }
      g.setLineDash(opt.dash || []); g.strokeStyle = `rgba(${opt.edge || '35,40,45'},${aS})`; g.lineWidth = opt.lw || 1.2; if (!opt.open) g.stroke();
      if (opt.windows && !opt.open) {
        const [p0, p1, p2, p3] = f.pts, L = Math.hypot(poly[f.j][0] - poly[(f.j + 1) % poly.length][0], poly[f.j][1] - poly[(f.j + 1) % poly.length][1]), m = Math.min(5, Math.round(L / (R * .42)));
        const at = (s, v) => [p0[0] + (p1[0] - p0[0]) * s + ((p3[0] - p0[0]) * (1 - s) + (p2[0] - p1[0]) * s) * v, p0[1] + (p1[1] - p0[1]) * s + ((p3[1] - p0[1]) * (1 - s) + (p2[1] - p1[1]) * s) * v];
        g.setLineDash([]); g.strokeStyle = 'rgba(130,150,165,.6)'; g.lineWidth = .8;  // D170: windows as outlines
        for (let i = 0; i < m; i++) { const a = (i + .28) / m, c = (i + .72) / m; path(g, [at(a, .3), at(c, .3), at(c, .75), at(a, .75)]); g.stroke(); }
      }
    });
    g.setLineDash([]);
    if (opt.open) { path(g, t); g.strokeStyle = `rgba(35,40,45,${aS})`; g.lineWidth = 2.4; g.stroke(); poly.forEach((_, j) => line(b[j], t[j], 'rgba(35,40,45,.9)', 4)); }
    return faces.map((f) => f.pts).concat([t]);
  };
  // the stairs on one floor: up one half, a landing, back along the other half; one shaft in the same place on every floor
  // that holds it, drawn before the floor's walls so they show through them, not in front (D159). A box around them when
  // the resident said so (D158).
  const stairsIn = (i, z0, z1) => {
    const [a, b] = stairHalf(S), x = S.stairs.x, y = S.stairs.y, F = (pts) => pts, zm = (z0 + z1) / 2, L = y + b * .5;
    if (S.core === 'box' || S.core === 'brick') solid(F(stairBox(S)), z0, z1, S.core === 'box' ? '89,99,107' : '201,143,107', .2, .5);
    const ink = 'rgba(10,108,255,.9)', run = (x0, x1, ya, yb, za, zb) => {
      path(g, F([[x0, ya], [x1, ya], [x1, yb], [x0, yb]]).map((q, j) => P(q[0], q[1], j < 2 ? za : zb))); g.fillStyle = 'rgba(10,108,255,.26)'; g.fill(); g.strokeStyle = ink; g.lineWidth = 1.4; g.stroke();
      for (let k = 1; k < 7; k++) { const t = k / 7, yy = ya + (yb - ya) * t, zz = za + (zb - za) * t, e = F([[x0, yy], [x1, yy]]); line(P(e[0][0], e[0][1], zz), P(e[1][0], e[1][1], zz), ink, 1); }
    };
    run(x - a, x, y - b, L, z0, zm);
    path(g, F([[x - a, L], [x + a, L], [x + a, y + b], [x - a, y + b]]).map((q) => P(q[0], q[1], zm))); g.fillStyle = 'rgba(10,108,255,.34)'; g.fill(); g.strokeStyle = ink; g.lineWidth = 1.4; g.stroke();
    run(x, x + a, L, y - b, zm, z1);
  };
  const order = []; for (let i = -u; i < n; i++) order.push(i);
  if (u === 0) ground();
  order.forEach((i) => {
    const me = S.level === i, add = S.added.includes(i), z0 = zOf(S, i), z1 = zOf(S, i + 1), open = i === 0 && ['open', 'cars', 'stilts'].includes(S.base);
    if (S.stairs && stairsOn(S, i)) stairsIn(i, z0, z1);
    const poly = floorPoly(S, i, S.outline), tone = me ? '34,211,238' : add ? '240,138,0' : FUSES[S.floorUse[i]] ? hex(FUSES[S.floorUse[i]][1]) : i < 0 ? '142,107,67' : '130,150,165';
    const polys = solid(poly, z0, z1, tone, me ? .32 : FUSES[S.floorUse[i]] ? .34 : i < 0 ? .26 : .17, me ? 1 : .62, {open, dash: add ? [5, 4] : i < 0 ? [3, 3] : [], lw: me ? 1.6 : 1, edge: me ? '34,211,238' : undefined, windows: i >= 0 && !(i === 0 && S.base === 'shop'),
      face: i === 0 && S.base === 'shop' ? (j) => (S.street === null || j === S.street ? '10,108,255' : null) : null});
    if (S.hole) solid(floorPoly(S, i, S.hole), z0, z1, '255,255,255', .35, .45);
    hits.push({i, polys});
    if (i >= 0) (S.touch || []).forEach((j) => {  // the side that touches another building
      const p = poly[j], q = poly[(j + 1) % poly.length]; if (!p || !q) return;
      path(g, [P(p[0], p[1], z0), P(q[0], q[1], z0), P(q[0], q[1], z1), P(p[0], p[1], z1)]); g.fillStyle = 'rgba(142,107,67,.6)'; g.fill();
    });
    if (S.has.includes('balconies') && i >= 1) {
      const e = S.street ?? 0, p = poly[e], q = poly[(e + 1) % poly.length]; if (p && q) {
        const o = .16 * R, a = [p[0] * .7 + q[0] * .3, p[1] * .7 + q[1] * .3], c = [p[0] * .3 + q[0] * .7, p[1] * .3 + q[1] * .7], z = z0 + .1;
        path(g, [P(a[0], a[1], z), P(c[0], c[1], z), P(c[0] + d[0] * o, c[1] + d[1] * o, z), P(a[0] + d[0] * o, a[1] + d[1] * o, z)]); g.fillStyle = 'rgba(89,99,107,.65)'; g.fill();
      }
    }
    if (i === -1) ground();
    if (me) S.posts.forEach((p) => line(P(p.x, p.y, z0), P(p.x, p.y, z1), '#23282d', 5));
  });
  if (S.nexts && S.nexts !== 'unknown') S.touch.forEach((j) => {  // the building next door, as a ghost
    const p = S.outline[j], q = S.outline[(j + 1) % S.outline.length]; if (!p || !q) return; const o = outOf(S.outline, j).n, e = R * .32;
    solid([p, q, [q[0] + o[0] * e, q[1] + o[1] * e], [p[0] + o[0] * e, p[1] + o[1] * e]], 0, ZT * (S.nexts === 'lower' ? .5 : S.nexts === 'taller' ? 1.4 : 1), '142,107,67', .1, .4);
  });
  const top = floorPoly(S, n - 1, S.outline), tc = centre(top), zt = ZT, box = (dx, dy, s, z, tone) => solid([[tc[0] + dx - s, tc[1] + dy - s], [tc[0] + dx + s, tc[1] + dy - s], [tc[0] + dx + s, tc[1] + dy + s], [tc[0] + dx - s, tc[1] + dy + s]], zt, zt + z, tone, .6, .9);
  const rs = R * .13 * sizeOf(S, n - 1)[0];
  if (S.roof === 'pitched' || S.roof === 'dome') top.forEach((p, j) => { const c = top[(j + 1) % top.length]; path(g, [P(p[0], p[1], zt), P(c[0], c[1], zt), P(tc[0], tc[1], zt + 2.6)]); g.fillStyle = 'rgba(130,150,165,.4)'; g.fill(); g.strokeStyle = '#23282d'; g.lineWidth = 1; g.stroke(); });
  if (S.roof === 'bars') top.forEach((p) => line(P(p[0], p[1], zt), P(p[0], p[1], zt + 1.6), K.steel, 3));
  if (S.has.includes('tank')) box(-rs * 1.7, rs, rs, 1.8, '91,147,184');
  if (S.has.includes('shed')) box(rs * 1.7, rs, rs * 1.3, 2, '197,154,99');
  if (S.has.includes('garden')) { path(g, top.map((p) => P(tc[0] + (p[0] - tc[0]) * .8, tc[1] + (p[1] - tc[1]) * .8, zt))); g.fillStyle = 'rgba(127,174,90,.6)'; g.fill(); }
  if (S.has.includes('mast')) { const c = [tc[0], tc[1] - rs * 1.6]; line(P(c[0], c[1], zt), P(c[0], c[1], zt + 3), '#23282d', 2.5); }
  if (typeof S.level === 'number' && S.spot) {
    const z0 = zOf(S, S.level), z1 = zOf(S, S.level + 1);
    const x = S.spot.x, y = S.spot.y, a = P(x, y, z0), b = P(x, y, z1);
    line(a, b, '#fff', 9); line(a, b, C.red, 5);
    const m = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2]; g.fillStyle = '#fff'; g.strokeStyle = C.red; g.lineWidth = 3; g.beginPath(); g.arc(m[0], m[1], 6, 0, 7); g.fill(); g.stroke();
  }
  return hits;
}

function drawPlan(cv, S, opt = {}) {
  const [g, w, h] = ctxOf(cv);
  if (!S.outline) return null;
  const a = turn(S), lv = opt.level !== undefined ? opt.level : typeof S.level === 'number' ? S.level : 0, poly = floorPoly(S, lv, S.outline), R = radius(S.outline) * 1.05, pad = opt.pad || 30, k = (Math.min(w, h) / 2 - pad) / R, big = !!opt.big;
  const P = (p) => { const r = rot(p, a); return [w / 2 + r[0] * k, h / 2 - 6 - r[1] * k]; }, M = (x, y) => rot([(x - w / 2) / k, (h / 2 - 6 - y) / k], -a);
  (S.around || []).forEach((o) => { path(g, o.map(P)); g.fillStyle = '#f0f1f2'; g.fill(); g.strokeStyle = '#b6bec4'; g.lineWidth = 1; g.stroke(); });
  if (S.street !== null) { g.fillStyle = '#7f8a92'; const y = h - (big ? 30 : 20); g.fillRect(0, y, w, h); g.fillStyle = '#fff'; g.font = (big ? '700 17px' : '700 12px') + ' ' + FONT; g.textAlign = 'center'; g.fillText('street', w / 2, h - (big ? 9 : 6)); }
  path(g, poly.map(P)); g.fillStyle = lv < 0 ? 'rgba(142,107,67,.14)' : 'rgba(130,150,165,.1)'; g.fill(); g.lineJoin = 'round'; g.lineWidth = big ? 3 : 2; g.strokeStyle = '#23282d'; g.stroke();  // D170: a thin plan line
  if (S.hole) { path(g, floorPoly(S, lv, S.hole).map(P)); g.fillStyle = '#dcead0'; g.fill(); g.lineWidth = big ? 6 : 4; g.stroke(); }
  const side = (j, c) => { const p = P(poly[j]), q = P(poly[(j + 1) % poly.length]); g.strokeStyle = c; g.lineWidth = big ? 11 : 7; g.beginPath(); g.moveTo(p[0], p[1]); g.lineTo(q[0], q[1]); g.stroke(); };
  (S.touch || []).forEach((j) => poly[j] && side(j, '#8e6b43'));
  if (S.street !== null && poly[S.street]) side(S.street, C.pick);
  S.near.forEach((key) => {
    const j = S.nearAt[key]; if (typeof j !== 'number' || !poly[j]) return; const o = outOf(poly, j), d = (big ? 26 : 13) / k, c = P([o.m[0] + o.n[0] * d, o.m[1] + o.n[1] * d]);
    if (j !== S.street && !S.touch.includes(j)) side(j, `rgb(${NEAR_TONE[key]})`);
    if (big && !opt.quiet) { g.font = '700 15px ' + FONT; g.textAlign = 'center'; g.lineWidth = 4; g.strokeStyle = '#fffffe'; const x = Math.max(46, Math.min(w - 46, c[0])); g.strokeText(NEAR_SHORT[key], x, c[1] + 5); g.fillStyle = '#23282d'; g.fillText(NEAR_SHORT[key], x, c[1] + 5); }
  });
  if (typeof S.level === 'number' && lv === S.level) S.posts.forEach((p) => { const c = P([p.x, p.y]), z = big ? 8 : 4; g.fillStyle = '#23282d'; g.fillRect(c[0] - z, c[1] - z, 2 * z, 2 * z); });
  if (S.stairs && (opt.handle || stairsOn(S, lv))) {
    const box = stairBox(S), [a, b] = stairHalf(S), x = S.stairs.x, y = S.stairs.y, F = (q) => q;
    path(g, box.map(P)); g.fillStyle = '#fff'; g.fill(); g.strokeStyle = C.pick; g.lineWidth = big ? 3 : 2; g.stroke();
    for (let i = 1; i < 6; i++) { const t = y - b + i * 2 * b / 6, u = P(F([x - a, t])), v = P(F([x + a, t])); g.beginPath(); g.moveTo(u[0], u[1]); g.lineTo(v[0], v[1]); g.stroke(); }  // the treads
    if (opt.handle) {  // D156: drag it to make the stairs wider or longer
      const h = P(F([x + a, y + b])); cv.__handle = h; g.fillStyle = C.pick; g.strokeStyle = '#fff'; g.lineWidth = 3; g.beginPath(); g.arc(h[0], h[1], 14, 0, 7); g.fill(); g.stroke();
      g.strokeStyle = '#fff'; g.lineWidth = 2.2; g.beginPath(); g.moveTo(h[0] - 6, h[1]); g.lineTo(h[0] + 6, h[1]); g.moveTo(h[0], h[1] - 6); g.lineTo(h[0], h[1] + 6); g.stroke();
    }
  }
  if (opt.north && S.formFrom === 'map') {  // the map's north
    const r = rot([0, 1], a), x = w - 28, y = 34; g.strokeStyle = '#23282d'; g.fillStyle = '#23282d'; g.lineWidth = 2.5; g.beginPath(); g.moveTo(x - r[0] * 13, y + r[1] * 13); g.lineTo(x + r[0] * 13, y - r[1] * 13); g.stroke();
    g.beginPath(); g.arc(x + r[0] * 13, y - r[1] * 13, 4, 0, 7); g.fill(); g.font = '700 13px ' + FONT; g.textAlign = 'center'; g.fillText('N', x + r[0] * 24, y - r[1] * 24 + 4);
  }
  if (S.spot && !opt.noSpot) { const c = P([S.spot.x, S.spot.y]); g.fillStyle = C.red; g.beginPath(); g.arc(c[0], c[1], big ? 13 : 8, 0, 7); g.fill(); g.strokeStyle = '#fff'; g.lineWidth = 3; g.stroke(); }
  return M;
}
const PHOTO_UP = {};  // D172: the photo from above, decoded once per place
function drawMap(cv, S, list, chosen, air, ready) {
  const [g, w, h] = ctxOf(cv), R = 48, k = Math.min(w, h) / 2 / R, P = (p) => [w / 2 + p[0] * k, h / 2 - p[1] * k];
  let im = null;
  if (air && air.src) {
    im = PHOTO_UP[air.src];
    if (!im) { im = PHOTO_UP[air.src] = new Image(); im.onload = () => { if (ready) ready(); }; im.src = air.src; }
    if (im.complete && im.naturalWidth) { const s = 2 * air.half_m * k; g.drawImage(im, w / 2 - s / 2, h / 2 - s / 2, s, s); } else im = null;
  }
  list.forEach((b, i) => {
    path(g, b.outline.map(P)); g.fillStyle = i === chosen ? 'rgba(10,108,255,' + (im ? '.35' : '.55') + ')' : im ? 'rgba(255,255,255,.08)' : '#d5d9db'; g.fill();
    g.strokeStyle = i === chosen ? (im ? '#fff' : C.pick) : im ? 'rgba(255,255,255,.75)' : '#23282d'; g.lineWidth = i === chosen ? 3 : 1.2; g.stroke();
  });
  g.fillStyle = C.red; g.beginPath(); g.arc(w / 2, h / 2, 7, 0, 7); g.fill(); g.strokeStyle = '#fff'; g.lineWidth = 2; g.stroke();
  return (x, y) => [(x - w / 2) / k, (h / 2 - y) / k];
}

const floorName = (i) => i < 0 ? String(i) : i === 0 ? 'G' : String(i);
// the front of the building as a drawing to tap: floors above, earth and floors below. Each floor is one big button.
function facade(S, mode) {
  // D174: an architect's elevation: walls and slabs in line, openings with sills, the earth in section hatch, a level
  // mark at each slab (3 m a floor: the drawing only, not a measurement). Each floor is still one big button.
  const n = S.floors, u = S.under, plus = mode === 'floors' || mode === 'level', rowH = n + u > 12 ? 30 : 38, W = 320, X = 92, BW = 168, pad = 10;
  const rows = n + u + (plus ? 2 : 0), gy = pad + (n + (plus ? 1 : 0)) * rowH, Hh = pad + rows * rowH + 12, mono = 'font-family="Segoe UI,Helvetica,Arial,sans-serif"';
  let o = `<rect x="0" y="0" width="${W}" height="${Hh}" fill="${K.sky}" stroke="none"/>`;
  // the earth, in section: light ground and a 45 degree hatch, cut around the floors underground
  o += `<rect x="0" y="${gy}" width="${W}" height="${Hh - gy}" fill="${K.soil}" fill-opacity=".18" stroke="none"/>`;
  let h = ''; for (let x = -Hh; x < W; x += 9) h += `M${x} ${Hh}L${x + Hh - gy} ${gy}`;
  o += `<path d="${h}" stroke="${K.soil}" stroke-width=".8" opacity=".55"/>`;
  if (u) o += `<rect x="${X - 6}" y="${gy}" width="${BW + 12}" height="${u * rowH + 4}" fill="${K.sky}" stroke="none"/>`;
  const add = (y, key) => `<g data-f="${key}" style="cursor:pointer"><rect x="${X}" y="${y + 4}" width="${BW}" height="${rowH - 8}" fill="none" stroke="${C.pick}" stroke-width="1.5" stroke-dasharray="5 4"/><text x="${X + BW / 2}" y="${y + rowH / 2 + 6}" text-anchor="middle" font-size="17" ${mono} fill="${C.pick}" stroke="none">+ ${key === '+' ? 'floor' : 'underground'}</text></g>`;
  if (plus) o += add(pad, '+');
  const slab = (y) => `<rect x="${X - 5}" y="${y - 2}" width="${BW + 10}" height="4" fill="${C.ink}" stroke="none"/>`;
  const level = (y, i) => `<path d="M${X - 40} ${y}h10l-5 -6z" fill="none" stroke="${C.mut}" stroke-width="1"/><text x="${X - 44}" y="${y + 1}" text-anchor="end" font-size="9.5" ${mono} fill="${C.mut}" stroke="none">${i === 0 ? '±0.0' : (i > 0 ? '+' : '') + (i * 3).toFixed(1)}</text>`;
  for (let i = n - 1; i >= -u; i--) {
    const y = gy - (i + 1) * rowH, cs = mode === 'case', on = mode === 'level' ? S.level === i : mode === 'added' ? S.added.includes(i) : mode === 'tall' && S.tall.includes(i), dead = mode === 'added' && i < 1, fu = FUSES[S.floorUse[i]];
    const fill = on ? (mode === 'level' ? C.red : C.amb) : (mode === 'uses' || cs) && fu ? fu[1] : 'none', op = on ? '.22' : fu && (mode === 'uses' || cs) ? '.55' : '0';
    let in_ = '';
    const op_ = (x, w, hh, yy) => `<rect x="${x}" y="${yy}" width="${w}" height="${hh}" fill="${K.glass}" fill-opacity=".5" stroke="${C.ink}" stroke-width="1"/><path d="M${x - 2} ${yy + hh}h${w + 4}" stroke="${C.ink}" stroke-width="1.6"/>`;
    if (i < 0) in_ = [0, 1, 2, 3].map((j) => `<rect x="${X + 20 + j * 40}" y="${y + 4}" width="7" height="${rowH - 6}" fill="none" stroke="${C.mut}" stroke-width="1" stroke-dasharray="3 3"/>`).join('');
    else if (i === 0) in_ = `<rect x="${X + 74}" y="${y + rowH * .2}" width="20" height="${rowH * .8 - 2}" fill="none" stroke="${C.ink}" stroke-width="1.2"/>` + op_(X + 18, 36, rowH * .42, y + rowH * .24) + op_(X + 114, 36, rowH * .42, y + rowH * .24);
    else in_ = [14, 56, 98, 140].map((x) => op_(X + x, 16, rowH * .44, y + rowH * .22)).join('');
    o += `<g ${dead ? '' : `data-f="${i}" style="cursor:pointer"`} opacity="${dead ? .4 : 1}"><rect x="${X - 44}" y="${y}" width="${BW + 44}" height="${rowH}" fill="transparent" stroke="none"/><rect x="${X}" y="${y}" width="${BW}" height="${rowH}" fill="${fill}" fill-opacity="${op}" stroke="none"/>`
      + `<path d="M${X} ${y}V${y + rowH}M${X + BW} ${y}V${y + rowH}" stroke="${C.ink}" stroke-width="1.6"/>${in_}`
      + `<text x="${X - 10}" y="${y + rowH / 2 + 6}" text-anchor="end" font-size="16" ${mono} font-weight="600" fill="${on ? (mode === 'level' ? C.red : '#b35f00') : C.ink}" stroke="none">${floorName(i)}</text></g>`;
    o += slab(y + rowH) + level(y + rowH, i);
    if (on) o += `<path d="M${X + BW + 12} ${y + rowH / 2}h24m-24 0l8-7m-8 7l8 7" stroke="${mode === 'level' ? C.red : C.amb}" stroke-width="3" fill="none"/>`;
  }
  const top = gy - n * rowH;
  o += slab(top) + `<path d="M${X - 5} ${top - 2}v-7M${X + BW + 5} ${top - 2}v-7" stroke="${C.ink}" stroke-width="1.6"/>` + level(top, n);  // the roof and its parapet
  o += `<path d="M0 ${gy}H${W}" stroke="${C.ink}" stroke-width="2.4"/>`;  // the ground line, the firmest line
  if (plus) o += add(gy + u * rowH + 4, '-');
  if (mode === 'case') for (let i = n - 1; i >= -u; i--) {
    const y = gy - (i + 1) * rowH, t = [S.added.includes(i) ? 'later' : '', S.tall.includes(i) ? 'higher' : ''].filter(Boolean).join(', ');
    if (S.level === i) o += `<rect x="${X}" y="${y}" width="${BW}" height="${rowH}" fill="${C.red}" fill-opacity=".3" stroke="${C.red}" stroke-width="3"/>`;
    if (t || S.level === i) o += `<text x="${X + BW + 8}" y="${y + rowH / 2 + 5}" font-size="13" ${mono} stroke="none" fill="${S.level === i ? C.red : C.amb}">${S.level === i ? 'crack' : t}</text>`;
  }
  if (plus || mode === 'uses') o += man(292, gy, 1) + tree(310, gy);
  return `<svg class="draw" viewBox="0 0 ${W} ${Hh}" style="max-height:560px" fill="none" stroke="${C.ink}" stroke-width="1.4">${o}</svg>`;
}
// D172: the people from the homes and the country's household size, the upper end of the range (household.py)
const peopleWords = (S) => (typeof S.flats === 'number' && S.hh ? `about ${Math.ceil(S.flats * S.hh.size)} (${S.hh.size} per home in ${S.hh.country}, UN ${S.hh.year})` : '');
const levelWords = (S) => typeof S.level !== 'number' ? 'Floor not known' : S.level < 0 ? 'Underground ' + S.level : S.level === 0 ? 'Ground floor' : 'Floor ' + S.level;
const word = (set, k) => (set[k] ? set[k][0] : 'not known');

const boot = new WeakMap();

export default function (component) {
  if (component.data && component.data.view) return showCase(component);  // the engineer's page (builder_case.js)
  const {parentElement: root, data, setTriggerValue, setStateValue} = component;
  let B = boot.get(root);
  if (!B) { B = make(root); boot.set(root, B); }
  B.send = (n, v) => setTriggerValue(n, v);
  B.keep = (n, v) => setStateValue(n, v);
  B.answer(data || {});
  return () => {};
}

function make(root) {
  const el = document.createElement('div'); el.className = 'bb framed';  // D209: the questions sit inside the logo's bracket
  el.innerHTML = `<style>${CSS}</style><style>${INTRO_CSS}</style><div class="stage"><div class="pane"><canvas class="v3" aria-label="The building in 3D, drag to turn"></canvas><span class="tag">turn me</span></div><div class="pane"><canvas class="vp" aria-label="The floor from above"></canvas><span class="tag t2">from above</span></div></div><div class="chap"></div><div class="q"></div>`;
  root.appendChild(el);
  const v3 = el.querySelector('.v3'), vp = el.querySelector('.vp'), q = el.querySelector('.q'), chap = el.querySelector('.chap');
  let S = fresh(), paintUse = 'home', list = [], aerial = null, streetPic = null, chosen = -1, busy = false, msg = '', typing = false, hits = [], seen = null, finished = false, GS = null;
  try { const k = sessionStorage.getItem('sl-builder-4'); if (k) S = Object.assign(fresh(), JSON.parse(k)); } catch (e) {}
  S.full = true;  // D178: every question, straight away (no short path, no choice)
  const view = {yaw: .6, pitch: .45, auto: true}, calm = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const B = {send() {}, keep() {}, answer};

  const GEO = geoStage(el);  // D221: the real place at the top, once the building is on the map
  function paint() { GEO.update(S); hits = draw3d(v3, S, view); drawPlan(vp, S); const all3 = q.querySelector('.c-all'); if (all3) draw3d(all3, S, view); el.querySelector('.t2').textContent = typeof S.level === 'number' ? levelWords(S) : 'from above'; }
  let drag = null;
  v3.addEventListener('pointerdown', (e) => { drag = {x: e.clientX, y: e.clientY, yaw: view.yaw, pitch: view.pitch, far: 0}; view.auto = false; v3.setPointerCapture(e.pointerId); });
  v3.addEventListener('pointermove', (e) => {
    if (!drag) return; const dx = e.clientX - drag.x, dy = e.clientY - drag.y; drag.far = Math.max(drag.far, Math.hypot(dx, dy));
    view.yaw = drag.yaw + dx * .012; view.pitch = Math.max(.1, Math.min(1.3, drag.pitch + dy * .008)); paint();
  });
  v3.addEventListener('pointerup', (e) => {
    const d = drag; drag = null;
    if (!d || d.far > 8 || S.step !== 'level') return;  // a tap on a floor of the model
    const r = v3.getBoundingClientRect(), x = e.clientX - r.left, y = e.clientY - r.top;
    for (let i = hits.length - 1; i >= 0; i--) if (hits[i].polys.some((p) => within(x, y, p))) { setLevel(hits[i].i); show(); break; }
  });
  v3.addEventListener('pointercancel', () => { drag = null; });
  (function loop() { if (!el.isConnected && B.was) return; if (el.isConnected) B.was = true; if (view.auto && !calm && S.outline && !document.hidden) { view.yaw += .006; paint(); } requestAnimationFrame(loop); })();
  if (window.ResizeObserver) new ResizeObserver(paint).observe(el);
  new MutationObserver(() => { if (el.isConnected) show(); }).observe(document.documentElement, {attributes: true, attributeFilter: ['data-sl-mode']});

  function setLevel(i) { if (S.level !== i) { S.spot = null; S.posts = []; S.postsSaid = false; } S.level = i; }
  function save() { try { sessionStorage.setItem('sl-builder-4', JSON.stringify(S)); } catch (e) {} }
  function next(step) { S.trail.push(S.step); S.step = step; msg = ''; save(); show(true); }
  const on_ = () => next(after(S, S.step));
  function undone() { if (finished) { finished = false; B.keep('building', null); } }
  function back() { if (S.trail.length) { S.step = S.trail.pop(); if (S.step === 'nearside' && S.trail.length) S.step = S.trail.pop(); undone(); msg = ''; save(); show(true); } }
  function say(t) { try { speechSynthesis.cancel(); const u = new SpeechSynthesisUtterance(t); u.lang = 'en'; u.rate = .9; speechSynthesis.speak(u); } catch (e) {} }

  const pic = (key, art, words, on) => `<button class="pic${on ? ' on' : ''}" data-k="${key}" ${on !== undefined ? `aria-pressed="${!!on}"` : ''}>${art}<span>${words}</span></button>`;
  const set = (o, cur) => { const cr_ = Object.keys(o).filter((k) => o[k].credit).map((k) => o[k].credit); return `<div class="grid">${Object.keys(o).map((k) => pic(k, pic0(o[k][1]), o[k][0], cur === undefined ? undefined : Array.isArray(cur) ? cur.includes(k) : cur === k)).join('')}</div>${cr_.length ? `<p class="small">Photos: ${[...new Set(cr_)].join('; ')}</p>` : ''}`; };
  const SV_STEPS = ['near', 'ground', 'nearside'];  // D179: where the street picture helps
  const unknown = (w = "I don't know") => `<button class="plain" data-k="unknown">${w}</button>`;
  function page(title, body) {
    const MAPPED = {street: (S) => S.fromMap && S.fromMap.street !== null && S.street === S.fromMap.street, touch: (S) => S.fromMap && S.fromMap.touch.length, near: (S) => S.fromMap && S.fromMap.near.length};
    if (MAPPED[S.step] && MAPPED[S.step](S)) body = `<p class="frommap">Already marked from the map (OpenStreetMap). Check it, and change it if it is wrong.</p>` + body;  // D181
    if (streetPic && SV_STEPS.includes(S.step)) body = `<figure class="sv"><img src="${streetPic.src}" alt="The street near your building, from Google Street View"><figcaption>Your street, seen from the road${streetPic.date ? ' (' + streetPic.date + ')' : ''}. Google Street View, ${streetPic.credit}</figcaption></figure>` + body;  // D179
    const ch = chapterOf(S.step), skip = (ch === 1 || ch === 2) && S.step !== 'floors';
    el.classList.toggle('lite', !isDark());
    q.innerHTML = tint(`<div class="head">${S.trail.length ? '<button class="back" aria-label="Back"><svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round"><path d="M15 4l-8 8 8 8"/></svg></button>' : ''}<span class="no" aria-hidden="true">${String(stepNo(S)).padStart(2, '0')}</span><h2>${title}</h2><button class="say" aria-label="Read aloud"><svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="M4 9v6h4l6 5V4L8 9z"/><path d="M18 8c2 2 2 6 0 8"/></svg></button></div>${body}<div class="msg" role="status">${msg}</div>${skip ? `<button class="skip">Skip to: ${FLOW[ch + 1][0].toLowerCase()} →</button>` : ''}`);
    scramble(q.querySelector('h2'), 450);  // D211: the question settles in, letter by letter
    const sk = q.querySelector('.skip'); if (sk) sk.onclick = () => next(ch === 2 && !S.floorsSaid ? 'floors' : FLOW[ch + 1][1][0][0]);
    const b = q.querySelector('.back'); if (b) b.onclick = back;
    q.querySelector('.say').onclick = () => say([title].concat([...q.querySelectorAll('.pic span')].map((s) => s.textContent)).join('. '));
  }
  const on = (f) => q.querySelectorAll('[data-k]').forEach((b) => { b.onclick = () => f(b.dataset.k); });
  const go = (f) => { const b = q.querySelector('.go'); if (b) b.onclick = f; };
  const taps = (f) => q.querySelectorAll('[data-f]').forEach((n) => { n.onclick = () => f(n.dataset.f); });
  // one question answered by one picture
  // D219: "I don't know" is kept by name (S.dunno), so the score can read it at its best and its worst case
  const dk = (k, yes) => { S.dunno = (S.dunno || []).filter((x) => x !== k).concat(yes ? [k] : []); };
  const choose = (title, o, key, hint) => { page(title, set(o, S[key]) + unknown() + (hint ? `<p class="small">${hint}</p>` : '')); on((k) => { S[key] = k; dk(key, k === 'unknown'); on_(); }); };
  const several = (title, o, key, then) => {
    page(title, `${set(o, S[key])}<button class="go">${S[key].length ? 'Done' : 'None of these'}</button>${unknown()}`);
    on((k) => {
      if (k === 'unknown') { S[key] = []; S[key + 'Said'] = false; dk(key, true); if (then) then(); on_(); return; }
      S[key] = S[key].includes(k) ? S[key].filter((a) => a !== k) : S[key].concat(k);
      const b = q.querySelector(`[data-k="${k}"]`); b.classList.toggle('on'); b.setAttribute('aria-pressed', S[key].includes(k)); q.querySelector('.go').textContent = S[key].length ? 'Done' : 'None of these'; paint();
    });
    go(() => { S[key + 'Said'] = true; dk(key, false); if (then) then(); on_(); });
  };
  // D174: a number answered with -10, -, +, +10; "I don't know" leaves it open
  const counter = (title, key, lo, hi, start, unit, hint) => {
    let n = typeof S[key] === 'number' ? S[key] : start;
    const say_ = () => (hint ? hint(n) : '');
    page(title, `<div class="count"><button class="cnt" data-d="-10" aria-label="10 fewer">−10</button><button class="cnt" data-d="-1" aria-label="One fewer">−</button><output aria-live="polite"><b>${n}</b><span>${unit(n)}</span></output><button class="cnt" data-d="1" aria-label="One more">+</button><button class="cnt" data-d="10" aria-label="10 more">+10</button></div><button class="go">That is right</button>${unknown()}<p class="small hint">${say_()}</p>`);
    q.querySelectorAll('.cnt').forEach((b) => { b.onclick = () => { n = Math.max(lo, Math.min(hi, n + +b.dataset.d)); q.querySelector('output b').textContent = n; q.querySelector('output span').textContent = unit(n); q.querySelector('.hint').textContent = say_(); }; });
    go(() => { S[key] = n; dk(key, false); on_(); }); on(() => { S[key] = null; dk(key, true); on_(); });
  };
  const planTap = (f, opt) => { const cv = q.querySelector('.plan'), M = drawPlan(cv, S, Object.assign({big: true, pad: 48}, opt)); cv.onclick = (e) => { const r = cv.getBoundingClientRect(), [x, y] = M(e.clientX - r.left, e.clientY - r.top); f(x, y); show(); }; };
  const planPage = '<canvas class="draw plan" aria-label="The floor from above"></canvas>';

  function ask(kind, extra) { busy = true; msg = kind === 'place' ? 'Looking for the place…' : 'Looking at the map…'; B.ticket = Date.now() + Math.random(); B.send('ask', Object.assign({kind, ticket: B.ticket}, extra)); show(); }
  // D181: the map's reading of what is around the chosen building, ticked for the resident to confirm; never over
  // what the resident already said. S.fromMap keeps what the map said, so the engineer sees who said what.
  function fromMap(m) {
    if (!m || !S.outline) return;
    const n = S.outline.length, side = (j) => Number.isInteger(j) && j >= 0 && j < n;
    const keys = (m.near || []).filter((k) => NEARS[k]);
    S.fromMap = {street: side(m.street) ? m.street : null, touch: (m.touch || []).filter(side), near: keys};
    // D212, D217: the map is the only source of the street side and the sides that touch; the resident is not asked
    S.street = S.fromMap.street;
    S.touch = S.fromMap.touch.filter((j) => j !== S.street); S.touchSaid = true;
    if (!S.nearSaid && !S.trail.includes('near')) {
      S.near = keys.slice(); S.nearAt = {};
      keys.forEach((k) => { if (ON_SIDE.includes(k) && side((m.near_at || {})[k])) S.nearAt[k] = m.near_at[k]; });
    }
    paint();
  }
  function answer(d) {
    const c = d.crack || null;  // what the photo showed, after it was read (builder.crack_card)
    if (JSON.stringify(c) !== JSON.stringify(B.crack || null)) { B.crack = c; if (S.step === 'end') show(); }
    const r = d.reply;
    if (!r || r.ticket === undefined || r.ticket === seen || r.ticket !== B.ticket) return;
    seen = r.ticket; busy = false; msg = '';
    if (GS && r.kind !== 'street') {  // D219: the map answered: the globe flies to the place (a typed address), then gives way
      const g = GS;
      if (r.reason === 'no_such_place') { g.say('We did not find this place. Check the address, or skip.'); return; }
      GS = null;
      if (r.lat !== undefined && r.lat !== null) { g.land(r.lat, r.lon, () => placed(r)); return; }
      g.stop();
    }
    placed(r);
  }
  function placed(r) {
    if (r.kind === 'street') { streetPic = r.street || null; fromMap(r.map); if (SV_STEPS.includes(S.step)) show(); return; }  // D179, D181
    if (r.lat !== undefined && r.lat !== null) { S.lat = r.lat; S.lon = r.lon; }
    aerial = r.aerial || null; S.hh = r.hh || null;
    if (r.found && (r.buildings || []).length) { list = r.buildings; chosen = list.findIndex((b) => b.contains); if (chosen < 0 && list[0].distance_m <= 15) chosen = 0; /* D172: an address often lands in the street: the nearest building, to confirm */ if (S.step === 'where') next('pick'); else show(); }
    else if (r.reason === 'no_such_place') { msg = 'We did not find this place. Try again, or skip.'; show(); }
    else if (S.step === 'where') { list = []; next('pick'); if (r.reason === 'unavailable') { msg = 'The map does not answer now. Choose a shape.'; show(); } }
  }
  // a new outline: what was placed on the old one no longer means anything
  function outline(o) { Object.assign(S, {geo: null, hole: null, around: [], mapFloors: null, floorsFrom: null, mapYear: null, floors: 1, floorsSaid: false, under: 0, floorUse: {}, tall: [], tallSaid: false, added: [], addedSaid: null}, PLACED(), o); on_(); }

  const pages = {
    where() {
      page('Where is the building?', (typing
        ? `<input class="addr" type="text" aria-label="Street and city" placeholder="Street and city" maxlength="200"><button class="go" ${busy ? 'disabled' : ''}>Find</button>`
        : `<div class="grid">${pic('gps', I.here, 'I am there now')}${pic('type', I.type, 'Write the address')}</div>`)
        + `<button class="plain" data-k="skip">Skip</button><p class="small">Your place is sent to OpenStreetMap, a public map, and to an aerial and a street photo service, to find your building. Engineers see it only if you share it.</p>`);
      on((k) => {
        if (busy && k !== 'skip') return;
        if (k === 'skip') { busy = false; B.ticket = null; list = []; next('pick'); }
        else if (k === 'type') { typing = true; show(); }
        else {
          if (!navigator.geolocation) { msg = 'This phone does not give its place here.'; show(); return; }
          if (!window.isSecureContext) { msg = 'This link cannot ask for your place (it is not https). Write the address, or skip.'; show(); return; }
          busy = true; msg = 'Asking the phone…'; show();
          navigator.geolocation.getCurrentPosition((p) => { S.lat = p.coords.latitude; S.lon = p.coords.longitude; S.from = 'phone'; S.acc = Math.round(p.coords.accuracy); ask('near', {lat: S.lat, lon: S.lon}); },
            (e) => { busy = false; msg = e.code === 1 ? 'The phone did not allow it. Write the address, or skip.' : 'The phone did not find its place. Write the address, or skip.'; show(); }, {enableHighAccuracy: true, timeout: 15000});
        }
      });
      go(() => { const t = q.querySelector('.addr').value.trim(); if (t.length < 3) return; S.from = 'address'; ask('place', {text: t}); });
    },
    pick() {
      if (list.length) {
        page(chosen < 0 ? 'Seen from above: tap your building' : 'Seen from above: is this your building?', `<canvas class="draw map" aria-label="Your place seen from above, with the buildings around it"></canvas><button class="go" ${chosen < 0 ? 'disabled' : ''}>Yes, this one</button><button class="plain" data-k="none">My building is not here</button><p class="small">The red dot is the place you gave; tap another building if it is not yours. ${aerial ? aerial.credit + '. ' : ''}Outlines © OpenStreetMap contributors</p>`);
        const cv = q.querySelector('.map'), M = drawMap(cv, S, list, chosen, aerial, () => { if (S.step === 'pick') show(); });
        cv.onclick = (e) => {
          const r = cv.getBoundingClientRect(), [x, y] = M(e.clientX - r.left, e.clientY - r.top); let i = list.findIndex((b) => within(x, y, b.outline));
          if (i < 0) list.forEach((b, j) => { const d = nearEdge(x, y, b.outline).d; if (d < 5 && (i < 0 || d < nearEdge(x, y, list[i].outline).d)) i = j; });
          if (i >= 0) { chosen = i; show(); }
        };
        on(() => { list = []; show(); });
        go(() => {
          const b = list[chosen], c = centre(b.outline), move = (o) => o.map((p) => [p[0] - c[0], p[1] - c[1]]);
          outline({geo: S.lat !== null ? [S.lat + c[1] / 110540, S.lon + c[0] / (111320 * Math.cos(S.lat * Math.PI / 180))] : null, outline: simple(move(b.outline)), around: list.filter((_, j) => j !== chosen).map((o) => move(o.outline)), mapFloors: b.floors || null, floorsFrom: b.floors_from || null, mapYear: b.year_built, formFrom: 'map', floors: Math.max(1, Math.min(MAX_FLOORS, b.floors || 1)), under: Math.max(0, Math.min(MAX_UNDER, b.underground || 0)), floorsSaid: !!b.floors});
          // D179: Google's street picture of the chosen building, to show on the street and around questions
          streetPic = null; S.fromMap = null; S.street = null; S.touch = []; S.touchSaid = false;  /* D217: the new building's map answers replace these */ if (S.lat !== null) { const la = S.lat + c[1] / 110540, lo = S.lon + c[0] / (111320 * Math.cos(S.lat * Math.PI / 180)); B.ticket = Date.now() + Math.random(); B.send('ask', {kind: 'street', lat: la, lon: lo, outline: S.outline, around: S.around, ticket: B.ticket}); }  // D181: and what is around it, from the map
        });
      } else {
        const art = (k) => pic0(rc(0, 0, 160, 120, '#eaf1f6', 'stroke="none"') + `<path fill-rule="evenodd" d="${FORMS[k].map((o) => 'M' + o.map((a) => (80 + a[0] * 5.4).toFixed(1) + ' ' + (60 - a[1] * 5.4).toFixed(1)).join('L') + 'z').join('')}" fill="${K.hi}" stroke-width="4"/>`);
        page('Which shape, seen by a bird?', `<div class="grid">${Object.keys(FORMS).map((k) => pic(k, art(k), FORM_WORDS[k])).join('')}</div>${unknown()}`);
        on((k) => { const f = FORMS[k] || FORMS.block; outline({outline: f[0], hole: f[1] || null, formFrom: k === 'unknown' ? 'unknown' : 'you'}); });
      }
    },
    ground() {  // D188: the slope and the ground in one question
      const L = Object.assign({}, GROUNDS, {wetland: SOILS.wetland, fill: SOILS.fill, rock: SOILS.rock});
      S.land = [S.ground, S.soil].filter((k) => L[k]);
      page('Is the building on a slope or a hill? What is the ground like? Tap all', `${set(L, S.land)}<button class="go">${S.land.length ? 'Done' : 'None of these'}</button>${unknown()}`);
      on((k) => {
        if (k === 'unknown') { S.ground = null; S.soil = null; dk('ground', true); on_(); return; }
        if (GROUNDS[k]) S.ground = S.ground === k ? null : k; else S.soil = S.soil === k ? null : k;
        show();
      });
      go(() => { dk('ground', false); on_(); });
    },
    age() { choose('How old is it?', AGES, 'age'); },
    floors() {
      page('Tap + until it looks like your building', `<div class="num"><b>${S.floors}</b>above <b>${S.under}</b>underground</div>${facade(S, 'floors')}<button class="go">It looks right</button><p class="small">${S.mapFloors ? 'The map says ' + S.mapFloors + (S.floorsFrom === 'height' ? ' (from its height)' : '') + '. Change it if it is wrong. ' : ''}G is the ground floor. Tap a floor to take away the ones after it.</p>`);
      taps((f) => {
        if (f === '+') S.floors = Math.min(MAX_FLOORS, S.floors + 1); else if (f === '-') S.under = Math.min(MAX_UNDER, S.under + 1);
        else if (+f >= 0) S.floors = +f + 1; else S.under = S.under === -f ? -f - 1 : -f;  // the deepest one: take it away
        S.added = S.added.filter((a) => a < S.floors); S.tall = S.tall.filter((a) => a < S.floors && a >= -S.under); Object.keys(S.floorUse).forEach((a) => { if (+a >= S.floors || +a < -S.under) delete S.floorUse[a]; }); if (typeof S.level === 'number' && (S.level >= S.floors || S.level < -S.under)) { S.level = null; S.spot = null; }
        undone(); show();
      });
      go(() => { S.floorsSaid = true; on_(); });
    },
    upper() { choose('How does it go up?', UPPERS, 'upper'); },
    frame() { choose('What carries it?', FRAMES, 'frame'); },
    alarm() { several('Do you see any of these? Tap all', ALARMS, 'alarm'); },  // D216: Enrique's red flags D1 to D8
    // D158: the engineer's context (Enrique Corres Sojo, 30 Nov 2026), in drawings; none of it moves a level
    built() { choose('Who built it?', BUILDERS, 'built'); },
    people() { choose('How many people sleep or work here?', PEOPLE, 'people'); },
    flats() {  // D172, D174: a number; the people from the country's household size
      counter('How many flats or homes are in the building?', 'flats', 1, 2000, 1, (n) => (n === 1 ? 'home' : 'homes'),
        (n) => (S.hh ? `About ${Math.ceil(n * S.hh.size)} people live here: ${S.hh.size} per home on average in ${S.hh.country} (UN, ${S.hh.year}).` : 'A guess is fine.'));
    },
    others() { several('Are there more cracks? Where? Tap all', OTHERS, 'others'); },  // D189: asked first, after the building
    past() { several('What happened to the building? Tap all', PAST, 'past', () => { S.added = []; S.addedSaid = S.past.includes('added') ? 'yes' : null; }); },  // D188: with floors built on top and the ground floor opened up
    state() { several('How is it now? Tap all', STATES, 'state'); },
    level() {
      page('Where is the crack? Tap its floor', `${facade(S, 'level')}<button class="go" ${typeof S.level === 'number' ? '' : 'disabled'}>This floor</button>${unknown()}<p class="small">${S.mapFloors ? 'The map says ' + S.mapFloors + ' floors. ' : ''}A floor missing? Tap + above the roof or under the ground.</p>`);
      taps((f) => {  // D174: floors can be added here as well
        if (f === '+') { S.floors = Math.min(MAX_FLOORS, S.floors + 1); S.floorsSaid = true; }
        else if (f === '-') { S.under = Math.min(MAX_UNDER, S.under + 1); S.floorsSaid = true; }
        else setLevel(+f);
        show();
      });
      go(on_); on(() => { setLevel(null); on_(); });
    },
    side() { choose('Is the crack inside or outside?', SIDES, 'side'); },  // D213
    spot() {
      // D214: inside or outside decides where a tap may land: outside only on the outer walls, inside only in the building
      const only = S.side === 'inside' || S.side === 'outside' ? S.side : null;
      if (S.spot && only && (S.spot.kind === 'inside') !== (only === 'inside')) S.spot = null;
      const where_ = only === 'outside' ? 'Tap the outside wall where the crack is' : only === 'inside' ? 'Tap inside the building, where the crack is' : 'Tap where the crack is';
      page(where_, `${planPage}<button class="go" ${S.spot ? '' : 'disabled'}>Here</button>${unknown()}<p class="small">${only === 'outside' ? 'Only the outside walls can be tapped. ' : only === 'inside' ? 'Only the inside of the building can be tapped. ' : ''}Blue is the street side.${S.stairs ? ' The small box is the stairs.' : ''}${S.touch.length ? ' Brown sides touch another building.' : ''}</p>`);
      planTap((x, y) => {
        const poly = floorPoly(S, S.level, S.outline), R = radius(poly), inBuilding = within(x, y, poly);
        if (only === 'inside' && !inBuilding) { msg = 'Inside, you said: tap inside the building.'; return; }
        const n = nearEdge(x, y, poly, only === 'outside' ? S.touch : []);
        if (only === 'inside') { msg = ''; S.spot = {x, y, kind: 'inside', street: false, touch: false}; return; }
        msg = '';
        if (only === 'outside' || !inBuilding || n.d < R * .16) {
          const p = poly[n.i], z = poly[(n.i + 1) % poly.length], L = Math.hypot(z[0] - p[0], z[1] - p[1]), c = Math.min(n.t, 1 - n.t) * L < R * .16, v = n.t < .5 ? p : z;
          S.spot = {x: c ? v[0] : n.x, y: c ? v[1] : n.y, kind: c ? 'corner' : 'outer wall', street: n.i === S.street, touch: S.touch.includes(n.i)};
        } else S.spot = {x, y, kind: 'inside', street: false, touch: false};
      });
      go(on_); on(() => { S.spot = null; on_(); });
    },
    end() {
      const who = (a) => `<em>${a === 'map' ? 'from the map' : a === 'both' ? 'the map and you agree' : a === 'phone' ? "from the phone's place" : a === 'address' ? 'from the address' : a ? 'you said' : 'not known'}</em>`;
      const low = (t) => t.toLowerCase(), list_ = (o, ks) => ks.filter((k) => o[k]).map((k) => low(o[k][0])).join('; '), c = B.crack, row = (t, v) => (v ? `<span><i>${t}</i> ${v}</span>` : ''), w1 = (o, k) => (o[k] ? low(o[k][0]) : '');
      const near = S.near.map((k) => low(NEARS[k][0]) + (typeof S.nearAt[k] === 'number' ? (S.nearAt[k] === S.street ? ' (street side)' : ' (side ' + (S.nearAt[k] + 1) + ')') : '')).join('; ');
      const spot = S.spot ? (S.spot.kind === 'inside' ? 'inside the building' : S.spot.kind + (S.spot.street ? ', street side' : '') + (S.spot.touch ? ', side that touches another building' : '')) : '';
      const uses = Object.keys(FUSES).map((k) => { const f = Object.keys(S.floorUse).filter((i) => S.floorUse[i] === k).map(Number).sort((a, b) => a - b); return f.length ? low(FUSES[k][0]) + ': ' + f.map(floorName).join(', ') : ''; }).filter(Boolean).join('; ');
      const above = typeof S.level === 'number' && S.floorsSaid ? S.floors - 1 - S.level : null;
      // D176: one model with every answer in it, and one list of the answers under it, instead of five small cards
      const crack = c ? c.words : '';
      const all = [['Place', row('Place', S.lat !== null ? S.lat.toFixed(4) + ', ' + S.lon.toFixed(4) + ' ' + who(S.from) : '') + row('Near', near || (S.nearSaid ? 'nothing told' : '')) + row('Touches', S.touchSaid ? (S.touch.length ? S.touch.length + (S.touch.length > 1 ? ' sides' : ' side') + (NEXTS[S.nexts] ? ', ' + w1(NEXTS, S.nexts) : '') : 'stands alone') : '') + row('Land', w1(GROUNDS, S.ground)) + row('Ground', w1(SOILS, S.soil))],
        [USES[S.use] ? USES[S.use][0] : 'Building', row('Floors', S.floorsSaid ? S.floors + (S.under ? ' and ' + S.under + ' underground' : '') + (S.added.length ? ', built later: ' + S.added.map(floorName).join(', ') : '') + (S.tall.length ? ', higher: ' + S.tall.map(floorName).join(', ') : '') + ' ' + who(S.mapFloors === S.floors ? (S.trail.includes('floors') ? 'both' : 'map') : 'you') : '') + row('Age', (w1(AGES, S.age)) + (S.mapYear ? ' (the map says ' + S.mapYear + ')' : '')) + row('Bottom', w1(BASES, S.base)) + row('Form', w1(UPPERS, S.upper)) + row('Roof', w1(ROOFS, S.roof)) + row('Carried by', w1(FRAMES, S.frame)) + row('Red flags', list_(ALARMS, S.alarm)) + row('Built by', w1(BUILDERS, S.built)) + row('Homes', typeof S.flats === 'number' ? String(S.flats) : '') + row('People', peopleWords(S) || w1(PEOPLE, S.people)) + row('Staircases', typeof S.stairsn === 'number' ? String(S.stairsn) : '') + row('Stairs', w1(CORES, S.core)) + row('Happened', list_(PAST, S.past)) + row('Now', list_(STATES, S.state))],
        ['The crack', row('Floor', typeof S.level === 'number' ? levelWords(S) : '') + row('Inside or outside', w1(SIDES, S.side)) + row('On', w1(PARTS, S.part)) + row('Starts', w1(STARTS, S.start)) + row('Made of', w1(MADE, S.made)) + row('Near it', S.nearbySaid ? (S.nearby.length ? list_(NEARBY, S.nearby) : 'none of these') : '') + row('Since then', S.sinceSaid ? (S.since.length ? list_(SINCE, S.since) : 'nothing') : '') + row('Other cracks', S.othersSaid ? (S.others.length ? list_(OTHERS, S.others) : 'none told') : '') + row('Where', spot) + row('Above it', above !== null ? above + ' floor' + (above === 1 ? '' : 's') : '') + row('Posts shown', S.postsSaid ? String(S.posts.length) : '') + row('From the photos', crack)]];
      page('This is your building', `<div class="card one3d"><canvas class="c-all" aria-label="Your building in 3D with all your answers, drag to turn"></canvas><span class="tag">turn me</span>${all.map(([t, b]) => `<div><b>${t}</b>${b || '<span>Not known</span>'}</div>`).join('')}</div>
        <button class="go">${finished ? 'Photo: see below ↓' : 'Now photograph the crack'}</button>${S.full ? '' : '<button class="plain" data-k="more">Tell us more (about 5 minutes): it helps the engineer</button>'}<button class="plain" data-k="again">Start again</button><p class="small">A drawing, not to scale. It shows what you told us; an engineer checks it.</p>`);
      const big = q.querySelector('.c-all');
      if (big) {
        const draw = () => draw3d(big, S, view); draw(); let dr = null;
        big.addEventListener('pointerdown', (e) => { dr = {x: e.clientX, y: e.clientY, yaw: view.yaw, pitch: view.pitch}; view.auto = false; big.setPointerCapture(e.pointerId); });
        big.addEventListener('pointermove', (e) => { if (!dr) return; view.yaw = dr.yaw + (e.clientX - dr.x) * .012; view.pitch = Math.max(.1, Math.min(1.3, dr.pitch + (e.clientY - dr.y) * .008)); draw(); paint(); });
        big.addEventListener('pointerup', () => { dr = null; }); big.addEventListener('pointercancel', () => { dr = null; });
      }
      go(() => { if (!finished) { finished = true; B.keep('building', exportS()); show(); } let tries = 0; const toPhoto = () => { const t = document.getElementById('ph-photo-start'); if (t) t.scrollIntoView({block: 'start', behavior: calm ? 'auto' : 'smooth'}); else if (tries++ < 20) setTimeout(toPhoto, 250); else el.scrollIntoView({block: 'end'}); }; setTimeout(toPhoto, 400); });
      on((k) => {
        if (k === 'more') {  // D161: the questions the short path left out, in their order
          S.full = true; const first = STEPS.find(([key, ok]) => !SHORT.has(key) && (!ok || ok(S)));
          if (first) { next(first[0]); return; }
        }
        S = fresh(); list = []; chosen = -1; streetPic = null; typing = false; finished = false; view.auto = true; save(); B.keep('building', null); show(true);
      });
    },
  };
  function exportS() {
    const keys = 'lat lon from outline hole street ground soil use blocks age under base upper roof frame stairs level room side spot nexts kind built front deep people core made part start flats stairsn hh dunno'.split(' '), o = {version: 4};
    keys.forEach((k) => { o[k] = S[k] ?? null; });
    ['has', 'past', 'state', 'alarm', 'near', 'touch', 'tall', 'posts', 'others', 'nearby', 'since'].forEach((k) => { o[k] = S[k + 'Said'] ? S[k] : null; });
    return Object.assign(o, {accuracy_m: S.acc ?? null, outline_from: S.formFrom, floors: S.floorsSaid ? S.floors : null, floors_map: S.mapFloors, floors_from: S.floorsFrom ?? null, year_map: S.mapYear ?? null, around: S.around, floor_use: S.floorUse, near_at: S.nearAt, added: S.added, added_said: S.addedSaid, to_scale: false, said_by: 'resident', from_map: S.fromMap || null}, S.past.includes('openfloor') && !S.base ? {base: 'open'} : {}, S.past.includes('added') ? {added_said: 'yes'} : {});  // D188: from 'what happened'
  }
  function show(moved) {
    const ch = chapterOf(S.step);
    chap.innerHTML = FLOW.map(([name, st], c) => { const part = c < ch || S.step === 'end' ? 1 : c > ch ? 0 : (st.findIndex(([k]) => k === S.step) + .15) / st.length; return `<span class="${c === ch ? 'now' : ''}"><i><b style="width:${Math.round(part * 100)}%"></b></i>${name}</span>`; }).join('');
    (pages[S.step] || pages.where)(); paint(); save();
    if (moved && el.getBoundingClientRect().top < 0) el.scrollIntoView({block: 'start'});
  }
  if (!pages[S.step] || (S.step === 'pick' && !S.outline)) { S.step = 'where'; S.trail = []; }
  show();
  // D219: the way in is the wall's globe (builder_globe.js): share the location, the globe flies down to it. The
  // drone film of D207 to D211 (builder_intro.js) is no longer the start.
  // D220: first the Second Look film (once a session, started by a scroll or a double tap), then the globe
  const globe = () => { if (S.step === 'where' && !S.trail.length && !GS) GS = globeStart(el, {
    place: (lat, lon, acc) => { S.lat = lat; S.lon = lon; S.from = 'phone'; S.acc = acc; ask('near', {lat, lon}); show();
      setTimeout(() => { if (GS) { GS.stop(); GS = null; } }, 25000); },  // the map slow: the questions anyway
    find: (text) => { S.from = 'address'; ask('place', {text}); },  // D219: typed on the globe, it flies there too
    skip: () => { busy = false; B.ticket = null; list = []; next('pick'); }}); };
  if (S.step === 'where' && !S.trail.length && !intro(el, globe)) globe();
  return B;
}
