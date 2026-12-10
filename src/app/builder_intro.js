// D207 to D210: the way in, after basement.studio, in the app's own cyan. A drawn concrete-frame building among its
// neighbours, seen from above at a slant, like a drone; inside, a hall (columns, beams, a slab, infill walls) with one
// white crack in the far wall, the crack of the logo (logo.py CRACK). It waits for a tap. Then the drone flies down
// into the open ground floor and on, close to the crack (D210), the crack glows cyan, the logo's scan bracket
// (logo.py FRAME) closes around it, the name "Second Look" appears, everything falls away, and the bracket opens out
// to hold the questions. A drawing, not a real building and not a real crack. No library, no network: one canvas.
// A second tap or "Skip →" ends it. Once a session; never with "reduce motion". Only the look: no answer, no level.
const INTRO_KEY = 'sl-intro-1';
// the film after the tap, in ms (D209)
const T_FLY = 8600, T_GLOW = 9700, T_FRAME = 10700, T_NAME = 12100, T_FALL = 13300, T_END = 13700;  // D210: the drone first
const CYAN = '#22d3ee';  // the app's scan cyan (theme.py, logo.py GREY)
// the logo's own drawing, in its 50 x 50 box (logo.py FRAME and CRACK; a test keeps them equal)
const LOGO_FRAME = 'M5 18 L5 5 L18 5 M32 5 L45 5 L45 18 M45 32 L45 45 L32 45 M18 45 L5 45 L5 32';
const LOGO_CRACK = 'M25 2 L22 10 L27 17 L23 25 L28 33 L24 40 L26 48';
const INTRO_CSS = `
.bb{position:relative}
.bb .intro{position:relative;height:min(78vh,620px);background:#060a12;overflow:hidden;cursor:pointer}
.bb .intro canvas.gl{z-index:0}
.bb .intro canvas{position:absolute;inset:0;width:100%;height:100%;display:block;transition:transform .9s cubic-bezier(.6,0,.9,.4),opacity .9s}
.bb .intro .ui{position:absolute;inset:0;pointer-events:none;color:#f2f2f2;font-family:var(--mono,-apple-system,BlinkMacSystemFont,"SF Pro Display","Segoe UI","Noto Sans",Helvetica,Arial,sans-serif);transition:transform .9s cubic-bezier(.6,0,.9,.4),opacity .7s}
.bb .intro.fall canvas,.bb .intro.fall .ui{transform:translateY(70px);opacity:0}
.bb .intro .tl{position:absolute;left:16px;top:14px;font-size:11px;letter-spacing:.12em;text-transform:uppercase;opacity:.75}
.bb .intro .tr{position:absolute;right:16px;top:14px;font-size:11px;letter-spacing:.12em;text-transform:uppercase;opacity:.55}
.bb .intro .big{position:absolute;left:16px;right:16px;bottom:54px;font-family:-apple-system,BlinkMacSystemFont,"SF Pro Display","Segoe UI","Noto Sans",Helvetica,Arial,sans-serif;font-weight:800;font-size:clamp(34px,9vw,64px);line-height:.92;letter-spacing:-.045em;text-transform:uppercase}
.bb .intro .big em{font-style:normal;color:${CYAN}}
.bb .intro .bl{position:absolute;left:16px;bottom:18px;font-size:11px;letter-spacing:.12em;text-transform:uppercase;opacity:.6}
.bb .intro .sk{position:absolute;right:12px;bottom:10px;pointer-events:auto;font:600 12px/1 var(--mono,-apple-system,BlinkMacSystemFont,"SF Pro Display","Segoe UI","Noto Sans",Helvetica,Arial,sans-serif);letter-spacing:.12em;text-transform:uppercase;color:#f2f2f2;background:none;border:1px solid rgba(255,255,255,.35);padding:10px 14px;cursor:pointer}
.bb .intro .tap{position:absolute;left:50%;top:44%;transform:translate(-50%,-50%);width:74px;height:74px;border-radius:50%;border:1px solid rgba(255,255,255,.7);display:grid;place-items:center;font:600 11px/1 var(--mono,-apple-system,BlinkMacSystemFont,"SF Pro Display","Segoe UI","Noto Sans",Helvetica,Arial,sans-serif);letter-spacing:.12em;color:#fff;animation:slpulse 1.6s ease-in-out infinite}
@keyframes slpulse{50%{transform:translate(-50%,-50%) scale(1.12);border-color:${CYAN}}}
.bb .intro .bar{position:absolute;left:0;top:0;height:2px;background:${CYAN};width:0}
.bb .intro .name{position:absolute;left:0;right:0;text-align:center;font-family:-apple-system,BlinkMacSystemFont,"SF Pro Display","Segoe UI","Noto Sans",Helvetica,Arial,sans-serif;font-weight:700;font-size:clamp(30px,8.5vw,46px);letter-spacing:-.03em;color:#f4f6f8;opacity:0;transform:translateY(10px);transition:opacity .6s,transform .6s}
.bb .intro .name.on{opacity:1;transform:none}
.bb .intro .name svg{display:inline-block;width:1.1em;height:.567em;vertical-align:-.02em;margin:0 .02em 0 .03em}
.bb .intro .brk,.bb.framed::after{position:absolute;pointer-events:none;--k:${CYAN};--l:26px;--w:3px;background:
linear-gradient(var(--k),var(--k)) top left/var(--l) var(--w) no-repeat,linear-gradient(var(--k),var(--k)) top left/var(--w) var(--l) no-repeat,
linear-gradient(var(--k),var(--k)) top right/var(--l) var(--w) no-repeat,linear-gradient(var(--k),var(--k)) top right/var(--w) var(--l) no-repeat,
linear-gradient(var(--k),var(--k)) bottom left/var(--l) var(--w) no-repeat,linear-gradient(var(--k),var(--k)) bottom left/var(--w) var(--l) no-repeat,
linear-gradient(var(--k),var(--k)) bottom right/var(--l) var(--w) no-repeat,linear-gradient(var(--k),var(--k)) bottom right/var(--w) var(--l) no-repeat}
.bb .intro .brk{opacity:0;transform:scale(1.18);transition:opacity .5s,transform .6s cubic-bezier(.2,.7,.2,1)}
.bb .intro .brk.on{opacity:1;transform:none}
.bb .intro .brk.open{transition:left .8s cubic-bezier(.7,0,.2,1),top .8s cubic-bezier(.7,0,.2,1),width .8s cubic-bezier(.7,0,.2,1),height .8s cubic-bezier(.7,0,.2,1)}
.bb.framed::after{content:"";inset:6px;z-index:5;--l:22px}
.bb.playing::after{display:none}
.bb .intro.gone{opacity:0;transition:opacity .3s}
.bb.playing > :not(.intro):not(style){display:none}
.bb .q.rise,.bb .stage.rise,.bb .chap.rise{animation:slrise .7s cubic-bezier(.2,.7,.2,1) both}
@keyframes slrise{from{opacity:0;transform:translateY(18px)}to{opacity:1;transform:none}}
/* D211: the questions after igloo.inc: numbered answers in mono, each fading in from a blur, one after another */
.bb .grid{counter-reset:o}
.bb .pic{position:relative}
.bb .pic::before{counter-increment:o;content:counter(o,decimal-leading-zero);position:absolute;left:8px;top:7px;z-index:1;font:600 10px/1 var(--mono,-apple-system,BlinkMacSystemFont,"SF Pro Display","Segoe UI","Noto Sans",Helvetica,Arial,sans-serif);letter-spacing:.1em;color:var(--mut)}
.bb .q .grid .pic,.bb .q .plain,.bb .q .go,.bb .q .skip{animation:slin .55s cubic-bezier(.2,.7,.2,1) both}
.bb .q .grid .pic:nth-child(2){animation-delay:.05s}.bb .q .grid .pic:nth-child(3){animation-delay:.1s}.bb .q .grid .pic:nth-child(4){animation-delay:.15s}
.bb .q .grid .pic:nth-child(5){animation-delay:.2s}.bb .q .grid .pic:nth-child(6){animation-delay:.25s}.bb .q .grid .pic:nth-child(n+7){animation-delay:.3s}
.bb .q .go,.bb .q .plain,.bb .q .skip{animation-delay:.25s}
@keyframes slin{from{opacity:0;transform:translateY(10px);filter:blur(6px)}to{opacity:1;transform:none;filter:none}}
@media (prefers-reduced-motion:reduce){.bb .q *{animation:none!important}}
`;

