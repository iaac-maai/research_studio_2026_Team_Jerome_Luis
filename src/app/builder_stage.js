// D229: one 3D scene from the globe to the photo, after the change film of the team's FRAME FIT tool: each answer is
// drawn into the building, with the number of its question on a label and a thin line to its place, and one line
// under the scene says what changed. The building is drawn with Three.js (vendor/, D211) on the globe's own map (a
// MapLibre custom layer over the aerial photo) or, without the map (offline, "Skip", a drawn shape), on its own
// ground. What was told, not a measure: 3 m a floor (an assumption), the lean and the signs are symbols. Nothing is
// read from the scene or the photo, and it moves no level (rules 5, 6, 8).
const ST_SAT = 'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}';
const ST_CREDIT = 'Aerial photo: Esri, Maxar, Earthstar Geographics · Buildings © OpenStreetMap contributors · A drawing, not to scale';
const ST = {cy: '#22d3ee', red: '#ff3b5c', amb: '#f0b45a', blue: '#3b8bff', brown: '#a07850', con: '#e3e8ec', win: '#ffd27a', pale: '#cfd6dd'};
const ST_SOIL = {rock: '#8d8a84', sand: '#d8c08c', clay: '#b07a4a', wetland: '#4f8f8a', fill: '#7a5f45', paved: '#6d737a'};
const ST_WALLS = {brick: '#c58a66', stone: '#a9a397', mud: '#a47b52', shear: '#cfd5da'};  // carried by its walls
const ST_POSTS = {concrete: '#cfd5da', infill: '#cfd5da', steel: '#9a6a48', wood: '#a5835a'};  // carried by posts
const ST_FLOOR_M = 3;  // assumption: one floor is about 3 m (as builder.js FLOOR_M)
const ST_CSS = `
.bb .gs.st3{border-radius:0;touch-action:pan-y}
.gs.st3 > .gshead,.gs.st3 > .gstitle,.gs.st3 > .gsact,.gs.st3 > .gsrings,.gs.st3 > .gsload,.gs.st3 > .gsstars{display:none}
.gs.st3 .maplibregl-canvas-container,.gs.st3 .maplibregl-canvas,.gs.st3 canvas.stgl{touch-action:pan-y!important;cursor:grab}
.gs.st3 canvas.stgl{position:absolute;inset:0;width:100%;height:100%;display:block}
.gs.st3 .maplibregl-ctrl-bottom-right{display:none}
.gs .stv{position:absolute;inset:0;pointer-events:none;z-index:3;font-family:-apple-system,"Helvetica Neue",Arial,sans-serif}
.gs .stv svg{position:absolute;inset:0;width:100%;height:100%;overflow:visible}
.gs .stv path{fill:none;stroke-width:1}
.gs .stv circle{stroke:none}
.gs .sttop{position:absolute;left:16px;right:16px;top:14px;display:flex;justify-content:space-between;gap:12px;font:600 11px/1.2 ui-monospace,"SF Mono",Menlo,monospace;letter-spacing:.12em;text-transform:uppercase;color:#c9d2dc;text-shadow:0 1px 3px #000}
.gs .sttop b{color:#22d3ee;font-weight:600}
.gs .sttag{position:absolute;left:0;top:0;max-width:min(240px,36%);padding:6px 9px 7px;background:rgba(6,9,13,.78);border:1px solid rgba(255,255,255,.14);border-left:2px solid var(--t,#22d3ee);color:#eef1f5;font-size:12.5px;line-height:1.25;backdrop-filter:blur(6px);-webkit-backdrop-filter:blur(6px);transition:opacity .35s,border-color .35s;will-change:transform}
.gs .sttag i{display:block;font:600 9.5px/1.2 ui-monospace,"SF Mono",Menlo,monospace;letter-spacing:.12em;text-transform:uppercase;color:var(--t,#22d3ee);margin-bottom:2px;font-style:normal}
.gs .sttag i b{color:#fff;margin-right:6px}
.gs .sttag.hot{border-color:var(--t,#22d3ee);box-shadow:0 0 0 1px var(--t,#22d3ee),0 8px 30px rgba(0,0,0,.5)}
.gs .sttag.dim{opacity:.55}
.gs .stdot{position:absolute;left:0;top:0;min-width:22px;height:22px;margin:-11px 0 0 -11px;border-radius:11px;background:rgba(6,9,13,.85);border:1px solid var(--t,#22d3ee);color:#fff;font:600 10px/20px ui-monospace,"SF Mono",Menlo,monospace;text-align:center;padding:0 4px;will-change:transform}
.gs .stsay{position:absolute;left:0;right:0;bottom:0;padding:44px 18px 30px;background:linear-gradient(transparent,rgba(4,6,9,.86) 45%);color:#fff;opacity:0;transform:translateY(8px);transition:opacity .5s,transform .5s}
.gs .stsay.on{opacity:1;transform:none}
.gs .stsay span{display:block;font:600 11px/1.2 ui-monospace,"SF Mono",Menlo,monospace;letter-spacing:.12em;text-transform:uppercase;color:var(--t,#22d3ee);margin-bottom:5px}
.gs .stsay b{display:block;font-size:clamp(18px,2.4vw,26px);font-weight:600;line-height:1.15;letter-spacing:-.01em}
.gs .stsay em{display:block;font-style:normal;font-size:14px;color:#f0b45a;margin-top:6px}
.gs .stcr{position:absolute;left:12px;right:12px;bottom:6px;font-size:9.5px;line-height:1.2;color:rgba(255,255,255,.72);text-shadow:0 1px 2px #000;pointer-events:none}
.gs .stctl{position:absolute;right:12px;top:40px;display:flex;flex-direction:column;gap:6px;pointer-events:auto}
.gs .stctl .sllang > button{width:auto;border-radius:0;padding:0 8px;font-size:11px}
.gs .stctl > button{width:34px;height:34px;border:1px solid rgba(255,255,255,.25);background:rgba(6,9,13,.7);color:#fff;font:600 17px/1 ui-monospace,monospace;cursor:pointer;display:grid;place-items:center;padding:0}
.gs .stctl > button:hover{border-color:#22d3ee;color:#22d3ee}
.gs .sthint{position:absolute;left:16px;top:40px;font:600 10.5px/1 ui-monospace,"SF Mono",Menlo,monospace;letter-spacing:.1em;text-transform:uppercase;color:#cfd6de;background:rgba(0,0,0,.5);padding:6px 10px;border-radius:999px;transition:opacity .6s;white-space:nowrap}
.gs .sthint.off{opacity:0}
.gs .stempty{position:absolute;left:0;right:0;top:46%;text-align:center;font:600 12px/1.4 ui-monospace,"SF Mono",Menlo,monospace;letter-spacing:.1em;text-transform:uppercase;color:#8d98a5}
@media (max-width:560px){.gs .stsay{padding:30px 14px 26px}.gs .stsay b{font-size:17px}.gs .stsay em{font-size:12.5px}}
@media (max-width:820px){
.bb.staged .gs .sttop{top:10px;left:12px;right:60px}.bb.staged .gs .sttop > span:first-child{display:none}
.bb.staged .gs .stctl{top:8px;right:8px}
.bb.staged .gs .sthint{top:34px;left:12px}
.bb.staged .gs .stsay{display:none}  /* the answer is on its label in the scene and in the list: the building stays free */
.bb.staged .gs .stcr{bottom:auto;top:calc(var(--slsee,36dvh) - 30px);font-size:8.5px;left:10px;right:10px}
}
@media (prefers-reduced-motion:reduce){.gs .stsay,.gs .sttag{transition:none}}
`;

const stLL = (o, p) => [o[0] + p[0] / (111320 * Math.cos(o[1] * Math.PI / 180)), o[1] + p[1] / 110540];  // [lon, lat] + metres
const stHeight = (b) => (typeof b.height_m === 'number' && isFinite(b.height_m) && b.height_m >= 2 ? b.height_m
  : typeof b.floors === 'number' && b.floors >= 1 ? b.floors * ST_FLOOR_M
  : typeof b.draw_h === 'number' && isFinite(b.draw_h) && b.draw_h >= 2 ? Math.min(b.draw_h, 120) : 6);  // draw_h: the tiles' own guess, drawing only

