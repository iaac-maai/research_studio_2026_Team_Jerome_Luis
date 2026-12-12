// The crack as it is in a real wall: the logo's line (LOGO_CRACK) as its course, broken up the way concrete breaks
// (each segment split and pushed aside, six times over), wider in its middle, with a few short branches and hairlines.
// In metres on the far wall; fixed seeds, so it is the same crack every time. A drawing, not a real crack.
function crackShape() {
  let s = 20211;
  const rnd = () => { s = (s * 16807) % 2147483647; return s / 2147483647; };
  const split = (pts, depth, k) => {
    for (let d = 0; d < depth; d++) {
      const out = [pts[0]];
      for (let i = 1; i < pts.length; i++) {
        const a = pts[i - 1], b = pts[i], L = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1e-6, n = [-(b[1] - a[1]) / L, (b[0] - a[0]) / L], m = (rnd() - .5) * L * k;
        out.push([(a[0] + b[0]) / 2 + n[0] * m, (a[1] + b[1]) / 2 + n[1] * m], b);
      }
      pts = out;
    }
    return pts;
  };
  const main = split(logoPoints(LOGO_CRACK)[0].map(onWall), 6, .34);
  const N = main.length, wide = [];  // the opening along it, in metres: widest in the middle, never even
  let w = .5; for (let i = 0; i < N; i++) { w += (rnd() - .5) * .16; w = Math.max(.25, Math.min(1, w)); const t = i / (N - 1); wide.push(.014 * (.16 + .84 * Math.pow(Math.sin(Math.PI * t), .6)) * (.55 + .7 * w)); }
  const branches = [];
  for (const [t, side, len] of [[.18, 1, .2], [.34, -1, .12], [.47, 1, .3], [.63, -1, .22], [.71, 1, .1], [.86, -1, .16]]) {
    const i = Math.round(t * (N - 1)), a = main[i], b = main[Math.min(N - 1, i + 3)], dir = Math.atan2(b[1] - a[1], b[0] - a[0]) + side * (.55 + rnd() * .5);
    const end = [a[0] + Math.cos(dir) * len, a[1] + Math.sin(dir) * len];
    branches.push({pts: split([a, end], 4, .45), w: wide[i] * .45});
  }
  const hairs = [];  // the hairlines beside it, a few centimetres each
  for (let j = 0; j < 46; j++) {
    const i = 4 + Math.floor(rnd() * (N - 8)), a = main[i], dir = rnd() * Math.PI * 2, len = .015 + rnd() * .06;
    hairs.push(split([a, [a[0] + Math.cos(dir) * len, a[1] + Math.sin(dir) * len]], 3, .6));
  }
  return {main, wide, branches, hairs};
}
let CRACK_ = null;
const crackOnce = () => CRACK_ || (CRACK_ = crackShape());  // when the film starts: the hall's measures (builder_intro.js) are known then

