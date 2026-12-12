// D230: the way in starts at the crack. The far wall of a drawn concrete hall (columns, beams, a slab, infill walls),
// full screen, the name Second Look on it, its only words. The name breaks along the crack in its second "o" and its
// halves move apart; at that moment the crack of the logo (logo.py CRACK) starts to grow in the wall, and the wall
// shakes harder as it grows: at its full length the shaking is at its strongest, never more. The crack never opens.
// Then, quickly, the camera flies into it while it glows cyan and white, the light fills the screen and the globe (D219)
// comes towards you out of it, from small to large, in about four seconds. A touch, scroll or key makes it go faster. A drawing, not a real building and not a
// real crack. Three.js when it can (builder_three.js, D211), else one canvas; no network. Once a session; never with
// "reduce motion". Only the look: no answer, no level.
// (D207 to D210, the drone flight, and D220, the written prompt to scroll, are replaced.)
const INTRO_KEY = 'sl-intro-1';
// from the start, in ms: the name parts, the crack starts and the shaking with it; the crack has its length and the
// shaking its peak, and the flight into it starts, glowing on the way; the white; the globe; the end
const T_LOGO = 900, T_SHAKE = T_LOGO, T_GROWN = 2900, T_GLOW0 = T_GROWN, T_GLOW1 = 3500, T_IN0 = T_GROWN, T_IN1 = 4000, T_WHITE0 = 3500, T_WHITE = 4000, T_END = 4900;
const CYAN = '#22d3ee';  // the app's scan cyan (theme.py, logo.py GREY)
// the logo's own drawing, in its 50 x 50 box (logo.py FRAME and CRACK; a test keeps them equal)
const LOGO_FRAME = 'M5 18 L5 5 L18 5 M32 5 L45 5 L45 18 M45 32 L45 45 L32 45 M18 45 L5 45 L5 32';
const LOGO_CRACK = 'M25 2 L22 10 L27 17 L23 25 L28 33 L24 40 L26 48';
const INTRO_CSS = `
.bb{position:relative}
.bb .intro{position:fixed;inset:0;width:100vw;height:100vh;height:100dvh;z-index:2147483000;background:#060a12;overflow:hidden;cursor:pointer;touch-action:none;-webkit-user-select:none;user-select:none}
.bb .intro canvas{position:absolute;inset:0;width:100%;height:100%;display:block}
.bb .intro canvas.gl{z-index:0}
.bb .intro .ilogo{position:absolute;left:0;top:0;z-index:2;pointer-events:none;opacity:0}
.bb .intro .ilogo .h{position:absolute;left:0;top:0;white-space:nowrap;font:700 clamp(38px,11.5vw,76px)/1 -apple-system,BlinkMacSystemFont,"SF Pro Display","Segoe UI",Helvetica,Arial,sans-serif;letter-spacing:-.02em;color:#f4f6f8;text-shadow:0 2px 22px rgba(0,0,0,.5);will-change:transform,opacity}
.bb .intro .ilogo svg{display:inline-block;width:1.35em;height:.695em;vertical-align:-.03em;margin:0 .02em 0 .03em;overflow:visible}
.bb .intro .flash{position:absolute;inset:0;pointer-events:none;opacity:0;background:radial-gradient(circle at 50% 48%,#ffffff 0%,#f1fcfe 38%,#dcf3f7 78%,#cbe9ef 100%)}
.bb .intro.gone{opacity:0;transition:opacity .9s ease}
.bb.framed::after{position:absolute;pointer-events:none;--k:${CYAN};--l:26px;--w:3px;background:
linear-gradient(var(--k),var(--k)) top left/var(--l) var(--w) no-repeat,linear-gradient(var(--k),var(--k)) top left/var(--w) var(--l) no-repeat,
linear-gradient(var(--k),var(--k)) top right/var(--l) var(--w) no-repeat,linear-gradient(var(--k),var(--k)) top right/var(--w) var(--l) no-repeat,
linear-gradient(var(--k),var(--k)) bottom left/var(--l) var(--w) no-repeat,linear-gradient(var(--k),var(--k)) bottom left/var(--w) var(--l) no-repeat,
linear-gradient(var(--k),var(--k)) bottom right/var(--l) var(--w) no-repeat,linear-gradient(var(--k),var(--k)) bottom right/var(--w) var(--l) no-repeat}
.bb.framed::after{content:"";inset:6px;z-index:5;--l:22px}
.bb.playing::after{display:none}
.bb.playing > :not(.intro):not(style):not(.gs){display:none}
/* D211: the questions after igloo.inc: numbered answers in mono, each fading in from a blur, one after another */
.bb .grid{counter-reset:o}
.bb .pic{position:relative}
.bb .pic::before{counter-increment:o;content:counter(o,decimal-leading-zero);position:absolute;left:8px;top:7px;z-index:1;font:600 10px/1 var(--mono,ui-monospace,monospace);letter-spacing:.1em;color:var(--mut)}
.bb .q .grid .pic,.bb .q .plain,.bb .q .go,.bb .q .skip{animation:slin .55s cubic-bezier(.2,.7,.2,1) both}
.bb .q .grid .pic:nth-child(2){animation-delay:.05s}.bb .q .grid .pic:nth-child(3){animation-delay:.1s}.bb .q .grid .pic:nth-child(4){animation-delay:.15s}
.bb .q .grid .pic:nth-child(5){animation-delay:.2s}.bb .q .grid .pic:nth-child(6){animation-delay:.25s}.bb .q .grid .pic:nth-child(n+7){animation-delay:.3s}
.bb .q .go,.bb .q .plain,.bb .q .skip{animation-delay:.25s}
@keyframes slin{from{opacity:0;transform:translateY(10px);filter:blur(6px)}to{opacity:1;transform:none;filter:none}}
@media (prefers-reduced-motion:reduce){.bb .q *{animation:none!important}}
`;