// the buildings of the map's own tiles (OpenFreeMap, OpenStreetMap data) around a place, in metres east and north of
// it, as our map server gives them; no floors (the tiles' height is a guess, used only to draw). Up to 90 m away.
function stTileBuildings(map, lat, lon) {
  if (!map || !map.getSource || !map.getSource('gs-ofm')) return [];
  let fs = []; try { fs = map.querySourceFeatures('gs-ofm', {sourceLayer: 'building'}); } catch (e) { return []; }
  const kx = 111320 * Math.cos(lat * Math.PI / 180), ky = 110540, seen = new Set(), out = [];
  const edge = (xy) => { let d = Infinity; xy.forEach((p, i) => { const q = xy[(i + 1) % xy.length], dx = q[0] - p[0], dy = q[1] - p[1], L = dx * dx + dy * dy || 1e-9;
    const t = Math.max(0, Math.min(1, -(p[0] * dx + p[1] * dy) / L)); d = Math.min(d, Math.hypot(p[0] + t * dx, p[1] + t * dy)); }); return d; };
  for (const f of fs) {
    const g = f.geometry; if (!g) continue;
    const polys = g.type === 'Polygon' ? [g.coordinates] : g.type === 'MultiPolygon' ? g.coordinates : [];
    for (const poly of polys) {
      const ring = poly && poly[0]; if (!Array.isArray(ring) || ring.length < 4) continue;
      const xy = ring.slice(0, -1).map(([a, b]) => [(a - lon) * kx, (b - lat) * ky]);
      const c = centre(xy); if (!isFinite(c[0]) || Math.hypot(c[0], c[1]) > 90) continue;
      const id = `${f.id ?? ''}:${c[0].toFixed(1)}:${c[1].toFixed(1)}`; if (seen.has(id)) continue; seen.add(id);
      let a = 0; xy.forEach((p, i) => { const q = xy[(i + 1) % xy.length]; a += p[0] * q[1] - q[0] * p[1]; }); if (Math.abs(a) / 2 < 10) continue;
      const inside = within(0, 0, xy), h = f.properties ? Number(f.properties.render_height) : NaN;
      out.push({outline: xy.map((p) => [Math.round(p[0] * 100) / 100, Math.round(p[1] * 100) / 100]), contains: inside, distance_m: inside ? 0 : Math.round(edge(xy) * 10) / 10,
        floors: null, height_m: null, draw_h: isFinite(h) && h > 0 ? h : null, year_built: null, from: 'tiles'});
    }
  }
  return out.sort((x, y) => x.distance_m - y.distance_m).slice(0, 40);
}

