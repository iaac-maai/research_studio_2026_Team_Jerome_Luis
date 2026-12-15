// D229: one 3D scene from the globe to the photo, after the change film of the team's FRAME FIT tool: each answer is
// drawn into the building, with the number of its question on a label and a thin line to its place, and one line
// under the scene says what changed. The building is drawn with Three.js (vendor/, D211) on the globe's own map (a
// MapLibre custom layer over the aerial photo) or, without the map (offline, "Skip", a drawn shape), on its own
// ground. What was told, not a measure: 4 m a floor (an assumption), the lean and the signs are symbols. Nothing is
// read from the scene or the photo, and it moves no level (rules 5, 6, 8).
const ST_SAT = 'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}';
const ST_CREDIT = 'Aerial photo: Esri, Maxar, Earthstar Geographics · Buildings © OpenStreetMap contributors, Overture Maps Foundation (ODbL) · A drawing, not to scale';
const ST = {cy: '#22d3ee', red: '#ff3b5c', amb: '#f0b45a', blue: '#3b8bff', brown: '#a07850', con: '#e3e8ec', win: '#ffd27a', pale: '#cfd6dd'};
const ST_SOIL = {rock: '#8d8a84', sand: '#d8c08c', clay: '#b07a4a', wetland: '#4f8f8a', fill: '#7a5f45', paved: '#6d737a'};
const ST_WALLS = {brick: '#c58a66', stone: '#a9a397', mud: '#a47b52', shear: '#cfd5da'};  // carried by its walls
const ST_POSTS = {concrete: '#cfd5da', infill: '#cfd5da', steel: '#6f7478', wood: '#8a6a45'};  // carried by posts
const ST_FLOOR_M = 4;  // the drawing: one floor 4 m high (as builder.js FLOOR_M)
const ST_CSS = `
.bb .gs.st3{border-radius:0;touch-action:pan-y}
.gs.st3 > .gshead,.gs.st3 > .gstitle,.gs.st3 > .gsact,.gs.st3 > .gsrings,.gs.st3 > .gsload,.gs.st3 > .gsstars{display:none}
/* Luis, 15 Dec 2026: at the landing the globe's head and words fade out, not cut */
.gs.st3.landing > .gshead,.gs.st3.landing > .gsact{display:flex;animation:stout .7s ease both;pointer-events:none}
@keyframes stout{to{opacity:0}}
.gs.st3 .maplibregl-canvas-container,.gs.st3 .maplibregl-canvas,.gs.st3 canvas.stgl{touch-action:pan-y!important;cursor:grab}
.gs.st3 canvas.stgl{position:absolute;inset:0;width:100%;height:100%;display:block}
.gs.st3 .maplibregl-ctrl-bottom-right{display:none}
.gs .stv{position:absolute;inset:0;pointer-events:none;z-index:3;font-family:-apple-system,"Helvetica Neue",Arial,sans-serif}
.gs .stv svg{position:absolute;inset:0;width:100%;height:100%;overflow:visible}
.gs .stv path{fill:none;stroke-width:1}
.gs .stv circle{stroke:none}
.gs .stbar{display:none;position:absolute;left:16px;right:60px;top:16px;height:4px;border-radius:2px;background:rgba(255,255,255,.22);overflow:hidden}  /* Luis, 15 Dec 2026: the bar is under the question's number now (.qbar) */
.gs .stbar i{display:block;height:100%;width:0;background:#22d3ee;border-radius:2px;transition:width .6s cubic-bezier(.2,.7,.2,1)}
.gs .sttag{position:absolute;left:0;top:0;max-width:min(240px,36%);padding:6px 9px 7px;background:rgba(6,9,13,.78);border:1px solid rgba(255,255,255,.14);border-left:2px solid var(--t,#22d3ee);color:#eef1f5;font-size:12.5px;line-height:1.25;backdrop-filter:blur(6px);-webkit-backdrop-filter:blur(6px);transition:opacity .35s,border-color .35s;will-change:transform}
.gs .sttag i{display:block;font:600 9.5px/1.2 ui-monospace,"SF Mono",Menlo,monospace;letter-spacing:.12em;text-transform:uppercase;color:var(--t,#22d3ee);margin-bottom:2px;font-style:normal}
.gs .sttag i svg{width:12px;height:12px;vertical-align:-2px;margin-right:5px;stroke:currentColor;fill:none;stroke-width:2.2;stroke-linecap:round;stroke-linejoin:round}
.gs .sttag.hot{border-color:var(--t,#22d3ee);box-shadow:0 0 0 1px var(--t,#22d3ee),0 8px 30px rgba(0,0,0,.5)}
.gs .sttag.dim{opacity:.55}
.gs .stdot{position:absolute;left:0;top:0;min-width:22px;height:22px;margin:-11px 0 0 -11px;border-radius:11px;background:rgba(6,9,13,.85);border:1px solid var(--t,#22d3ee);color:var(--t,#22d3ee);display:grid;place-items:center;padding:0;will-change:transform}
.gs .stdot svg{width:13px;height:13px;stroke:currentColor;fill:none;stroke-width:2.2;stroke-linecap:round;stroke-linejoin:round}
.gs .stdot i{width:6px;height:6px;border-radius:3px;background:currentColor}
.gs .stsay{position:absolute;left:0;right:0;bottom:0;padding:44px 18px 30px;background:linear-gradient(transparent,rgba(4,6,9,.86) 45%);color:#fff;opacity:0;transform:translateY(8px);transition:opacity .5s,transform .5s}
.gs .stsay.on{opacity:1;transform:none}
.gs .stsay span svg{width:12px;height:12px;vertical-align:-2px;margin-right:5px;stroke:currentColor;fill:none;stroke-width:2.2}
.gs .stsay span{display:block;font:600 11px/1.2 ui-monospace,"SF Mono",Menlo,monospace;letter-spacing:.12em;text-transform:uppercase;color:var(--t,#22d3ee);margin-bottom:5px}
.gs .stsay b{display:block;font-size:clamp(18px,2.4vw,26px);font-weight:600;line-height:1.15;letter-spacing:-.01em}
.gs .stsay em{display:block;font-style:normal;font-size:14px;color:#f0b45a;margin-top:6px}
.gs .stinfo{position:absolute;left:10px;bottom:8px;width:24px;height:24px;border-radius:12px;border:1px solid rgba(255,255,255,.35);background:rgba(6,9,13,.55);color:#fff;font:600 13px/1 Georgia,serif;font-style:italic;display:grid;place-items:center;padding:0;cursor:pointer;pointer-events:auto}
.gs .stcr{position:absolute;left:40px;right:12px;bottom:8px;font-size:10px;line-height:1.25;color:#fff;background:rgba(6,9,13,.78);padding:5px 8px;border-radius:6px;pointer-events:none;display:none}
.gs .stcr.on{display:block}
.gs .stgoo{position:absolute;right:12px;bottom:8px;font:500 15px/1 "Product Sans",Arial,sans-serif;color:#fff;text-shadow:0 1px 3px rgba(0,0,0,.8);pointer-events:none;letter-spacing:.01em}
.gs .stctl{position:absolute;right:12px;top:40px;display:flex;flex-direction:column;gap:6px;pointer-events:auto}
.gs .stctl .sllang > button{width:auto;border-radius:0;padding:0 8px;font-size:11px}
.gs .stctl > button{width:34px;height:34px;border:1px solid rgba(255,255,255,.25);background:rgba(6,9,13,.7);color:#fff;font:600 17px/1 ui-monospace,monospace;cursor:pointer;display:grid;place-items:center;padding:0}
.gs .stctl > button:hover{border-color:#22d3ee;color:#22d3ee}
.gs .sthint{position:absolute;left:50%;top:42%;width:64px;height:64px;margin:-32px 0 0 -32px;border-radius:32px;background:rgba(6,9,13,.55);display:grid;place-items:center;transition:opacity .6s;pointer-events:none}
.gs .sthint svg{width:40px;height:40px;stroke:#fff;fill:none;stroke-width:1.8;stroke-linecap:round;stroke-linejoin:round;animation:sthand 1.6s ease-in-out infinite}
@keyframes sthand{0%,100%{transform:translateX(-9px)}50%{transform:translateX(9px)}}
.gs .sthint.off{opacity:0}
@media (prefers-reduced-motion:reduce){.gs .sthint svg{animation:none}}
.gs .stempty{position:absolute;left:0;right:0;top:46%;text-align:center;font:600 12px/1.4 ui-monospace,"SF Mono",Menlo,monospace;letter-spacing:.1em;text-transform:uppercase;color:#8d98a5}
@media (max-width:560px){.gs .stsay{padding:30px 14px 26px}.gs .stsay b{font-size:17px}.gs .stsay em{font-size:12.5px}}
@media (max-width:820px){
.bb.staged .gs .stbar{top:12px;left:12px;right:56px}
.bb.staged .gs .stctl{top:62px;right:8px}  /* under the name's bar, which spans the top (15 Dec 2026) */
.bb.staged .gs .stsay{display:none}  /* the answer is on its label in the scene and in the list: the building stays free */
.bb.staged .gs .stcr,.bb.staged .gs .stinfo{bottom:auto;top:calc(var(--slsee,40dvh) - 34px)}
}
@media (prefers-reduced-motion:reduce){.gs .stsay,.gs .sttag{transition:none}}
`;

// D255: the answers in the scene carry a small picture of their question, not a number
const ST_ICON = {where: 'M12 21s-6-5.5-6-11a6 6 0 0 1 12 0c0 5.5-6 11-6 11zM12 12.5a2.5 2.5 0 1 0 0-5 2.5 2.5 0 0 0 0 5z', pick: 'M12 21s-6-5.5-6-11a6 6 0 0 1 12 0c0 5.5-6 11-6 11z',
  age: 'M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18zM12 7v5l3 2', built: 'M14 6l4 4-9 9H5v-4zM13 7l4 4', floors: 'M4 20h16M6 20V5h12v15M6 10h12M6 15h12',
  upper: 'M5 20V12h4V7h6v5h4v8z', flats: 'M4 20V9l8-5 8 5v11M10 20v-6h4v6', past: 'M4 12a8 8 0 1 0 2.5-5.8M4 4v4h4M12 8v4l3 2',
  frame: 'M5 20V4M12 20V4M19 20V4M3 9h18M3 15h18', alarm: 'M12 4l9 16H3zM12 10v4M12 17v.5', others: 'M8 3l3 6-3 4 4 8M16 5l-2 5 3 3',
  level: 'M4 20h16M4 14h16M4 8h16M15 11l3 3-3 3', side: 'M4 20V4h10v16M14 12h7M18 9l3 3-3 3', spot: 'M12 3v4M12 17v4M3 12h4M17 12h4M12 15a3 3 0 1 0 0-6 3 3 0 0 0 0 6z'};
const stIcon = (k) => (ST_ICON[k] ? `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="${ST_ICON[k]}"/></svg>` : '');
const ST_HAND = '<svg viewBox="0 0 48 48" aria-hidden="true"><path d="M20 26V12a3 3 0 0 1 6 0v10l8 2a4 4 0 0 1 3 4.5L35 40H22l-7-8a2.6 2.6 0 0 1 4-3.4z"/><path d="M6 10h8M6 10l3-3M6 10l3 3M42 10h-8M42 10l-3-3M42 10l-3 3"/></svg>';

const stLL = (o, p) => [o[0] + p[0] / (111320 * Math.cos(o[1] * Math.PI / 180)), o[1] + p[1] / 110540];  // [lon, lat] + metres
const stHeight = (b) => (typeof b.height_m === 'number' && isFinite(b.height_m) && b.height_m >= 2 ? b.height_m
  : typeof b.floors === 'number' && b.floors >= 1 ? b.floors * ST_FLOOR_M
  : typeof b.draw_h === 'number' && isFinite(b.draw_h) && b.draw_h >= 2 ? Math.min(b.draw_h, 120) : 6);  // draw_h: the tiles' own guess, drawing only