// concrete, drawn on a canvas: the grey of cast concrete, clouded at every scale, a few small air holes, the panels of
// the formwork (each cast a little lighter or darker, the joints with a thin fin and a seep below; tie holes only when
// asked), rain stains from the top and dirt at the foot. Real enough to read as a wall, not a photo.
function concreteCanvas(w, h, o = {}) {
  const c = document.createElement('canvas'); c.width = w; c.height = h; const g = c.getContext('2d');
  let s = o.seed || 7; const rnd = () => { s = (s * 16807) % 2147483647; return s / 2147483647; };
  const base = o.base || [176, 174, 168];
  g.fillStyle = `rgb(${base})`; g.fillRect(0, 0, w, h);
  const blot = (n, r0, r1, a0, a1, spread) => { for (let i = 0; i < n; i++) {
    const x = rnd() * w, y = rnd() * h, r = r0 + rnd() * (r1 - r0), d = (rnd() - .5) * spread, gr = g.createRadialGradient(x, y, 0, x, y, r);
    const col = base.map((v) => Math.round(Math.max(0, Math.min(255, v + d))));
    gr.addColorStop(0, `rgba(${col},${a0 + rnd() * (a1 - a0)})`); gr.addColorStop(1, `rgba(${col},0)`); g.fillStyle = gr; g.fillRect(x - r, y - r, 2 * r, 2 * r);
  } };
  const k = w / 1024;
  const A = k * k * h / w; blot(Math.round(90 * A), 120 * k, 360 * k, .25, .5, 34); blot(Math.round(500 * A), 18 * k, 70 * k, .18, .35, 26); blot(Math.round(1200 * A), 3 * k, 12 * k, .15, .3, 30);
  // the grain: a fixed noise, laid over in "overlay"
  const n = document.createElement('canvas'); n.width = n.height = 256; const ng = n.getContext('2d'), im = ng.createImageData(256, 256);
  for (let i = 0; i < im.data.length; i += 4) { const v = 128 + (rnd() - .5) * 70; im.data[i] = im.data[i + 1] = im.data[i + 2] = v; im.data[i + 3] = 255; }
  ng.putImageData(im, 0, 0); g.globalCompositeOperation = 'overlay'; g.globalAlpha = o.grain ?? .55; g.fillStyle = g.createPattern(n, 'repeat'); g.fillRect(0, 0, w, h);
  g.globalCompositeOperation = 'source-over'; g.globalAlpha = 1;
  if (o.stains) for (let i = 0; i < o.stains; i++) {  // rain from the top: darker streaks that fade downwards
    const x = rnd() * w, len = h * (.15 + rnd() * .55), sw = (4 + rnd() * 26) * k, gr = g.createLinearGradient(0, 0, 0, len);
    gr.addColorStop(0, `rgba(58,56,50,${.1 + rnd() * .16})`); gr.addColorStop(1, 'rgba(58,56,50,0)'); g.fillStyle = gr;
    g.beginPath(); g.moveTo(x, 0); for (let y = 0; y <= len; y += 8 * k) g.lineTo(x + Math.sin(y * .02 + i) * 3 * k, y); g.lineTo(x + sw, len); g.lineTo(x + sw, 0); g.fill();
  }
  if (o.foot) { const gr = g.createLinearGradient(0, h * (1 - o.foot), 0, h); gr.addColorStop(0, 'rgba(70,64,54,0)'); gr.addColorStop(1, 'rgba(70,64,54,.32)'); g.fillStyle = gr; g.fillRect(0, h * (1 - o.foot), w, h * o.foot); }
  if (o.panel) {  // formwork: each panel a little lighter or darker, the joints between them, the tie holes if asked
    const [pw, ph] = o.panel; g.lineWidth = 1.6 * k;
    for (let x = 0; x < w; x += pw) for (let y = 0; y < h; y += ph) {
      const d = (rnd() - .5) * 2, gr = g.createLinearGradient(0, y, 0, y + ph);  // a pour: darker where the paste settled
      gr.addColorStop(0, `rgba(${d < 0 ? '46,44,40' : '236,232,222'},${Math.abs(d) * .07})`); gr.addColorStop(1, `rgba(46,44,40,${.04 + rnd() * .05})`); g.fillStyle = gr; g.fillRect(x, y, pw, ph);
    }
    for (let x = pw; x < w; x += pw) { const gr = g.createLinearGradient(x, 0, x + 9 * k, 0); gr.addColorStop(0, 'rgba(48,46,42,.16)'); gr.addColorStop(1, 'rgba(48,46,42,0)'); g.fillStyle = gr; g.fillRect(x, 0, 9 * k, h);
      g.strokeStyle = 'rgba(40,40,38,.3)'; g.beginPath(); g.moveTo(x, 0); g.lineTo(x, h); g.stroke(); g.strokeStyle = 'rgba(255,255,255,.12)'; g.beginPath(); g.moveTo(x + 1.5 * k, 0); g.lineTo(x + 1.5 * k, h); g.stroke(); }
    for (let y = ph; y < h; y += ph) { const gr = g.createLinearGradient(0, y, 0, y + 14 * k); gr.addColorStop(0, 'rgba(48,46,42,.14)'); gr.addColorStop(1, 'rgba(48,46,42,0)'); g.fillStyle = gr; g.fillRect(0, y, w, 14 * k);
      g.strokeStyle = 'rgba(40,40,38,.26)'; g.beginPath(); g.moveTo(0, y); g.lineTo(w, y); g.stroke(); }
    if (o.ties) for (let x = pw / 4; x < w; x += pw / 2) for (let y = ph / 4; y < h; y += ph / 2) {
      g.fillStyle = 'rgba(44,42,38,.75)'; g.beginPath(); g.arc(x, y, 4.2 * k, 0, 7); g.fill(); g.strokeStyle = 'rgba(255,255,255,.22)'; g.lineWidth = 1.2 * k; g.beginPath(); g.arc(x + .8 * k, y + .8 * k, 5 * k, .2, 2.6); g.stroke();
    }
  }
  for (let i = 0; i < (o.pores ?? 900) * k * k * (h / w) * 2; i++) {  // air holes of cast concrete
    const x = rnd() * w, y = rnd() * h, r = (.35 + Math.pow(rnd(), 4) * (o.poreSize ?? 1.6)) * k;
    g.fillStyle = `rgba(52,50,46,${.45 + rnd() * .4})`; g.beginPath(); g.arc(x, y, r, 0, 7); g.fill();
    g.fillStyle = 'rgba(255,255,255,.18)'; g.beginPath(); g.arc(x + r * .35, y + r * .45, r * .7, 0, 3.2); g.fill();
  }
  return c;
}
// the crack on a square of the wall (size metres, centred on the crack), as colour (dark, chipped edges, a damp halo)
// and as its light (the same line, white, for the glow when it opens)
function crackCanvases(size, px) {
  const toPx = ([x, y]) => [(x - CRACK_AT[0]) / size * px + px / 2, (CRACK_AT[1] - y) / size * px + px / 2], m = px / size;
  const col = document.createElement('canvas'), glow = document.createElement('canvas'); col.width = col.height = glow.width = glow.height = px;
  const g = col.getContext('2d'), L = glow.getContext('2d');
  const band = (pts, wide) => {  // the crack as a filled band of varying width
    const P = pts.map(toPx), left = [], right = [];
    P.forEach((p, i) => { const a = P[Math.max(0, i - 1)], b = P[Math.min(P.length - 1, i + 1)], dx = b[0] - a[0], dy = b[1] - a[1], l = Math.hypot(dx, dy) || 1, h = Math.max(.5, wide(i) * m / 2);
      left.push([p[0] - dy / l * h, p[1] + dx / l * h]); right.push([p[0] + dy / l * h, p[1] - dx / l * h]); });
    return {P, left, right};
  };
  const poly = (ctx, b) => { ctx.beginPath(); b.left.forEach(([x, y], i) => (i ? ctx.lineTo(x, y) : ctx.moveTo(x, y))); b.right.slice().reverse().forEach(([x, y]) => ctx.lineTo(x, y)); ctx.closePath(); };
  const line = (ctx, pts) => { ctx.beginPath(); pts.forEach(([x, y], i) => (i ? ctx.lineTo(x, y) : ctx.moveTo(x, y))); };
  const CRACK = crackOnce(), main = band(CRACK.main, (i) => CRACK.wide[i]), br = CRACK.branches.map((b) => band(b.pts, (i) => b.w * (1 - i / b.pts.length * .85)));
  // the damp halo: a soft darkening along it, and a pale salt line under its widest part
  g.save(); g.lineCap = g.lineJoin = 'round'; g.strokeStyle = 'rgba(60,56,50,.16)'; g.shadowColor = 'rgba(60,56,50,.5)'; g.shadowBlur = .05 * m; g.lineWidth = .028 * m; line(g, main.P); g.stroke(); g.restore();
  // the hairlines
  g.save(); g.lineCap = 'round'; g.strokeStyle = 'rgba(38,36,33,.5)'; g.lineWidth = Math.max(.6, .0012 * m); CRACK.hairs.forEach((h) => { line(g, h.map(toPx)); g.stroke(); }); g.restore();
  // the opening: lit upper edge, a shadow under it, the dark inside
  for (const b of [main, ...br]) {
    g.save(); g.translate(.0014 * m, .0018 * m); poly(g, b); g.fillStyle = 'rgba(20,18,16,.45)'; g.shadowColor = 'rgba(0,0,0,.6)'; g.shadowBlur = .004 * m; g.fill(); g.restore();
    g.save(); g.translate(-.0012 * m, -.0012 * m); poly(g, b); g.fillStyle = 'rgba(235,232,224,.55)'; g.fill(); g.restore();
    poly(g, b); g.fillStyle = '#17150f'; g.fill();
  }
  // when each part appears (grey = 0 first, 1 last): from the middle of the crack outwards, the branches and hairlines
  // after the part they start from. Drawn latest first, so the earliest stays where strokes overlap.
  const time = document.createElement('canvas'); time.width = time.height = px; const Q = time.getContext('2d');
  Q.fillStyle = '#ffffff'; Q.fillRect(0, 0, px, px); Q.lineCap = Q.lineJoin = 'round';
  const N = main.P.length, mid = (N - 1) / 2, tOf = (i) => Math.abs(i - mid) / mid * .8;
  const strokes = [];
  for (let i = 1; i < N; i++) strokes.push([tOf(i), [main.P[i - 1], main.P[i]], .045]);
  CRACK.branches.forEach((b, j) => { const P = b.pts.map(toPx), i0 = CRACK.main.indexOf(b.pts[0]), t0 = tOf(i0 >= 0 ? i0 : mid) + .04; for (let i = 1; i < P.length; i++) strokes.push([Math.min(1, t0 + .14 * i / P.length), [P[i - 1], P[i]], .03]); });
  CRACK.hairs.forEach((h) => { const P = h.map(toPx); let best = 0, d = 1e9; main.P.forEach((q, i) => { const e = Math.hypot(q[0] - P[0][0], q[1] - P[0][1]); if (e < d) { d = e; best = i; } }); const t0 = Math.min(1, tOf(best) + .08); for (let i = 1; i < P.length; i++) strokes.push([t0, [P[i - 1], P[i]], .02]); });
  strokes.sort((a, b) => b[0] - a[0]).forEach(([t, [a, b], w]) => { const v = Math.round(t * 255); Q.strokeStyle = `rgb(${v},${v},${v})`; Q.lineWidth = w * m; Q.beginPath(); Q.moveTo(a[0], a[1]); Q.lineTo(b[0], b[1]); Q.stroke(); });
  L.lineCap = L.lineJoin = 'round';
  for (const [w, a, blur] of [[.05, .35, .05], [.016, .8, .012], [.005, 1, 0]]) {
    L.save(); L.strokeStyle = blur ? `rgba(34,211,238,${a})` : '#ffffff'; L.shadowColor = '#22d3ee'; L.shadowBlur = blur * m; L.lineWidth = w * m;
    line(L, main.P); L.stroke(); br.forEach((b) => { L.lineWidth = w * m * .5; line(L, b.P); L.stroke(); }); L.restore();
  }
  return {col, glow, time};
}