// the resident's answers as one Three.js group, in metres: x east, y north, z up, from the building's centre (or, while
// the building is chosen, from the place given). Returns the group, the anchors of the labels and what can be tapped.
function stModel(T, S, ctx) {
  const g = new T.Group(), A = {}, pick = [], floors = [], pulse = [];
  const V = (x, y, z) => new T.Vector3(x, y, z);
  const std = (c, o = 1, x = {}) => new T.MeshStandardMaterial(Object.assign({color: c, roughness: .82, metalness: 0, transparent: o < 1, opacity: o, depthWrite: o >= .7, side: T.DoubleSide}, x));
  const flat = (c, o = 1) => new T.MeshBasicMaterial({color: c, transparent: o < 1, opacity: o, depthWrite: o >= .7, side: T.DoubleSide});
  const shapeOf = (poly, hole) => {
    const s = new T.Shape(poly.map((p) => new T.Vector2(p[0], p[1])));
    if (hole && hole.length > 2) s.holes.push(new T.Path(hole.map((p) => new T.Vector2(p[0], p[1]))));
    return s;
  };
  const prism = (poly, z0, h, m, hole) => {
    const me = new T.Mesh(new T.ExtrudeGeometry(shapeOf(poly, hole), {depth: Math.max(.04, h), bevelEnabled: false, curveSegments: 2}), m);
    me.position.z = z0; return me;
  };
  const edges = (me, c, o, dashed) => {
    const l = new T.LineSegments(new T.EdgesGeometry(me.geometry, 25), dashed
      ? new T.LineDashedMaterial({color: c, dashSize: .7, gapSize: .5, transparent: true, opacity: o})
      : new T.LineBasicMaterial({color: c, transparent: o < 1, opacity: o}));
    l.position.copy(me.position); if (dashed) l.computeLineDistances(); return l;
  };
  const bar = (a, b, w, m) => {
    const d = V(b[0] - a[0], b[1] - a[1], b[2] - a[2]), L = d.length();
    const me = new T.Mesh(new T.BoxGeometry(w, w, Math.max(L, .01)), m);
    me.position.set((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2);
    if (L > 1e-6) me.quaternion.setFromUnitVectors(V(0, 0, 1), d.normalize());
    return me;
  };
  const dash = (pts, c, o = .9) => {
    const l = new T.Line(new T.BufferGeometry().setFromPoints(pts.map((p) => V(p[0], p[1], p[2]))),
      new T.LineDashedMaterial({color: c, dashSize: .5, gapSize: .4, transparent: true, opacity: o}));
    l.computeLineDistances(); return l;
  };
  const ball = (p, r, m) => { const me = new T.Mesh(new T.SphereGeometry(r, 16, 12), m); me.position.set(p[0], p[1], p[2]); return me; };
  const pin = (parent, p, z0, z1, c) => { const m = flat(c); parent.add(bar([p[0], p[1], z0], [p[0], p[1], z1], .14, m)); parent.add(ball([p[0], p[1], z1], .45, m)); };
  // a crack, drawn as the logo's zigzag on a wall: base point, the wall's direction, height
  const zig = (parent, b, t, nn, zc, h, m, w = .14) => {
    const off = [-.3, .25, -.15, .3, -.2, .15, -.05];
    const pts = off.map((f, k) => [b[0] + t[0] * f + nn[0] * .05, b[1] + t[1] * f + nn[1] * .05, zc - h / 2 + h * k / (off.length - 1)]);
    for (let k = 1; k < pts.length; k++) parent.add(bar(pts[k - 1], pts[k], w, m));
  };
  const flatZig = (parent, b, t, len, z, m) => {  // a crack in the ground
    const nn = [-t[1], t[0]], pts = [0, 1, 2, 3, 4, 5].map((k) => [b[0] + t[0] * len * k / 5 + nn[0] * (k % 2 ? .35 : -.35), b[1] + t[1] * len * k / 5 + nn[1] * (k % 2 ? .35 : -.35), z]);
    for (let k = 1; k < pts.length; k++) parent.add(bar(pts[k - 1], pts[k], .16, m));
  };
  const hullOf = (poly, z0, h) => poly.flatMap((p) => [V(p[0], p[1], z0), V(p[0], p[1], z0 + h)]);  // the corners, for a tap
  const mark = (parent, k, x, y, z, keep) => { if (keep && A[k]) return; const o = new T.Object3D(); o.position.set(x, y, z); parent.add(o); A[k] = o; };
  const done = () => {
    g.updateMatrixWorld(true);
    Object.keys(A).forEach((k) => { A[k] = A[k].getWorldPosition(new T.Vector3()); });
    return {g, A, pick, floors, pulse};
  };

  if (ctx.mode === 'pick') {  // the buildings around the place given; the one chosen in cyan
    (ctx.list || []).forEach((b, i) => {
      if (!Array.isArray(b.outline) || b.outline.length < 3) return;
      const on = i === ctx.chosen, h = stHeight(b);
      const me = prism(b.outline, 0, h, on ? std(ST.cy, .7, {emissive: ST.cy, emissiveIntensity: .3}) : std(ST.pale, .52));
      me.userData.pick = i; me.userData.hull = hullOf(b.outline, 0, h); me.renderOrder = on ? 3 : 1; pick.push(me); g.add(me);
      g.add(edges(me, on ? '#e8fbff' : '#ffffff', on ? .95 : .4));
      if (on) { const c = centre(b.outline); mark(g, 'pick', c[0], c[1], h); }
    });
    pin(g, [0, 0], 0, 5, ST.cy); mark(g, 'where', 0, 0, 5);
    return done();
  }
  if (!S.outline || S.outline.length < 3) return done();

  const out = S.outline, N = out.length, n = Math.max(1, S.floors || 1), u = Math.max(0, S.under || 0), R = radius(out), zTop = zOf(S, n);
  const d = streetDir(S), said = (key, k) => Array.isArray(S[key]) && S[key].includes(k);
  const added = (S.added || []).length ? S.added : said('past', 'added') && n > 1 ? [n - 1] : [];
  const open = said('past', 'openfloor') || S.base === 'open';
  const postC = ST_POSTS[S.frame] || (open ? ST_POSTS.concrete : null), wallC = ST_WALLS[S.frame];
  const front = (poly) => poly.reduce((a, p) => (p[0] * d[0] + p[1] * d[1] > a[0] * d[0] + a[1] * d[1] ? p : a), poly[0]);  // the corner nearest the street
  const level = typeof S.level === 'number' && S.level >= -u && S.level < n ? S.level : null;

  // the buildings around, from the map: light blocks
  (S.around || []).forEach((o, i) => {
    if (!Array.isArray(o) || o.length < 3) return;
    const me = prism(o, 0, (S.aroundH || [])[i] || 6, std(ST.pale, .36)); me.renderOrder = 1; g.add(me); g.add(edges(me, '#ffffff', .25));
  });
  if (ctx.place) { pin(g, ctx.place, 0, 4, ST.cy); mark(g, 'where', ctx.place[0], ctx.place[1], 4); }
  else mark(g, 'where', -d[0] * R * 1.4, -d[1] * R * 1.4, 0);

  // the ground told: a disc in the ground's colour, the slope, the bank, the edge, the hollow
  if (S.ground || S.soil) {
    const r = R * 1.75, c = ST_SOIL[S.soil] || '#9aa4ad';
    const disc = new T.Mesh(new T.CircleGeometry(r, 56), flat(c, .4)); disc.position.z = .05; g.add(disc);
    g.add(dash(Array.from({length: 57}, (_, k) => [r * Math.cos(k * Math.PI / 28), r * Math.sin(k * Math.PI / 28), .1]), c, .95));
    const am = flat(ST.amb);
    if (S.ground === 'slope' || S.ground === 'cut') [-1, 0, 1].forEach((k) => {  // downhill arrows, towards the street
      const s = [-d[0] * r * .75 - d[1] * k * R * .7, -d[1] * r * .75 + d[0] * k * R * .7, .2], e = [s[0] + d[0] * r * .45, s[1] + d[1] * r * .45, .2];
      g.add(bar(s, e, .22, am)); const cone = new T.Mesh(new T.ConeGeometry(.55, 1.3, 12), am);
      cone.position.set(e[0], e[1], e[2]); cone.quaternion.setFromUnitVectors(V(0, 1, 0), V(d[0], d[1], 0)); g.add(cone);
    });
    if (S.ground === 'cut') {  // a bank rising behind
      const b0 = [-d[0] * R * 1.25, -d[1] * R * 1.25], t = [-d[1], d[0]], w = R * 1.4;
      g.add(prism([[b0[0] - t[0] * w, b0[1] - t[1] * w], [b0[0] + t[0] * w, b0[1] + t[1] * w], [b0[0] + t[0] * w - d[0] * 4, b0[1] + t[1] * w - d[1] * 4], [b0[0] - t[0] * w - d[0] * 4, b0[1] - t[1] * w - d[1] * 4]], 0, 5, std(c, .6)));
    }
    if (S.ground === 'top') {  // the edge of a drop behind
      const b0 = [-d[0] * R * 1.3, -d[1] * R * 1.3], t = [-d[1], d[0]], w = R * 1.6;
      g.add(bar([b0[0] - t[0] * w, b0[1] - t[1] * w, .15], [b0[0] + t[0] * w, b0[1] + t[1] * w, .15], .25, flat(ST.red)));
      g.add(dash([[b0[0], b0[1], 0], [b0[0] - d[0] * .5, b0[1] - d[1] * .5, -6]], ST.red));
    }
    if (S.ground === 'low') {  // in a hollow: the street around is higher
      const ring = new T.Shape(Array.from({length: 48}, (_, k) => new T.Vector2(r * 1.18 * Math.cos(k * Math.PI / 24), r * 1.18 * Math.sin(k * Math.PI / 24))));
      ring.holes.push(new T.Path(Array.from({length: 48}, (_, k) => new T.Vector2(r * Math.cos(k * Math.PI / 24), r * Math.sin(k * Math.PI / 24)))));
      g.add(new T.Mesh(new T.ExtrudeGeometry(ring, {depth: 1.4, bevelEnabled: false}), std(c, .55)));
    }
    mark(g, 'ground', -d[0] * r * .92, -d[1] * r * .92, .2);
  }

  // the street side in blue, with its name written on it (from the map, D212, D217); the sides that touch another
  // building are not drawn: the buildings around show them
  if (Number.isInteger(S.street) && out[S.street]) {
    const j = S.street, p = out[j], q = out[(j + 1) % N], o = outOf(out, j);
    g.add(prism([[p[0], p[1]], [q[0], q[1]], [q[0] + o.n[0] * 5, q[1] + o.n[1] * 5], [p[0] + o.n[0] * 5, p[1] + o.n[1] * 5]], .03, .05, flat(ST.blue, .42)));
    g.add(bar([p[0], p[1], .12], [q[0], q[1], .12], .35, flat(ST.blue)));
    const L = Math.max(3, Math.min(12, Math.hypot(q[0] - p[0], q[1] - p[1]) * .8)), word = String(tr('Street')).toUpperCase();
    const c = document.createElement('canvas'); c.width = 1024; c.height = 160; const x2 = c.getContext('2d');
    x2.font = '700 104px -apple-system,"Helvetica Neue",Arial,sans-serif'; x2.textAlign = 'center'; x2.textBaseline = 'middle'; x2.fillStyle = '#ffffff';
    if ('letterSpacing' in x2) x2.letterSpacing = '18px'; x2.fillText(word, 512, 84);
    const t = new T.CanvasTexture(c); t.colorSpace = T.SRGBColorSpace;
    const me = new T.Mesh(new T.PlaneGeometry(L, L * 160 / 1024), new T.MeshBasicMaterial({map: t, transparent: true, depthWrite: false}));
    me.position.set((p[0] + q[0]) / 2 + o.n[0] * 2.6, (p[1] + q[1]) / 2 + o.n[1] * 2.6, .09);
    me.rotation.z = Math.atan2(o.n[0], -o.n[1]);  // the letters' tops towards the building: read from the street
    g.add(me);
  }

  // the building; it leans when the resident said so (drawn larger than it is: a sign, not a measure)
  const lean = said('alarm', 'lean') || said('alarm', 'sinks') || said('state', 'leans') || said('state', 'half');  // 'sinks': D1 or D6 (red_flags.py)
  const piv = new T.Group(), bld = new T.Group(); g.add(piv); piv.add(bld);
  if (lean) {
    piv.position.set(d[0] * R, d[1] * R, 0); bld.position.set(-d[0] * R, -d[1] * R, 0);
    piv.quaternion.setFromAxisAngle(V(-d[1], d[0], 0).normalize(), .06);
  }
  for (let i = -u; i < n; i++) {
    const poly = floorPoly(S, i, out), hole = S.hole ? floorPoly(S, i, S.hole) : null, z0 = zOf(S, i), h = zOf(S, i + 1) - z0;
    const crack = level === i, later = added.includes(i), under = i < 0, col = crack ? ST.red : later ? ST.amb : under ? '#8fa0ad' : ST.con;
    const glow = crack ? {emissive: ST.red, emissiveIntensity: .45} : later ? {emissive: ST.amb, emissiveIntensity: .25} : {};
    const slab = prism(poly, z0, .3, std(col, under ? .4 : .96, glow), hole); bld.add(slab);
    let hit = slab;
    if (!(open && i === 0)) {
      const o = crack ? .55 : under ? .16 : wallC ? .8 : S.frame === 'infill' ? .55 : later ? .5 : .3;
      const vol = prism(poly, z0 + .3, h - .3, std(wallC && !crack && !later ? wallC : col, o, glow), hole);
      vol.renderOrder = 2; bld.add(vol); hit = vol;
      bld.add(edges(vol, crack ? '#ff9aac' : later ? '#ffd79a' : under ? '#a9bccb' : ST.cy, crack || later ? 1 : under ? .75 : .8, under));
    } else bld.add(edges(slab, ST.amb, 1));
    hit.userData.floor = i; hit.userData.hull = hullOf(poly, z0, h); floors.push(hit);
    const f = front(poly);
    if (crack) mark(bld, 'level', f[0], f[1], z0 + h / 2);
    if (later) mark(bld, 'past', f[0], f[1], z0 + h / 2, true);
    if (open && i === 0) mark(bld, 'past', f[0], f[1], z0 + h / 2, true);
  }
  const top = floorPoly(S, n - 1, out), roof = prism(top, zTop, .3, std(ST.con, .96), S.hole ? floorPoly(S, n - 1, S.hole) : null);
  bld.add(roof); bld.add(edges(roof, ST.cy, .9));
  const ft = front(top), c0 = centre(top), fb = front(out);
  mark(bld, 'pick', c0[0], c0[1], zTop + .3); mark(bld, 'upper', c0[0], c0[1], zTop + .3); mark(bld, 'floors', ft[0], ft[1], zTop);
  mark(bld, 'built', top[0][0], top[0][1], zTop); mark(bld, 'age', fb[0], fb[1], 1);
  if (u) mark(bld, 'under', fb[0], fb[1], zOf(S, -u) / 2);

  // what carries it: posts and beams, or the walls themselves (in the walls' colour above)
  if (postC) {
    const pm = std(postC, 1, {roughness: .6});
    for (let i = -u; i < n; i++) {
      const poly = floorPoly(S, i, out), z0 = zOf(S, i) + .3, z1 = zOf(S, i + 1), pts = [];
      poly.forEach((p, j) => { const q = poly[(j + 1) % poly.length], L = Math.hypot(q[0] - p[0], q[1] - p[1]), k = Math.max(1, Math.round(L / 5));
        for (let s = 0; s < k; s++) pts.push([p[0] + (q[0] - p[0]) * s / k, p[1] + (q[1] - p[1]) * s / k]);
        bld.add(bar([p[0], p[1], z1 - .2], [q[0], q[1], z1 - .2], .3, pm)); });
      pts.slice(0, 48).forEach((p) => bld.add(bar([p[0], p[1], z0], [p[0], p[1], z1], .4, pm)));
      if (i === 0) mark(bld, 'frame', pts[0][0], pts[0][1], z0 + (z1 - z0) / 2);
    }
  } else mark(bld, 'frame', fb[0], fb[1], ST_FLOOR_M / 2);

  // the homes: one lit window each, spread over the floors' outer walls
  if (typeof S.flats === 'number' && S.flats > 0) {
    const slots = [];
    for (let i = open ? 1 : 0; i < n; i++) {
      const poly = floorPoly(S, i, out), z = zOf(S, i) + (zOf(S, i + 1) - zOf(S, i)) * .52;
      poly.forEach((p, j) => {
        if ((S.touch || []).includes(j)) return;
        const q = poly[(j + 1) % poly.length], L = Math.hypot(q[0] - p[0], q[1] - p[1]), o = outOf(poly, j);
        for (let s = 1.7; s < L - 1.2; s += 2.9) slots.push([p[0] + (q[0] - p[0]) * s / L + o.n[0] * .12, p[1] + (q[1] - p[1]) * s / L + o.n[1] * .12, z, Math.atan2(q[1] - p[1], q[0] - p[0])]);
      });
    }
    const k = Math.min(S.flats, slots.length, 160), wm = flat(ST.win, .95);
    for (let a = 0; a < k; a++) {
      const s = slots[Math.floor(a * slots.length / k)], w = new T.Mesh(new T.BoxGeometry(1.1, .1, 1.25), wm);
      w.position.set(s[0], s[1], s[2]); w.rotation.z = s[3]; bld.add(w); if (!a) mark(bld, 'flats', s[0], s[1], s[2]);
    }
  }

  // the crack's place: the logo's zigzag on the wall, in red, with a ring that beats
  const rm = flat(ST.red);
  if (S.spot && level !== null) {
    const i = level, z0 = zOf(S, i), h = zOf(S, i + 1) - z0, poly = floorPoly(S, i, out), zc = z0 + h * .55;
    if (S.spot.kind !== 'inside') {
      const e = nearEdge(S.spot.x, S.spot.y, poly), p = poly[e.i], q = poly[(e.i + 1) % poly.length], o = outOf(poly, e.i);
      const L = Math.hypot(q[0] - p[0], q[1] - p[1]) || 1, t = [(q[0] - p[0]) / L, (q[1] - p[1]) / L], b = [e.x + o.n[0] * .25, e.y + o.n[1] * .25];
      zig(bld, b, t, o.n, zc, h * .72, rm, .18);
      const ring = new T.Mesh(new T.RingGeometry(1.05, 1.3, 48), flat(ST.red, .9)); ring.position.set(b[0] + o.n[0] * .1, b[1] + o.n[1] * .1, zc);
      ring.lookAt(b[0] + o.n[0] * 5, b[1] + o.n[1] * 5, zc); bld.add(ring); pulse.push(ring);
      mark(bld, 'spot', b[0] + o.n[0] * .5, b[1] + o.n[1] * .5, zc);
    } else {
      pin(bld, [S.spot.x, S.spot.y], z0 + .3, z0 + h - .4, ST.red);
      const ring = new T.Mesh(new T.RingGeometry(1.05, 1.3, 48), flat(ST.red, .9)); ring.position.set(S.spot.x, S.spot.y, z0 + .36); bld.add(ring); pulse.push(ring);
      mark(bld, 'spot', S.spot.x, S.spot.y, zc);
    }
  }
  if (level !== null) { const f = front(floorPoly(S, level, out)); mark(bld, 'side', f[0], f[1], zOf(S, level) + 1.2); }

  // other cracks: smaller zigzags where the resident said
  const om = flat(ST.red, .8), wallAt = (i, j, f) => {
    const poly = floorPoly(S, i, out), p = poly[j % poly.length], q = poly[(j + 1) % poly.length], o = outOf(poly, j % poly.length), L = Math.hypot(q[0] - p[0], q[1] - p[1]) || 1;
    const b = [p[0] + (q[0] - p[0]) * f + o.n[0] * .2, p[1] + (q[1] - p[1]) * f + o.n[1] * .2], z = zOf(S, i) + (zOf(S, i + 1) - zOf(S, i)) * .5;
    zig(bld, b, [(q[0] - p[0]) / L, (q[1] - p[1]) / L], o.n, z, 1.5, om, .12); mark(bld, 'others', b[0], b[1], z, true);
  };
  const others = Array.isArray(S.others) ? S.others : [], lv = level === null ? 0 : level;
  if (others.includes('floor')) [0, 1, 2].forEach((k) => wallAt(lv, k, .3 + .2 * k));
  if (others.includes('next')) wallAt(lv, 1, .7);
  if (others.includes('floors')) [0, 1].forEach((k) => { const i = (lv + 1 + k) % n; if (i !== lv) wallAt(i, k + 2, .45); });
  if (others.includes('outside')) [0, 1, 2].forEach((k) => wallAt((k * 2 + 1) % n, k * 3 + 1, .25 + .2 * k));

  // the red flags (D216) and how it is now (D219): signs where they are, red; what happened before: amber
  const flags = Array.isArray(S.alarm) ? S.alarm : [], states = Array.isArray(S.state) ? S.state : [], past = Array.isArray(S.past) ? S.past : [];
  const p0 = out[0], p1 = out[1 % N], am = flat(ST.amb);
  if (lean) {  // the plumb line from the leaning roof corner straight down, and where that corner would stand upright
    g.updateMatrixWorld(true); const w = bld.localToWorld(V(ft[0], ft[1], zTop));
    g.add(dash([[w.x, w.y, w.z], [w.x, w.y, 0]], ST.red)); g.add(dash([[ft[0], ft[1], zTop], [ft[0], ft[1], 0]], '#ffffff', .5));
    mark(bld, flags.includes('lean') || flags.includes('sinks') ? 'alarm' : 'state', ft[0], ft[1], zTop, true);
  }
  if (flags.includes('collapse') || flags.includes('falls')) {
    const i = Math.max(0, Math.floor((n - 1) / 2)), poly = floorPoly(S, i, out), z = zOf(S, i) + .35, c = centre(poly), a = poly[0], b = poly[Math.floor(poly.length / 2)];
    bld.add(bar([a[0], a[1], z], [c[0], c[1], z - 1.1], .22, rm)); bld.add(bar([c[0], c[1], z - 1.1], [b[0], b[1], z], .22, rm)); mark(bld, 'alarm', c[0], c[1], z, true);
  }
  if (flags.includes('bars') || flags.includes('xcol')) {
    const o = outOf(out, 0), q = [p0[0] + o.n[0] * .3, p0[1] + o.n[1] * .3], t = [(p1[0] - p0[0]) / (Math.hypot(p1[0] - p0[0], p1[1] - p0[1]) || 1), (p1[1] - p0[1]) / (Math.hypot(p1[0] - p0[0], p1[1] - p0[1]) || 1)];
    bld.add(bar([q[0] - t[0] * .7, q[1] - t[1] * .7, .5], [q[0] + t[0] * .7, q[1] + t[1] * .7, 2.6], .18, rm));
    bld.add(bar([q[0] + t[0] * .7, q[1] + t[1] * .7, .5], [q[0] - t[0] * .7, q[1] - t[1] * .7, 2.6], .18, rm)); mark(bld, 'alarm', q[0], q[1], 1.5, true);
  }
  if (flags.includes('stairs') || flags.includes('falls')) {
    const c = centre(out), box = new T.Mesh(new T.BoxGeometry(2.4, 3.6, zTop - zOf(S, -u)), rm); box.position.set(c[0] + R * .25, c[1] + R * .2, (zTop + zOf(S, -u)) / 2);
    bld.add(edges(box, ST.red, 1)); mark(bld, 'alarm', box.position.x, box.position.y, zTop * .5, true);
  }
  if (flags.includes('ground') || flags.includes('sinks')) { const o = outOf(out, 0); [-1, 1].forEach((k) => flatZig(g, [o.m[0] + o.n[0] * 2 + k * 2, o.m[1] + o.n[1] * 2], o.n, 4, .12, rm)); mark(g, 'alarm', o.m[0] + o.n[0] * 3, o.m[1] + o.n[1] * 3, .2, true); }
  if (flags.includes('loose')) { top.forEach((p, j) => { const q = top[(j + 1) % top.length]; bld.add(bar([p[0], p[1], zTop + .9], [q[0], q[1], zTop + .9], .22, rm)); }); mark(bld, 'alarm', top[0][0], top[0][1], zTop + .9, true); }
  if (flags.includes('danger')) { const o = outOf(out, Number.isInteger(S.street) ? S.street : 0); const p = [o.m[0] + o.n[0] * 1.5, o.m[1] + o.n[1] * 1.5]; pin(g, p, 0, 4.5, ST.red); mark(g, 'alarm', p[0], p[1], 4.5, true); }
  if (states.includes('split')) { const j = (S.touch || [])[0] ?? 1, p = out[j % N]; g.add(dash([[p[0], p[1], 0], [p[0], p[1], zTop]], ST.red)); mark(g, 'state', p[0], p[1], zTop * .6, true); }
  if (states.includes('sunk')) {
    const r = R * 1.6, ring = new T.Shape(Array.from({length: 48}, (_, k) => new T.Vector2(r * Math.cos(k * Math.PI / 24), r * Math.sin(k * Math.PI / 24))));
    ring.holes.push(new T.Path(Array.from({length: 48}, (_, k) => new T.Vector2(R * 1.1 * Math.cos(k * Math.PI / 24), R * 1.1 * Math.sin(k * Math.PI / 24)))));
    const m = new T.Mesh(new T.ExtrudeGeometry(ring, {depth: .5, bevelEnabled: false}), std('#5a4634', .6)); m.position.z = -.9; g.add(m);
    mark(g, 'state', -d[0] * r, -d[1] * r, -.4, true);
  }
  if (states.includes('half')) { const o = outOf(out, Number.isInteger(S.street) ? S.street : 0), j = Number.isInteger(S.street) ? S.street : 0, p = out[j], q = out[(j + 1) % N];
    g.add(bar([p[0] + o.n[0] * .5, p[1] + o.n[1] * .5, .1], [q[0] + o.n[0] * .5, q[1] + o.n[1] * .5, .1], .3, rm)); mark(g, 'state', o.m[0], o.m[1], .3, true); }
  if (states.includes('basement') || past.includes('flood')) {
    const wm = std(ST.blue, .45, {emissive: ST.blue, emissiveIntensity: .2});
    if (states.includes('basement') && u) { const z = zOf(S, -u) + .3; bld.add(prism(floorPoly(S, -u, out), z, 1.1, wm)); mark(bld, 'state', fb[0], fb[1], z + .6, true); }
    if (past.includes('flood')) {
      const r = R * 1.7, ring = new T.Shape(Array.from({length: 48}, (_, k) => new T.Vector2(r * Math.cos(k * Math.PI / 24), r * Math.sin(k * Math.PI / 24))));
      ring.holes.push(new T.Path(out.map((p) => new T.Vector2(p[0], p[1])))); g.add(new T.Mesh(new T.ExtrudeGeometry(ring, {depth: 1.1, bevelEnabled: false}), wm));
      mark(g, 'past', -d[0] * r * .8, -d[1] * r * .8, 1.1, true);
    }
  }
  if (states.includes('drips')) { const c = centre(top); [-1, 1].forEach((k) => [0, 1].forEach((s) => bld.add(bar([c[0] + k * R * .3, c[1] + s * R * .2, zTop - .2], [c[0] + k * R * .3, c[1] + s * R * .2, zTop - 1.3], .12, flat(ST.blue))))); mark(bld, 'state', c[0], c[1], zTop - .6, true); }
  if (states.includes('shakes')) { const o = outOf(out, Number.isInteger(S.street) ? S.street : 0); flatZig(g, [o.m[0] + o.n[0] * 3.5 + o.n[1] * 3, o.m[1] + o.n[1] * 3.5 - o.n[0] * 3], [-o.n[1], o.n[0]], 6, .14, am); mark(g, 'state', o.m[0] + o.n[0] * 3.5, o.m[1] + o.n[1] * 3.5, .3, true); }
  if (states.includes('pieces')) { const o = outOf(out, 0); [1, 2.6, 4.1, 5.5].forEach((z, k) => { const p = [o.m[0] + o.n[0] * (1 + k * .3) + o.n[1] * (k - 1.5), o.m[1] + o.n[1] * (1 + k * .3) - o.n[0] * (k - 1.5)]; const c = new T.Mesh(new T.BoxGeometry(.45, .35, .3), rm); c.position.set(p[0], p[1], z); c.rotation.set(k, k * .7, k * 1.3); g.add(c); }); mark(g, 'state', o.m[0] + o.n[0] * 1.5, o.m[1] + o.n[1] * 1.5, 3, true); }
  if (past.includes('quake')) { const o = outOf(out, 1 % N); flatZig(g, [o.m[0] + o.n[0] * 2.5, o.m[1] + o.n[1] * 2.5], [-o.n[1], o.n[0]], 5, .13, am); mark(g, 'past', o.m[0] + o.n[0] * 2.5, o.m[1] + o.n[1] * 2.5, .2, true); }
  if (past.includes('fire')) { const i = Math.min(1, n - 1), poly = floorPoly(S, i, out), z = zOf(S, i) + .3, me = prism(poly, z, zOf(S, i + 1) - z, std('#1d1b1a', .55)); bld.add(me); mark(bld, 'past', front(poly)[0], front(poly)[1], z + 1.2, true); }
  if (past.includes('heavier')) { const c = centre(top); [-1, 0, 1].forEach((k) => { const p = [c[0] + k * R * .35, c[1]]; bld.add(bar([p[0], p[1], zTop + 3.4], [p[0], p[1], zTop + 1.4], .2, am)); const cone = new T.Mesh(new T.ConeGeometry(.5, 1, 12), am); cone.position.set(p[0], p[1], zTop + 1); cone.rotation.x = -Math.PI / 2; bld.add(cone); }); mark(bld, 'past', c[0], c[1], zTop + 3.4, true); }
  if (past.length) mark(bld, 'past', fb[0], fb[1], 1.5, true);
  if (flags.length) mark(bld, 'alarm', ft[0], ft[1], zTop, true);
  if (states.length) mark(bld, 'state', fb[0], fb[1], 2, true);
  return done();
}

function hull2(pts) {  // the convex outline of points on the screen
  const p = pts.slice().sort((a, b) => a[0] - b[0] || a[1] - b[1]), cr = (o, a, b) => (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]);
  const lo = [], up = [];
  for (const q of p) { while (lo.length > 1 && cr(lo[lo.length - 2], lo[lo.length - 1], q) <= 0) lo.pop(); lo.push(q); }
  for (const q of p.reverse()) { while (up.length > 1 && cr(up[up.length - 2], up[up.length - 1], q) <= 0) up.pop(); up.push(q); }
  return lo.slice(0, -1).concat(up.slice(0, -1));
}