// the buildings of the map's own tiles (OpenFreeMap, OpenStreetMap data) around a place, in metres east and north of
// it, as our map server gives them; no floors (the tiles' height is a guess, used only to draw). Up to 90 m away.
function stTileBuildings(map, lat, lon, far = 90) {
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
      const c = centre(xy); if (!isFinite(c[0]) || Math.hypot(c[0], c[1]) > far) continue;
      const id = `${f.id ?? ''}:${c[0].toFixed(1)}:${c[1].toFixed(1)}`; if (seen.has(id)) continue; seen.add(id);
      let a = 0; xy.forEach((p, i) => { const q = xy[(i + 1) % xy.length]; a += p[0] * q[1] - q[0] * p[1]; }); if (Math.abs(a) / 2 < 10) continue;
      const inside = within(0, 0, xy), h = f.properties ? Number(f.properties.render_height) : NaN;
      out.push({outline: xy.map((p) => [Math.round(p[0] * 100) / 100, Math.round(p[1] * 100) / 100]), contains: inside, distance_m: inside ? 0 : Math.round(edge(xy) * 10) / 10,
        floors: null, height_m: null, draw_h: isFinite(h) && h > 0 ? h : null, year_built: null, from: 'tiles'});
    }
  }
  return out.sort((x, y) => x.distance_m - y.distance_m).slice(0, far > 90 ? 400 : 40);
}