// the hall, in metres: x across, y up, z away from the camera; the far wall stands at z = HALL_D
const HALL_W = 5.2, HALL_H = 3.1, HALL_D = 15;
const CRACK_AT = [0.9, 1.55], CRACK_BOX = 2.4;  // the logo's 50 x 50 box, as a square of the far wall (m)

function logoPoints(d) {  // "M25 2 L22 10 ..." to [[25, 2], [22, 10], ...] per stroke
  const out = []; for (const m of d.match(/[ML][^ML]+/g)) { const [x, y] = m.slice(1).trim().split(/\s+/).map(Number); if (m[0] === 'M') out.push([]); out[out.length - 1].push([x, y]); } return out;
}
const onWall = ([u, v]) => [CRACK_AT[0] + (u - 25) / 50 * CRACK_BOX, CRACK_AT[1] - (v - 25) / 50 * CRACK_BOX];

// the drone's path (D210): a cubic curve from above and in front, down through the open ground floor to the crack
const DRONE = [[-16, 17, -20], [-5, 7, -16], [0.6, 1.2, -6]], LOOK_FROM = [0, 3, 7];
const LIGHT = (() => { const v = [-.45, .8, -.4], n = Math.hypot(...v); return v.map((c) => c / n); })();

function hallScene() {
  // polygons: {pts, c: base grey, n: outward normal, one: drawn only from the outer side, line}
  const P = [];
  const tiles = (a, b, c, d, nu, nv, g, n, one, line) => {  // a quad cut in tiles, so the far-to-near order holds
    const at = (u, v) => [0, 1, 2].map((i) => (1 - v) * ((1 - u) * a[i] + u * b[i]) + v * ((1 - u) * d[i] + u * c[i]));
    for (let i = 0; i < nu; i++) for (let j = 0; j < nv; j++) P.push({pts: [at(i / nu, j / nv), at((i + 1) / nu, j / nv), at((i + 1) / nu, (j + 1) / nv), at(i / nu, (j + 1) / nv)], c: g, n, one, line});
  };
  const quad = (a, b, c, d, g, n, one, line) => tiles(a, b, c, d, 1, 1, g, n, one, line);
  const cut = (L, m) => Math.max(1, Math.ceil(L / m));
  const box = (x0, x1, y0, y1, z0, z1, g, m = 99) => {  // a closed box: each face seen only from outside
    quad([x0, y0, z0], [x1, y0, z0], [x1, y1, z0], [x0, y1, z0], g, [0, 0, -1], 1);
    quad([x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1], g, [0, 0, 1], 1);
    tiles([x0, y0, z0], [x0, y0, z1], [x0, y1, z1], [x0, y1, z0], cut(z1 - z0, m), 1, g, [-1, 0, 0], 1);
    tiles([x1, y0, z0], [x1, y0, z1], [x1, y1, z1], [x1, y1, z0], cut(z1 - z0, m), 1, g, [1, 0, 0], 1);
    tiles([x0, y1, z0], [x1, y1, z0], [x1, y1, z1], [x0, y1, z1], cut(x1 - x0, m), cut(z1 - z0, m), g, [0, 1, 0], 1);
    tiles([x0, y0, z0], [x1, y0, z0], [x1, y0, z1], [x0, y0, z1], cut(x1 - x0, m), cut(z1 - z0, m), g, [0, -1, 0], 1);
  };
  const windows = (x0, x1, y0, z0, z1, h, dark) => {  // a storey's windows on the four sides of a block
    const e = .02, wy0 = y0 + .9, wy1 = y0 + h - .6;
    for (let x = x0 + 1; x + 1.2 <= x1 - .6; x += 2.4) {
      quad([x, wy0, z0 - e], [x + 1.2, wy0, z0 - e], [x + 1.2, wy1, z0 - e], [x, wy1, z0 - e], dark, [0, 0, -1], 1);
      quad([x, wy0, z1 + e], [x + 1.2, wy0, z1 + e], [x + 1.2, wy1, z1 + e], [x, wy1, z1 + e], dark, [0, 0, 1], 1);
    }
    for (let z = z0 + 1; z + 1.2 <= z1 - .6; z += 2.6) {
      quad([x0 - e, wy0, z], [x0 - e, wy0, z + 1.2], [x0 - e, wy1, z + 1.2], [x0 - e, wy1, z], dark, [-1, 0, 0], 1);
      quad([x1 + e, wy0, z], [x1 + e, wy0, z + 1.2], [x1 + e, wy1, z + 1.2], [x1 + e, wy1, z], dark, [1, 0, 0], 1);
    }
  };
  // the ground around, the street in front
  tiles([-40, -.02, -36], [40, -.02, -36], [40, -.02, 44], [-40, -.02, 44], 14, 14, 40, [0, 1, 0], 1, 'ground');
  tiles([-40, -.01, -9], [40, -.01, -9], [40, -.01, -3], [-40, -.01, -3], 14, 1, 30, [0, 1, 0], 1, 'street');
  // the hall: the ground floor of our building, open at the front
  tiles([-HALL_W, 0, 0], [HALL_W, 0, 0], [HALL_W, 0, HALL_D], [-HALL_W, 0, HALL_D], 7, 10, 52, [0, 1, 0], 1, 'floor');
  tiles([-HALL_W, HALL_H, 0], [HALL_W, HALL_H, 0], [HALL_W, HALL_H, HALL_D], [-HALL_W, HALL_H, HALL_D], 7, 10, 40, [0, -1, 0], 1);
  tiles([-HALL_W, 0, HALL_D], [HALL_W, 0, HALL_D], [HALL_W, HALL_H, HALL_D], [-HALL_W, HALL_H, HALL_D], 7, 2, 96, [0, 0, -1], 0, 'wall');
  for (const sx of [-1, 1]) for (const [z0, z1] of [[0, 3.2], [7.4, 10.6]]) {  // infill between the columns, open bays
    const x = sx * HALL_W; tiles([x, 0, z0], [x, 0, z1], [x, HALL_H, z1], [x, HALL_H, z0], 2, 2, 66, [sx, 0, 0], 0);
  }
  for (const z of [.2, 3.2, 7.4, 11.6, 14.8]) {
    for (const x of [-5, -1.7, 1.7, 5]) if (z === .2 || z === 14.8 || Math.abs(x) === 5) box(x - .2, x + .2, 0, HALL_H, z - .2, z + .2, 82);  // the frame's edge
    if (z > 1 && z < 14) for (const x of [-2.9, 2.9]) box(x - .2, x + .2, 0, HALL_H, z - .2, z + .2, 82);  // columns inside
    if (z > 1 && z < 14) box(-HALL_W, HALL_W, HALL_H - .45, HALL_H - .01, z - .17, z + .17, 72);            // beams across
  }
  box(-.2, .2, HALL_H - .38, HALL_H - .01, 0, HALL_D, 66);  // one beam along the middle
  // the floors above: slabs with their edges, infill walls with windows, a roof with a tank
  box(-5.45, 5.45, HALL_H, HALL_H + .3, -.25, HALL_D + .25, 88, 3);
  for (let i = 0; i < 2; i++) {
    const y0 = HALL_H + .3 + i * 3.1;
    box(-HALL_W, HALL_W, y0, y0 + 2.8, 0, HALL_D, 70, 3); windows(-HALL_W, HALL_W, y0, 0, HALL_D, 2.8, 16);
    box(-5.45, 5.45, y0 + 2.8, y0 + 3.1, -.25, HALL_D + .25, 88, 3);
  }
  box(2, 4, HALL_H + 6.5, HALL_H + 7.6, 9, 11, 60);
  // the neighbours: a lower block to the left, a taller one to the right, one behind
  for (const [x0, x1, z0, z1, n] of [[-17, -7.5, 0, 13, 2], [7.5, 17, 2, 16, 3], [-6, 6, 18, 27, 4], [-18, -8, 16, 26, 3]]) {
    for (let i = 0; i < n; i++) { const y0 = i * 3.1; box(x0, x1, y0, y0 + 3.1, z0, z1, 62 - i * 2, 3.5); windows(x0, x1, y0, z0, z1, 3.1, 18); }
  }
  return P;
}