// the labels, FRAME FIT's callouts: boxes in two columns beside the building, each with a thin line to its place.
// A small screen shows the newest one whole and the others as their numbers on their places.
function stLayout(tags, W, H, few) {
  const top = 40, bottom = H - 96, gap = 6, cols = {l: [], r: []};
  tags.forEach((t) => { t.side = t.x < W / 2 ? 'l' : 'r'; if (t.whole) cols[t.side].push(t); });
  const half = Math.ceil((cols.l.length + cols.r.length) / 2) + 1;
  for (const [a, b] of [['l', 'r'], ['r', 'l']]) while (cols[a].length > half) {
    cols[a].sort((p, q) => Math.abs(q.x - W / 2) - Math.abs(p.x - W / 2)); const t = cols[a].pop(); t.side = b; cols[b].push(t);
  }
  Object.values(cols).forEach((list) => {
    list.sort((p, q) => p.y - q.y);
    let y = top;  // from the top down, each under the last; then from the bottom up, so the last ones fit
    list.forEach((t) => { t.ty = Math.max(y, Math.min(bottom - t.h, t.y - t.h / 2)); y = t.ty + t.h + gap; });
    let lim = bottom;
    for (let i = list.length - 1; i >= 0; i--) { const t = list[i]; if (t.ty + t.h > lim) t.ty = lim - t.h; lim = t.ty - gap; }
    list.forEach((t) => { t.ty = Math.max(top, t.ty); t.tx = t.side === 'l' ? 12 : W - 12 - t.w; });
  });
  return few;
}