const HALL_W = 5.2, HALL_H = 3.1, HALL_D = 15;
const CRACK_AT = [0.9, 1.55], CRACK_BOX = 2.4;  // the logo's 50 x 50 box, as a square of the far wall (m)

function logoPoints(d) {  // "M25 2 L22 10 ..." to [[25, 2], [22, 10], ...] per stroke
  const out = []; for (const m of d.match(/[ML][^ML]+/g)) { const [x, y] = m.slice(1).trim().split(/\s+/).map(Number); if (m[0] === 'M') out.push([]); out[out.length - 1].push([x, y]); } return out;
}
const onWall = ([u, v]) => [CRACK_AT[0] + (u - 25) / 50 * CRACK_BOX, CRACK_AT[1] - (v - 25) / 50 * CRACK_BOX];

// the camera at rest, in front of the crack (D230), and where it ends: just before the wall, inside the tear
const REST = [CRACK_AT[0] - .32, 1.45, HALL_D - 3.1], INTO = [CRACK_AT[0], CRACK_AT[1], HALL_D - .1];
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

// the name as in the app's header (logo.py logo_title): "Second L", the two frames, the crack in the second, "k"
const INTRO_LOGO = (() => {
  const oo = `<svg viewBox="0 0 264 136" aria-hidden="true"><g transform="translate(139 10) scale(2.28)"><path d="${LOGO_FRAME}" fill="none" stroke="#eef1f5" stroke-width="10"/>`
    + `<path d="${LOGO_CRACK}" fill="none" stroke="#000000" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/></g>`
    + `<g transform="translate(13 10) scale(2.28)"><path d="${LOGO_FRAME}" fill="none" stroke="${CYAN}" stroke-width="10"/></g></svg>`;
  const one = (side) => `<span class="h ${side}">Second L${oo}k</span>`;
  return `<div class="ilogo" aria-hidden="true">${one('l')}${one('r')}</div>`;
})();