function intro(el, done) {
  let seen = false;
  try { seen = sessionStorage.getItem(INTRO_KEY) === '1'; } catch (e) {}
  if (seen || window.matchMedia('(prefers-reduced-motion: reduce)').matches) return false;
  const box = document.createElement('div'); box.className = 'intro'; box.setAttribute('role', 'img');
  box.setAttribute('aria-label', 'A concrete building seen from above; the view flies into its ground floor, to a crack in the far wall, and the name Second Look appears');
  const mark = `<svg viewBox="0 0 264 136" aria-hidden="true"><g transform="translate(13 10) scale(2.28)"><path d="${LOGO_FRAME}" fill="none" stroke="${CYAN}" stroke-width="10"/></g><g transform="translate(139 10) scale(2.28)"><path d="${LOGO_FRAME}" fill="none" stroke="#f4f6f8" stroke-width="10"/><path d="${LOGO_CRACK}" fill="none" stroke="${CYAN}" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/></g></svg>`;
  box.innerHTML = `<canvas></canvas><div class="bar"></div><div class="ui"><div class="tl">Second Look / 001</div><div class="tr">Scroll or tap twice</div><div class="big">Every crack<br>tells <em>a story.</em></div><div class="bl">A drawing, not your building</div><div class="name" role="img" aria-label="Second Look">Second L${mark}k</div><button class="sk">Skip →</button></div><div class="tap" aria-hidden="true">SCROLL</div><div class="brk"></div>`;
  el.prepend(box); el.classList.add('playing');
  const cv = box.querySelector('canvas'), cx = cv.getContext('2d'), big = box.querySelector('.big'), bar = box.querySelector('.bar');
  const name = box.querySelector('.name'), brk = box.querySelector('.brk');
  const G = film3d(box, cv);  // D211: Three.js when it can; else the canvas film below
  const P = G ? [] : hallScene(), CR = logoPoints(LOGO_CRACK).map((s) => s.map(onWall));
  const grain = document.createElement('canvas'); grain.width = grain.height = 128;  // a fixed grain, drawn once
  { const g = grain.getContext('2d'), im = g.createImageData(128, 128); let s = 7;
    for (let i = 0; i < im.data.length; i += 4) { s = (s * 16807) % 2147483647; const v = s % 255; im.data[i] = im.data[i + 1] = im.data[i + 2] = v; im.data[i + 3] = 22; }
    g.putImageData(im, 0, 0); }
  const ease = (t) => t < .5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;
  const span = (ms, a, b) => Math.max(0, Math.min(1, (ms - a) / (b - a)));
  let t0 = null, over = false, started = false, W = 0, H = 0, dpr = 1, rect = null, stage = 0;
  function size() { dpr = Math.min(2, window.devicePixelRatio || 1); W = box.clientWidth; H = box.clientHeight; cv.width = W * dpr; cv.height = H * dpr; }
  size();
  function frame(now) {
    if (over) return;
    if (!started) t0 = now; else if (t0 === null) t0 = now;  // D208: still until the first tap
    const ms = now - t0, k = ease(span(ms, 0, T_FLY));
    if (W !== box.clientWidth || H !== box.clientHeight) size();
    const f = Math.max(W, H) * .62, side = Math.min(W * .62, H * .5);  // the bracket's size on screen at the end
    const endZ = HALL_D - f * CRACK_BOX / side, near = .05;
    const pts = [...DRONE, [CRACK_AT[0], CRACK_AT[1], endZ]], u = k, w4 = [(1 - u) ** 3, 3 * (1 - u) ** 2 * u, 3 * (1 - u) * u * u, u ** 3];
    const pos = [0, 1, 2].map((i) => pts.reduce((a, p, j) => a + w4[j] * p[i], 0));
    const turn = (x) => x * x * (3 - 2 * x), lk = turn(Math.max(0, Math.min(1, (u - .3) / .5)));
    const aim = [0, 1, 2].map((i) => LOOK_FROM[i] + ([CRACK_AT[0], CRACK_AT[1], HALL_D][i] - LOOK_FROM[i]) * lk);
    const norm = (v) => { const n = Math.hypot(...v) || 1; return v.map((c) => c / n); };
    const fw = norm(aim.map((c, i) => c - pos[i])), rt = norm([fw[2], 0, -fw[0]]), up = [fw[1] * rt[2] - fw[2] * rt[1], fw[2] * rt[0] - fw[0] * rt[2], fw[0] * rt[1] - fw[1] * rt[0]];  // up = forward x right
    const view = (p) => { const v = [p[0] - pos[0], p[1] - pos[1], p[2] - pos[2]]; return [v[0] * rt[0] + v[1] * rt[1] + v[2] * rt[2], v[0] * up[0] + v[1] * up[1] + v[2] * up[2], v[0] * fw[0] + v[1] * fw[1] + v[2] * fw[2]]; };
    const roll = .03 * Math.sin(k * Math.PI);
    const glow = span(ms, T_FLY, T_GLOW); let pr;
    cx.setTransform(dpr, 0, 0, dpr, 0, 0);
    if (G) { pr = G.draw(pos, aim, roll, glow, f, W, H, started ? ms : 0); cx.clearRect(0, 0, W, H); } else {
    cx.fillStyle = '#050506'; cx.fillRect(0, 0, W, H);
    cx.save(); cx.translate(W / 2, H * .46); cx.rotate(roll);
    const prv = ([x, y, d]) => [f * x / d, -f * y / d, d];
    pr = (p) => prv(view(p));
    const clip = (pts) => {  // in camera space: keep what is in front of the camera (one plane)
      const out = []; for (let i = 0; i < pts.length; i++) {
        const a = pts[i], b = pts[(i + 1) % pts.length], da = a[2] - near, db = b[2] - near;
        if (da >= 0) out.push(a);
        if ((da >= 0) !== (db >= 0)) { const s = da / (da - db); out.push([a[0] + (b[0] - a[0]) * s, a[1] + (b[1] - a[1]) * s, a[2] + (b[2] - a[2]) * s]); }
      } return out;
    };
    const polys = []; let walls = 0;
    for (const p of P) {
      const m = [0, 1, 2].map((i) => p.pts.reduce((a, v) => a + v[i], 0) / p.pts.length), to = [pos[0] - m[0], pos[1] - m[1], pos[2] - m[2]];
      const facing = to[0] * p.n[0] + to[1] * p.n[1] + to[2] * p.n[2];
      if (p.one && facing <= 0) continue;  // the back of a closed box
      const c = clip(p.pts.map(view)); if (c.length < 3) continue;
      polys.push({q: c.map(prv), d: p.line === 'ground' ? 3e9 : p.line === 'street' ? 2e9 : p.line === 'floor' ? 1e9 : Math.hypot(...to), p, lit: Math.abs(p.n[0] * LIGHT[0] + p.n[1] * LIGHT[1] + p.n[2] * LIGHT[2]) * (facing < 0 ? .6 : 1)});
      if (p.line === 'wall') walls++;
    }
    polys.sort((a, b) => b.d - a.d);
    for (const {q, d, p, lit} of polys) {
      const fog = Math.max(.3, 1 - Math.min(d, Math.hypot(...p.pts[0].map((v, i) => v - pos[i]))) / 85), g = Math.round(p.c * (.62 + .5 * lit) * fog + 6 * (1 - fog));
      cx.beginPath(); q.forEach(([x, y], i) => (i ? cx.lineTo(x, y) : cx.moveTo(x, y))); cx.closePath();
      cx.fillStyle = `rgb(${g},${g},${g + 2})`; cx.fill();
      cx.strokeStyle = p.line === 'floor' || p.line === 'ground' ? `rgba(255,255,255,${.05 * fog})` : `rgb(${g},${g},${g + 2})`; cx.lineWidth = .8; cx.stroke();
      if (p.line === 'wall' && --walls > 0) continue;  // the crack goes on after the last piece of the far wall
      if (p.line === 'wall') {  // the logo's crack, white, then glowing cyan (D209)
        const d0 = Math.max(.1, view([CRACK_AT[0], CRACK_AT[1], HALL_D])[2]), w = Math.max(1.2, f * .022 / d0);
        cx.lineCap = cx.lineJoin = 'round';
        const col = `rgb(${Math.round(255 + (34 - 255) * glow)},${Math.round(255 + (211 - 255) * glow)},${Math.round(255 + (238 - 255) * glow)})`;
        for (const s of CR) {
          cx.beginPath(); s.forEach((pt, i) => { const [x, y] = pr([pt[0], pt[1], HALL_D - .001]); i ? cx.lineTo(x, y) : cx.moveTo(x, y); });
          if (glow > 0) { cx.shadowColor = CYAN; cx.shadowBlur = 28 * glow; cx.strokeStyle = `rgba(34,211,238,${.35 * glow})`; cx.lineWidth = w * 4; cx.stroke(); }
          cx.shadowBlur = 0; cx.strokeStyle = col; cx.lineWidth = w; cx.stroke();
        }
      }
    }
    cx.restore();
    const gl = cx.createRadialGradient(W * .12, H * .35, 0, W * .12, H * .35, W * .9); gl.addColorStop(0, 'rgba(255,255,255,.07)'); gl.addColorStop(1, 'rgba(0,0,0,.35)');
    cx.fillStyle = gl; cx.fillRect(0, 0, W, H);
    }
    if (G) { const vg = cx.createRadialGradient(W / 2, H * .46, H * .2, W / 2, H * .46, H * .8); vg.addColorStop(0, 'rgba(0,0,0,0)'); vg.addColorStop(1, 'rgba(2,4,10,.55)'); cx.fillStyle = vg; cx.fillRect(0, 0, W, H); }
    cx.fillStyle = cx.createPattern(grain, 'repeat'); cx.fillRect(0, 0, W, H);
    big.style.opacity = started ? Math.max(0, 1 - span(ms, T_FLY * .35, T_FLY * .7)) : 1;
    bar.style.width = (started ? Math.min(100, ms / T_END * 100) : 0) + '%';
    // the bracket: the logo's frame around the crack, where the crack's 50 x 50 box stands on the screen
    if (!rect || stage < 3) {
      const a = pr([...onWall([0, 0]), HALL_D]), b = pr([...onWall([50, 50]), HALL_D]);
      if (a[2] > 0 && b[2] > 0) {
      const pad = (b[0] - a[0]) * 5 / 50;  // the frame's corners are drawn 5 units inside the box
      rect = {x: W / 2 + a[0] + pad, y: H * .46 + a[1] + pad, w: b[0] - a[0] - 2 * pad, h: b[1] - a[1] - 2 * pad};
      Object.assign(brk.style, {left: rect.x + 'px', top: rect.y + 'px', width: rect.w + 'px', height: rect.h + 'px'});
      name.style.top = Math.min(H - 110, rect.y + rect.h + 22) + 'px';
    } }
    if (started && stage < 1 && ms >= T_GLOW) { stage = 1; brk.classList.add('on'); }
    if (started && stage < 2 && ms >= T_FRAME) { stage = 2; name.classList.add('on'); scramble(name, 700); }
    if (started && stage < 3 && ms >= T_NAME) {  // everything falls away; the bracket opens out to the card
      stage = 3; box.classList.add('fall'); brk.classList.add('open'); void brk.offsetWidth;
      Object.assign(brk.style, {left: '6px', top: '6px', width: (W - 12) + 'px', height: (H - 12) + 'px'});
    }
    if (started && ms >= T_END) return end();
    requestAnimationFrame(frame);
  }
  function end() {
    if (over) return; over = true; unhook();
    try { sessionStorage.setItem(INTRO_KEY, '1'); } catch (e) {}
    box.classList.add('gone'); if (G) setTimeout(() => G.stop(), 320);
    setTimeout(() => {
      box.remove(); el.classList.remove('playing');  // the questions, inside the bracket (.bb.framed)
      for (const s of el.querySelectorAll('.stage,.chap,.q')) { s.classList.remove('rise'); void s.offsetWidth; s.classList.add('rise'); }
      if (done) done();
    }, 300);
  }
  // D220: the film starts when the resident tries to scroll (wheel, a swipe) or taps twice; once it runs, a tap ends it
  const go = () => { if (started || over) return; started = true; t0 = null; const tp = box.querySelector('.tap'); if (tp) tp.remove(); };
  let lastTap = 0;
  box.addEventListener('click', () => { if (started) return end(); const t = performance.now(); if (t - lastTap < 450) go(); lastTap = t; });
  box.addEventListener('dblclick', go);
  const tries = ['wheel', 'touchmove'], tryGo = () => go();
  tries.forEach((ev) => { window.addEventListener(ev, tryGo, {passive: true}); box.addEventListener(ev, tryGo, {passive: true}); });
  const unhook = () => tries.forEach((ev) => window.removeEventListener(ev, tryGo));
  box.querySelector('.sk').addEventListener('click', (e) => { e.stopPropagation(); end(); });
  for (const n of box.querySelectorAll('.tl,.tr,.big,.bl')) scramble(n, 900);  // D211: igloo.inc's settling letters
  requestAnimationFrame(frame);
  return true;
}