// el: the builder's card. The stage is the globe's box once it lands (adopt), else a box of its own; it shows the
// building from S and ctx = {mode, list, chosen, origin [lon, lat], place [x, y], aerial}
function stage3d(el) {
  const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
  let T = null; try { T = loadThree(); } catch (e) { console.warn('three:', e); }
  let box = null, view = null, map = null, solo = null, scene = null, model = null, key = '', S0 = null, ctx0 = {}, mvp = null, tags = [], hot = null, still = 0, onTap = () => {}, focusK = null, want = null, askedMap = false, held = false;
  const st = document.createElement('style'); st.textContent = ST_CSS; el.prepend(st);

  function ui() {  // the overlay: step, labels, the line that says what changed, credits, zoom
    view = document.createElement('div'); view.className = 'stv';
    view.innerHTML = `<svg class="stl" aria-hidden="true"></svg><div class="sttop"><span>Second Look · your building</span><span class="stn"></span></div><div class="stctl"><button type="button" data-z="1" aria-label="Closer">+</button><button type="button" data-z="-1" aria-label="Further">−</button><button type="button" data-z="0" aria-label="Back to the building">◎</button></div><div class="sthint">Drag sideways to turn</div><div class="stsay" role="status"></div><span class="stcr">${ST_CREDIT}</span>`;
    box.appendChild(view);
    view.querySelector('.stctl').prepend(langButton());  // D232: the language can be changed here too
    setTimeout(() => { if (view) view.querySelector('.sthint').classList.add('off'); }, 9000);
    view.querySelectorAll('.stctl > button').forEach((b) => { b.onclick = () => { still = performance.now(); zoom(+b.dataset.z); }; });
    let drag = null;
    const hint = () => view.querySelector('.sthint').classList.add('off');
    box.addEventListener('pointerdown', (e) => { if (e.target.closest('.stctl')) return; drag = {x: e.clientX, y: e.clientY, far: 0, id: e.pointerId}; still = performance.now(); });
    box.addEventListener('pointermove', (e) => {
      if (!drag || drag.id !== e.pointerId) return;
      const dx = e.clientX - drag.x, dy = e.clientY - drag.y; drag.far = Math.max(drag.far, Math.hypot(dx, dy)); drag.x = e.clientX; drag.y = e.clientY; still = performance.now();
      if (drag.far > 4) { hint(); turn(dx, e.pointerType === 'mouse' ? dy : 0); }
    });
    box.addEventListener('pointerup', (e) => { const d = drag; drag = null; if (d && d.far < 6 && e.pointerType !== 'touch' && !e.target.closest('.stctl')) tap(e); });
    // D231: on a phone the tap is read from the touch itself (the browser may take the pointer to scroll the page)
    let tt = null;
    box.addEventListener('touchstart', (e) => { const t = e.touches[0]; tt = e.touches.length === 1 && !e.target.closest('.stctl') ? {x: t.clientX, y: t.clientY, at: performance.now()} : null; }, {passive: true});
    box.addEventListener('touchmove', (e) => { const t = e.touches[0]; if (tt && (e.touches.length > 1 || Math.hypot(t.clientX - tt.x, t.clientY - tt.y) > 12)) tt = null; }, {passive: true});
    box.addEventListener('touchend', () => { const d = tt; tt = null; if (d && performance.now() - d.at < 700) tap({clientX: d.x, clientY: d.y}); }, {passive: true});
    box.addEventListener('pointercancel', () => { drag = null; });
    // a camera move started while the box changed size ends beside the middle: once the size settles, again
    let rt = 0, was = 0;
    new ResizeObserver(() => {
      if (map) map.resize(); if (solo) solo.size();
      const now = box.clientWidth * 10000 + box.clientHeight; if (Math.abs(now - was) < 1) return; was = now;
      clearTimeout(rt); rt = setTimeout(() => { if (focusK && model) focus(focusK); }, 260);
    }).observe(box);
  }
  function ensureBox() {
    if (box) return;
    box = document.createElement('div'); box.className = 'gs st3'; el.insertBefore(box, el.querySelector('.col'));
    ui();
  }

  // ---- the map host: the globe's MapLibre map, the aerial photo, our building as a custom layer ----
  function mapLayer() {
    return {id: 'sl-3d', type: 'custom', renderingMode: '3d',
      onAdd(m, gl) { this.r = new T.WebGLRenderer({canvas: m.getCanvas(), context: gl, antialias: true}); this.r.autoClear = false; this.cam = new T.Camera(); },
      render(gl, a) {
        if (!ctx0.origin) return;
        const raw = Array.isArray(a) || ArrayBuffer.isView(a) ? a : (a.defaultProjectionData && a.defaultProjectionData.mainMatrix) || a.modelViewProjectionMatrix;
        const o = ctx0.origin, mc = maplibregl.MercatorCoordinate.fromLngLat(o, 0), s = mc.meterInMercatorCoordinateUnits();
        mvp = new T.Matrix4().fromArray(raw).multiply(new T.Matrix4().makeTranslation(mc.x, mc.y, mc.z).scale(new T.Vector3(s, -s, s)));
        this.cam.projectionMatrix.copy(mvp); this.cam.projectionMatrixInverse.copy(mvp).invert();
        this.r.resetState(); this.r.render(scene, this.cam); frame();
      }};
  }
  function dress(m) {  // the globe's map, landed: the aerial photo close in, its grey blocks give way to ours
    const under = m.getStyle().layers.find((l) => l.type === 'symbol');
    if (!m.getSource('st-sat')) {
      m.addSource('st-sat', {type: 'raster', tiles: [ST_SAT], tileSize: 256, maxzoom: 19, attribution: 'Esri, Maxar, Earthstar Geographics'});
      m.addLayer({id: 'st-sat', type: 'raster', source: 'st-sat', paint: {'raster-opacity': ['interpolate', ['linear'], ['zoom'], 13, 0, 15.5, 1], 'raster-saturation': -.2}}, under && under.id);
    }
    if (m.getLayer('gs-bld')) m.setPaintProperty('gs-bld', 'fill-extrusion-opacity', ['interpolate', ['linear'], ['zoom'], 15, .92, 16.6, 0]);
    if (!m.getLayer('sl-3d')) m.addLayer(mapLayer());
    m.setMaxZoom(21); m.dragPan.disable(); m.scrollZoom.disable(); m.doubleClickZoom.disable(); m.keyboard.disable(); m.touchPitch.disable(); m.dragRotate.disable();
    m.on('movestart', (e) => { if (e.originalEvent) still = performance.now(); });
    spin();
  }
  function ownMap(o) {  // no globe (a reload, or the globe skipped): a map of our own at the place
    glLoad().then(() => {
      if (map || !box) return;
      const link = document.createElement('link'); link.rel = 'stylesheet'; link.href = GL_LIB + '.css'; box.prepend(link);
      const div = document.createElement('div'); div.className = 'gsmap'; box.insertBefore(div, view);
      const m = new maplibregl.Map({container: div, center: o, zoom: 17.6, pitch: 58, bearing: -24, maxPitch: 75, attributionControl: false,
        style: {version: 8, sources: {}, layers: [{id: 'bg', type: 'background', paint: {'background-color': '#0b0d10'}}]}});
      m.on('error', (e) => console.warn('stage map:', e && e.error && e.error.message));
      m.once('load', () => { if (solo) { solo.stop(); solo = null; } map = m; dress(m); go(); focus(focusK || 'whole', 'jump'); });
    }).catch(() => {});
  }

  // ---- the solo host: our own renderer and camera, on the aerial photo or a dark grid ----
  function soloHost() {
    const cv = document.createElement('canvas'); cv.className = 'stgl'; box.insertBefore(cv, view);
    let r = null; try { r = new T.WebGLRenderer({canvas: cv, antialias: true, alpha: true}); } catch (e) { cv.remove(); return null; }
    r.setPixelRatio(Math.min(2, window.devicePixelRatio || 1));
    const cam = new T.PerspectiveCamera(36, 1, .5, 6000); cam.up.set(0, 0, 1);
    const o = {yaw: -.42, pitch: .56, dist: 80, t: new T.Vector3(0, 0, 4)}, to = {...o, t: o.t.clone()};
    let ground = null, gkey = '', dead = false;
    const size = () => { const w = box.clientWidth, h = box.clientHeight; r.setSize(w, h, false); cam.aspect = w / Math.max(h, 1); cam.updateProjectionMatrix(); };
    const floor = () => {  // the ground: the aerial photo of the place (aerial.py) where there is one
      const a = ctx0.aerial, k = a ? a.src.length + ':' + (ctx0.place || [0, 0]).join(',') : 'grid';
      if (k === gkey) return; gkey = k; if (ground) { scene.remove(ground); ground = null; }
      if (a && a.src) {
        const img = new Image(); img.onload = () => {
          const tex = new T.Texture(img); tex.colorSpace = T.SRGBColorSpace; tex.needsUpdate = true;
          const s = 2 * a.half_m, me = new T.Mesh(new T.PlaneGeometry(s, s), new T.MeshBasicMaterial({map: tex, depthWrite: false}));
          const p = ctx0.place || [0, 0]; me.position.set(p[0], p[1], -.02); me.renderOrder = -1; if (ground) scene.remove(ground); ground = me; scene.add(me);
        }; img.src = a.src;
      } else {
        const gr = new T.GridHelper(240, 48, 0x2b3542, 0x1a222c); gr.rotation.x = Math.PI / 2; gr.material.transparent = true; gr.material.opacity = .8; gr.renderOrder = -1;
        ground = gr; scene.add(gr);
      }
    };
    const loop = () => {
      if (dead) return; requestAnimationFrame(loop);
      if (!el.isConnected || document.hidden) return;
      const k = calm ? 1 : .08; ['yaw', 'pitch', 'dist'].forEach((x) => { o[x] += (to[x] - o[x]) * k; }); o.t.lerp(to.t, k);
      if (!calm && performance.now() - still > 5000) to.yaw += focusK === 'end' ? .0024 : .0011;
      cam.position.set(o.t.x + o.dist * Math.cos(o.pitch) * Math.sin(o.yaw), o.t.y - o.dist * Math.cos(o.pitch) * Math.cos(o.yaw), o.t.z + o.dist * Math.sin(o.pitch));
      cam.lookAt(o.t); cam.updateMatrixWorld();
      const cv = cover(), w = box.clientWidth, h = Math.max(1, box.clientHeight);
      if (cv > 0) { cam.aspect = w / (h + cv); cam.setViewOffset(w, h + cv, 0, cv, w, h); }
      else if (cam.view && cam.view.enabled) { cam.aspect = w / h; cam.clearViewOffset(); }
      mvp = new T.Matrix4().multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse);
      r.render(scene, cam); frame();
    };
    size(); requestAnimationFrame(loop);
    return {size, floor, to, stop() { dead = true; r.dispose(); cv.remove(); if (ground) scene.remove(ground); },
      turn(dx, dy) { to.yaw -= dx * .008; to.pitch = Math.max(.12, Math.min(1.45, to.pitch + dy * .006)); },
      zoom(k) { to.dist = Math.max(8, Math.min(900, to.dist * (k > 0 ? .78 : 1.28))); }};
  }

  // ---- shared: the scene, the labels each frame, taps, the camera ----
  function sceneOf() {
    const s = new T.Scene();
    s.add(new T.HemisphereLight(0xdfe9f5, 0x3a3226, 2.1));
    const sun = new T.DirectionalLight(0xffffff, 2.4); sun.position.set(-40, -60, 90); s.add(sun);
    return s;
  }
  const W = () => box.clientWidth, H = () => box.clientHeight;
  const PH = matchMedia('(max-width:820px)');
  const cover = () => (PH.matches && el.classList.contains('staged') ? Math.max(0, H() - innerHeight * .36 + 8) : 0);
  function toScreen(v) {
    if (!mvp) return null;
    const e = mvp.elements, w = e[3] * v.x + e[7] * v.y + e[11] * v.z + e[15];
    if (w <= 1e-6) return null;
    const x = (e[0] * v.x + e[4] * v.y + e[8] * v.z + e[12]) / w, y = (e[1] * v.x + e[5] * v.y + e[9] * v.z + e[13]) / w;
    return [(x + 1) / 2 * W(), (1 - y) / 2 * H()];
  }
  function frame() {  // after each picture: the labels follow their places
    if (model && model.pulse.length && !calm) { const s = 1 + .22 * Math.sin(performance.now() / 260); model.pulse.forEach((p) => p.scale.set(s, s, s)); }
    if (!view || !model) return;
    const w = W(), h = H(), few = w < 560, svg = view.querySelector('svg'); let lines = '';
    tags.forEach((t) => { if (!t.w) { t.w = t.node.offsetWidth; t.h = t.node.offsetHeight; } });
    const live = tags.map((t) => { const v = model.A[t.anchor]; const p = v && toScreen(v); return p && p[0] > -40 && p[0] < w + 40 && p[1] > -40 && p[1] < h + 40 ? Object.assign(t, {x: p[0], y: p[1], whole: !few || t.k === hot}) : Object.assign(t, {x: null}); });
    stLayout(live.filter((t) => t.x !== null), w, Math.max(160, h - cover()), few);
    live.forEach((t) => {
      if (t.x === null) { t.node.style.opacity = 0; if (t.dot) t.dot.style.opacity = 0; return; }
      if (t.whole) {
        t.node.style.opacity = ''; t.node.style.transform = `translate(${t.tx}px,${t.ty}px)`; if (t.dot) t.dot.style.opacity = 0;
        const ex = t.side === 'l' ? t.tx + t.w : t.tx, ey = t.ty + Math.min(t.h / 2, 14), mx = t.side === 'l' ? Math.min(t.x - 14, ex + 18) : Math.max(t.x + 14, ex - 18);
        lines += `<path d="M${ex} ${ey}H${mx}L${t.x} ${t.y}" stroke="${t.tone}" stroke-opacity="${t.k === hot ? 1 : .7}"/><circle cx="${t.x}" cy="${t.y}" r="${t.k === hot ? 4 : 3}" fill="${t.tone}"/>`;
      } else { t.node.style.opacity = 0; if (t.dot) { t.dot.style.opacity = ''; t.dot.style.transform = `translate(${t.x}px,${t.y}px)`; } }
    });
    svg.innerHTML = lines;
  }
  // D231: a tap chooses what lies under the finger on the screen: each building or floor drawn with the same
  // projection as the labels (its corners on the screen, their outline), the nearest one when several overlap
  function tap(e) {
    if (!model || !mvp) return;
    const r = box.getBoundingClientRect(), x = e.clientX - r.left, y = e.clientY - r.top, e_ = mvp.elements;
    let best = null;
    for (const o of model.pick.concat(model.floors)) {
      const H_ = o.userData.hull; if (!H_) continue;
      const m = o.parent ? o.parent.matrixWorld : null, pts = [];
      let depth = 0, ok = true;
      for (const v0 of H_) {
        const v = m ? v0.clone().applyMatrix4(m) : v0, w = e_[3] * v.x + e_[7] * v.y + e_[11] * v.z + e_[15];
        if (w <= 1e-6) { ok = false; break; }
        const s_ = toScreen(v); pts.push(s_); depth += w;
      }
      if (!ok || pts.length < 3 || !within(x, y, hull2(pts))) continue;
      depth /= pts.length;
      if (!best || depth < best.depth) best = {o, depth};
    }
    if (best) onTap(best.o.userData);
  }
  function turn(dx, dy) {
    if (map) { map.setBearing(map.getBearing() - dx * .35); if (dy) map.setPitch(Math.max(0, Math.min(75, map.getPitch() - dy * .25))); }
    else if (solo) solo.turn(dx, dy);
  }
  function zoom(k) {
    if (!k) { focus(focusK, true); return; }
    if (map) map.easeTo({zoom: map.getZoom() + k * .6, duration: calm ? 0 : 500});
    else if (solo) solo.zoom(k);
  }
  function spin() {  // it turns slowly by itself until touched, faster at the end, never with "reduce motion"
    if (!map || calm) return;
    const step = () => { if (!map) return; if (!map.isMoving() && performance.now() - still > 5000 && !document.hidden && el.isConnected) map.setBearing(map.getBearing() + (focusK === 'end' ? .09 : .04)); requestAnimationFrame(step); };
    requestAnimationFrame(step);
  }
  // where the camera goes for each question: the whole building, the ground around, the crack's floor, the choice
  function frameOf(k) {
    if (!model) return null;
    const S = S0;
    if (ctx0.mode === 'pick') {
      const L = ctx0.list || [], b = L[ctx0.chosen] || null, pts = (b ? [b.outline] : L.map((x) => x.outline)).flat().filter(Boolean);
      const c = b ? centre(b.outline) : [0, 0], span = pts.length ? Math.max(70, ...pts.map((p) => Math.hypot(p[0] - c[0], p[1] - c[1]) * 2.6)) : 70;  // the neighbours stay in view, to tap another
      return {c: [c[0], c[1], b ? stHeight(b) / 2 : 0], span, pitch: 52};
    }
    if (!S || !S.outline) return {c: [0, 0, 0], span: 60, pitch: 55};
    const R = radius(S.outline), n = Math.max(1, S.floors || 1), zT = zOf(S, n), zB = zOf(S, -(S.under || 0));
    const lv = typeof S.level === 'number' ? S.level : null;
    if ((k === 'spot' || k === 'side') && lv !== null) return {c: [0, 0, zOf(S, lv) + 1.5], span: Math.max(2.2 * R, 16), pitch: 60};
    if (k === 'ground') return {c: [0, 0, zT / 3], span: Math.max(R * 4.2, zT * 1.4, 40), pitch: 50};
    return {c: [0, 0, (zT + Math.min(0, zB)) / 2], span: Math.max(2.5 * R, (zT - Math.min(0, zB)) * 1.35, 22), pitch: k === 'end' ? 52 : 58};
  }
  function focus(k, now) {
    focusK = k; const f = frameOf(k); if (!f) return;
    const dur = calm || now === 'jump' ? 0 : 1700;
    if (map && ctx0.origin) {
      const cv = cover(), lat = ctx0.origin[1], px = Math.min(W(), H() - cv), z = Math.max(14, Math.min(20.6, Math.log2(78271.5 * Math.cos(lat * Math.PI / 180) * px / f.span)));
      const ppm = Math.pow(2, z) / (78271.5 * Math.cos(lat * Math.PI / 180)), oy = Math.min((H() - cv) * .3, f.c[2] * Math.sin(f.pitch * Math.PI / 180) * ppm);
      map.easeTo({center: stLL(ctx0.origin, f.c), zoom: z, pitch: f.pitch, offset: [0, oy], padding: {top: 0, bottom: cv, left: 0, right: 0}, duration: dur, essential: true});
    } else if (solo) {
      // the span over about .62 of the free part of the picture (room for the labels beside it); the covered part of a
      // phone's screen counts in the camera's full picture (setViewOffset), not in the free part
      const to = solo.to, cv = cover(), vis = Math.max(120, Math.min(W(), H() - cv));
      to.t.set(f.c[0], f.c[1], f.c[2]); to.dist = (H() + cv) / 2 / Math.tan(18 * Math.PI / 180) * f.span / (.62 * vis);
      to.pitch = (90 - f.pitch) * Math.PI / 180;
    }
  }
  function go() {  // the model again, once there is a host
    if (!scene || !S0) return;
    if (model) { scene.remove(model.g); model.g.traverse((o) => { if (o.geometry) o.geometry.dispose(); if (o.material) o.material.dispose(); }); }
    model = stModel(T, S0, ctx0); scene.add(model.g);
    if (solo) solo.floor();
    if (map) map.triggerRepaint();
    // the camera goes again to what the question is about: a new choice, a new floor, the model grown
    const k = want || focusK, first = !!want; want = null; if (k) focus(k, first ? 'jump' : false);
  }

  const last = {};  // what was said while there was no box yet (the globe), shown when it comes
  const api = {
    get held() { return held; },
    hold(v) { held = v; if (!v && last.S) api.update(last.S, last.ctx); },
    adopt(gs, m) {  // the globe landed: its box and its map become the stage
      held = false; if (!T) { gs.remove(); m.remove(); return; }
      box = gs; box.classList.add('st3'); ui(); map = m; scene = scene || sceneOf();
      if (m.isStyleLoaded()) dress(m); else m.once('idle', () => dress(m));
      el.insertBefore(box, el.querySelector('.col'));
      replay();
    },
    update(S, ctx) {
      last.S = S; last.ctx = ctx; if (held) return;
      const fresh = !box; ensureBox();
      if (!T) { if (!box.querySelector('.stempty')) box.insertAdjacentHTML('beforeend', '<p class="stempty">3D is not available here</p>'); return; }
      scene = scene || sceneOf();
      // on the map the model keeps the last place it had (a drawn shape stands where the resident is)
      const o = ctx.origin || (map ? ctx0.origin : null), k = JSON.stringify([S.outline, S.hole, S.around, S.aroundH, S.floors, S.under, S.level, S.spot, S.street, S.touch,
        S.frame, S.flats, S.upper, S.added, S.past, S.state, S.alarm, S.others, S.ground, S.soil, S.base, S.tall, ctx.mode, ctx.chosen, (ctx.list || []).length, o, ctx.place, !!ctx.aerial]);
      S0 = S; ctx0 = Object.assign({}, ctx, {origin: o});
      if (!map && !solo) solo = soloHost();  // at once; the map replaces it when it has loaded
      if (o && !map && !askedMap) { askedMap = true; ownMap(o); }
      if (k !== key) { key = k; go(); }
      if (fresh) replay();
    },
    focus(k) { if (!model) { want = k; focusK = k; return; } if (k !== focusK) focus(k); },
    step(n, of) { last.step = [n, of]; if (!view) return; view.querySelector('.stn').innerHTML = n ? `Step <b>${String(n).padStart(2, '0')}</b> / ${String(of).padStart(2, '0')}` : 'All told'; },
    // the labels: [{k, n, title, value, tone, anchor}], the hot one (just answered or pointed at) on top
    labels(list, h) {
      last.labels = [list, h]; hot = h; if (!view) return;
      view.querySelectorAll('.sttag,.stdot').forEach((x) => x.remove());
      tags = list.map((t) => {
        const node = document.createElement('div'); node.className = 'sttag' + (t.k === h ? ' hot' : ''); node.style.setProperty('--t', t.tone);
        node.innerHTML = `<i>${t.n ? `<b>${String(t.n).padStart(2, '0')}</b>` : ''}${t.title}</i>${t.value}`; view.appendChild(node);
        const dot = document.createElement('div'); dot.className = 'stdot'; dot.style.setProperty('--t', t.tone); dot.textContent = t.n ? String(t.n).padStart(2, '0') : '•'; view.appendChild(dot);
        return Object.assign({}, t, {node, dot, w: node.offsetWidth, h: node.offsetHeight});
      });
      frame(); if (map) map.triggerRepaint();
    },
    hot(k) { hot = k; tags.forEach((t) => t.node.classList.toggle('hot', t.k === k)); frame(); },
    // FRAME FIT's line under the film: the question, the answer, and what it changed
    say(t) {
      last.say = t; if (!view) return; const s = view.querySelector('.stsay');
      if (!t) { s.classList.remove('on'); return; }
      s.style.setProperty('--t', t.tone || ST.cy);
      s.innerHTML = `<span>${t.n ? String(t.n).padStart(2, '0') + ' · ' : ''}${t.title}</span><b>${t.value}</b>${t.diff ? `<em>${t.diff}</em>` : ''}`;
      s.classList.remove('on'); void s.offsetWidth; s.classList.add('on');
      clearTimeout(s._t); s._t = setTimeout(() => s.classList.remove('on'), 7000);
    },
    onTap(f) { onTap = f; },
    tiles(lat, lon, cb) {
      const m = map; if (!m) { cb([]); return; }
      let over = false; const end = (L) => { if (!over) { over = true; cb(L); } };
      const look = () => { if (over) return; const L = stTileBuildings(m, lat, lon); if (L.length) end(L); else m.once('idle', look); };
      look(); setTimeout(() => end(stTileBuildings(m, lat, lon)), 6000);
    },
  };
  function replay() { if (last.step) api.step(...last.step); if (last.labels) api.labels(...last.labels); }
  return api;
}