// D211: the way in, in 3D with Three.js (vendor/three.module.min.js, MIT): the ground floor of a concrete building in
// grey daylight, the far wall of cast concrete with the crack. Same building, path and timing as the canvas film
// (builder_intro.js), which stays as the fallback when WebGL or the library fails. A drawing, not a real building.
// Only the look: no answer, no level.
function film3d(box, under) {
  let T, R;
  try {
    T = loadThree();
    const cv = document.createElement('canvas'); cv.className = 'gl';
    R = new T.WebGLRenderer({canvas: cv, antialias: true, powerPreference: 'high-performance'});
    box.insertBefore(cv, under);
  } catch (e) { return null; }
  R.setPixelRatio(Math.min(2, window.devicePixelRatio || 1));
  R.outputColorSpace = T.SRGBColorSpace; R.toneMapping = T.ACESFilmicToneMapping; R.toneMappingExposure = .98;
  R.shadowMap.enabled = true; R.shadowMap.type = T.PCFSoftShadowMap;
  const SKY = 0xc4ced5, scene = new T.Scene();
  scene.background = new T.Color(SKY); scene.fog = new T.FogExp2(SKY, .018);
  const cam = new T.PerspectiveCamera(50, 1, .02, 200);
  // light: an overcast sky, the day coming in through the open front, a little bounce from the floor
  scene.add(new T.HemisphereLight(0xe4ecf2, 0x7a766e, 1.75));
  const sun = new T.DirectionalLight(0xfff3e2, 2.1); sun.position.set(9, 16, -22); sun.castShadow = true;
  sun.shadow.mapSize.set(2048, 2048); Object.assign(sun.shadow.camera, {left: -24, right: 24, top: 24, bottom: -24, near: 1, far: 90});
  sun.shadow.bias = -.0006; sun.shadow.radius = 4; scene.add(sun);
  const fill = new T.PointLight(0xfff0dc, 7, 14, 1.5); fill.position.set(-.4, 2.3, HALL_D - 3.4); scene.add(fill);
  const glowLight = new T.PointLight(0x22d3ee, 0, 6, 1.6); glowLight.position.set(-CRACK_AT[0], CRACK_AT[1], HALL_D - .5); scene.add(glowLight);
  const tex = (c, rx = 1, ry = 1) => { const t = new T.CanvasTexture(c); t.colorSpace = T.SRGBColorSpace; t.wrapS = t.wrapT = T.RepeatWrapping; t.repeat.set(rx, ry); t.anisotropy = 8; return t; };
  const bump = (c, rx = 1, ry = 1) => { const t = new T.CanvasTexture(c); t.wrapS = t.wrapT = T.RepeatWrapping; t.repeat.set(rx, ry); return t; };
  const conC = concreteCanvas(1024, 1024, {seed: 11, base: [150, 148, 142], stains: 8, pores: 90, poreSize: .6, grain: .26}), wallC = concreteCanvas(2048, 640, {seed: 5, base: [146, 144, 138], stains: 16, foot: .14, panel: [2048 / 10.4 * 2.4, 640 / 3.1 * 1.2], pores: 70, poreSize: .5, grain: .18});
  const floorC = concreteCanvas(1024, 1024, {seed: 3, base: [118, 115, 108], stains: 0, pores: 60, poreSize: .5, grain: .3}), plasterC = concreteCanvas(1024, 1024, {seed: 9, base: [184, 177, 162], stains: 14, foot: .1, pores: 40, poreSize: .5});
  const mat = (c, rx, ry, o = {}) => new T.MeshStandardMaterial(Object.assign({map: tex(c, rx, ry), bumpMap: bump(c, rx, ry), bumpScale: .7, roughness: .93, metalness: 0}, o));
  const concrete = mat(conC, .5, .5), slab = mat(conC, 1.5, .4, {color: 0xe8e8e4}), infill = mat(plasterC, .8, .5);
  const wallM = mat(wallC, 1, 1, {bumpScale: .3});
  const floorM = mat(floorC, 3, 4, {roughness: .8});
  const glass = new T.MeshStandardMaterial({color: 0x1d262e, roughness: .12, metalness: .55});
  const add = (x0, x1, y0, y1, z0, z1, m) => {
    const mesh = new T.Mesh(new T.BoxGeometry(x1 - x0, y1 - y0, z1 - z0), m);
    // x turned over: Three.js looks the other way round, and the crack must keep the logo's shape
    mesh.position.set(-(x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2); mesh.castShadow = mesh.receiveShadow = true; scene.add(mesh);
    return mesh;
  };
  const windows = (x0, x1, y0, z0, z1, h) => {
    const e = .03, wy = y0 + .9, wh = h - 1.5;
    for (let x = x0 + 1; x + 1.2 <= x1 - .6; x += 2.4) for (const z of [z0 - e, z1 + e]) add(x, x + 1.2, wy, wy + wh, z - .01, z + .01, glass);
    for (let z = z0 + 1; z + 1.2 <= z1 - .6; z += 2.6) for (const x of [x0 - e, x1 + e]) add(x - .01, x + .01, wy, wy + wh, z, z + 1.2, glass);
  };
  // the ground and the street outside
  const ground = new T.Mesh(new T.PlaneGeometry(160, 160), mat(floorC, 30, 30, {color: 0x8d8a82}));
  ground.rotation.x = -Math.PI / 2; ground.position.y = -.02; ground.receiveShadow = true; scene.add(ground);
  const street = new T.Mesh(new T.PlaneGeometry(160, 6), new T.MeshStandardMaterial({color: 0x45484b, roughness: .85}));
  street.rotation.x = -Math.PI / 2; street.position.set(0, -.01, -6); street.receiveShadow = true; scene.add(street);
  // the hall: our building's ground floor, open at the front
  add(-HALL_W, HALL_W, -.05, 0, 0, HALL_D, floorM);
  // the far wall: two halves cut along the crack, from the floor to the ceiling (see the crack, below)
  wallM.map.repeat.set(1 / (2 * HALL_W), 1 / HALL_H); wallM.map.offset.set(.5, 0); wallM.bumpMap.repeat.copy(wallM.map.repeat); wallM.bumpMap.offset.copy(wallM.map.offset);
  for (const sx of [-1, 1]) for (const [z0, z1] of [[0, 3.2], [7.4, 10.6]]) add(sx * HALL_W - .1, sx * HALL_W + .1, 0, HALL_H, z0, z1, infill);
  for (const z of [.2, 3.2, 7.4, 11.6, 14.8]) {
    for (const x of [-5, -1.7, 1.7, 5]) if (z === .2 || z === 14.8 || Math.abs(x) === 5) add(x - .2, x + .2, 0, HALL_H, z - .2, z + .2, concrete);
    if (z > 1 && z < 14) { for (const x of [-2.9, 2.9]) add(x - .2, x + .2, 0, HALL_H, z - .2, z + .2, concrete); add(-HALL_W, HALL_W, HALL_H - .45, HALL_H, z - .17, z + .17, concrete); }
  }
  add(-.2, .2, HALL_H - .38, HALL_H, 0, HALL_D, concrete);
  // the floors above, the roof and its tank
  add(-5.45, 5.45, HALL_H, HALL_H + .3, -.25, HALL_D + .25, slab);
  for (let i = 0; i < 2; i++) {
    const y0 = HALL_H + .3 + i * 3.1;
    add(-HALL_W, HALL_W, y0, y0 + 2.8, 0, HALL_D, infill); windows(-HALL_W, HALL_W, y0, 0, HALL_D, 2.8);
    add(-5.45, 5.45, y0 + 2.8, y0 + 3.1, -.25, HALL_D + .25, slab);
  }
  add(2, 4, HALL_H + 6.5, HALL_H + 7.6, 9, 11, concrete);
  // the neighbours
  for (const [x0, x1, z0, z1, n] of [[-17, -7.5, 0, 13, 2], [7.5, 17, 2, 16, 3], [-6, 6, 18, 27, 4], [-18, -8, 16, 26, 3]]) {
    for (let i = 0; i < n; i++) { const y0 = i * 3.1; add(x0, x1, y0, y0 + 3.1, z0, z1, i % 2 ? infill : concrete); windows(x0, x1, y0, z0, z1, 3.1); }
  }
  // the crack. The wall is cut along it into a left and a right half (the crack's course, on to the floor and the
  // ceiling); each half carries its part of the crack's drawing, which grows from the middle (a time map), and of its
  // light. When it opens the halves shake and shift against each other and the light behind the wall comes through.
  const SZ = 2.8, cc = crackCanvases(SZ, 1536), CM = crackOnce().main;
  const course = [[CM[0][0], HALL_H + .05], ...CM, [CM[CM.length - 1][0], -.05]];  // top to bottom, in wall metres
  const halfShape = (side) => {  // side -1: left of the crack, +1: right (wall x grows to the right on the screen)
    const e = side * (HALL_W + .3), pts = [[e, HALL_H + .05], ...course, [e, -.05]];
    return new T.Shape((side < 0 ? pts : pts.slice().reverse()).map(([x, y]) => new T.Vector2(x, y)));
  };
  const grow = {value: 0}, dtex = (c) => { const t = new T.CanvasTexture(c); t.repeat.set(1 / SZ, 1 / SZ); t.offset.set(.5 - CRACK_AT[0] / SZ, .5 - CRACK_AT[1] / SZ); return t; };
  const ctex = dtex(cc.col), gtex = dtex(cc.glow), ttex = dtex(cc.time); ctex.colorSpace = gtex.colorSpace = T.SRGBColorSpace; ctex.anisotropy = 8;
  const masked = (m) => { m.onBeforeCompile = (sh) => { sh.uniforms.tMap = {value: ttex}; sh.uniforms.grow = grow;
    sh.fragmentShader = 'uniform sampler2D tMap;\nuniform float grow;\n' + sh.fragmentShader.replace('#include <map_fragment>', '#include <map_fragment>\n  diffuseColor.a *= 1.0 - smoothstep(grow - 0.05, grow, texture2D(tMap, vMapUv).r);'); }; return m; };
  const decalM = masked(new T.MeshStandardMaterial({map: ctex, transparent: true, depthWrite: false, roughness: .95, polygonOffset: true, polygonOffsetFactor: -2}));
  const glowM = masked(new T.MeshBasicMaterial({map: gtex, transparent: true, opacity: 0, blending: T.AdditiveBlending, depthWrite: false}));
  const halves = [-1, 1].map((side) => {
    const sh = halfShape(side), g = new T.Group(); g.rotation.y = Math.PI; scene.add(g);  // x turned over, as add() does
    const w = new T.Mesh(new T.ExtrudeGeometry(sh, {depth: .2, bevelEnabled: false, curveSegments: 1}), [wallM, concrete]); w.position.z = -.2 - HALL_D; w.castShadow = w.receiveShadow = true; g.add(w);
    const flatG = new T.ShapeGeometry(sh, 1);
    const d = new T.Mesh(flatG, decalM); d.position.z = -HALL_D + .004; d.receiveShadow = true; g.add(d);
    const l = new T.Mesh(flatG, glowM); l.position.z = -HALL_D + .006; g.add(l);
    return {g, side};
  });
  // the light behind the wall, seen only through the opening crack
  const beyondM = new T.MeshBasicMaterial({color: 0xffffff, transparent: true, opacity: 0, fog: false});
  const beyond = new T.Mesh(new T.PlaneGeometry(14, 6), beyondM); beyond.rotation.y = Math.PI; beyond.position.set(-CRACK_AT[0], HALL_H / 2, HALL_D + .5); scene.add(beyond);
  const through = new T.PointLight(0xdffbff, 0, 9, 1.2); through.position.set(-CRACK_AT[0], CRACK_AT[1], HALL_D + .25); scene.add(through);
  // the name Second Look standing in the air before the wall, about 1.2 m out: letters with depth (layers of its
  // picture, the back ones darker), floating a little, its soft shadow on the wall. It breaks along the crack in its
  // second "o" and its halves swing apart and fade (st.logo: {show, part, fade}, from builder_intro.js)
  const LG = (() => {
    const fs = 300, pad = 70, c = document.createElement('canvas'), g = c.getContext('2d');
    const font = `700 ${fs}px -apple-system, BlinkMacSystemFont, "SF Pro Display", "Segoe UI", Helvetica, Arial, sans-serif`;
    g.font = font; const a = g.measureText('Second L').width, b = g.measureText('k').width, ow = 1.35 * fs, oh = .695 * fs;
    c.width = Math.ceil(pad * 2 + a + .05 * fs + ow + b); c.height = Math.ceil(fs * 1.3 + pad * 2);
    const base = pad + fs, ox = pad + a + .03 * fs, oy = base + .03 * fs - oh, k = ow / 264;
    g.font = font; g.fillStyle = '#f4f6f8'; g.fillText('Second L', pad, base); g.fillText('k', ox + ow + .02 * fs, base);
    const mark = (tx, d, col, w) => { g.save(); g.translate(ox + tx * k, oy + 10 * k); g.scale(2.28 * k, 2.28 * k); g.strokeStyle = col; g.lineWidth = w; g.lineCap = w < 8 ? 'round' : 'butt'; g.lineJoin = 'round'; g.stroke(new Path2D(d)); g.restore(); };
    mark(13, LOGO_FRAME, CYAN, 10); mark(139, LOGO_FRAME, '#eef1f5', 10); mark(139, LOGO_CRACK, '#000000', 4);
    return {c, crack: logoPoints(LOGO_CRACK)[0].map(([u, v]) => [ox + (139 + 2.28 * u) * k, oy + (10 + 2.28 * v) * k])};
  })();
  const LW = 1.12, LH = LW * LG.c.height / LG.c.width, cm = LG.crack[Math.floor(LG.crack.length / 2)];
  const piv = [-LW / 2 + cm[0] / LG.c.width * LW, LH / 2 - cm[1] / LG.c.height * LH];  // the crack's middle: where the halves turn
  const cutHalf = (side) => { const h = document.createElement('canvas'); h.width = LG.c.width; h.height = LG.c.height; const g = h.getContext('2d'), x = side < 0 ? 0 : h.width;
    g.beginPath(); g.moveTo(x, 0); g.lineTo(LG.crack[0][0], 0); LG.crack.forEach(([a, b]) => g.lineTo(a, b)); g.lineTo(LG.crack[LG.crack.length - 1][0], h.height); g.lineTo(x, h.height); g.closePath(); g.clip(); g.drawImage(LG.c, 0, 0); return h; };
  const shadeOf = (src) => { const d = document.createElement('canvas'); d.width = src.width / 2; d.height = src.height / 2; const g = d.getContext('2d');  // a blurred black silhouette
    g.shadowColor = '#000'; g.shadowBlur = 26; g.shadowOffsetX = d.width * 2; g.drawImage(src, -d.width * 2, 0, d.width, d.height); return d; };
  const lgGeo = () => { const gm = new T.PlaneGeometry(LW, LH); gm.translate(-piv[0], -piv[1], 0); return gm; };
  const lroot = new T.Group(); scene.add(lroot); lroot.visible = false;
  const restW = new T.Vector3(-REST[0], REST[1], REST[2]), aimW = new T.Vector3(-CRACK_AT[0], CRACK_AT[1], HALL_D);
  const lpos = restW.clone().add(aimW.clone().sub(restW).setLength(1.85)); lroot.position.copy(lpos);
  const lhalves = [-1, 1].map((side) => {
    const t = new T.CanvasTexture(cutHalf(side)); t.colorSpace = T.SRGBColorSpace; t.anisotropy = 8;
    const front = new T.MeshStandardMaterial({map: t, emissive: 0xffffff, emissiveMap: t, emissiveIntensity: .32, roughness: .45, metalness: .05, alphaTest: .5, transparent: true});
    const back = new T.MeshStandardMaterial({map: t, color: 0x596069, roughness: .7, alphaTest: .5, transparent: true});
    const g = new T.Group(); g.position.set(piv[0], piv[1], 0); lroot.add(g);
    for (let i = 0; i < 16; i++) { const me = new T.Mesh(lgGeo(), i ? back : front); me.position.z = -i * .003; me.renderOrder = 20 - i; g.add(me); }
    const st = new T.CanvasTexture(shadeOf(cutHalf(side))); const shM = new T.MeshBasicMaterial({map: st, color: 0x000000, transparent: true, opacity: 0, depthWrite: false});
    const sh = new T.Mesh(lgGeo(), shM); sh.rotation.y = Math.PI; scene.add(sh);
    return {g, side, mats: [front, back], sh, shM};
  });
  const wp = new T.Vector3();
  function logoAt(lo, ms) {
    lroot.visible = !!lo && lo.show > 0 && lo.fade < 1;
    lhalves.forEach((h) => { h.sh.visible = lroot.visible; });
    if (!lroot.visible) return;
    lroot.position.set(lpos.x, lpos.y + .018 * Math.sin(ms * .0016), lpos.z); lroot.rotation.set(-.05, Math.PI + .26 + .035 * Math.sin(ms * .0007), .01 * Math.sin(ms * .0011));
    const p = lo.part, a = lo.show * (1 - lo.fade);
    lhalves.forEach((h) => {
      h.g.position.set(piv[0] + h.side * p * .62, piv[1] + h.side * p * .04, p * .32); h.g.rotation.set(0, -h.side * p * .95, -h.side * p * .12);
      h.mats.forEach((m) => { m.opacity = a; });
      h.g.getWorldPosition(wp); h.sh.position.set(wp.x - .14, wp.y - .32, HALL_D - .012); h.sh.scale.set(1.15 * Math.max(.25, Math.cos(h.g.rotation.y)), 1.15, 1); h.shM.opacity = .42 * a;
    });
  }
  // dust in the air, in the light from the front
  const N = 900, dust = new Float32Array(N * 3);
  for (let i = 0; i < N; i++) { dust[i * 3] = (Math.random() - .5) * 10; dust[i * 3 + 1] = Math.random() * HALL_H; dust[i * 3 + 2] = Math.random() * HALL_D; }
  const dot = document.createElement('canvas'); dot.width = dot.height = 32;
  { const g = dot.getContext('2d'), r = g.createRadialGradient(16, 16, 0, 16, 16, 16); r.addColorStop(0, 'rgba(255,255,255,1)'); r.addColorStop(1, 'rgba(255,255,255,0)'); g.fillStyle = r; g.fillRect(0, 0, 32, 32); }
  const dg = new T.BufferGeometry(); dg.setAttribute('position', new T.BufferAttribute(dust, 3));
  const motes = new T.Points(dg, new T.PointsMaterial({color: 0xfff6ea, size: .018, map: new T.CanvasTexture(dot), transparent: true, opacity: .55, depthWrite: false}));
  scene.add(motes);
  let lastW = 0, lastH = 0; const v = new T.Vector3();
  return {
    // st: {grow: 0..1 the crack's length, split: 0..1 how far the halves have moved apart, shake: the jolt now (the wall
    // shakes as one, the crack stays closed), logo: the name in the air ({show, part, fade}) or none}
    draw(pos, aim, roll, glow, f, W, H, ms, st = {grow: 1, split: 0, shake: 0}) {
      if (W !== lastW || H !== lastH) { R.setSize(W, H, false); lastW = W; lastH = H; }
      cam.aspect = W / H; cam.fov = 2 * Math.atan(H / 2 / f) * 180 / Math.PI;
      cam.setViewOffset(W, H, 0, H * .04, W, H);  // the centre of the picture at .46 of the height, as on the canvas
      cam.updateProjectionMatrix();
      cam.position.set(-pos[0], pos[1], pos[2]); cam.up.set(-Math.sin(roll), Math.cos(roll), 0); cam.lookAt(-aim[0], aim[1], aim[2]);
      cam.updateMatrixWorld();
      const k = Math.max(0, glow - .16);  // at rest it does not glow: a crack in a wall; after the touch the light comes through
      glowM.opacity = Math.min(1, k * 1.1); glowLight.intensity = 4 * k; grow.value = st.grow * 1.06;
      // the halves: the left one down and to the left, the right one up and to the right (wall metres; x turned over), jolting
      halves.forEach(({g, side}, i) => {
        const j = st.shake, n = (a) => Math.sin(ms * (.019 + i * .013 * st.split) + a) * Math.sin(ms * .0071 + a * 2);  // slow and smooth
        g.position.set(-(side * .085 * st.split + j * .02 * n(1)), side * .04 * st.split + j * .014 * n(2), j * .01 * n(3));
        g.rotation.z = side * .006 * st.split + j * .004 * n(4);
      });
      beyondM.opacity = Math.min(1, st.split * 2.2); through.intensity = 40 * st.split;
      logoAt(st.logo, ms);
      motes.position.y = -((ms / 1000 * .03) % .4); motes.rotation.y = ms / 1000 * .002;
      R.render(scene, cam);
      return (p) => { v.set(-p[0], p[1], p[2]).applyMatrix4(cam.matrixWorldInverse); const d = -v.z; return [f * v.x / d, -f * v.y / d, d]; };
    },
    logo: true,  // the name stands in this scene (builder_intro.js leaves out its flat one)
    stop() { try { R.dispose(); } catch (e) {} },
  };
}

// igloo.inc's text: letters that settle from random glyphs, left to right (D211). Never with "reduce motion".
const GLYPHS = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789/<>_-+*#';
function scramble(node, ms = 600) {
  if (!node || window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  const texts = []; const walk = (n) => { for (const c of n.childNodes) { if (c.nodeType === 3) { if (c.textContent.trim()) texts.push([c, c.textContent]); } else walk(c); } }; walk(node);
  const t0 = performance.now(), id = (node.dataset.scr = String(Math.random()));
  (function tick(now) {
    if (node.dataset.scr !== id) return;
    const k = Math.min(1, (now - t0) / ms);
    for (const [c, s] of texts) {
      const fixed = Math.floor(s.length * k);
      c.textContent = s.slice(0, fixed) + [...s.slice(fixed)].map((ch) => (ch === ' ' ? ' ' : GLYPHS[(Math.random() * GLYPHS.length) | 0])).join('');
    }
    if (k < 1) requestAnimationFrame(tick); else for (const [c, s] of texts) c.textContent = s;
  })(t0);
}