function intro(el, done) {
  let seen = false;
  try { seen = sessionStorage.getItem(INTRO_KEY) === '1'; } catch (e) {}
  if (seen || window.matchMedia('(prefers-reduced-motion: reduce)').matches) return false;
  const box = document.createElement('div'); box.className = 'intro'; box.setAttribute('role', 'img'); box.tabIndex = 0;
  box.setAttribute('aria-label', 'A crack in a concrete wall. Touch the screen, scroll or press a key to begin.');
  box.innerHTML = '<canvas></canvas><div class="flash"></div>' + INTRO_LOGO;
  el.prepend(box); el.classList.add('playing');
  const cv = box.querySelector('canvas'), cx = cv.getContext('2d'), flash = box.querySelector('.flash');
  const lg = box.querySelector('.ilogo'), lh = lg.querySelector('.h.l'), rh = lg.querySelector('.h.r');
  const G = film3d(box, cv);  // D211: Three.js when it can; else the canvas drawing below
  const P = G ? [] : hallScene(), CM = crackOnce().main, CR = [CM.filter((_, i) => i % 4 === 0 || i === CM.length - 1)];  // the real crack's course
  const grain = document.createElement('canvas'); grain.width = grain.height = 128;  // a fixed grain, drawn once
  { const g = grain.getContext('2d'), im = g.createImageData(128, 128); let s = 7;
    for (let i = 0; i < im.data.length; i += 4) { s = (s * 16807) % 2147483647; const v = s % 255; im.data[i] = im.data[i + 1] = im.data[i + 2] = v; im.data[i + 3] = 22; }
    g.putImageData(im, 0, 0); }
  // the tear: the crack's line, on to the floor and the ceiling once it opens; a fixed roughness along its edges
  const line = CR[0], jag = line.map((_, i) => .55 + .45 * Math.abs(Math.sin(i * 2.7 + 1.3)));
  const ease = (t) => t < .5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2, easeIn = (t) => t * t * t;
  const span = (ms, a, b) => Math.max(0, Math.min(1, (ms - a) / (b - a)));
  let last = null, ms = 0, fast = false, over = false, handed = false, W = 0, H = 0, dpr = 1, nextBuzz = 0;
  // the phone shakes with the wall: Android's vibration; on an iPhone (iOS 18) the tick of a switch, the only touch
  // feedback a page has there. Either only when the browser allows it (mostly after a first touch); else nothing
  const tick = document.createElement('label'); tick.setAttribute('aria-hidden', 'true'); tick.style.cssText = 'position:absolute;left:0;top:0;width:1px;height:1px;overflow:hidden;opacity:0;pointer-events:none';
  tick.innerHTML = '<input type="checkbox" switch tabindex="-1">'; box.appendChild(tick);
  const vib = typeof navigator.vibrate === 'function';
  const buzz = (len) => { try { if (vib) navigator.vibrate(Math.round(len)); else tick.click(); } catch (e) {} };
  function size() { dpr = Math.min(2, window.devicePixelRatio || 1); W = box.clientWidth; H = box.clientHeight; cv.width = W * dpr; cv.height = H * dpr; cut(); }
  // the name cut along the crack in its second "o": two copies of it, each clipped to its side of the crack; the name
  // in the middle of the screen
  function cut() {
    const sv = lh.querySelector('svg'), sb = sv.getBoundingClientRect(), lb = lh.getBoundingClientRect(); if (!sb.width) return;
    const k = sb.width / 264, pts = logoPoints(LOGO_CRACK)[0].map(([u, v]) => [sb.left - lb.left + (139 + 2.28 * u) * k, sb.top - lb.top + (10 + 2.28 * v) * k]);
    const line = [[pts[0][0], -60], ...pts, [pts[pts.length - 1][0], lb.height + 60]];
    const poly = (x) => 'polygon(' + [[x, -60], ...line, [x, lb.height + 60]].map(([a, b]) => `${a}px ${b}px`).join(',') + ')';
    lh.style.clipPath = lh.style.webkitClipPath = poly(-60); rh.style.clipPath = rh.style.webkitClipPath = poly(lb.width + 60);
    lg.style.transform = `translate(${(W - lb.width) / 2}px, ${H * .46 - lb.height / 2}px)`;
  }
  size(); if (document.fonts && document.fonts.ready) document.fonts.ready.then(cut);
  function frame(now) {
    if (over) return;
    if (last === null) last = now;
    ms += Math.min(80, now - last) * (fast ? 2.2 : 1); last = now;  // the film's own time: faster after a touch
    const idle = ms / 1000;
    if (W !== box.clientWidth || H !== box.clientHeight) size();
    const f = Math.max(W, H) * .62;
    // the shaking and the crack grow together; then the glow; then the flight into it (slow first, then fast)
    const quake = ease(span(ms, T_SHAKE, T_GROWN)), grown = .04 + .96 * quake;
    const glow = .1 + 1.5 * ease(span(ms, T_GLOW0, T_GLOW1)), k = easeIn(span(ms, T_IN0, T_IN1)), o = 0, ext = 0;
    // the shaking: subtle, slow and smooth, a sway of a few millimetres (slow waves, a faint quicker one on top)
    const amp = ms < T_SHAKE ? 0 : (.0006 + .0085 * quake) * (1 - .85 * k);
    const wave = (a, b, c) => Math.sin(ms * a + c) * .75 + Math.sin(ms * b + c * 2) * .25;
    const shake = [amp * wave(.0105, .031, 1), amp * .8 * wave(.0083, .027, 2)];
    const pos = [0, 1, 2].map((i) => REST[i] + (INTO[i] - REST[i]) * k + (i < 2 ? shake[i] : 0));
    const aim = [CRACK_AT[0], CRACK_AT[1], HALL_D];
    const norm = (v) => { const n = Math.hypot(...v) || 1; return v.map((c) => c / n); };
    const fw = norm(aim.map((c, i) => c - pos[i])), rt = norm([fw[2], 0, -fw[0]]), up = [fw[1] * rt[2] - fw[2] * rt[1], fw[2] * rt[0] - fw[0] * rt[2], fw[0] * rt[1] - fw[1] * rt[0]];
    const view = (p) => { const v = [p[0] - pos[0], p[1] - pos[1], p[2] - pos[2]]; return [v[0] * rt[0] + v[1] * rt[1] + v[2] * rt[2], v[0] * up[0] + v[1] * up[1] + v[2] * up[2], v[0] * fw[0] + v[1] * fw[1] + v[2] * fw[2]]; };
    const roll = .004 * quake * (1 - k) * Math.sin(ms * .0071);
    let pr;
    cx.setTransform(dpr, 0, 0, dpr, 0, 0);
    const part = ease(span(ms, T_LOGO, T_LOGO + 850)), gone = span(ms, T_LOGO + 350, T_LOGO + 1000), show = Math.min(1, ms / 260);
    if (G) { pr = G.draw(pos, aim, roll, glow, f, W, H, ms, {grow: grown, split: 0, shake: ms < T_SHAKE ? 0 : (.08 + .42 * quake) * (1 - k), logo: {show, part, fade: gone}}); cx.clearRect(0, 0, W, H); } else {
      cx.fillStyle = '#050506'; cx.fillRect(0, 0, W, H);
      cx.save(); cx.translate(W / 2, H * .46); cx.rotate(roll);
      const near = .05, prv = ([x, y, d]) => [f * x / d, -f * y / d, d];
      pr = (p) => prv(view(p));
      const clip = (pts) => {  // in camera space: keep what is in front of the camera (one plane)
        const out = []; for (let i = 0; i < pts.length; i++) {
          const a = pts[i], b = pts[(i + 1) % pts.length], da = a[2] - near, db = b[2] - near;
          if (da >= 0) out.push(a);
          if ((da >= 0) !== (db >= 0)) { const s = da / (da - db); out.push([a[0] + (b[0] - a[0]) * s, a[1] + (b[1] - a[1]) * s, a[2] + (b[2] - a[2]) * s]); }
        } return out;
      };
      const polys = [];
      for (const p of P) {
        const m = [0, 1, 2].map((i) => p.pts.reduce((a, v) => a + v[i], 0) / p.pts.length), to = [pos[0] - m[0], pos[1] - m[1], pos[2] - m[2]];
        const facing = to[0] * p.n[0] + to[1] * p.n[1] + to[2] * p.n[2];
        if (p.one && facing <= 0) continue;
        const c = clip(p.pts.map(view)); if (c.length < 3) continue;
        polys.push({q: c.map(prv), d: p.line === 'ground' ? 3e9 : p.line === 'street' ? 2e9 : p.line === 'floor' ? 1e9 : Math.hypot(...to), p, lit: Math.abs(p.n[0] * LIGHT[0] + p.n[1] * LIGHT[1] + p.n[2] * LIGHT[2]) * (facing < 0 ? .6 : 1)});
      }
      polys.sort((a, b) => b.d - a.d);
      for (const {q, d, p, lit} of polys) {
        const fog = Math.max(.3, 1 - Math.min(d, Math.hypot(...p.pts[0].map((v, i) => v - pos[i]))) / 85), g = Math.round(p.c * (.62 + .5 * lit) * fog + 6 * (1 - fog));
        cx.beginPath(); q.forEach(([x, y], i) => (i ? cx.lineTo(x, y) : cx.moveTo(x, y))); cx.closePath();
        cx.fillStyle = `rgb(${g},${g},${g + 2})`; cx.fill();
        cx.strokeStyle = p.line === 'floor' || p.line === 'ground' ? `rgba(255,255,255,${.05 * fog})` : `rgb(${g},${g},${g + 2})`; cx.lineWidth = .8; cx.stroke();
      }
      cx.restore();
    }
    // the crack in screen space: a thin line at rest, a glowing tear once it opens
    const at = (p) => { const q = pr([p[0], p[1], HALL_D - .001]); return [W / 2 + q[0], H * .46 + q[1]]; };
    const pts = [[line[0][0], line[0][1] + (HALL_H - line[0][1]) * ext], ...line, [line[line.length - 1][0], line[line.length - 1][1] * (1 - ext)]];
    const n = pts.length, half = pts.map((p, i) => (i === 0 || i === n - 1 ? .25 : jag[i - 1]) * o * .6 * Math.sin(Math.PI * (.12 + .76 * i / (n - 1))));
    if (o > 0 && !G) {  // the canvas drawing's tear; in 3D the wall itself opens (film3d)
      const L = pts.map((p, i) => at([p[0] - half[i], p[1]])), R = pts.map((p, i) => at([p[0] + half[i], p[1]])).reverse(), c = at([CRACK_AT[0], CRACK_AT[1]]);
      cx.save(); cx.beginPath(); L.concat(R).forEach(([x, y], i) => (i ? cx.lineTo(x, y) : cx.moveTo(x, y))); cx.closePath();
      const gr = cx.createRadialGradient(c[0], c[1], 0, c[0], c[1], Math.max(40, Math.abs(L[0][1] - L[L.length - 1][1]) * .7));
      gr.addColorStop(0, '#ffffff'); gr.addColorStop(.35, '#d4fbff'); gr.addColorStop(1, CYAN);
      cx.shadowColor = CYAN; cx.shadowBlur = 30 + 60 * o; cx.fillStyle = gr; cx.fill();
      cx.shadowBlur = 0; cx.strokeStyle = 'rgba(4,8,14,.55)'; cx.lineWidth = 1.2; cx.stroke(); cx.restore();
    } else if (!G) {  // the canvas drawing: the crack itself, white with its faint glow
      cx.save(); cx.lineCap = cx.lineJoin = 'round'; cx.beginPath(); line.forEach((p, i) => { const [x, y] = at(p); i ? cx.lineTo(x, y) : cx.moveTo(x, y); });
      cx.shadowColor = CYAN; cx.shadowBlur = 18 * glow; cx.strokeStyle = '#ffffff'; cx.lineWidth = Math.max(1.4, f * .02 / Math.max(.5, HALL_D - pos[2])); cx.stroke(); cx.restore();
    }
    const vg = cx.createRadialGradient(W / 2, H * .46, H * .2, W / 2, H * .46, H * .85); vg.addColorStop(0, 'rgba(0,0,0,0)'); vg.addColorStop(1, 'rgba(2,4,10,.6)');
    cx.fillStyle = vg; cx.fillRect(0, 0, W, H);
    cx.fillStyle = cx.createPattern(grain, 'repeat'); cx.fillRect(0, 0, W, H);
    // the name: there at once, then its halves part along the crack and fade, the left one left, the right one right.
    // In 3D it stands in the scene (film3d); this flat one is for the canvas drawing only
    lg.style.opacity = G && G.logo ? 0 : ms > T_LOGO + 1000 ? 0 : show;
    lh.style.transform = `translate(${-part * W * .42}px, ${part * 6}px) rotate(${-part * 5}deg)`; rh.style.transform = `translate(${part * W * .42}px, ${-part * 6}px) rotate(${part * 5}deg)`;
    lh.style.opacity = rh.style.opacity = 1 - gone;
    if (ms >= T_SHAKE && ms < T_IN0 + 300 && ms >= nextBuzz) { buzz(10 + 30 * quake); nextBuzz = ms + 300 - 190 * quake; }
    flash.style.opacity = ease(span(ms, T_WHITE0, T_WHITE));
    if (!handed && ms >= T_WHITE) hand();
    if (ms >= T_END) return end();
    requestAnimationFrame(frame);
  }
  function hand() {  // in the full light: the globe is laid under it, then the light fades away
    if (handed) return; handed = true; unhook();
    try { sessionStorage.setItem(INTRO_KEY, '1'); } catch (e) {}
    el.classList.remove('playing'); if (done) done();
    box.classList.add('gone');
  }
  function end() { if (over) return; over = true; hand(); if (G) G.stop(); box.remove(); }
  // a touch, scroll or key makes the film go faster; nothing on the screen says so (D230)
  const go = (e) => { if (over) return; if (e && e.type === 'keydown' && ['Shift', 'Control', 'Alt', 'Meta', 'Tab'].includes(e.key)) return; fast = true; };
  const tries = [['pointerdown', box], ['wheel', window], ['touchstart', window], ['keydown', window]];
  tries.forEach(([ev, on]) => on.addEventListener(ev, go, {passive: true}));
  const unhook = () => tries.forEach(([ev, on]) => on.removeEventListener(ev, go));
  requestAnimationFrame(frame);
  box.focus({preventScroll: true});
  return true;
}