// the resident's answers as one Three.js group, in metres: x east, y north, z up, from the building's centre (or, while
// the building is chosen, from the place given). Returns the group, the anchors of the labels and what can be tapped.
function stModel(T, S, ctx) {
  const g = new T.Group(), A = {}, pick = [], floors = [], pulse = [];
  let inner = null, spotN = null;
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
  // D239: walls as plaster (a fine grain, not a measure), so the building reads as built; each floor its own group, so
  // the camera can lift the floors above off and look into the room (stage3d cutTo)
  const grain = stGrain(T), plaster = (c, o = .97, x = {}) => std(c, o, Object.assign({map: grain, roughness: .93}, x));
  // Luis, 14 Dec 2026: over Google's 3D tiles (ctx.real) the drawing is a veil over the real building: blue, see-through,
  // its floors as thick lines that show through trees and roofs, scaled to the height the tiles show (drawing only)
  const real = ctx.real || null;
  // Luis, 15 Dec 2026: after the choice Google's 3D is hidden; the drawing (as without Google) takes the height of the
  // real building from it (ctx.fit), so ten floors said in a lower building make the floors lower, not the house taller
  const fit = !real && ctx.fit ? ctx.fit : null;
  const ring = (parent, poly, zs, w, c, o, posts) => {
    const m = new T.MeshBasicMaterial({color: c, transparent: true, opacity: o, depthTest: false, depthWrite: false});
    zs.forEach((z) => poly.forEach((p, j) => { const q = poly[(j + 1) % poly.length], b = bar([p[0], p[1], z], [q[0], q[1], z], w, m); b.renderOrder = 9; parent.add(b); }));
    if (posts && zs.length > 1) poly.forEach((p) => { const b = bar([p[0], p[1], zs[0]], [p[0], p[1], zs[zs.length - 1]], w * .8, m); b.renderOrder = 9; parent.add(b); });
  };
  const FL = {}, flG = (i) => { if (!FL[i]) { FL[i] = new T.Group(); FL[i].userData.fl = i; bld.add(FL[i]); } return FL[i]; };
  let bld = null;
  const hullOf = (poly, z0, h) => poly.flatMap((p) => [V(p[0], p[1], z0), V(p[0], p[1], z0 + h)]);  // the corners, for a tap
  const mark = (parent, k, x, y, z, keep) => { if (keep && A[k]) return; const o = new T.Object3D(); o.position.set(x, y, z); parent.add(o); A[k] = o; };
  const done = () => {
    g.updateMatrixWorld(true);
    Object.keys(A).forEach((k) => { A[k] = A[k].getWorldPosition(new T.Vector3()); });
    // each part of a floor its own material, so a floor can fade alone
    Object.values(FL).forEach((G) => G.traverse((o) => { if (o.material) { o.material = o.material.clone(); o.material.transparent = true; o.material.userData.o = o.material.opacity; } }));
    return {g, A, pick, floors, pulse, FL, inner, spotN, kz: g.scale.z, postC: !!(S.outline && (ST_POSTS[S.frame] || (Array.isArray(S.past) && S.past.includes('openfloor')) || S.base === 'open')), cutL: typeof S.level === 'number' ? S.level : null};
  };

  const greys = (parent) => (ctx.grey || []).forEach((b) => {  // the buildings around, as the map's shapes in grey, faded in with the choice
    const m = std('#b4bac0', 1, {roughness: .95}), me = prism(b.outline, 0, Math.min(b.h, 150), m), l = edges(me, '#eef1f4', .45);
    [m, l.material].forEach((x) => { x.transparent = true; x.userData.o = x.opacity; if (ctx.greyM) ctx.greyM.push(x); });
    me.renderOrder = 1; parent.add(me); parent.add(l);
  });
  if (ctx.mode === 'pick') {  // the buildings around the place given; the one chosen in cyan
    if (real) greys(g);
    (ctx.list || []).forEach((b, i) => {
      if (!Array.isArray(b.outline) || b.outline.length < 3) return;
      const on = i === ctx.chosen, h = (real && real.h(b.outline)) || stHeight(b);
      if (real) {  // Google's buildings are there: ours is only an outline over the real one, the chosen one in blue
        const o = real.grow(b.outline), me = prism(o, 0, h, on ? std(ST.cy, .38, {emissive: ST.cy, emissiveIntensity: .45, depthWrite: false}) : flat('#ffffff', .0));
        me.userData.pick = i; me.userData.hull = hullOf(b.outline, 0, h); me.renderOrder = on ? 3 : 1; pick.push(me); g.add(me);
        if (on) ring(g, o, [0, h], .32, ST.cy, 1, true);
        if (on) { const c = centre(b.outline); mark(g, 'pick', c[0], c[1], h); }
        return;
      }
      // Luis, 14 Dec 2026: the map's own blocks show the buildings (as at the end of the flight); ours draws only the
      // chosen one, a little wider so it lies over the map's block; the others are there to be tapped, unseen
      const c0 = centre(b.outline), R0 = Math.max(1, radius(b.outline)), kk = (R0 + .35) / R0, o = on ? b.outline.map((p) => [c0[0] + (p[0] - c0[0]) * kk, c0[1] + (p[1] - c0[1]) * kk]) : b.outline;
      const me = prism(o, 0, on ? h + .3 : h, on ? std(ST.cy, .72, {emissive: ST.cy, emissiveIntensity: .3}) : flat('#ffffff', 0));
      me.userData.pick = i; me.userData.hull = hullOf(b.outline, 0, h); me.renderOrder = on ? 3 : 1; pick.push(me); g.add(me);
      if (on) { g.add(edges(me, '#e8fbff', .95)); ring(g, o, [0, h + .3], .25, ST.cy, .9, true); }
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
  const greyG = new T.Group(); g.add(greyG); if (real) greys(greyG);  // not stretched with the building (below)
  (real ? [] : S.around || []).forEach((o, i) => {
    if (!Array.isArray(o) || o.length < 3) return;
    const me = prism(o, 0, (fit && fit.h(o)) || (S.aroundH || [])[i] || 6, std(ST.pale, .36)); me.renderOrder = 1; greyG.add(me); greyG.add(edges(me, '#ffffff', .25));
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

  // Luis, 15 Dec 2026: the street side is no longer drawn (no blue band with STREET under the questions); it is kept
  // only in the answers (S.street, from the map, D212, D217), for the camera's views and the expert

  // the building; it leans when the resident said so (drawn larger than it is: a sign, not a measure)
  const lean = said('alarm', 'lean') || said('alarm', 'sinks') || said('state', 'leans') || said('state', 'half');  // 'sinks': D1 or D6 (red_flags.py)
  const piv = new T.Group(); bld = new T.Group(); g.add(piv); piv.add(bld);
  const old = S.age === 'old', self = S.built === 'family' || S.built === 'mason';  // D239: what was said about who and when, drawn
  const face = old ? '#bdb5a8' : S.age === 'fresh' ? '#eef0ee' : '#dcdedb';
  if (lean) {
    piv.position.set(d[0] * R, d[1] * R, 0); bld.position.set(-d[0] * R, -d[1] * R, 0);
    piv.quaternion.setFromAxisAngle(V(-d[1], d[0], 0).normalize(), .06);
  }
  for (let i = -u; i < n; i++) {
    const poly = floorPoly(S, i, out), hole = S.hole ? floorPoly(S, i, S.hole) : null, z0 = zOf(S, i), h = zOf(S, i + 1) - z0;
    const crack = level === i, later = added.includes(i), under = i < 0, col = crack ? ST.red : later ? ST.amb : under ? '#8fa0ad' : ST.con;
    const glow = crack ? {emissive: ST.red, emissiveIntensity: .22} : later ? {emissive: ST.amb, emissiveIntensity: .18} : {};
    const slab = prism(poly, z0, .3, real ? std(ST.cy, .3, {depthWrite: false}) : std(under ? col : '#c9ccc9', under ? .4 : .98, under ? glow : {}), hole); bld.add(slab);
    let hit = slab;
    if (!(open && i === 0)) {
      // the wall: plaster in the age's tone, or brick, stone, mud as said; the crack's floor and a floor added later tinted
      const bare = self && i === n - 1 && !ST_SURF[S.frame], surf = ST_SURF[S.frame] || (bare ? 'brick' : null), tone = surf ? '#ffffff' : face;
      const tint = crack ? (surf ? '#ffc4cb' : '#f1c9cd') : later ? (surf ? '#ffe2b0' : '#f3dcb5') : tone;
      const vol = real ? prism(poly, z0 + .3, h - .3, std(crack ? ST.red : later ? ST.amb : ST.cy, crack || later ? .42 : .26, {emissive: crack ? ST.red : later ? ST.amb : ST.cy, emissiveIntensity: .4, depthWrite: false}), hole)
        : prism(poly, z0 + .3, h - .3, under ? std(col, .16) : surf ? std(tint, .97, Object.assign({map: stTex(T, surf), roughness: surf === 'sheet' ? .55 : .92, metalness: surf === 'sheet' ? .35 : 0}, glow)) : plaster(tint, .97, glow), hole);
      vol.renderOrder = 2; flG(i).add(vol); hit = vol;
      if (real) ring(flG(i), poly, [z0], crack || later ? .3 : .2, crack ? ST.red : later ? ST.amb : ST.cy, .95, false);
      else flG(i).add(edges(vol, crack ? '#ff6b80' : later ? '#ffc66b' : under ? '#a9bccb' : ST.cy, crack || later ? 1 : under ? .75 : .32, under));
    } else bld.add(edges(slab, ST.amb, 1));
    hit.userData.floor = i; hit.userData.hull = hullOf(poly, z0, h); floors.push(hit);
    const f = front(poly);
    if (crack) mark(bld, 'level', f[0], f[1], z0 + h / 2);
    if (later) mark(bld, 'past', f[0], f[1], z0 + h / 2, true);
    if (open && i === 0) mark(bld, 'past', f[0], f[1], z0 + h / 2, true);
  }
  const top = floorPoly(S, n - 1, out), roof = prism(top, zTop, .3, real ? std(ST.cy, .3, {depthWrite: false}) : std('#c9ccc9', .98), S.hole ? floorPoly(S, n - 1, S.hole) : null);
  flG(n).add(roof);
  if (real) ring(flG(n), top, [zOf(S, -u), zTop], .32, ST.cy, 1, true); else flG(n).add(edges(roof, ST.cy, .5));
  if (S.built === 'firm') top.forEach((p, j) => { const q = top[(j + 1) % top.length]; flG(n).add(bar([p[0], p[1], zTop + .55], [q[0], q[1], zTop + .55], .22, std('#e8eae8'))); });  // a parapet, finished
  if (old && !real) out.forEach((p, j) => {  // old: dark streaks where rain runs down from the roof
    if ((S.touch || []).includes(j)) return;
    const q = out[(j + 1) % N], o = outOf(out, j), L = Math.hypot(q[0] - p[0], q[1] - p[1]);
    for (let s = 1.1; s < L - .6; s += 2.3) { const f = s / L, x = p[0] + (q[0] - p[0]) * f + o.n[0] * .03, y = p[1] + (q[1] - p[1]) * f + o.n[1] * .03, len = 1.2 + 1.6 * ((s * 7.3) % 1);
      const st = new T.Mesh(new T.PlaneGeometry(.35, len), std('#4a4740', .32)); st.position.set(x, y, zTop - len / 2); st.up.set(0, 0, 1); st.lookAt(x + o.n[0], y + o.n[1], zTop - len / 2); flG(n - 1).add(st); }
  });
  const ft = front(top), c0 = centre(top), fb = front(out);
  mark(bld, 'pick', c0[0], c0[1], zTop + .3); mark(bld, 'upper', c0[0], c0[1], zTop + .3); mark(bld, 'floors', ft[0], ft[1], zTop);
  mark(bld, 'built', top[0][0], top[0][1], zTop); mark(bld, 'age', fb[0], fb[1], 1);
  if (u) mark(bld, 'under', fb[0], fb[1], zOf(S, -u) / 2);

  // what carries it: posts and beams, or the walls themselves (in the walls' colour above)
  if (postC) {  // Q9: the frame stands a little out of the wall, so it reads from outside: posts at the corners and every 4-5 m, a beam under each floor
    const conc = S.frame === 'concrete' || S.frame === 'infill' || !ST_POSTS[S.frame];
    const pm = conc ? std('#ffffff', 1, {map: stTex(T, 'concrete'), roughness: .85}) : std(postC, 1, {roughness: S.frame === 'steel' ? .45 : .7, metalness: S.frame === 'steel' ? .5 : 0});
    const nv = (poly, j) => { const a = outOf(poly, (j - 1 + poly.length) % poly.length).n, b = outOf(poly, j).n, x = a[0] + b[0], y = a[1] + b[1], L = Math.hypot(x, y) || 1; return [x / L, y / L]; };
    for (let i = -u; i < n; i++) {
      const poly = floorPoly(S, i, out), z0 = zOf(S, i) + .3, z1 = zOf(S, i + 1), pts = [];
      poly.forEach((p, j) => { const q = poly[(j + 1) % poly.length], L = Math.hypot(q[0] - p[0], q[1] - p[1]), k = Math.max(1, Math.round(L / 4.5)), o = outOf(poly, j).n, v = nv(poly, j);
        pts.push([p[0] + v[0] * .16, p[1] + v[1] * .16]);
        for (let s = 1; s < k; s++) pts.push([p[0] + (q[0] - p[0]) * s / k + o[0] * .12, p[1] + (q[1] - p[1]) * s / k + o[1] * .12]);
        const bm = bar([p[0] + o[0] * .1, p[1] + o[1] * .1, z1 - .22], [q[0] + o[0] * .1, q[1] + o[1] * .1, z1 - .22], .38, pm); bm.userData.post = true; flG(i).add(bm); });
      pts.slice(0, 60).forEach((p) => { const c = bar([p[0], p[1], z0 - .3], [p[0], p[1], z1], .42, pm); c.userData.post = true; flG(i).add(c); });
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
        for (let s = 1.7; s < L - 1.2; s += 2.9) slots.push([p[0] + (q[0] - p[0]) * s / L + o.n[0] * .12, p[1] + (q[1] - p[1]) * s / L + o.n[1] * .12, z, Math.atan2(q[1] - p[1], q[0] - p[0]), i]);
      });
    }
    // D239: a window for each home: a frame, a sill, the glass lit warm from inside (one lit window, one home)
    const k = Math.min(S.flats, slots.length, 160), fm = std('#f4f4f2', 1, {roughness: .5}), gm = std('#ffcf7a', 1, {emissive: '#ffb347', emissiveIntensity: .7, roughness: .3}), sm = std('#9d9a94');
    for (let a = 0; a < k; a++) {
      const s = slots[Math.floor(a * slots.length / k)], w = new T.Group();
      const fr = new T.Mesh(new T.BoxGeometry(1.25, .08, 1.4), fm), gl = new T.Mesh(new T.BoxGeometry(1.05, .1, 1.2), gm), mul = new T.Mesh(new T.BoxGeometry(.05, .12, 1.2), fm), sill = new T.Mesh(new T.BoxGeometry(1.45, .22, .08), sm);
      sill.position.set(0, .08, -.74); w.add(fr, gl, mul, sill);
      w.position.set(s[0], s[1], s[2]); w.rotation.z = s[3]; flG(s[4]).add(w); if (!a) mark(bld, 'flats', s[0], s[1], s[2]);
    }
  }

  // the crack's place: the logo's zigzag on the wall, in red, with a ring that beats
  const rm = flat(ST.red);
  if (S.spot && level !== null) {
    const i = level, z0 = zOf(S, i), h = zOf(S, i + 1) - z0, poly = floorPoly(S, i, out), zc = z0 + h * .55;
    if (S.spot.kind !== 'inside') {
      const e = nearEdge(S.spot.x, S.spot.y, poly), p = poly[e.i], q = poly[(e.i + 1) % poly.length], o = outOf(poly, e.i);
      const L = Math.hypot(q[0] - p[0], q[1] - p[1]) || 1, t = [(q[0] - p[0]) / L, (q[1] - p[1]) / L], b = [e.x + o.n[0] * .25, e.y + o.n[1] * .25];
      zig(bld, b, t, o.n, zc, h * .72, rm, .18); spotN = o.n;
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
    zig(flG(i), b, [(q[0] - p[0]) / L, (q[1] - p[1]) / L], o.n, z, 1.5, om, .12); mark(bld, 'others', b[0], b[1], z, true);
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
    // D239: a crushed post on the crack's floor (or the ground floor): the concrete broken out at mid-height and the
    // steel bars bent outwards, where it happened, not a sign beside the building
    const i = level !== null ? level : 0, poly = floorPoly(S, i, out), z0 = zOf(S, i) + .3, z1 = zOf(S, i + 1), zm = (z0 + z1) / 2, c = front(poly);
    const G = flG(i), sm = std('#5b3b2a', 1, {metalness: .35, roughness: .6}), cm = std('#cfd5da'), dark = std('#3a3532');
    G.add(bar([c[0], c[1], z0], [c[0], c[1], zm - .55], .42, cm)); G.add(bar([c[0], c[1], zm + .55], [c[0], c[1], z1], .42, cm));  // the post above and below the break
    G.add(bar([c[0], c[1], zm - .55], [c[0], c[1], zm + .55], .2, dark));  // what is left of its core
    [[1, 1], [1, -1], [-1, 1], [-1, -1]].forEach(([a, b]) => {  // four corner bars, bowed out
      const p = [c[0] + a * .14, c[1] + b * .14], q = [c[0] + a * .34, c[1] + b * .34];
      G.add(bar([p[0], p[1], zm - .6], [q[0], q[1], zm], .035, sm)); G.add(bar([q[0], q[1], zm], [p[0], p[1], zm + .6], .035, sm));
    });
    [zm - .7, zm - .5].forEach((z, k) => { const ch = new T.Mesh(new T.BoxGeometry(.2, .16, .12), cm); ch.position.set(c[0] + .5 - k * .9, c[1] + .4, zOf(S, i) + .4); ch.rotation.set(k, .6, k * .8); G.add(ch); });  // pieces on the floor
    mark(bld, 'alarm', c[0], c[1], zm, true);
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
  if (level !== null) inner = stRoom(T, S, bld, {std, bar, zig, flat, prism, d, postC, spot: S.spot, i: level, z0: zOf(S, level), h: zOf(S, level + 1) - zOf(S, level), poly: floorPoly(S, level, out)});
  if (past.length) mark(bld, 'past', fb[0], fb[1], 1.5, true);
  if (flags.length) mark(bld, 'alarm', ft[0], ft[1], zTop, true);
  if (states.length) mark(bld, 'state', fb[0], fb[1], 2, true);
  if (real) {  // as wide as the real building and a little more (the veil lies outside its walls), as high as the tiles show
    const H = real.h(out), k = H ? Math.max(.45, Math.min(2.4, H / zTop)) : 1, kx = (R + .5) / Math.max(R, 1);
    g.scale.set(kx, kx, k); greyG.scale.set(1 / kx, 1 / kx, 1 / k);
  } else if (fit) {  // as high as the real building in Google's 3D, the floors lower or higher; the buildings around as they are
    const H = fit.h(out), k = H ? Math.max(.3, Math.min(5, H / zTop)) : 1;
    g.scale.set(1, 1, k); greyG.scale.set(1, 1, 1 / k);
  }
  return done();
}

// D239: a fine plaster grain for the walls (a drawing's texture, nothing read from it); made once
let ST_GRAIN = null;
function stGrain(T) {
  if (ST_GRAIN) return ST_GRAIN;
  const c = document.createElement('canvas'); c.width = c.height = 256; const x = c.getContext('2d'), im = x.createImageData(256, 256);
  let r = 7; const rnd = () => ((r = (r * 16807) % 2147483647) / 2147483647);
  for (let i = 0; i < 256 * 256; i++) { const v = 226 + rnd() * 26 - (rnd() < .012 ? 40 : 0); im.data.set([v, v, v - 2, 255], i * 4); }
  x.putImageData(im, 0, 0);
  ST_GRAIN = new T.CanvasTexture(c); ST_GRAIN.wrapS = ST_GRAIN.wrapT = T.RepeatWrapping; ST_GRAIN.repeat.set(.35, .35); ST_GRAIN.colorSpace = T.SRGBColorSpace;
  return ST_GRAIN;
}

// Q9 (what carries it), drawn: the walls' own surface, in metres (an ExtrudeGeometry's side UVs are in metres):
// brick, stone, mud, board-marked concrete, corrugated sheets; concrete for the posts and beams. A drawing's
// texture, nothing read from it; made once each
const ST_TEX = {};
function stTex(T, kind) {
  if (ST_TEX[kind]) return ST_TEX[kind];
  const W = 512, c = document.createElement('canvas'); c.width = c.height = W; const g = c.getContext('2d');
  let s = 11 + kind.length * 7; const rnd = () => ((s = (s * 16807) % 2147483647) / 2147483647);
  const noise = (a) => { const im = g.getImageData(0, 0, W, W); for (let i = 0; i < im.data.length; i += 4) { const v = (rnd() - .5) * a; im.data[i] += v; im.data[i + 1] += v; im.data[i + 2] += v; } g.putImageData(im, 0, 0); };
  let size = 1.2;  // metres the canvas covers
  if (kind === 'brick') {  // 0.24 x 0.075 m bricks, 1 cm mortar, running bond
    size = 1.2; const px = W / size, bh = .085 * px, bw = .25 * px;
    g.fillStyle = '#b9a99a'; g.fillRect(0, 0, W, W);
    for (let r = 0, y = 0; y < W; r++, y += bh) for (let x = -(r % 2) * bw / 2; x < W; x += bw) {
      const t = rnd(); g.fillStyle = `rgb(${150 + t * 45 | 0},${74 + t * 30 | 0},${52 + t * 18 | 0})`;
      g.fillRect(x + 1.5, y + 1.5, bw - 3, bh - 3);
    }
    noise(26);
  } else if (kind === 'stone') {  // rubble stone in mortar
    size = 2.4; g.fillStyle = '#8f8676'; g.fillRect(0, 0, W, W);
    for (let i = 0; i < 260; i++) { const x = rnd() * W, y = rnd() * W, rx = 14 + rnd() * 26, ry = 9 + rnd() * 16, t = rnd();
      g.fillStyle = `rgb(${150 + t * 50 | 0},${142 + t * 46 | 0},${124 + t * 40 | 0})`; g.beginPath(); g.ellipse(x, y, rx, ry, rnd() * .6 - .3, 0, 7); g.fill();
      g.strokeStyle = 'rgba(60,54,44,.5)'; g.lineWidth = 1.5; g.stroke(); }
    noise(30);
  } else if (kind === 'mud') {  // earth render with straw
    size = 2; g.fillStyle = '#a57b54'; g.fillRect(0, 0, W, W);
    for (let i = 0; i < 900; i++) { g.strokeStyle = `rgba(${200 + rnd() * 40 | 0},${170 + rnd() * 30 | 0},${100 | 0},.35)`; g.lineWidth = 1; const x = rnd() * W, y = rnd() * W, a = rnd() * 6.3; g.beginPath(); g.moveTo(x, y); g.lineTo(x + Math.cos(a) * 9, y + Math.sin(a) * 9); g.stroke(); }
    noise(34);
  } else if (kind === 'board') {  // concrete cast in boards: lines every 15 cm, tie holes
    size = 2.4; g.drawImage(concreteCanvas(W, W, {base: [178, 180, 178], seed: 5}), 0, 0); const px = W / size;
    g.strokeStyle = 'rgba(90,92,92,.35)'; g.lineWidth = 2; for (let y = 0; y < W; y += .15 * px) { g.beginPath(); g.moveTo(0, y); g.lineTo(W, y); g.stroke(); }
    g.fillStyle = 'rgba(70,72,72,.6)'; for (let y = .3 * px; y < W; y += .6 * px) for (let x = .3 * px; x < W; x += .6 * px) { g.beginPath(); g.arc(x, y, 3, 0, 7); g.fill(); }
  } else if (kind === 'sheet') {  // corrugated metal sheets, some rust
    size = 1.6; const px = W / size, p = .076 * px;
    for (let x = 0; x < W; x++) { const v = Math.cos(x / p * 2 * Math.PI); const l = 150 + v * 42; g.fillStyle = `rgb(${l - 6 | 0},${l | 0},${l + 6 | 0})`; g.fillRect(x, 0, 1, W); }
    for (let i = 0; i < 26; i++) { const x = rnd() * W, y = rnd() * W, r = 10 + rnd() * 40, gr = g.createRadialGradient(x, y, 0, x, y, r); gr.addColorStop(0, 'rgba(140,72,34,.55)'); gr.addColorStop(1, 'rgba(140,72,34,0)'); g.fillStyle = gr; g.fillRect(x - r, y - r, 2 * r, 2 * r); }
    g.fillStyle = 'rgba(40,40,40,.5)'; g.fillRect(0, W * .5, W, 2);  // a sheet's overlap
  } else {  // 'concrete': posts and beams
    size = 1.5; g.drawImage(concreteCanvas(W, W, {base: [188, 189, 186], seed: 9}), 0, 0);
  }
  const t = new T.CanvasTexture(c); t.wrapS = t.wrapT = T.RepeatWrapping; t.repeat.set(1 / size, 1 / size); t.colorSpace = T.SRGBColorSpace; t.anisotropy = 4;
  return (ST_TEX[kind] = t);
}
const ST_SURF = {infill: 'brick', brick: 'brick', stone: 'stone', mud: 'mud', shear: 'board', wood: 'sheet'};  // FRAMES -> the walls' surface

// D239: the room of the crack's floor, seen when the camera goes in (the floors above lifted off): the far walls in
// plaster with a window and a door, a tiled floor, and the crack where the resident said, on the wall facing the
// camera. No furniture: nothing is known about this home.
function stRoom(T, S, bld, k) {
  const G = new T.Group(); G.visible = false; G.userData.inner = true; bld.add(G);
  const {std, bar, d, poly, z0, h} = k, zf = z0 + .31, c = centre(poly), r = [-d[1], d[0]];
  const at = (u, v, z) => [c[0] + d[0] * u + r[0] * v, c[1] + d[1] * u + r[1] * v, z];  // u: towards the street, v: across
  const box = (sx, sy, sz, u, v, z, m, rot = 0) => { const me = new T.Mesh(new T.BoxGeometry(sx, sy, sz), m); const p = at(u, v, z); me.position.set(p[0], p[1], p[2]); me.rotation.z = Math.atan2(r[1], r[0]) + rot; G.add(me); return me; };
  const reach = (dir) => Math.max(1.5, ...poly.map((p) => (p[0] - c[0]) * dir[0] + (p[1] - c[1]) * dir[1]));
  const back = Math.min(reach([-d[0], -d[1]]) - .45, 7), side = Math.min(reach(r) - .45, 6), front = Math.min(reach(d) - .6, 5);
  // the floor: tiles
  const tc = document.createElement('canvas'); tc.width = tc.height = 128; const tx = tc.getContext('2d');
  tx.fillStyle = '#d9cfc0'; tx.fillRect(0, 0, 128, 128); tx.strokeStyle = '#b6ab9b'; tx.lineWidth = 2; tx.strokeRect(1, 1, 126, 126);
  const tt = new T.CanvasTexture(tc); tt.wrapS = tt.wrapT = T.RepeatWrapping; tt.repeat.set(1.6, 1.6); tt.colorSpace = T.SRGBColorSpace;
  const fl = new T.Mesh(new T.ShapeGeometry(new T.Shape(poly.map((p) => new T.Vector2(p[0], p[1])))), new T.MeshStandardMaterial({map: tt, roughness: .7}));
  fl.position.z = zf + .005; G.add(fl);
  // the inner faces of the walls away from the street (the near one stays open, for the camera)
  const wallM = std('#efeae1', 1, {roughness: .95}), wallH = h - .35;
  poly.forEach((p, j) => {
    const q = poly[(j + 1) % poly.length], o = outOf(poly, j), dot = o.n[0] * d[0] + o.n[1] * d[1]; if (dot > .3) return;
    const L = Math.hypot(q[0] - p[0], q[1] - p[1]); if (L < .8) return;
    const me = new T.Mesh(new T.BoxGeometry(L, .12, wallH), wallM);
    me.position.set((p[0] + q[0]) / 2 - o.n[0] * .3, (p[1] + q[1]) / 2 - o.n[1] * .3, zf + wallH / 2); me.rotation.z = Math.atan2(q[1] - p[1], q[0] - p[0]); G.add(me);
    if (dot < -.5 && L > 3) {  // a window in the far wall, daylight in it
      const w = new T.Mesh(new T.BoxGeometry(1.3, .16, 1.2), std('#cfe6f5', 1, {emissive: '#9fd0f0', emissiveIntensity: .55}));
      w.position.set(me.position.x + (q[0] - p[0]) / L * Math.min(2.2, L / 4), me.position.y + (q[1] - p[1]) / L * Math.min(2.2, L / 4), zf + 1.55); w.rotation.z = me.rotation.z; G.add(w);
    } else if (Math.abs(dot) <= .5 && L > 2.5) {  // a door in a side wall
      const dr = new T.Mesh(new T.BoxGeometry(.9, .16, 2.05), std('#7a5236', 1, {roughness: .6}));
      dr.position.set(me.position.x, me.position.y, zf + 1.03); dr.rotation.z = me.rotation.z; G.add(dr);
    }
  });
  // D239: no furniture (nothing is known about the home): the room's walls, floor and, where the building has them, a post;
  // a soft light inside so the room reads
  if (k.postC && back + front > 7) box(.35, .35, wallH, 0, -side * .55, zf + wallH / 2, std(k.postC));
  const light = new T.PointLight(0xfff0dc, 14, Math.max(10, back * 3), 1.6), lp = at(0, 0, zf + wallH - .4); light.position.set(lp[0], lp[1], lp[2]); G.add(light);
  // the crack: on the far wall, where the resident said it is inside (a drawing of where, not of the crack itself)
  if ((S.spot && S.spot.kind === 'inside') || S.side === 'inside' || S.side === 'both') {
    const p = at(-back - .2, S.spot && S.spot.kind === 'inside' ? Math.max(-side + .6, Math.min(side - .6, (S.spot.x - c[0]) * r[0] + (S.spot.y - c[1]) * r[1])) : -.9, 0);
    k.zig(G, [p[0], p[1]], r, d, zf + wallH * .55, wallH * .62, k.flat(ST.red), .06);
  }
  return G;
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

// D239: each question its own view, flown to smoothly as the questions scroll: [turn from the street front (degrees),
// pitch from straight down (degrees), what is framed, 'xray' or 'in' (the room)]. From the large picture to the small one.
const SHOTS = {ground: [38, 46, 'site'], age: [-30, 72, 'whole'], built: [44, 64, 'whole'], floors: [-6, 75, 'whole'], upper: [84, 66, 'whole'],
  flats: [-18, 71, 'face'], past: [150, 54, 'site'], frame: [26, 60, 'whole', 'xray'], alarm: [205, 60, 'whole'], others: [272, 64, 'whole'],
  level: [-14, 71, 'level'], side: [6, 64, 'level'], spot: [0, 66, 'spot'], end: [30, 56, 'whole']};

// el: the builder's card. The stage is the globe's box once it lands (adopt), else a box of its own; it shows the
// building from S and ctx = {mode, list, chosen, origin [lon, lat], place [x, y], aerial}
function stage3d(el) {
  const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
  let T = null; try { T = loadThree(); } catch (e) { console.warn('three:', e); }
  let box = null, view = null, map = null, solo = null, scene = null, model = null, key = '', S0 = null, ctx0 = {}, mvp = null, tags = [], hot = null, still = 0, onTap = () => {}, focusK = null, want = null, askedMap = false, held = false;
  const st = document.createElement('style'); st.textContent = ST_CSS; el.prepend(st);
  // ---- Luis, 14 Dec 2026: Google's photorealistic 3D tiles (Map Tiles API, 3DTilesRendererJS) on the map, in place of
  // the aerial photo and the grey blocks. Shown only: nothing is read from them (D179, rules 5, 6, 8). Google's logo
  // and its data credits stay on the picture, as its terms ask. Without a key, a T without the renderer, or no tiles
  // at the place, the aerial photo and the blocks stay.
  let gk = null, tiles = null, lodCam = null, tilesAt = '', ground = null, shown3d = false, measT = 0, gz = 0, framedTop = 0, paused = false, reveal = null, fadeT = 0;  // gz: the street's height under the ellipsoid frame, kept when the tiles move
  const heights = new Map();  // an outline -> the height of its roof in the tiles (m above the street), drawing only
  const tileErr = new WeakMap();  // a tile's scene -> its geometric error (m)
  const fine = (o) => { for (let x = o; x; x = x.parent) { const g = tileErr.get(x); if (g !== undefined) return g <= 40; } return false; };
  const ENU = (lat, lon, h) => {  // the earth-centred frame (WGS84) -> east, north, up in metres around (lat, lon, h)
    const f = lat * Math.PI / 180, l = lon * Math.PI / 180, a = 6378137, e2 = 6.69437999014e-3, N = a / Math.sqrt(1 - e2 * Math.sin(f) ** 2);
    const P = [(N + h) * Math.cos(f) * Math.cos(l), (N + h) * Math.cos(f) * Math.sin(l), (N * (1 - e2) + h) * Math.sin(f)];
    const E = [-Math.sin(l), Math.cos(l), 0], Nn = [-Math.sin(f) * Math.cos(l), -Math.sin(f) * Math.sin(l), Math.cos(f)], U = [Math.cos(f) * Math.cos(l), Math.cos(f) * Math.sin(l), Math.sin(f)];
    const d = (v) => -(v[0] * P[0] + v[1] * P[1] + v[2] * P[2]);
    return new T.Matrix4().set(E[0], E[1], E[2], d(E), Nn[0], Nn[1], Nn[2], d(Nn), U[0], U[1], U[2], d(U), 0, 0, 0, 1);
  };
  function tilesStart() {
    if (paused || !gk || !T || !T.TilesRenderer || !scene || !map || !ctx0.origin) return;
    const at = ctx0.origin.map((v) => v.toFixed(5)).join(',');
    if (tiles && at === tilesAt) return;
    if (tiles) {  // the same tiles, anchored at the new place (the building's centre after the choice): no reload
      tilesAt = at; ground = null; heights.clear();  // the street's height kept: no frame at the ellipsoid's height (a jump)
      tiles.group.matrix.copy(ENU(ctx0.origin[1], ctx0.origin[0], 0)).premultiply(new T.Matrix4().makeTranslation(0, 0, -gz)); tiles.group.matrixWorldNeedsUpdate = true; settle(); return;
    }
    tilesAt = at; ground = null;
    try {
      tiles = new T.TilesRenderer();
      tiles.registerPlugin(new T.GoogleCloudAuthPlugin({apiToken: gk, autoRefreshToken: true}));
      tiles.registerPlugin(new T.GLTFExtensionsPlugin({dracoLoader: new T.DRACOLoader().setDecoderPath('https://www.gstatic.com/draco/versioned/decoders/1.5.7/').setWorkerLimit(GL_PHONE ? 1 : 4)}));
      tiles.errorTarget = 10;
      // Luis, 15 Dec 2026: on a phone less of Google's 3D is kept (0.25 GB, not 0.4): the page stays inside the phone's memory
      if (GL_PHONE && tiles.lruCache && 'maxBytesSize' in tiles.lruCache) { tiles.lruCache.maxBytesSize = .15 * 2 ** 30; tiles.lruCache.minBytesSize = .1 * 2 ** 30; }
    } catch (e) { console.warn('3d tiles:', e); slDiag('tiles', {start: String(e).slice(0, 160)}); tiles = null; return; }
    tiles.group.matrixAutoUpdate = false; tiles.group.matrix.copy(ENU(ctx0.origin[1], ctx0.origin[0], 0)); tiles.group.renderOrder = -2; tiles.group.visible = false;  // shown once it stands on our ground (settle)
    lodCam = lodCam || new T.PerspectiveCamera(); tiles.setCamera(lodCam);
    let soon = 0;  // Luis, 15 Dec 2026: while the camera still comes down the loads never end: the ground is tried as pieces come
    // Luis, 15 Dec 2026: on a phone each tile's picture is let go once it is in the graphics memory (it was kept twice)
    const letGo = (t) => { if (t && t.image && typeof t.image.close === 'function' && !t.onUpdate) t.onUpdate = () => { try { t.image.close(); } catch (e) {} }; };
    tiles.addEventListener('load-model', (e) => { if (e && e.scene) { e.scene.traverse((o) => { if (o.material) [].concat(o.material).forEach((m) => { cutMat(m); if (GL_PHONE) letGo(m.map); }); }); tileErr.set(e.scene, e.tile ? e.tile.geometricError : 1e9); } if (map) map.triggerRepaint();
      if (!shown3d && !soon) soon = setTimeout(() => { soon = 0; settle(); }, 250); });
    tiles.addEventListener('tiles-load-end', () => { settle(); measure(); if (map) map.triggerRepaint(); if (reveal && ground) setTimeout(() => reveal && reveal(), 400); });  // back from the photos: shown once it stands
    tiles.addEventListener('load-error', (e) => { console.warn('3d tiles:', e && e.error && e.error.message); slDiag('tiles', {error: String(e && e.error && e.error.message).slice(0, 160)}); });
    scene.add(tiles.group);
  }
  // Luis, 14 Dec 2026: of Google's 3D only the chosen building stays: each tile's shader drops what lies outside its
  // footprint (a little wider, for the eaves), seen from above; the buildings around are the map's shapes in grey
  // Luis, 14 Dec 2026 (the video): no jump; Google's 3D dissolves in as the map's blocks fade out (slShow), the
  // buildings' shapes stay unseen for the tap, and only after a tap the others dissolve into grey shapes (slFade)
  const CUT = {slP: {value: Array.from({length: 64}, () => new T.Vector2())}, slN: {value: 0}, slShow: {value: 0}, slFade: {value: 0}};
  function cutMat(m) {
    if (!m || m.userData.slCut) return; m.userData.slCut = true;
    m.onBeforeCompile = (sh) => {
      sh.uniforms.slP = CUT.slP; sh.uniforms.slN = CUT.slN; sh.uniforms.slShow = CUT.slShow; sh.uniforms.slFade = CUT.slFade;
      sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec2 vSlW;')
        .replace('#include <project_vertex>', '#include <project_vertex>\nvSlW = (modelMatrix * vec4(transformed, 1.0)).xy;');
      sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec2 vSlW;\nuniform vec2 slP[64];\nuniform int slN;\nuniform float slShow;\nuniform float slFade;')
        .replace('#include <clipping_planes_fragment>', `#include <clipping_planes_fragment>
        bool slIn = true;
        if (slN > 0) { bool inS = false; for (int i = 0; i < 64; i++) { if (i >= slN) break; int j = i == 0 ? slN - 1 : i - 1; vec2 a = slP[i], b = slP[j];
          if ((a.y > vSlW.y) != (b.y > vSlW.y) && vSlW.x < (b.x - a.x) * (vSlW.y - a.y) / (b.y - a.y) + a.x) inS = !inS; } slIn = inS; }
        float slD = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(.06711056, .00583715))));
        if (slD > slShow) discard;
        if (!slIn && slD < slFade) discard;`)
        .replace('#include <opaque_fragment>', '#include <opaque_fragment>\ngl_FragColor.rgb = mix(gl_FragColor.rgb, vec3(.86, .89, .92), slIn ? .35 * slFade : .6 * slFade);');  // the chosen building a little faded, so the drawing reads over it; the others greyer as they go
    };
    m.customProgramCacheKey = () => 'slcut'; m.needsUpdate = true;
  }
  // a uniform eased to a value (smoothstep); the grey shapes follow slFade
  let greyMats = [];
  const greyO = () => { const v = CUT.slFade.value; greyMats.forEach((m) => { m.opacity = m.userData.o * v; m.depthWrite = v > .95; m.visible = v > .01; }); };
  function tween(u, to, ms, then) {
    const from = u.value, t0 = performance.now(), id = (u.id = (u.id || 0) + 1);
    const step = () => {
      if (u.id !== id) return;
      const t = calm || ms <= 0 ? 1 : Math.min(1, (performance.now() - t0) / ms), e = t * t * (3 - 2 * t);
      u.value = from + (to - from) * e; if (u === CUT.slFade) greyO(); if (map) map.triggerRepaint();
      if (t < 1) requestAnimationFrame(step); else if (then) then();
    };
    step();
  }
  // the footprint to keep, in metres from the origin; none (no building chosen yet): all of Google's 3D shows. A new
  // footprint at another place: the buildings come back, then the others go again; the same place in a new frame (the
  // building's centre after "Yes"): at once
  let cutAt = null;
  function cutTo3d(poly) {
    const P = poly && poly.length > 2 ? real.grow(poly, 1.2).slice(0, 64) : [], o = ctx0.origin || [0, 0];
    const c = P.length ? centre(P) : null, at = c ? [o[0] + c[0] / (111320 * Math.cos(o[1] * Math.PI / 180)), o[1] + c[1] / 110540] : null;
    const set = () => { P.forEach((p, i) => CUT.slP.value[i].set(p[0], p[1])); CUT.slN.value = P.length; cutAt = at; };
    const same = at && cutAt && Math.hypot((at[0] - cutAt[0]) * 111320 * Math.cos(at[1] * Math.PI / 180), (at[1] - cutAt[1]) * 110540) < 2.5;
    if (same || (!at && !cutAt)) { set(); return; }
    if (CUT.slShow.value < .05) { set(); CUT.slFade.value = at ? 1 : 0; greyO(); return; }  // Google's 3D not seen yet: as it will be, no flicker
    if (cutAt && CUT.slFade.value > .01) tween(CUT.slFade, 0, 450, () => { set(); if (at) tween(CUT.slFade, 1, 900); });
    else { set(); if (at) tween(CUT.slFade, 1, 900); }
  }
  // the map's own shapes around, in grey, without the chosen building's (its pieces in the tiles)
  function greyOf(poly) {
    const o = ctx0.origin; if (!map || !o) return [];
    const c0 = poly ? centre(poly) : null;
    return stTileBuildings(map, o[1], o[0], 250).filter((b) => { if (!poly) return true; const c = centre(b.outline); return !within(c[0], c[1], poly) && !within(c0[0], c0[1], b.outline); })
      .map((b) => ({outline: b.outline, h: b.draw_h || 6}));
  }
  // Luis, 15 Dec 2026: in the choice nothing of Google's 3D is cut away (the chosen one only in blue); after "Yes" it is hidden
  const chosenPoly = () => (ctx0.mode === 'pick' ? null : S0 && S0.outline && S0.outline.length > 2 ? S0.outline : null);
  // the ground: the tiles' heights are above the ellipsoid; the lowest third of a ring of rays around the building is the
  // street, moved to our 0 (the floors stand on it). Again after each load, until it is sure.
  // Luis, 15 Dec 2026: only from fine tiles. The first tiles of the flight down are coarse: flat faces cut through the
  // Earth, kilometres under the street. A ground read from them lifted Google's 3D by 27 km (Barcelona), out of the
  // camera's view; nothing was drawn or refined again, and the page kept the flat aerial photo. A hit counts only on a
  // tile whose error is at most 40 m, and a street lies between -600 m and 6 km above the ellipsoid.
  function settle() {
    if (!tiles || (ground && ground.sure)) return;
    tiles.group.updateMatrixWorld(true);
    const rc = new T.Raycaster(), hits = [], R = Math.max(18, (S0 && S0.outline ? radius(S0.outline) : 10) * 1.8);
    for (let k = 0; k < 16; k++) {  // from 9 km up, so a city in the mountains is under the rays too
      const a = k * Math.PI / 8; rc.set(new T.Vector3(R * Math.cos(a), R * Math.sin(a), 9000), new T.Vector3(0, 0, -1));
      const h = rc.intersectObject(tiles.group, true)[0]; if (h && fine(h.object)) hits.push(h.point.z);
    }
    if (hits.length < 5) return;
    hits.sort((x, y) => x - y); const z = hits[Math.floor(hits.length / 6)];
    if (gz + z < -600 || gz + z > 6000) return;
    tiles.group.matrix.premultiply(new T.Matrix4().makeTranslation(0, 0, -z)); tiles.group.matrixWorldNeedsUpdate = true;
    gz += z; ground = {sure: hits.length >= 10 && Math.abs(z) < .5};
    tiles.group.visible = true;
    if (!shown3d) { shown3d = true; slDiag('tiles', {shown: true}); tween(CUT.slShow, 1, 1400); dressTiles(); go(true); }  // no camera move: the resident may be zooming
    measure();
  }
  // the roof over an outline: rays straight down at its middle and around it, the median hit above our ground
  function roofOf(poly) {
    if (!tiles || !ground) return null;  // hidden after the choice, still measured
    const c = centre(poly), rc = new T.Raycaster(), hits = [], pts = [c];
    poly.forEach((p) => [.35, .7].forEach((f) => pts.push([c[0] + (p[0] - c[0]) * f, c[1] + (p[1] - c[1]) * f])));
    pts.slice(0, 25).forEach((p) => { rc.set(new T.Vector3(p[0], p[1], 3000), new T.Vector3(0, 0, -1)); const h = rc.intersectObject(tiles.group, true)[0]; if (h) hits.push(h.point.z); });
    if (hits.length < 3) return null;
    hits.sort((x, y) => x - y); const z = hits[Math.floor(hits.length / 2)];
    return z >= 2.5 && z <= 300 ? z : null;
  }
  const hKey = (poly) => poly.map((p) => p[0].toFixed(1) + ',' + p[1].toFixed(1)).join(';');
  const kept = new Map();  // the heights read in the choice, carried to the building's own frame after "Yes"
  const real = {h: (poly) => heights.get(hKey(poly)) || kept.get(hKey(poly)) || null,
    grow: (poly, m = .5) => { const c = centre(poly), R = Math.max(1, radius(poly)), k = (R + m) / R; return poly.map((p) => [c[0] + (p[0] - c[0]) * k, c[1] + (p[1] - c[1]) * k]); }};
  // after each load: the heights again; the drawing again when one changed by more than a metre (not more than every 1.2 s)
  function measure() {
    if (!shown3d || !S0) return;
    clearTimeout(measT);
    measT = setTimeout(() => {
      const polys = ctx0.mode === 'pick' ? (ctx0.list || []).map((b) => b.outline).filter((o) => Array.isArray(o) && o.length > 2) : S0.outline && S0.outline.length > 2 ? [S0.outline] : [];
      let moved = false;
      polys.forEach((o) => { const k = hKey(o), z = roofOf(o), was = heights.get(k); if (z && (!was || Math.abs(z - was) > 1)) { heights.set(k, z); moved = true; } });
      // the roofs of the nearest buildings around, so the camera can look past them (inSight); the drawing stays
      let near = false;
      if (ctx0.mode !== 'pick') (S0.around || []).filter((o) => Array.isArray(o) && o.length > 2).map((o) => [o, Math.hypot(...centre(o))]).filter((x) => x[1] < 120)
        .sort((a, b) => a[1] - b[1]).slice(0, 12).forEach(([o]) => { const k = hKey(o), z = roofOf(o), was = heights.get(k); if (z && (!was || Math.abs(z - was) > 1)) { heights.set(k, z); near = true; } });
      if (near && !moved) go(true);
      if (near && !moved && focusK && !inside && lastF && performance.now() - still > 4000) {
        const f = frameOf(focusK); if (f && (Math.abs(f.bear - lastF.bear) > 1 || Math.abs(f.pitch - lastF.pitch) > 1)) focus(focusK, false);
      }
      if (moved) {
        go(true);
        const f = ctx0.mode !== 'pick' && focusK && !inside ? frameOf(focusK) : null;  // the roof came in: framed again, unless the resident is moving the scene
        if (f && Math.abs(f.top - framedTop) > Math.max(2, framedTop * .15) && performance.now() - still > 4000) focus(focusK, false);
      }
    }, 1200);
  }
  // the aerial photo and the map's blocks: shown while the building is chosen, hidden under Google's 3D after
  function paintMap() {
    if (!map || !shown3d) return;
    if (map.getLayer('st-sat')) map.setLayoutProperty('st-sat', 'visibility', 'visible');  // the ground around the cut
    if (map.getLayer('gs-bld')) { map.setLayoutProperty('gs-bld', 'visibility', 'visible'); map.setPaintProperty('gs-bld', 'fill-extrusion-opacity-transition', {duration: calm ? 0 : 1400, delay: 0}); map.setPaintProperty('gs-bld', 'fill-extrusion-opacity', 0); }  // unseen, still loaded, so its shapes can be read and tapped
  }
  function dressTiles() {  // the tiles are there: the aerial photo and the map's grey blocks give way, Google's credits show
    paintMap();
    if (view && !view.querySelector('.stgoo')) view.insertAdjacentHTML('beforeend', '<div class="stgoo">Google</div>');
    credits();
  }
  function credits() {
    if (!tiles || !view) return;
    const a = []; try { tiles.getAttributions(a); } catch (e) {}
    const words = a.filter((x) => x && x.type === 'string').map((x) => x.value).join(' · ');
    const cr = view.querySelector('.stcr'); if (cr) cr.textContent = '3D: Google' + (words ? ' · ' + words : '') + ' · Buildings © OpenStreetMap contributors, Overture Maps Foundation (ODbL) · A drawing, not to scale';
  }
  // the map's camera as a camera the tiles can choose their detail for: its place and turn from the inverse picture
  function lodFrom(m4) {
    const inv = m4.clone().invert(), pt = (x, y, z, w) => { const v = new T.Vector4(x, y, z, w).applyMatrix4(inv); return new T.Vector3(v.x / v.w, v.y / v.w, v.z / v.w); };
    const C = pt(0, 0, 1, 0), mid = pt(0, 0, 0, 1), up = pt(0, .5, 0, 1).sub(mid).normalize();
    lodCam.position.copy(C); lodCam.up.copy(up); lodCam.lookAt(mid); lodCam.updateMatrixWorld(true);
    lodCam.projectionMatrix.multiplyMatrices(m4, lodCam.matrixWorld); lodCam.projectionMatrixInverse.copy(lodCam.projectionMatrix).invert();
    // Luis, 15 Dec 2026: on a phone the detail follows its sharp screen (twice its points): counted in points alone, a
    // phone 393 points wide got far less detail than a laptop, and Google's 3D looked flat
    const c = box || (map && map.getContainer()), k = GL_PHONE ? GL_RATIO : 1;
    tiles.setResolution(lodCam, Math.max(1, (c ? c.clientWidth : innerWidth) * k), Math.max(1, (c ? c.clientHeight : innerHeight) * k));  // on the flight down: the globe's map
  }

  function ui() {  // the overlay: step, labels, the line that says what changed, credits, zoom
    view = document.createElement('div'); view.className = 'stv';
    view.innerHTML = `<svg class="stl" aria-hidden="true"></svg><div class="stbar" role="progressbar" aria-label="Progress"><i></i></div><div class="stctl"><button type="button" data-z="1" aria-label="Closer">+</button><button type="button" data-z="-1" aria-label="Further">−</button><button type="button" data-z="0" aria-label="Back to the building">◎</button></div><div class="sthint" aria-label="Drag sideways to turn">${ST_HAND}</div><div class="stsay" role="status"></div><button type="button" class="stinfo" aria-label="Sources">i</button><span class="stcr">${ST_CREDIT}</span>`;
    box.appendChild(view);
    view.querySelector('.stctl').prepend(langButton());  // D232: the language can be changed here too
    // D255: the hand shows once in a visit, then never again
    let shown = false; try { shown = sessionStorage.getItem('sl-hint-1') === '1'; sessionStorage.setItem('sl-hint-1', '1'); } catch (e) {}
    if (shown) view.querySelector('.sthint').classList.add('off'); else setTimeout(() => { if (view) view.querySelector('.sthint').classList.add('off'); }, 4000);
    const info = view.querySelector('.stinfo'); info.onclick = (e) => { e.stopPropagation(); view.querySelector('.stcr').classList.toggle('on'); };
    view.querySelectorAll('.stctl > button').forEach((b) => { b.onclick = () => { still = performance.now(); zoom(+b.dataset.z); }; });
    let drag = null;
    const hint = () => view.querySelector('.sthint').classList.add('off');
    box.addEventListener('pointerdown', (e) => { if (e.target.closest('.stctl,.stinfo')) return; drag = {x: e.clientX, y: e.clientY, far: 0, id: e.pointerId}; still = performance.now(); });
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
        if (!ctx0.origin || paused) return;
        const raw = Array.isArray(a) || ArrayBuffer.isView(a) ? a : (a.defaultProjectionData && a.defaultProjectionData.mainMatrix) || a.modelViewProjectionMatrix;
        const o = ctx0.origin, mc = maplibregl.MercatorCoordinate.fromLngLat(o, 0), s = mc.meterInMercatorCoordinateUnits();
        mvp = new T.Matrix4().fromArray(raw).multiply(new T.Matrix4().makeTranslation(mc.x, mc.y, mc.z).scale(new T.Vector3(s, -s, s)));
        this.cam.projectionMatrix.copy(mvp); this.cam.projectionMatrixInverse.copy(mvp).invert();
        const near = map && map.getZoom() >= 12.5;  // Luis, 15 Dec 2026: the tiles load and show only close in, during the flight down
        if (tiles) { tiles.group.visible = near && !!ground && !ours(); if (near) { try { lodFrom(mvp); tiles.update(); if (shown3d) credits(); } catch (e) { console.warn('3d tiles:', e); } } }
        this.r.resetState(); this.r.render(scene, this.cam); frame();
      }};
  }
  // Luis, 15 Dec 2026: on the flight down, before the landing: the aerial photo, our layer and Google's 3D start on the
  // globe's map, so the real buildings dissolve in while the camera still comes down (no switch after it)
  function prime(m, lat, lon) {
    if (!T || !m || map) return;
    map = m; scene = scene || sceneOf(); if (!ctx0.origin) ctx0 = Object.assign({}, ctx0, {origin: [lon, lat]});
    const go_ = () => {
      const under = m.getStyle().layers.find((l) => l.type === 'symbol');
      if (!m.getSource('st-sat')) {
        m.addSource('st-sat', {type: 'raster', tiles: [ST_SAT], tileSize: 256, maxzoom: 19, attribution: 'Esri, Maxar, Earthstar Geographics'});
        m.addLayer({id: 'st-sat', type: 'raster', source: 'st-sat', paint: {'raster-opacity': ['interpolate', ['linear'], ['zoom'], 13, 0, 15.5, 1], 'raster-saturation': -.2, 'raster-fade-duration': 400}}, under && under.id);
      }
      if (m.getLayer('gs-bld')) { m.setPaintProperty('gs-bld', 'fill-extrusion-color', '#d9dee2'); m.setPaintProperty('gs-bld', 'fill-extrusion-opacity', blocksO()); }
      if (!m.getLayer('sl-3d')) m.addLayer(mapLayer());
      tilesStart();
    };
    if (m.isStyleLoaded()) go_(); else m.once('idle', go_);
  }
  function dress(m) {  // the globe's map, landed: the aerial photo close in, its grey blocks give way to ours
    if (GL_PHONE) try { if (m.getLayer('gs-earth')) m.removeLayer('gs-earth'); if (m.getSource('gs-earth')) m.removeSource('gs-earth'); } catch (e) {}  // the Earth from space, no longer seen: its tiles freed on a phone
    const under = m.getStyle().layers.find((l) => l.type === 'symbol');
    if (!m.getSource('st-sat')) {
      m.addSource('st-sat', {type: 'raster', tiles: [ST_SAT], tileSize: 256, maxzoom: 19, attribution: 'Esri, Maxar, Earthstar Geographics'});
      m.addLayer({id: 'st-sat', type: 'raster', source: 'st-sat', paint: {'raster-opacity': ['interpolate', ['linear'], ['zoom'], 13, 0, 15.5, 1], 'raster-saturation': -.2}}, under && under.id);
    }
    if (m.getLayer('gs-bld')) {  // the map's own 3D blocks stay, light, until ours are drawn (go): no empty moment after the flight
      m.setPaintProperty('gs-bld', 'fill-extrusion-color', '#d9dee2'); m.setPaintProperty('gs-bld', 'fill-extrusion-opacity-transition', {duration: 900, delay: 0});
      m.setPaintProperty('gs-bld', 'fill-extrusion-opacity', blocksO());
    }
    if (!m.getLayer('sl-3d')) m.addLayer(mapLayer());
    tilesStart();
    m.setMaxZoom(23); m.setMaxPitch(80);  // D239: close enough to look into one room m.dragPan.disable(); m.scrollZoom.disable(); m.doubleClickZoom.disable(); m.keyboard.disable(); m.touchPitch.disable(); m.dragRotate.disable();
    m.on('movestart', (e) => { if (e.originalEvent) still = performance.now(); });
    spin();
  }
  function ownMap(o) {  // no globe (a reload, or the globe skipped): a map of our own at the place
    glLoad().then(() => {
      if (map || !box) return;
      const link = document.createElement('link'); link.rel = 'stylesheet'; link.href = GL_LIB + '.css'; box.prepend(link);
      const div = document.createElement('div'); div.className = 'gsmap'; box.insertBefore(div, view);
      const m = new maplibregl.Map({container: div, center: o, zoom: 17.6, pitch: 58, bearing: -24, maxPitch: 75, attributionControl: false, pixelRatio: GL_RATIO, ...(GL_PHONE ? {maxTileCacheSize: 32, maxTileCacheZoomLevels: 3} : {}),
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
      if (!calm && !inside && performance.now() - still > 5000) to.yaw += focusK === 'end' ? .0024 : .0011;
      cam.position.set(o.t.x + o.dist * Math.cos(o.pitch) * Math.sin(o.yaw), o.t.y - o.dist * Math.cos(o.pitch) * Math.cos(o.yaw), o.t.z + o.dist * Math.sin(o.pitch));
      cam.lookAt(o.t); cam.updateMatrixWorld();
      const cv = cover(), w = box.clientWidth, h = Math.max(1, box.clientHeight);
      if (cv > 0) { cam.aspect = w / (h + cv); cam.setViewOffset(w, h + cv, 0, cv, w, h); }
      else if (cam.view && cam.view.enabled) { cam.aspect = w / h; cam.clearViewOffset(); }
      mvp = new T.Matrix4().multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse);
      r.render(scene, cam); frame();
    };
    size(); requestAnimationFrame(loop);
    return {size, floor, to, o, stop() { dead = true; r.dispose(); cv.remove(); if (ground) scene.remove(ground); },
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
  const cover = () => (PH.matches && el.classList.contains('staged') ? Math.max(0, H() - (parseFloat(el.style.getPropertyValue('--slsee')) || innerHeight * .40) + 8) : 0);  // the question's part (lower in the choice of the building)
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
    // Luis, 15 Dec 2026: in the choice, over Google's 3D, the tap is read on Google's buildings themselves: the point hit
    // on them, and the map's outline that holds it. (The unseen blocks at the map's heights stood in front of the
    // building tapped, and another one turned blue.)
    if (ctx0.mode === 'pick' && shown3d && tiles && tiles.group.visible) {
      const inv = mvp.clone().invert(), nx = x / W() * 2 - 1, ny = 1 - y / H() * 2;
      const a = new T.Vector4(nx, ny, -1, 1).applyMatrix4(inv), b = new T.Vector4(nx, ny, 1, 1).applyMatrix4(inv);
      const A_ = new T.Vector3(a.x / a.w, a.y / a.w, a.z / a.w), B_ = new T.Vector3(b.x / b.w, b.y / b.w, b.z / b.w);
      const rc = new T.Raycaster(A_, B_.sub(A_).normalize()), hit = rc.intersectObject(tiles.group, true)[0];
      if (hit) {
        const L = ctx0.list || [], px = hit.point.x, py = hit.point.y;
        let i = L.findIndex((bb) => Array.isArray(bb.outline) && bb.outline.length > 2 && within(px, py, bb.outline));
        if (i < 0) i = L.findIndex((bb) => Array.isArray(bb.outline) && bb.outline.length > 2 && within(px, py, real.grow(bb.outline, 1.5)));
        if (i >= 0) { onTap({pick: i}); return; }
        if (hit.point.z > 2) { onTap({at: [px, py]}); return; }  // on a roof the map has no outline for here: its shape at that place
      }
    }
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
    // Luis, 14 Dec 2026: in the choice, a tap on no drawn building gives its place on the ground (metres from the
    // origin): the page takes the map's shape there, so every building on the map can be chosen
    if (!best && ctx0.mode === 'pick') {
      const inv = mvp.clone().invert(), nx = x / W() * 2 - 1, ny = 1 - y / H() * 2;
      const a = new T.Vector4(nx, ny, -1, 1).applyMatrix4(inv), b = new T.Vector4(nx, ny, 1, 1).applyMatrix4(inv);
      const A_ = new T.Vector3(a.x / a.w, a.y / a.w, a.z / a.w), B_ = new T.Vector3(b.x / b.w, b.y / b.w, b.z / b.w);
      const g0 = new T.Ray(A_, B_.sub(A_).normalize()).intersectPlane(new T.Plane(new T.Vector3(0, 0, 1), 0), new T.Vector3());
      if (g0) { onTap({at: [g0.x, g0.y]}); return; }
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
    const step = () => { if (!map) return; if (!paused && !map.isMoving() && !inside && performance.now() - still > 5000 && !document.hidden && el.isConnected) map.setBearing(map.getBearing() + (focusK === 'end' ? .09 : .04)); requestAnimationFrame(step); };
    requestAnimationFrame(step);
  }
  // where the camera goes for each question: the whole building, the ground around, the crack's floor, the choice
  function frameOf(k) {
    if (!model) return null;
    const S = S0;
    if (ctx0.mode === 'pick') {
      const L = ctx0.list || [], b = L[ctx0.chosen] || null, pts = (b ? [b.outline] : L.map((x) => x.outline)).flat().filter(Boolean);
      const c = b ? centre(b.outline) : [0, 0], span = pts.length ? Math.max(70, ...pts.map((p) => Math.hypot(p[0] - c[0], p[1] - c[1]) * 2.6)) : 70;  // the neighbours stay in view, to tap another
      return {c: [c[0], c[1], b ? ((shown3d && real.h(b.outline)) || stHeight(b)) / 2 : 0], span, pitch: 52};
    }
    if (!S || !S.outline) return {c: [0, 0, 0], span: 60, pitch: 55};
    // Luis, 15 Dec 2026: the whole building, bottom to top: the roof Google's tiles show counts, not only the floors
    // answered (before the floors question the drawing has one floor, the real house may have six)
    const R = radius(S.outline), n = Math.max(1, S.floors || 1), kz = model.kz || 1, zK = (S_, i) => zOf(S_, i) * kz, zB = zK(S, -(S.under || 0));
    const zT = Math.max(zK(S, n), (shown3d && real.h(S.outline)) || 0);
    const lv = typeof S.level === 'number' ? S.level : null, d = streetDir(S), deg = 180 / Math.PI;
    let [yaw, pitch, what, cut] = SHOTS[k] || [0, 58, 'whole'];
    // D239: from the crack's floor on, the camera stays close to that floor; it goes into the room only when the crack
    // is inside (on both sides of the wall, or outside, it stays outside, near the floor, so the tapped spot shows)
    if ((k === 'side' || k === 'spot') && (S.side === 'inside' || (S.spot && S.spot.kind === 'inside'))) cut = 'in';
    if (k === 'spot' && !(S.spot && model.A.spot)) what = 'level';
    if (cut === 'xray' && !model.postC) cut = null;  // Q9: walls that carry it are shown as they are, not made glass
    if (lv === null && (cut === 'in' || what === 'level' || what === 'spot')) { cut = null; what = 'whole'; }
    let bear = Math.atan2(-d[0], -d[1]) * deg + yaw, c, span;  // seen from the street, turned by the shot's yaw
    if (cut === 'in') {  // the whole room from above its open top, a little towards the far wall with the crack: high enough not to look into the floor
      const poly = floorPoly(S, lv, S.outline), r0 = centre(poly), rr = Math.max(3, ...poly.map((p) => Math.hypot(p[0] - r0[0], p[1] - r0[1])));
      const zf = zK(S, lv), hh = zK(S, lv + 1) - zf;
      c = [r0[0] - d[0] * rr * .18, r0[1] - d[1] * rr * .18, zf + hh * .35]; span = Math.max(9, Math.min(rr * 2.3, 26)); pitch = 44; yaw = 0;
      bear = Math.atan2(-d[0], -d[1]) * deg;
    }
    else if (what === 'site') { c = [0, 0, zT / 3]; span = Math.max(R * 4.2, zT * 1.4, 40); }
    else if (what === 'level') { c = [0, 0, (zK(S, lv) + zK(S, lv + 1)) / 2]; span = Math.max(1.45 * R, 12); }
    else if (what === 'spot') { const a = model.A.spot; c = [a.x, a.y, a.z]; span = Math.max(R * 1.1, 11); if (model.spotN) bear = Math.atan2(-model.spotN[0], -model.spotN[1]) * deg + yaw; }
    else if (what === 'face') { c = [0, 0, zT / 2]; span = Math.max(2 * R, zT * 1.15, 18); }
    else c = [0, 0, (zT + Math.min(0, zB)) / 2], span = Math.max(2.5 * R, (zT - Math.min(0, zB)) * 1.35, 22);
    if (cut !== 'in') ({bear, pitch} = inSight({c, span, pitch, bear}, S, zT, what));
    return {c, span, pitch, bear, top: zT, cut: cut ? {mode: cut, L: lv} : null};
  }
  // Luis, 15 Dec 2026: the building in focus stays in sight between the questions: the camera is not put behind a
  // building next to it. The rays from the camera to the point looked at and to the building's corners (low, middle,
  // roof) are tried against the buildings around (the map's outlines; their roofs in Google's 3D once measured, else the
  // map's height). From the shot's own turn and pitch, the nearest view from which the point looked at and most of the
  // building show: turned a little, else seen more from above. Drawing only: nothing is read from it (rules 5, 6).
  function camD(span) {  // the camera's distance to the point looked at, as focus() will set it (m)
    const cv = cover();
    if (map) { const px = Math.max(120, Math.min(W(), H() - cv - (cv ? 64 : 0))); return 1.5 * H() * span / px; }
    const vis = Math.max(120, Math.min(W(), H() - cv)); return (H() + cv) / 2 / Math.tan(18 * Math.PI / 180) * span / (.62 * vis);
  }
  function hidden(P, Q, b) {  // does the prism b (outline o, height h from the street) stand between P and Q?
    const o = b.o, ts = [0, 1], dx = Q[0] - P[0], dy = Q[1] - P[1];
    if (Math.max(P[0], Q[0]) < b.x0 || Math.min(P[0], Q[0]) > b.x1 || Math.max(P[1], Q[1]) < b.y0 || Math.min(P[1], Q[1]) > b.y1) return false;
    if (Math.min(P[2], Q[2]) >= b.h) return false;
    for (let i = 0; i < o.length; i++) {
      const a = o[i], c = o[(i + 1) % o.length], ex = c[0] - a[0], ey = c[1] - a[1], den = dx * ey - dy * ex;
      if (Math.abs(den) < 1e-9) continue;
      const t = ((a[0] - P[0]) * ey - (a[1] - P[1]) * ex) / den, u = ((a[0] - P[0]) * dy - (a[1] - P[1]) * dx) / den;
      if (t > 0 && t < 1 && u >= 0 && u <= 1) ts.push(t);
    }
    ts.sort((x, y) => x - y);
    for (let i = 0; i + 1 < ts.length; i++) {
      const t0 = ts[i], t1 = ts[i + 1]; if (t1 - t0 < 1e-6) continue;
      const tm = (t0 + t1) / 2; if (!within(P[0] + dx * tm, P[1] + dy * tm, o)) continue;
      if (Math.min(P[2] + (Q[2] - P[2]) * t0, P[2] + (Q[2] - P[2]) * t1) < b.h) return true;
    }
    return false;
  }
  function inSight(f, S, zT, what) {
    const own = S.outline || [], R = radius(own), D = camD(f.span), reach = D + R + 5;
    const nb = (S.around || []).map((o, i) => ({o, h: real.h(o) || (S.aroundH || [])[i] || 6})).filter((b) => Array.isArray(b.o) && b.o.length > 2)
      .map((b) => Object.assign(b, {x0: Math.min(...b.o.map((p) => p[0])), x1: Math.max(...b.o.map((p) => p[0])), y0: Math.min(...b.o.map((p) => p[1])), y1: Math.max(...b.o.map((p) => p[1]))}))
      .filter((b) => Math.hypot(Math.max(b.x0, Math.min(0, b.x1)), Math.max(b.y0, Math.min(0, b.y1))) < reach);
    if (!nb.length || !own.length) return f;
    // the points that should show: on the whole building its corners at three heights; on a floor or the spot, around it
    const step = Math.max(1, Math.ceil(own.length / 8)), cs = own.filter((_, i) => i % step === 0).map((p) => [p[0] * .97, p[1] * .97]);
    const zs = what === 'whole' || what === 'face' || what === 'site' ? [Math.min(2, zT * .25), zT * .55, zT * .97] : [f.c[2]];
    const pts = [].concat(...zs.map((z) => cs.map((p) => [p[0], p[1], z])));
    const seen = (bear, pitch) => {
      const b = bear * Math.PI / 180, p = pitch * Math.PI / 180, C = [f.c[0] - D * Math.sin(b) * Math.sin(p), f.c[1] - D * Math.cos(b) * Math.sin(p), f.c[2] + D * Math.cos(p)];
      if (nb.some((n) => hidden(C, f.c, n))) return -1;  // the point looked at itself behind a neighbour: never
      return pts.filter((q) => !nb.some((n) => hidden(C, q, n))).length / pts.length;
    };
    const first = seen(f.bear, f.pitch); if (first >= .8) return f;
    const turns = what === 'spot' || what === 'level' ? [0, 15, -15, 30, -30, 45, -45] : [0, 20, -20, 40, -40, 60, -60, 90, -90, 120, -120, 150, -150, 180];
    let best = {bear: f.bear, pitch: f.pitch, v: first, cost: 0};
    for (const dp of [0, 8, 16, 24, 32]) {
      const pitch = Math.max(28, f.pitch - dp);
      for (const dy of turns) {
        const v = seen(f.bear + dy, pitch), cost = Math.abs(dy) / 20 + dp / 8 * 1.4;
        if (v >= .8 && (best.v < .8 || cost < best.cost)) best = {bear: f.bear + dy, pitch, v, cost};
        else if (best.v < .8 && v > best.v + .05) best = {bear: f.bear + dy, pitch, v, cost};
      }
    }
    return best;
  }
  // D239: the floors above the room lifted off ('in'), or the walls made glass so what carries it shows ('xray'); faded
  let cutId = 0, cutKey = '', cutModel = null, inside = false, lastF = null;
  function cutTo(c, jump) {
    if (!model || !model.FL) return;
    const key = c ? c.mode + ':' + c.L : '', same = key === cutKey && model !== cutModel; cutKey = key; cutModel = model; inside = !!(c && c.mode === 'in');
    const tgt = [];
    Object.keys(model.FL).forEach((j_) => { const j = +j_; model.FL[j_].traverse((o) => {
      if (!o.material || !o.material.userData) return; const b = o.material.userData.o ?? 1;
      const f = !c ? 1 : c.mode === 'in' ? (j > c.L ? 0 : j === c.L && !o.userData.post ? .06 : 1) : o.userData.post ? 1 : .16;
      tgt.push([o, o.material.opacity, b * f]);
    }); });
    const G = model.inner, D = jump || same || calm ? 0 : 950, t0 = performance.now(), id = ++cutId;
    const step = () => {
      if (id !== cutId) return;
      const t = D ? Math.min(1, (performance.now() - t0) / D) : 1, e = t * t * (3 - 2 * t);
      tgt.forEach(([o, a, b]) => { const v = a + (b - a) * e; o.material.opacity = v; o.material.depthWrite = v >= .7; o.visible = v > .01; });
      if (G) G.visible = inside ? t > .4 : G.visible && t < .5;
      if (map) map.triggerRepaint(); if (t < 1) requestAnimationFrame(step);
    };
    step();
  }
  function focus(k, now) {
    focusK = k; const f = frameOf(k); if (!f) return; framedTop = f.top || 0; lastF = f;
    const dur = calm || now === 'jump' ? 0 : 2100;
    cutTo(f.cut, dur === 0);
    if (map && ctx0.origin) {
      const cv = cover(), tp = cv ? 64 : 0, lat = ctx0.origin[1], px = Math.min(W(), H() - cv - tp), z0 = Math.max(14, Math.min(22.8, Math.log2(78271.5 * Math.cos(lat * Math.PI / 180) * px / f.span)));
      const z = ctx0.mode === 'pick' && now !== 'jump' ? Math.max(z0, Math.min(22.8, map.getZoom())) : z0;  // a tap in the choice: never further out than the resident zoomed
      const ppm = Math.pow(2, z) / (78271.5 * Math.cos(lat * Math.PI / 180)), lifts = typeof map.setCenterClampedToGround === 'function';
      // the camera looks at the point's own height (MapLibre 5: a centre above the ground), else the old shift on the screen
      if (lifts) map.setCenterClampedToGround(false);
      const oy = lifts ? 0 : Math.min((H() - cv - tp) * .3, f.c[2] * Math.sin(f.pitch * Math.PI / 180) * ppm);
      map.easeTo(Object.assign({center: stLL(ctx0.origin, f.c), zoom: z, pitch: f.pitch, offset: [0, oy]}, lifts ? {elevation: f.c[2]} : {}, { padding: {top: tp, bottom: cv, left: 0, right: 0}, duration: dur, essential: true,
        easing: (t) => (t < .5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2)}, typeof f.bear === 'number' ? {bearing: f.bear} : {}));
    } else if (solo) {
      // the span over about .62 of the free part of the picture (room for the labels beside it); the covered part of a
      // phone's screen counts in the camera's full picture (setViewOffset), not in the free part
      const to = solo.to, cv = cover(), vis = Math.max(120, Math.min(W(), H() - cv));
      to.t.set(f.c[0], f.c[1], f.c[2]); to.dist = (H() + cv) / 2 / Math.tan(18 * Math.PI / 180) * f.span / (.62 * vis);
      to.pitch = (90 - f.pitch) * Math.PI / 180;
      if (typeof f.bear === 'number') { const y = -f.bear * Math.PI / 180, o = solo.o; to.yaw = o.yaw + Math.atan2(Math.sin(y - o.yaw), Math.cos(y - o.yaw)); }
    }
  }
  // the roofs read in the choice, to the outlines after "Yes" (moved to the building's centre and simplified): by centre
  function carry(was, o, polys) {
    const lat = o[1] * Math.PI / 180, dx = (o[0] - was.origin[0]) * 111320 * Math.cos(lat), dy = (o[1] - was.origin[1]) * 110540;
    const known = (was.list || []).filter((b) => Array.isArray(b.outline) && b.outline.length > 2 && real.h(b.outline)).map((b) => { const c = centre(b.outline); return [c[0] - dx, c[1] - dy, real.h(b.outline)]; });
    polys.filter((p) => Array.isArray(p) && p.length > 2).forEach((p) => {
      const c = centre(p); let best = null, d0 = 3;
      known.forEach((k) => { const d = Math.hypot(k[0] - c[0], k[1] - c[1]); if (d < d0) { d0 = d; best = k; } });
      if (best) kept.set(hKey(p), best[2]);
    });
  }
  const ours = () => !!(S0 && ctx0.mode !== 'pick' && S0.outline && S0.outline.length > 2);  // in the choice the map's blocks stay (Luis, 14 Dec 2026)
  // Luis, 15 Dec 2026: no grey blocks before Google's 3D (no switch from the one to the other); they show only when
  // Google's 3D does not come (no key, no tiles at the place) a few seconds after the landing
  let late = false;
  const blocksO = () => (ours() || shown3d || (gk && T && T.TilesRenderer && !late) ? 0 : .88);
  let pickSig = null;
  function go(keep) {  // the model again, once there is a host; keep: the camera stays (the tiles or a height came in)
    if (!scene || !S0) return;
    if (map && map.getLayer('gs-bld')) map.setPaintProperty('gs-bld', 'fill-extrusion-opacity', blocksO());
    if (model) { scene.remove(model.g); model.g.traverse((o) => { if (o.geometry) o.geometry.dispose(); [].concat(o.material || []).forEach((m) => { if (m.map) m.map.dispose(); m.dispose(); }); }); }  // Luis, 15 Dec 2026: the labels' pictures too, at each redraw
    const cp = chosenPoly(); if (shown3d) cutTo3d(cp);
    // Luis, 15 Dec 2026: the tapped building at once as high as Google's 3D shows it (no OpenStreetMap height first and a
    // jump a few seconds later, when the next measure came): its roof read now, at the tap
    if (shown3d && ctx0.mode === 'pick' && ctx0.list && ctx0.list[ctx0.chosen]) {
      const o = ctx0.list[ctx0.chosen].outline;
      if (Array.isArray(o) && o.length > 2 && !heights.get(hKey(o))) { const z = roofOf(o); if (z) heights.set(hKey(o), z); }
    }
    const gm = [];  // the grey shapes appear with the choice (slFade), none before it
    model = stModel(T, S0, ours() ? Object.assign({}, ctx0, {fit: real}) : shown3d ? Object.assign({}, ctx0, {real, grey: cp ? greyOf(cp) : [], greyM: gm}) : ctx0); scene.add(model.g);
    greyMats = gm; greyO();
    paintMap();
    tilesStart();
    if (solo) solo.floor();
    if (map) map.triggerRepaint();
    // the camera goes again to what the question is about: a new choice, a new floor, the model grown
    const k = want || focusK, first = !!want; want = null; if (!k) return;
    const sig = ctx0.mode === 'pick' ? 'pick:' + ctx0.chosen + ':' + (ctx0.origin || []).join(',') : null;
    if (first) { pickSig = sig; focus(k, sig && map ? false : 'jump'); return; }  // landed from the globe: eased, not set at once
    if (keep) return;
    if (sig) { if (sig === pickSig) return; pickSig = sig; }  // in the choice only a tap (or a new place) moves the camera
    focus(k, false);
  }

  const last = {};  // what was said while there was no box yet (the globe), shown when it comes
  const api = {
    get held() { return held; },
    // Luis, 15 Dec 2026: while the camera is open the scene rests: nothing is drawn, Google's 3D is let go (its memory
    // goes to the photos; the phone lagged), and it loads again after the photos
    // Luis, 15 Dec 2026: smooth both ways: it fades out, and Google's 3D is let go only once it is unseen; back, the
    // tiles load unseen and the scene fades in once they stand (or after 8 s), never piece by piece
    pause(on) {
      if (paused === !!on) return; paused = !!on; clearTimeout(fadeT); reveal = null;
      if (!box) return;
      box.style.transition = 'opacity ' + (on ? .6 : 1.1) + 's ease';
      if (on) {
        box.style.opacity = '0';
        fadeT = setTimeout(() => { box.style.visibility = 'hidden'; if (tiles) { try { scene.remove(tiles.group); tiles.dispose(); } catch (e) {} tiles = null; tilesAt = ''; ground = null; } }, calm ? 0 : 650);
        return;
      }
      box.style.opacity = '0'; box.style.visibility = '';
      tilesStart(); if (map) map.triggerRepaint();
      const show = () => { reveal = null; clearTimeout(fadeT); if (!paused && box) requestAnimationFrame(() => { box.style.opacity = '1'; }); };
      if (!tiles) { show(); return; }
      reveal = show; fadeT = setTimeout(show, 8000);
    },
    hold(v) { held = v; if (!v && last.S) api.update(last.S, last.ctx); },
    adopt(gs, m) {  // the globe landed: its box and its map become the stage
      held = false; if (!T) { gs.remove(); m.remove(); return; }
      setTimeout(() => { late = true; if (map && map.getLayer('gs-bld')) map.setPaintProperty('gs-bld', 'fill-extrusion-opacity', blocksO()); }, 3500);
      box = gs; box.classList.add('st3'); ui(); map = m; scene = scene || sceneOf();
      if (shown3d) dressTiles();  // Google's 3D came in on the flight down: its name and credits on the stage now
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
      if (ctx0.mode === 'pick' && ctx.mode !== 'pick' && ctx0.origin && o && S.outline) carry(ctx0, o, [S.outline].concat(S.around || []));
      S0 = S; ctx0 = Object.assign({}, ctx, {origin: o});
      if (!map && !solo) solo = soloHost();  // at once; the map replaces it when it has loaded
      if (o && !map && !askedMap) { askedMap = true; ownMap(o); }
      if (k !== key) { key = k; go(); measure(); }
      if (fresh) replay();
    },
    focus(k) { if (!model) { want = k; focusK = k; return; } if (k !== focusK) focus(k); },
    step(n, of) { last.step = [n, of]; if (!view) return; const b = view.querySelector('.stbar'); b.querySelector('i').style.width = (n && of ? Math.min(100, 100 * n / (of + 1)) : 100) + '%'; b.setAttribute('aria-valuenow', n || of); b.setAttribute('aria-valuemax', of); },
    // the labels: [{k, n, title, value, tone, anchor}], the hot one (just answered or pointed at) on top
    labels(list, h) {
      last.labels = [list, h]; hot = h; if (!view) return;
      view.querySelectorAll('.sttag,.stdot').forEach((x) => x.remove());
      tags = list.map((t) => {
        const node = document.createElement('div'); node.className = 'sttag' + (t.k === h ? ' hot' : ''); node.style.setProperty('--t', t.tone);
        node.innerHTML = `<i>${stIcon(t.k)}${t.title}</i>${t.value}`; view.appendChild(node);
        const dot = document.createElement('div'); dot.className = 'stdot'; dot.style.setProperty('--t', t.tone); dot.innerHTML = stIcon(t.k) || '<i></i>'; view.appendChild(dot);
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
      s.innerHTML = `<span>${stIcon(t.k)}${t.title}</span><b>${t.value}</b>${t.diff ? `<em>${t.diff}</em>` : ''}`;
      s.classList.remove('on'); void s.offsetWidth; s.classList.add('on');
      clearTimeout(s._t); s._t = setTimeout(() => s.classList.remove('on'), 7000);
    },
    onTap(f) { onTap = f; },
    prime(m, lat, lon) { prime(m, lat, lon); },
    gkey(k) { if (typeof k === 'string' && /^[\w-]{20,60}$/.test(k) && k !== gk) { gk = k; tilesStart(); } },
    tilesNow(lat, lon, far) { return map ? stTileBuildings(map, lat, lon, far || 90) : []; },
    tiles(lat, lon, cb) {
      const m = map; if (!m) { cb([]); return; }
      let over = false; const end = (L) => { if (!over) { over = true; cb(L); } };
      const look = () => { if (over) return; const L = stTileBuildings(m, lat, lon); if (L.length) end(L); else m.once('idle', look); };
      look(); setTimeout(() => end(stTileBuildings(m, lat, lon)), 6000);
    },
  };
  el.__st = () => ({g3: shown3d ? +CUT.slShow.value.toFixed(2) : -1, focusK, cutKey, inside, model, map: !!map, solo: !!solo, cam: map ? {zoom: +map.getZoom().toFixed(2), pitch: Math.round(map.getPitch()), max: map.getMaxZoom()} : null});  // for checks in a test browser only
  function replay() { if (last.step) api.step(...last.step); if (last.labels) api.labels(...last.labels); }
  return api;
}
