// The answers' pictures in 3D (Three.js, vendor/, D211): each answer is a small scene of a real-looking place, built
// from a few parts (a concrete frame with plastered, brick or block walls, windows, slabs, people at 1.7 m, cars, soil,
// water), lit by a soft day sky with shadows, rendered once and kept as an image. They show the situation the words
// name; they are drawings, not photos, and nothing is read from them (rules 6, 8). Without WebGL the line drawings of
// builder_art.js stay. One renderer for all of them, so the phone keeps its few WebGL contexts.
const P3_W = 480, P3_H = 360;
let P3K = null;  // the kit, made at the first picture; false when there is no WebGL
const P3_CACHE = {};

// the picture of one answer as an <img>, or null (no scene for it, or no WebGL)
function p3img(set, key) {
  const make = (P3_SCENES[set] || {})[key]; if (!make) return null;
  const id = set + ':' + key;
  if (!(id in P3_CACHE)) {
    if (P3K === null) P3K = p3kit();
    let url = null; try { url = P3K ? (Array.isArray(make) ? P3K.shoot2(...make) : P3K.shoot(make)) : null; } catch (e) { console.warn('picture', id, e); }
    P3_CACHE[id] = url;
  }
  return P3_CACHE[id] ? `<img class="p3" src="${P3_CACHE[id]}" alt="" draggable="false">` : null;
}

function p3kit() {
  let T, R;
  try {
    T = loadThree();
    const cv = document.createElement('canvas'); cv.width = P3_W; cv.height = P3_H;
    R = new T.WebGLRenderer({canvas: cv, antialias: true, preserveDrawingBuffer: true});
  } catch (e) { return false; }
  R.setPixelRatio(GL_PHONE ? 1.5 : 2); R.setSize(P3_W, P3_H, false);  // sharp on a phone's screen (a phone shows them about 170 points wide)
  R.outputColorSpace = T.SRGBColorSpace; R.toneMapping = T.ACESFilmicToneMapping; R.toneMappingExposure = 1.02;
  R.shadowMap.enabled = true; R.shadowMap.type = T.PCFSoftShadowMap;
  const V = (x, y, z) => new T.Vector3(x, y, z);

  // ---- surfaces: canvases made once, in metres (the boxes' UVs are in metres, see geo) ----
  const CAN = {}, CANV = {};
  const can = (k, f) => CAN[k] || (CAN[k] = f());
  const noisy = (w, h, base, o = {}) => concreteCanvas(w, h, Object.assign({base, pores: 0, stains: 0}, o));
  function bricks(w, h, brick, mortar, bw, bh, jitter, seed) {  // courses in running bond, each brick a little different
    const c = document.createElement('canvas'); c.width = w; c.height = h; const g = c.getContext('2d'); let s = seed;
    const rnd = () => { s = (s * 16807) % 2147483647; return s / 2147483647; };
    g.fillStyle = mortar; g.fillRect(0, 0, w, h);
    for (let r = 0, y = 0; y < h; r++, y += bh) for (let x = (r % 2) * -bw / 2; x < w; x += bw) {
      const d = (rnd() - .5) * jitter; g.fillStyle = `rgb(${brick.map((v) => Math.round(Math.max(0, Math.min(255, v + d))))})`; g.fillRect(x + 2, y + 2, bw - 4, bh - 4);
      g.fillStyle = `rgba(0,0,0,${rnd() * .12})`; g.fillRect(x + 2, y + bh - 5, bw - 4, 3);
    }
    const n = noisy(w, h, [128, 128, 128], {seed: seed + 3}); g.globalCompositeOperation = 'overlay'; g.globalAlpha = .45; g.drawImage(n, 0, 0); g.globalCompositeOperation = 'source-over'; g.globalAlpha = 1;
    return c;
  }
  function tiles(w, h, a, b) { const c = document.createElement('canvas'); c.width = w; c.height = h; const g = c.getContext('2d'); for (let i = 0; i < 4; i++) for (let j = 0; j < 4; j++) { g.fillStyle = (i + j) % 2 ? a : b; g.fillRect(i * w / 4, j * h / 4, w / 4, h / 4); } g.strokeStyle = 'rgba(80,70,60,.35)'; g.lineWidth = 2; for (let i = 0; i <= 4; i++) { g.beginPath(); g.moveTo(i * w / 4, 0); g.lineTo(i * w / 4, h); g.moveTo(0, i * h / 4); g.lineTo(w, i * h / 4); g.stroke(); } return c; }
  // name -> [canvas, metres the canvas covers (u, v)]
  const SURF = {
    concrete: () => [can('con', () => concreteCanvas(256, 256, {seed: 21, stains: 4, pores: 600})), 2.4, 2.4],
    plaster: () => [can('pla', () => noisy(256, 256, [222, 214, 198], {seed: 4, stains: 3})), 3, 3],
    plasterOld: () => [can('plo', () => concreteCanvas(256, 256, {seed: 8, base: [196, 186, 166], stains: 26, foot: .2, pores: 60})), 3, 3],
    plasterRuin: () => [can('plr', () => { const c = concreteCanvas(256, 256, {seed: 12, base: [176, 164, 142], stains: 40, foot: .3, pores: 80}); const g = c.getContext('2d'); let s = 5; const rnd = () => { s = (s * 16807) % 2147483647; return s / 2147483647; };
      for (let i = 0; i < 9; i++) { g.fillStyle = `rgba(${rnd() < .5 ? '150,80,60' : '120,112,100'},.55)`; g.beginPath(); const x = rnd() * 256, y = rnd() * 256, r = 8 + rnd() * 26; for (let a = 0; a < 7; a++) g.lineTo(x + Math.cos(a) * r * (.6 + rnd() * .5), y + Math.sin(a) * r * (.6 + rnd() * .5)); g.fill(); } return c; }), 3, 3],
    brick: () => [can('bri', () => bricks(256, 256, [168, 86, 58], 'rgb(178,166,148)', 64, 32, 34, 7)), 1.2, 1.2],
    block: () => [can('blo', () => bricks(256, 256, [150, 150, 144], 'rgb(120,118,112)', 128, 64, 18, 9)), 1.6, 1.6],
    soil: () => [can('soi', () => concreteCanvas(256, 256, {seed: 31, base: [122, 96, 70], stains: 0, pores: 900})), 3, 3],
    grass: () => [can('gra', () => concreteCanvas(256, 256, {seed: 33, base: [104, 122, 78], stains: 0, pores: 300})), 4, 4],
    mud: () => [can('mud', () => concreteCanvas(256, 256, {seed: 35, base: [92, 76, 58], stains: 0, pores: 500})), 3, 3],
    paving: () => [can('pav', () => { const c = concreteCanvas(256, 256, {seed: 37, base: [168, 166, 160], stains: 0, pores: 200}); const g = c.getContext('2d'); g.strokeStyle = 'rgba(70,70,66,.35)'; g.lineWidth = 2; for (let i = 0; i <= 256; i += 64) { g.beginPath(); g.moveTo(i, 0); g.lineTo(i, 256); g.moveTo(0, i); g.lineTo(256, i); g.stroke(); } return c; }), 4, 4],
    asphalt: () => [can('asp', () => noisy(256, 256, [74, 76, 78], {seed: 39})), 4, 4],
    floor: () => [can('flo', () => tiles(256, 256, '#cdc3b2', '#c4b9a6')), 1.2, 1.2],
  };
  const MAT = {};
  const surf = (name, o = {}) => {
    const k = name + JSON.stringify(o); if (MAT[k]) return MAT[k];
    const [c, u, v] = SURF[name](), t = new T.CanvasTexture(c); t.colorSpace = T.SRGBColorSpace; t.wrapS = t.wrapT = T.RepeatWrapping; t.repeat.set(1 / u, 1 / v); t.anisotropy = 4;
    return (MAT[k] = new T.MeshStandardMaterial(Object.assign({map: t, roughness: .92, metalness: 0}, o)));
  };
  const plain = (color, o = {}) => { const k = 'c' + color + JSON.stringify(o); return MAT[k] || (MAT[k] = new T.MeshStandardMaterial(Object.assign({color, roughness: .85, metalness: 0}, o))); };
  const M = {
    glass: () => plain(0x27343d, {roughness: .18, metalness: .35}), frame: () => plain(0xe9e7e2), dark: () => plain(0x15120f, {roughness: 1}),
    person: () => plain(0x5b6570, {roughness: .7}), steel: () => plain(0x7a4a2c, {roughness: .7, metalness: .3}), tank: () => plain(0x23282c, {roughness: .5}),
    water: () => plain(0x5f8796, {roughness: .08, metalness: .2, transparent: true, opacity: .82}), red: () => plain(0xd8283b, {roughness: .6}), wood: () => plain(0x8a6844),
    helmet: () => plain(0xf2c230, {roughness: .5}), paper: () => plain(0xf4f2ec), soot: () => plain(0x1b1918, {roughness: 1, transparent: true, opacity: .55}),
  };

  // a box whose UVs are in metres, so a brick is a brick whatever the wall's size
  const geo = (w, h, d) => {
    const g = new T.BoxGeometry(w, h, d), uv = g.attributes.uv, f = [[d, h], [d, h], [w, d], [w, d], [w, h], [w, h]];
    for (let i = 0; i < 24; i++) { const [a, b] = f[Math.floor(i / 4)]; uv.setXY(i, uv.getX(i) * a, uv.getY(i) * b); }
    return g;
  };

  // ---- a face painted like a photo of it: concrete, then cracks, broken cover and bare bars, drawn in metres (x to the
  // right and y up from the face's lower left corner, as seen from outside); PXM pixels a metre ----
  const PXM = 420;
  function face(wm, hm, o = {}) {
    const c = concreteCanvas(Math.round(wm * PXM), Math.round(hm * PXM), Object.assign({seed: 21, stains: 2, pores: 700}, o));
    const g = c.getContext('2d'); let s = (o.seed || 11) + 101; const rnd = () => { s = (s * 16807) % 2147483647; return s / 2147483647; };
    const P = ([x, y]) => [x * PXM, (hm - y) * PXM];
    // a line broken at random: each part's middle pushed sideways by up to jag times its length
    const jagged = (a, b, jag = .35, depth = 5) => { let pts = [a, b];
      for (let d = 0; d < depth; d++) { const out = [pts[0]]; for (let i = 1; i < pts.length; i++) { const [x0, y0] = pts[i - 1], [x1, y1] = pts[i], L = Math.hypot(x1 - x0, y1 - y0) || 1e-6, e = (rnd() - .5) * L * jag;
        out.push([(x0 + x1) / 2 - (y1 - y0) / L * e, (y0 + y1) / 2 + (x1 - x0) / L * e], pts[i]); } pts = out; }
      return pts; };
    const f = {
      // a crack from a to b, w metres wide in its middle and thinner to its ends: a damp halo, a light lip, the dark gap
      crack(a, b, w = .01, o2 = {}) {
        const mp = jagged(a, b, o2.jag ?? .35, o2.depth || 5), pts = mp.map(P), n = pts.length - 1, px = w * PXM;
        g.lineCap = g.lineJoin = 'round';
        const pass = (style, k, dx, dy) => { g.strokeStyle = style;
          for (let i = 1; i <= n; i++) { const t = (i - .5) / n; g.lineWidth = Math.max(.7, px * k * (.25 + .75 * Math.pow(Math.sin(Math.PI * t), .5)));
            g.beginPath(); g.moveTo(pts[i - 1][0] + dx, pts[i - 1][1] + dy); g.lineTo(pts[i][0] + dx, pts[i][1] + dy); g.stroke(); } };
        pass('rgba(74,66,56,.22)', 3.6, 0, 0); pass('rgba(250,246,236,.5)', .75, -px * .5, -px * .5); pass('rgba(16,13,11,.96)', 1, 0, 0);
        for (let i = 0; i < (o2.branches || 0); i++) {  // short side cracks, thinner, leaving at an angle
          const j = 2 + Math.floor(rnd() * (mp.length - 4)), q = mp[j], dir = Math.atan2(mp[j + 1][1] - mp[j - 1][1], mp[j + 1][0] - mp[j - 1][0]) + (rnd() < .5 ? -1 : 1) * (.45 + rnd() * .5), L = .04 + rnd() * .1;
          f.crack(q, [q[0] + Math.cos(dir) * L, q[1] + Math.sin(dir) * L], w * .4, {depth: 3, jag: .5});
        }
        return f;
      },
      // broken cover: the outline (metres) made ragged; inside it the rough core with its stones, the bars and ties bare and
      // rusty; the broken edge light where it faces up, its shadow inside
      spall(poly, o2 = {}) {
        const ring = []; for (let i = 0; i < poly.length; i++) ring.push(...jagged(poly[i], poly[(i + 1) % poly.length], .5, 3).slice(0, -1));
        const pts = ring.map(P), path = () => { g.beginPath(); pts.forEach(([x, y], i) => (i ? g.lineTo(x, y) : g.moveTo(x, y))); g.closePath(); };
        const xs = pts.map((p) => p[0]), ys = pts.map((p) => p[1]), x0 = Math.min(...xs), x1 = Math.max(...xs), y0 = Math.min(...ys), y1 = Math.max(...ys), A = (x1 - x0) * (y1 - y0);
        g.save(); path(); g.clip();
        g.fillStyle = 'rgb(98,94,87)'; g.fillRect(x0, y0, x1 - x0, y1 - y0);
        for (let i = 0; i < A / 26; i++) {  // the gravel of the core
          const x = x0 + rnd() * (x1 - x0), y = y0 + rnd() * (y1 - y0), r = 1.4 + Math.pow(rnd(), 2) * 6.5, v = 92 + rnd() * 84, wm_ = rnd() * 20;
          g.fillStyle = `rgb(${Math.round(v + wm_)},${Math.round(v + wm_ * .6)},${Math.round(v)})`; g.beginPath(); g.ellipse(x, y, r, r * (.6 + rnd() * .4), rnd() * 3, 0, 7); g.fill();
          g.fillStyle = 'rgba(255,255,255,.22)'; g.beginPath(); g.ellipse(x - r * .25, y - r * .3, r * .5, r * .3, 0, 0, 7); g.fill();
          g.fillStyle = 'rgba(20,18,15,.38)'; g.beginPath(); g.ellipse(x + r * .3, y + r * .45, r * .6, r * .25, 0, 0, 7); g.fill();
        }
        for (let i = 0; i < A / 80; i++) { g.fillStyle = 'rgba(25,22,18,.6)'; g.beginPath(); g.arc(x0 + rnd() * (x1 - x0), y0 + rnd() * (y1 - y0), .8 + rnd() * 1.8, 0, 7); g.fill(); }
        const bar = (vertical, at, from, to, d) => {  // a ribbed bar, rusty, its light from above left
          const r = d * PXM / 2, gr = vertical ? g.createLinearGradient(at - r, 0, at + r, 0) : g.createLinearGradient(0, at - r, 0, at + r);
          gr.addColorStop(0, '#3a2014'); gr.addColorStop(.3, '#9c5a34'); gr.addColorStop(.5, '#cf9466'); gr.addColorStop(.75, '#7a4226'); gr.addColorStop(1, '#2a160d');
          g.fillStyle = 'rgba(0,0,0,.42)'; if (vertical) g.fillRect(at - r * .4, from, 2 * r, to - from); else g.fillRect(from, at - r * .4, to - from, 2 * r);  // its shadow on the core
          g.fillStyle = gr; if (vertical) g.fillRect(at - r, from, 2 * r, to - from); else g.fillRect(from, at - r, to - from, 2 * r);
          g.strokeStyle = 'rgba(40,20,10,.55)'; g.lineWidth = Math.max(1, r * .35);
          for (let p = from; p < to; p += r * 1.6) { g.beginPath(); if (vertical) { g.moveTo(at - r, p); g.lineTo(at + r, p + r * .7); } else { g.moveTo(p, at - r); g.lineTo(p + r * .7, at + r); } g.stroke(); }
        };
        for (const x of (o2.bars || [])) bar(true, P([x, 0])[0], y0, y1, o2.bar || .016);
        for (const y of (o2.ties || [])) bar(false, P([0, y])[1], x0, x1, o2.tie || .008);  // the ties lie outside the bars
        g.shadowColor = 'rgba(0,0,0,.6)'; g.shadowBlur = 8; g.shadowOffsetY = 4; g.strokeStyle = 'rgba(0,0,0,.6)'; g.lineWidth = 3; path(); g.stroke();
        g.restore(); g.lineJoin = 'round';
        g.save(); g.translate(-1, -1.2); g.strokeStyle = 'rgba(238,234,224,.9)'; g.lineWidth = 2.2; path(); g.stroke(); g.restore();
        g.save(); g.translate(1.2, 1.4); g.strokeStyle = 'rgba(46,42,36,.45)'; g.lineWidth = 1.4; path(); g.stroke(); g.restore();
        return f;
      },
      mat(o3 = {}) { const t = new T.CanvasTexture(c); t.colorSpace = T.SRGBColorSpace; t.anisotropy = 4;
        const m = new T.MeshStandardMaterial(Object.assign({map: t, roughness: .92, metalness: 0}, o3)); m.userData.own = true; return m; },
    };
    return f;
  }

  // ---- the sky and the light: outside a soft sky and the sun with its shadows; inside a room (k.room) an even light from
  // the sky and the window, no cast shadows (they fell over walls and ceiling as dark bands) ----
  function sky(scene) {
    const c = document.createElement('canvas'); c.width = 4; c.height = 256; const g = c.getContext('2d'), gr = g.createLinearGradient(0, 0, 0, 256);
    gr.addColorStop(0, '#b9cbd8'); gr.addColorStop(.62, '#e7ecee'); gr.addColorStop(1, '#f1efe9'); g.fillStyle = gr; g.fillRect(0, 0, 4, 256);
    const t = new T.CanvasTexture(c); t.colorSpace = T.SRGBColorSpace; scene.background = t; scene.fog = new T.Fog(0xdde5ea, 60, 190); return t;
  }
  // the day sky as light from every side (image-based light): softer, truer surfaces than lamps alone; made once
  let ENV = null;
  function env() {
    if (ENV !== null) return ENV;
    try {
      const sc = new T.Scene(), c = document.createElement('canvas'); c.width = 8; c.height = 256; const g = c.getContext('2d'), gr = g.createLinearGradient(0, 0, 0, 256);
      gr.addColorStop(0, '#9fb9cf'); gr.addColorStop(.48, '#eef2f3'); gr.addColorStop(.52, '#b9b0a2'); gr.addColorStop(1, '#6f665a'); g.fillStyle = gr; g.fillRect(0, 0, 8, 256);
      const t = new T.CanvasTexture(c); t.colorSpace = T.SRGBColorSpace;
      sc.add(new T.Mesh(new T.SphereGeometry(50, 32, 16), new T.MeshBasicMaterial({map: t, side: T.BackSide})));
      const sunB = new T.Mesh(new T.SphereGeometry(4, 16, 8), new T.MeshBasicMaterial({color: 0xfff3d8})); sunB.position.set(-24, 36, 20); sc.add(sunB);
      const pm = new T.PMREMGenerator(R); ENV = pm.fromScene(sc, .02).texture; pm.dispose();
    } catch (e) { ENV = false; }
    return ENV;
  }
  function light(scene, cam) {
    const at = V(...(cam.at || [0, 4, 0]));
    const e = env(); if (e) { scene.environment = e; if ('environmentIntensity' in scene) scene.environmentIntensity = scene.userData.inside ? .55 : .45; }
    if (scene.userData.inside) {
      scene.add(new T.HemisphereLight(0xf7f4ee, 0xd6cdbe, 1.45));
      const d = new T.DirectionalLight(0xfff6ea, 1.15); d.position.copy(at).add(V(...(cam.sun || [3, 4, 5]))); d.target.position.copy(at); scene.add(d, d.target);
      return;
    }
    scene.add(new T.HemisphereLight(0xe8eff5, 0x80766a, 1.05));
    const sun = new T.DirectionalLight(0xfff1dc, 2.5), span = cam.shadow || 22; sun.castShadow = true; sun.shadow.mapSize.set(GL_PHONE ? 1024 : 2048, GL_PHONE ? 1024 : 2048); sun.shadow.bias = -.0005; sun.shadow.normalBias = .02; sun.shadow.radius = 3;
    scene.add(sun, sun.target); sun.position.copy(at).add(V(...(cam.sun || [-9, 16, 12]))); sun.target.position.copy(at);
    Object.assign(sun.shadow.camera, {left: -span, right: span, top: span, bottom: -span, near: .5, far: 80}); sun.shadow.camera.updateProjectionMatrix();
  }
  function clean(scene, bg) {
    // Luis, 15 Dec 2026: the sun's shadow map too (2048 x 2048, about 30 MB of the graphics memory each): it was never
    // freed, so the pictures made ahead filled a phone's memory and the phone closed the page
    scene.traverse((o) => { if (o.isLight && o.dispose) o.dispose(); if (o.geometry) o.geometry.dispose(); for (const m of [].concat(o.material || [])) if (m.userData.own) { if (m.map) m.map.dispose(); m.dispose(); } });
    bg.dispose();
  }

  // still water (k.flood) mirrors what stands above it: a cube map seen from the camera's mirror image under the water,
  // only what is above the water in it; the water's colour mixed with it
  function mirror(scene, camera) {
    const w = scene.userData.flood; if (!w) return null;
    const rt = new T.WebGLCubeRenderTarget(256), cc = new T.CubeCamera(.05, 60, rt);
    cc.position.set(camera.position.x, 2 * w.y - camera.position.y, camera.position.z);
    w.mesh.visible = false; R.clippingPlanes = [new T.Plane(V(0, 1, 0), -w.y)]; cc.update(R, scene); R.clippingPlanes = []; w.mesh.visible = true;
    w.mesh.material.envMap = rt.texture; w.mesh.material.needsUpdate = true;
    return rt;
  }

  // ---- one picture ----
  function shoot(make) {
    const scene = new T.Scene(), bg = sky(scene), cam = make(api(scene)) || {};
    light(scene, cam);
    const camera = new T.PerspectiveCamera(cam.fov || 30, P3_W / P3_H, .05, 600); camera.position.set(...(cam.pos || [15, 8.5, 19])); camera.lookAt(V(...(cam.at || [0, 4, 0])));
    const rt = mirror(scene, camera);
    R.render(scene, camera);
    const url = R.domElement.toDataURL('image/jpeg', .9);
    clean(scene, bg); if (rt) rt.dispose();
    return url;
  }

  // ---- the parts, in metres: x right, y up, z towards the usual camera ----
  function api(scene) {
    const put = (mesh, parent = scene) => { mesh.castShadow = mesh.receiveShadow = true; parent.add(mesh); return mesh; };
    const box = (w, h, d, x, y, z, m, parent) => { const me = new T.Mesh(geo(w, h, d), m); me.position.set(x, y, z); return put(me, parent); };
    const k = {T, V, M, surf, plain, box, scene, face};
    // a box with a material on each face, [+x, -x, +y, -y, +z, -z]; a painted face (face()) covers its side once
    k.pbox = (w, h, d, x, y, z, mats, parent) => { const me = new T.Mesh(new T.BoxGeometry(w, h, d), mats); me.position.set(x, y, z); return put(me, parent); };
    // a tube along points: a bar, a wire, a hose
    k.tube = (pts, r, m, closed = false) => { const me = new T.Mesh(new T.TubeGeometry(new T.CatmullRomCurve3(pts.map((p) => V(...p)), closed), Math.max(16, pts.length * 10), r, 8, closed), m); return put(me); };
    // broken concrete: n pieces with flat broken faces, s[0] to s[1] metres, within r of (x, z), on the floor or (y) in a
    // height range
    k.chunks = (o) => { let sd = o.seed || 3; const rnd = () => { sd = (sd * 16807) % 2147483647; return sd / 2147483647; };
      const mats = o.m ? [o.m] : [surf('concrete'), plain(0x9a968e, {roughness: 1}), plain(0x85817a, {roughness: 1})];
      for (let i = 0; i < o.n; i++) {
        const gq = new T.IcosahedronGeometry(1, 0), p = gq.attributes.position, bump = {};
        for (let j = 0; j < p.count; j++) { const key = [p.getX(j), p.getY(j), p.getZ(j)].map((v) => v.toFixed(3)).join(); const b = bump[key] || (bump[key] = .62 + rnd() * .55); p.setXYZ(j, p.getX(j) * b, p.getY(j) * b, p.getZ(j) * b); }
        gq.computeVertexNormals();
        const [s0, s1] = o.s || [.03, .1], sz = s0 + Math.pow(rnd(), 1.6) * (s1 - s0), a = rnd() * 6.283, d = Math.sqrt(rnd()) * o.r;
        const me = new T.Mesh(gq, mats[Math.floor(rnd() * mats.length)]); me.scale.set(sz, sz * (.4 + rnd() * .35), sz * (.65 + rnd() * .5));
        me.position.set(o.x + Math.cos(a) * d, o.y ? o.y[0] + rnd() * (o.y[1] - o.y[0]) : sz * .22, o.z + Math.sin(a) * d); me.rotation.set(rnd() * (o.y ? 3 : .5), rnd() * 6.3, rnd() * (o.y ? 3 : .5));
        put(me, o.parent);
      } };
    // a bright light seen in the air (a spark): a soft glow that adds to what is behind it
    k.glow = (x, y, z, size, rgb = '255,206,110') => { const c = document.createElement('canvas'); c.width = c.height = 64; const g = c.getContext('2d'), gr = g.createRadialGradient(32, 32, 0, 32, 32, 32);
      gr.addColorStop(0, 'rgba(255,255,245,1)'); gr.addColorStop(.18, `rgba(${rgb},.9)`); gr.addColorStop(1, `rgba(${rgb},0)`); g.fillStyle = gr; g.fillRect(0, 0, 64, 64);
      const t = new T.CanvasTexture(c); t.colorSpace = T.SRGBColorSpace; const m = new T.SpriteMaterial({map: t, transparent: true, depthWrite: false, blending: T.AdditiveBlending, toneMapped: false}); m.userData.own = true;
      const sp = new T.Sprite(m); sp.position.set(x, y, z); sp.scale.set(size, size, 1); scene.add(sp); return sp; };
    k.group = (parent = scene) => { const g = new T.Group(); parent.add(g); return g; };
    k.ground = (name = 'paving', size = 160, y = 0) => { const me = new T.Mesh(new T.PlaneGeometry(size, size), surf(name)); me.rotation.x = -Math.PI / 2; me.position.y = y;
      const uv = me.geometry.attributes.uv; for (let i = 0; i < uv.count; i++) uv.setXY(i, uv.getX(i) * size, uv.getY(i) * size); me.receiveShadow = true; scene.add(me); return me; };
    k.street = (z, w = 7, len = 160) => { box(len, .04, w, 0, .02, z, surf('asphalt')); box(len, .16, .3, 0, .08, z - w / 2, surf('concrete')); };
    // a window on a wall's face: glass, frame and sill; n: the face's outward direction (x or z), at: its centre
    k.window = (at, n, w = 1.2, h = 1.3, parent) => {
      const [x, y, z] = at, alongX = Math.abs(n[2]) > .5, o = .06;
      const fx = (a, b) => (alongX ? [a, b] : [b, a]);
      const [gw, gd] = fx(w, .05); box(gw, h, gd, x + n[0] * o, y, z + n[2] * o, M.glass(), parent);
      const [tw, td] = fx(w + .16, .1); box(tw, .08, td, x + n[0] * o, y + h / 2 + .04, z + n[2] * o, M.frame(), parent);
      const [sw, sd] = fx(w + .24, .22); box(sw, .06, sd, x + n[0] * .11, y - h / 2 - .03, z + n[2] * .11, M.frame(), parent);
      const [vw, vd] = fx(.08, .1); box(vw, h, vd, x + n[0] * o, y, z + n[2] * o, M.frame(), parent);
      for (const s of [-1, 1]) { const [ew, ed] = fx(.07, .1); box(ew, h + .08, ed, x + n[0] * o + (alongX ? s * w / 2 : 0), y, z + n[2] * o + (alongX ? 0 : s * w / 2), M.frame(), parent); }
    };
    k.door = (at, n, parent) => { const [x, y, z] = at, alongX = Math.abs(n[2]) > .5; box(alongX ? 1 : .06, 2.1, alongX ? .06 : 1, x + n[0] * .05, y + 1.05, z + n[2] * .05, M.wood(), parent); };
    // a building: a concrete frame (posts, slabs) with walls between, windows, a door, a parapet; o: w, d, floors, fh,
    // wall (a surface name), color, open (the ground floor only posts), rebar (bars out of the top posts), tank, faces
    k.block = (o = {}) => {
      const g = k.group(o.parent), w = o.w || 8, d = o.d || 7, n = o.floors || 3, fh = o.fh || 3, sl = .22, cw = o.cw || .32;
      const wall = o.wallMat || surf(o.wall || 'plaster', o.color ? {color: o.color} : {}), con = surf('concrete');
      const bays = (L) => Math.max(1, Math.round(L / 3.6)), bx = bays(w), bz = bays(d);
      const faces = o.faces || ['front', 'right', 'left', 'back'];
      for (let i = 0; i < n; i++) {
        const y0 = i * fh, hgt = fh - sl;
        box(w + .3, sl, d + .3, 0, y0 + fh - sl / 2, 0, con, g);  // the slab over the floor
        for (let a = 0; a <= bx; a++) for (const zz of [-d / 2, d / 2]) box(cw, hgt, cw, -w / 2 + a * w / bx, y0 + hgt / 2, zz, con, g);
        for (let b = 1; b < bz; b++) for (const xx of [-w / 2, w / 2]) box(cw, hgt, cw, xx, y0 + hgt / 2, -d / 2 + b * d / bz, con, g);
        if (i === 0 && o.open) continue;
        const ww = .2, yc = y0 + hgt / 2;
        if (faces.includes('front')) box(w - .05, hgt, ww, 0, yc, d / 2 - .06, wall, g);
        if (faces.includes('back')) box(w - .05, hgt, ww, 0, yc, -d / 2 + .06, wall, g);
        if (faces.includes('right')) box(ww, hgt, d - .05, w / 2 - .06, yc, 0, wall, g);
        if (faces.includes('left')) box(ww, hgt, d - .05, -w / 2 + .06, yc, 0, wall, g);
        if (o.windows !== false) {
          const wy = y0 + 1.55;
          for (let a = 0; a < bx; a++) { const x = -w / 2 + (a + .5) * w / bx; if (i === 0 && a === Math.floor(bx / 2) && o.door !== false) k.door([x, y0, d / 2 + .04], [0, 0, 1], g); else if (faces.includes('front')) k.window([x, wy, d / 2 + .04], [0, 0, 1], Math.min(1.4, w / bx * .45), 1.3, g); }
          if (faces.includes('right')) for (let b = 0; b < bz; b++) k.window([w / 2 + .04, wy, -d / 2 + (b + .5) * d / bz], [1, 0, 0], Math.min(1.4, d / bz * .45), 1.3, g);
        }
      }
      const top = n * fh;
      if (o.parapet !== false) { const ph = .9; box(w + .3, ph, .14, 0, top + ph / 2, d / 2 + .08, wall, g); box(w + .3, ph, .14, 0, top + ph / 2, -d / 2 - .08, wall, g); box(.14, ph, d + .3, w / 2 + .08, top + ph / 2, 0, wall, g); box(.14, ph, d + .3, -w / 2 - .08, top + ph / 2, 0, wall, g); }
      if (o.rebar) for (let a = 0; a <= bx; a++) for (const zz of [-d / 2, d / 2]) for (const [dx, dz] of [[-.08, -.08], [.08, -.08], [-.08, .08], [.08, .08]]) {
        const me = new T.Mesh(new T.CylinderGeometry(.016, .016, .9, 5), M.steel()); me.position.set(-w / 2 + a * w / bx + dx, top + .45, zz + dz); put(me, g); }
      if (o.tank) k.tank(w / 4, top, -d / 5, g);
      g.position.set(o.x || 0, o.y || 0, o.z || 0); if (o.ry) g.rotation.y = o.ry;
      g.userData = {w, d, h: top, fh};
      return g;
    };
    k.tank = (x, y, z, parent, c = M.tank()) => { const me = new T.Mesh(new T.CylinderGeometry(.6, .6, 1.3, 20), c); me.position.set(x, y + .65, z); return put(me, parent); };
    // a person, 1.72 m: an architect's scale figure in one grey, or dressed (shirt, pants, skin; a vest, a helmet). The
    // arms bend at the shoulder [forward, out] and the elbow [forward, in], in radians, so a figure can hold a plan,
    // point, shrug or carry; what a hand holds (o.hold: 'plan', 'block', 'bucket', 'shovel') goes with it
    k.person = (x, z, o = {}) => {
      const g = k.group(o.parent), s = (o.h || 1.72) / 1.72, base = o.m || M.person();
      const dress = (c) => (c ? plain(c, {roughness: .82}) : base), shirt = dress(o.shirt), pants = dress(o.pants), skin = dress(o.skin);
      const cap = (r, l, m, parent) => { const me = new T.Mesh(new T.CapsuleGeometry(r * s, l * s, 4, 10), m); return put(me, parent || g); };
      for (const side of [-1, 1]) { const hip = new T.Group(); hip.position.set(side * .09 * s, .86 * s, 0); hip.rotation.x = side * (o.step || 0); g.add(hip); cap(.075, .64, pants, hip).position.y = -.41 * s; }
      const torso = cap(.17, .36, shirt); torso.position.y = 1.17 * s; torso.scale.z = .62;
      if (o.vest) { const v = cap(.178, .28, plain(o.vest, {roughness: .55, emissive: o.vest, emissiveIntensity: .12})); v.position.y = 1.2 * s; v.scale.z = .66; }
      const arm = (side, [fw, out, bend, inn] = [0, .08, 0, 0]) => {
        const sh = new T.Group(); sh.position.set(side * .235 * s, 1.41 * s, 0); sh.rotation.set(-fw, 0, side * out); g.add(sh);
        cap(.05, .22, o.sleeves === false ? skin : shirt, sh).position.y = -.15 * s;
        const el = new T.Group(); el.position.y = -.3 * s; el.rotation.set(-bend, 0, -side * (inn || 0)); sh.add(el);
        cap(.044, .2, skin, el).position.y = -.14 * s;
        const hand = new T.Group(); hand.position.y = -.28 * s; el.add(hand); return hand;
      };
      const hl = arm(-1, o.left), hr = arm(1, o.right);
      const head = new T.Mesh(new T.SphereGeometry(.105 * s, 16, 12), skin); head.position.set(0, 1.6 * s, 0); put(head, g);
      if (o.hair) { const hm = new T.Mesh(new T.SphereGeometry(.112 * s, 16, 8, 0, Math.PI * 2, 0, Math.PI / 2.1), plain(o.hair, {roughness: .9})); hm.position.set(0, 1.61 * s, -.01 * s); put(hm, g); }
      if (o.helmet) { const hm = new T.Mesh(new T.SphereGeometry(.125 * s, 16, 8, 0, Math.PI * 2, 0, Math.PI / 2), o.helmet === true ? M.helmet() : plain(o.helmet, {roughness: .45})); hm.position.set(0, 1.62 * s, 0); put(hm, g);
        const brim = new T.Mesh(new T.CylinderGeometry(.15 * s, .15 * s, .012, 20), hm.material); brim.position.set(0, 1.625 * s, .02 * s); put(brim, g); }
      if (o.plan || o.hold === 'plan') { const sheet = box(.62 * s, .006, .42 * s, 0, 1.13 * s, .3 * s, M.paper(), g); sheet.rotation.x = -1.05;
        for (let i = 0; i < 4; i++) box(.4 * s, .004, .006, -.05 * s, 1.14 * s + i * .04 * s, .28 * s - i * .02 * s, plain(0x3f6f9f), g).rotation.x = -1.05; }
      if (o.hold === 'block') box(.4, .2, .2, 0, 1.02 * s, .33 * s, surf('block'), g);
      if (o.hold === 'brick') box(.22, .07, .11, 0, -.04, 0, surf('brick'), hr);
      if (o.hold === 'bucket') { const b = new T.Mesh(new T.CylinderGeometry(.13, .1, .24, 16), plain(0x2f2f2f, {roughness: .6})); b.position.set(0, -.16, 0); put(b, hr); }
      if (o.hold === 'shovel') { const sv = new T.Group(); sv.position.set(0, 1.0 * s, .32 * s); sv.rotation.x = .9; g.add(sv); box(.03, 1.2, .03, 0, 0, 0, M.wood(), sv); box(.24, .3, .02, 0, -.68, 0, plain(0x55595e, {metalness: .5, roughness: .5}), sv); }
      g.position.set(x, o.y || 0, z); g.rotation.y = o.ry || 0; return g;
    };
    k.car = (x, z, o = {}) => {
      const g = k.group(), c = plain(o.color || 0x8d969e, {roughness: .35, metalness: .4});
      box(4.2, .7, 1.8, 0, .62, 0, c, g); box(2.3, .6, 1.62, -.2, 1.25, 0, c, g); box(2.2, .5, 1.66, -.2, 1.25, 0, M.glass(), g);
      for (const [a, b] of [[-1.35, -.82], [1.35, -.82], [-1.35, .82], [1.35, .82]]) { const wh = new T.Mesh(new T.CylinderGeometry(.34, .34, .24, 18), plain(0x1d1f21)); wh.rotation.x = Math.PI / 2; wh.position.set(a, .34, b); put(wh, g); }
      g.position.set(x, 0, z); g.rotation.y = o.ry || 0; return g;
    };
    k.truck = (x, z, o = {}) => {
      const g = k.group(); box(2.2, 2.4, 2.4, 3.2, 1.65, 0, plain(0xc9cdd0, {roughness: .5}), g); box(1.4, 1.1, 2.3, 3.4, 2.1, 0, M.glass(), g);
      box(6, 2.9, 2.5, -1.2, 1.95, 0, plain(0x9aa3a8, {roughness: .6}), g);
      for (const a of [-3.2, -1.6, 3.2]) for (const b of [-1.1, 1.1]) { const wh = new T.Mesh(new T.CylinderGeometry(.5, .5, .32, 18), plain(0x1d1f21)); wh.rotation.x = Math.PI / 2; wh.position.set(a, .5, b); put(wh, g); }
      g.position.set(x, 0, z); g.rotation.y = o.ry || 0; return g;
    };
    k.tree = (x, z, h = 6) => { const g = k.group(); const tr = new T.Mesh(new T.CylinderGeometry(.12, .18, h * .5, 8), plain(0x6b5440)); tr.position.y = h * .25; put(tr, g);
      for (const [a, b, c, r] of [[0, .72, 0, .3], [.18, .62, .1, .24], [-.16, .64, -.08, .23]]) { const cr_ = new T.Mesh(new T.IcosahedronGeometry(h * r, 1), plain(0x6f8a57, {flatShading: true})); cr_.position.set(a * h, b * h, c * h); put(cr_, g); }
      g.position.set(x, 0, z); return g; };
    // a room's floor under still, muddy water y metres deep: it mirrors the room (mirror())
    k.flood = (y, w, d, color = 0x6f6648) => { const m = new T.MeshStandardMaterial({color, roughness: .06, metalness: .55}); m.userData.own = true;
      const me = new T.Mesh(new T.PlaneGeometry(w, d), m); me.rotation.x = -Math.PI / 2; me.position.y = y; scene.add(me); scene.userData.flood = {y, mesh: me}; return me; };
    // a soft patch on the floor (dust, a stain): a disc fading to its edge
    k.patch = (x, z, r, rgb, a = .6) => { const c = document.createElement('canvas'); c.width = c.height = 128; const g = c.getContext('2d'), gr = g.createRadialGradient(64, 64, 0, 64, 64, 64);
      gr.addColorStop(0, `rgba(${rgb},${a})`); gr.addColorStop(.55, `rgba(${rgb},${a * .6})`); gr.addColorStop(1, `rgba(${rgb},0)`); g.fillStyle = gr; g.fillRect(0, 0, 128, 128);
      const t = new T.CanvasTexture(c); t.colorSpace = T.SRGBColorSpace; const m = new T.MeshStandardMaterial({map: t, transparent: true, depthWrite: false, roughness: 1}); m.userData.own = true;
      const me = new T.Mesh(new T.PlaneGeometry(2 * r, 2 * r), m); me.rotation.x = -Math.PI / 2; me.position.set(x, .004, z); scene.add(me); return me; };
    k.water = (x, y, z, w, d, m = M.water()) => { const me = new T.Mesh(new T.PlaneGeometry(w, d), m); me.rotation.x = -Math.PI / 2; me.position.set(x, y, z); me.receiveShadow = true; scene.add(me); return me; };
    k.rubble = (x, z, r = 1.2, n = 18, seed = 3, m) => { let s = seed; const rnd = () => { s = (s * 16807) % 2147483647; return s / 2147483647; };
      for (let i = 0; i < n; i++) { const a = rnd() * 6.3, d = Math.sqrt(rnd()) * r, sz = .12 + rnd() * .3; const me = box(sz, sz * .7, sz * (.6 + rnd() * .6), x + Math.cos(a) * d, sz * .3, z + Math.sin(a) * d, m || (rnd() < .5 ? surf('concrete') : surf('plaster')));
        me.rotation.set(rnd() * .6, rnd() * 3, rnd() * .6); } };
    // a crack on a surface, from a to b (world): a jagged dark band, widest in its middle; n: the surface's outward normal
    k.crack = (a, b, o = {}) => {
      const n = V(...(o.n || [0, 0, 1])).normalize(), w = o.w || .07; let s = o.seed || 7; const rnd = () => { s = (s * 16807) % 2147483647; return s / 2147483647; };
      let pts = [V(...a), V(...b)];
      for (let d = 0; d < (o.depth || 4); d++) { const out = [pts[0]]; for (let i = 1; i < pts.length; i++) { const p = pts[i - 1], q = pts[i], L = p.distanceTo(q), side = new T.Vector3().subVectors(q, p).normalize().cross(n); out.push(p.clone().add(q).multiplyScalar(.5).addScaledVector(side, (rnd() - .5) * L * (o.jag ?? .5)), q); } pts = out; }
      const m = o.m || M.dark(), g = k.group(o.parent);
      for (let i = 1; i < pts.length; i++) {
        const p = pts[i - 1], q = pts[i], L = p.distanceTo(q), t = (i - .5) / (pts.length - 1), X = new T.Vector3().subVectors(q, p).normalize(), Z = n.clone(), Y = Z.clone().cross(X);
        const me = new T.Mesh(new T.BoxGeometry(L + w * .3, w * (.35 + .65 * Math.sin(Math.PI * t)), .012), m);
        me.quaternion.setFromRotationMatrix(new T.Matrix4().makeBasis(X, Y, Z)); me.position.copy(p).add(q).multiplyScalar(.5).addScaledVector(n, .014); g.add(me);
      }
      return g;
    };
    // a room seen from inside: the floor, the back wall (z = -d/2) and the left wall (x = -w/2); no ceiling unless asked.
    // Lit evenly, without cast shadows (light())
    k.room = (o = {}) => {
      scene.userData.inside = true;
      const w = o.w || 5, d = o.d || 4, h = o.h || 2.8, wall = surf(o.wall || 'plaster', o.color ? {color: o.color} : {});
      box(w + .4, .1, d + .4, 0, -.05, 0, surf(o.floor || 'floor'));
      if (o.back !== false) box(w + .4, h, .2, 0, h / 2, -d / 2 - .1, wall);
      if (o.left !== false) box(.2, h, d + .4, -w / 2 - .1, h / 2, 0, wall);
      if (o.ceiling) box(w + .4, .2, d + .4, 0, h + .1, 0, surf('concrete'));
      return {w, d, h};
    };
    // a lamp under a ceiling: a small bright bulb on its wire (the room's light stays even, light())
    k.lamp = (x, y, z) => { const b = new T.Mesh(new T.SphereGeometry(.09, 14, 10), plain(0xfff4dc, {emissive: 0xfff0d0, emissiveIntensity: 2})); b.position.set(x, y, z); scene.add(b);
      k.box(.02, .25, .02, x, y + .17, z, M.dark()); };
    // the ground as it is: a height field h(x, z) on a grid, coloured by its slope (grass where flat, earth and rock
    // where steep), so a hill, a cut or a drop reads as land, not as a box
    k.terrain = (h, size = 90, seg = 140, o = {}) => {
      const g = new T.PlaneGeometry(size, size, seg, seg); g.rotateX(-Math.PI / 2);
      const pos = g.attributes.position; for (let i = 0; i < pos.count; i++) pos.setY(i, h(pos.getX(i), pos.getZ(i)));
      g.computeVertexNormals();
      const nor = g.attributes.normal, col = new Float32Array(pos.count * 3), uv = g.attributes.uv;
      const grass = new T.Color(o.grass ?? 0x7c9160), soil = new T.Color(o.soil ?? 0x8a6c4e), rock = new T.Color(o.rock ?? 0x8b8780), c = new T.Color();
      for (let i = 0; i < pos.count; i++) {
        const up = nor.getY(i), n = .5 + .5 * Math.sin(pos.getX(i) * 1.7 + pos.getZ(i) * 2.3) * Math.sin(pos.getX(i) * .63 - pos.getZ(i) * .91);
        if (up > .86) c.copy(grass).lerp(soil, Math.max(0, (.95 - up) * 4) * .7 + n * .12); else if (up > .55) c.copy(soil).lerp(rock, n * .5); else c.copy(rock).lerp(soil, n * .35);
        col.set([c.r, c.g, c.b], i * 3); uv.setXY(i, uv.getX(i) * size / 3, uv.getY(i) * size / 3);
      }
      g.setAttribute('color', new T.BufferAttribute(col, 3));
      const me = new T.Mesh(g, surf('concrete', {vertexColors: true, color: 0xffffff, roughness: .97})); me.receiveShadow = me.castShadow = true; scene.add(me); return me;
    };
    k.rock = (x, y, z, r, seed = 1) => { const me = new T.Mesh(new T.DodecahedronGeometry(r, 0), plain(0x8e8a82, {roughness: .95, flatShading: true})); me.position.set(x, y, z); me.rotation.set(seed, seed * 2.1, seed * .7); me.scale.set(1, .7, 1.1); return put(me); };
    // the plumb line: a thin straight red line, to see a lean against it
    k.line = (a, b, m = M.red(), r = .03) => { const A = V(...a), B = V(...b), L = A.distanceTo(B), me = new T.Mesh(new T.CylinderGeometry(r, r, L, 6), m);
      me.position.copy(A).add(B).multiplyScalar(.5); me.quaternion.setFromUnitVectors(V(0, 1, 0), B.clone().sub(A).normalize()); scene.add(me); return me; };
    // ---- D255: the details that make a picture read at a glance ----
    // a canvas painted once, as a flat picture on a wall (a decal): soot, a flood line, a stain; faces +z unless ry
    const decal = (key, draw, w, h, x, y, z, ry = 0) => {
      const c = CANV[key] || (CANV[key] = (() => { const cv = document.createElement('canvas'); cv.width = 256; cv.height = Math.round(256 * h / w) || 256; draw(cv.getContext('2d'), cv.width, cv.height); return cv; })());
      const tx = new T.CanvasTexture(c); tx.colorSpace = T.SRGBColorSpace; const m = new T.MeshStandardMaterial({map: tx, transparent: true, depthWrite: false, roughness: 1, polygonOffset: true, polygonOffsetFactor: -2}); m.userData.own = true;
      const me = new T.Mesh(new T.PlaneGeometry(w, h), m); me.position.set(x, y, z); me.rotation.y = ry; scene.add(me); return me; };
    let sd2 = 17; const rnd2 = () => { sd2 = (sd2 * 16807) % 2147483647; return sd2 / 2147483647; };
    // soot over a burnt window: black at the opening, rising and spreading in tongues, fading upwards
    k.soot = (x, y, z, w = 2.2, h = 3.4, ry = 0) => decal('soot', (g, W, H) => {
      const gr = g.createLinearGradient(0, H, 0, 0); gr.addColorStop(0, 'rgba(12,10,9,.95)'); gr.addColorStop(.45, 'rgba(20,17,15,.7)'); gr.addColorStop(1, 'rgba(30,26,22,0)');
      g.filter = 'blur(5px)'; g.fillStyle = gr; g.beginPath(); g.moveTo(W * .3, H);
      for (let i = 0; i <= 10; i++) { const a = i / 10; g.lineTo(W * (.3 - .26 * a) + Math.sin(a * 13) * W * .05, H * (1 - a)); }
      for (let i = 10; i >= 0; i--) { const a = i / 10; g.lineTo(W * (.7 + .26 * a) + Math.sin(a * 11 + 1) * W * .05, H * (1 - a)); }
      g.closePath(); g.fill(); g.filter = 'none';
    }, w, h, x, y, z, ry);
    // a flood line: the wall stained brown up to the water's height, a sharp tide mark on top
    k.floodline = (x, y0, z, w, hgt, ry = 0) => decal('flood' + w, (g, W, H) => {
      const top = H * .06, gr = g.createLinearGradient(0, top, 0, H); gr.addColorStop(0, 'rgba(92,70,40,.75)'); gr.addColorStop(.12, 'rgba(110,88,56,.45)'); gr.addColorStop(1, 'rgba(70,55,35,.6)'); g.fillStyle = gr;
      g.beginPath(); g.moveTo(0, top); for (let xx = 0; xx <= W; xx += 8) g.lineTo(xx, top + Math.sin(xx * .09) * 2 + (rnd2() - .5) * 3); g.lineTo(W, H); g.lineTo(0, H); g.fill();
      g.strokeStyle = 'rgba(60,44,24,.9)'; g.lineWidth = 3; g.beginPath(); g.moveTo(0, top); for (let xx = 0; xx <= W; xx += 8) g.lineTo(xx, top + Math.sin(xx * .09) * 2); g.stroke();
    }, w, hgt, x, y0 + hgt / 2, z, ry);
    // a window burnt or blown out: the opening black, its glass gone, shards on the ground under it
    k.hole = (x, y, z, w = 1.2, h = 1.3, o = {}) => { k.box(w, h, .08, x, y, z + .05, M.dark()); if (o.shards) k.chunks({n: 14, x, z: z + 1.4, r: 1.2, s: [.04, .12], m: M.glass(), seed: 9}); };
    // fire in a window: flames as a bright painted sprite, their glow on the wall
    k.fire = (x, y, z, s = 1.3) => { const c = CANV.fire || (CANV.fire = (() => { const cv = document.createElement('canvas'); cv.width = 128; cv.height = 192; const g = cv.getContext('2d');
        for (const [col, k2] of [['255,120,30', 1], ['255,190,60', .7], ['255,245,200', .38]]) { g.fillStyle = `rgba(${col},.95)`; g.beginPath(); g.moveTo(64 - 52 * k2, 190);
          for (let i = 0; i <= 8; i++) { const a = i / 8, xx = 64 - 52 * k2 + a * 104 * k2, yy = 190 - (110 + 60 * Math.abs(Math.sin(a * 9.4))) * k2 * (1 - Math.abs(a - .5)); g.lineTo(xx, yy); } g.lineTo(64 + 52 * k2, 190); g.fill(); }
        return cv; })());
      const tx = new T.CanvasTexture(c); tx.colorSpace = T.SRGBColorSpace; const m = new T.SpriteMaterial({map: tx, transparent: true, depthWrite: false, toneMapped: false}); m.userData.own = true;
      const sp = new T.Sprite(m); sp.position.set(x, y, z); sp.scale.set(s * .67, s, 1); scene.add(sp); k.glow(x, y, z + .2, s * 2.2, '255,140,50'); return sp; };
    // the town around: two plain neighbours, a power pole with its wires to the house
    k.town = (o = {}) => {
      const L = k.block({x: o.lx ?? -11.5, z: o.lz ?? -1, w: 6, d: 7, floors: o.lf || 2, color: 0xbfc6c4, door: false, parapet: true});
      const B = k.block({x: o.bx ?? -3, z: o.bz ?? -15, w: 10, d: 6, floors: o.bf || 3, color: 0xd9cfbf, door: false});
      if (o.pole !== false) { const px = o.px ?? -7.2, pz = o.pz ?? 5; k.box(.22, 8, .22, px, 4, pz, k.surf('concrete')); k.box(1.4, .12, .12, px, 7.6, pz, k.surf('concrete'));
        for (const dx of [-.6, .6]) k.tube([[px + dx, 7.65, pz], [(px + dx) / 2 - 1.5, 6.6, pz / 2 + 1.8], [-3.2 + dx, 5.6, 3.6]], .012, M.dark()); }
      return [L, B];
    };
    // an air conditioner on a wall, a satellite dish: small things every house has
    k.ac = (x, y, z) => { k.box(.8, .55, .3, x, y, z + .15, k.plain(0xe8e8e4, {roughness: .5})); k.box(.5, .4, .02, x, y, z + .31, k.plain(0x9aa0a4)); };
    // inside: a window in the left wall with the day behind it, a sofa, a small table, a rug, a picture
    k.furnish = (r, o = {}) => {
      const x0 = -r.w / 2; k.box(.04, 1.2, 1.3, x0 + .02, 1.5, o.wz ?? -.2, k.plain(0xd9e7ef, {emissive: 0xd9e7ef, emissiveIntensity: .6}));
      for (const [a, b, c, d] of [[.06, 1.36, .08, 0], [.06, .08, 1.36, .62], [.06, .08, 1.36, -.62]]) k.box(a, b, c, x0 + .05, 1.5 + d * 0, (o.wz ?? -.2) + d, M.frame());
      const sx = o.sx ?? .6, sz = -r.d / 2 + .55, fab = k.plain(o.sofa || 0x6d7f8c, {roughness: .95});
      if (o.sofa !== false) { k.box(2, .42, .85, sx, .21, sz, fab); k.box(2, .5, .2, sx, .62, sz - .33, fab); for (const s of [-1, 1]) k.box(.2, .3, .85, sx + s * .95, .55, sz, fab); }
      if (o.table !== false) { k.box(.9, .05, .55, sx, .45, sz + 1.1, M.wood()); for (const [a, b] of [[-.4, -.22], [.4, -.22], [-.4, .22], [.4, .22]]) k.box(.04, .42, .04, sx + a, .21, sz + 1.1 + b, M.wood()); }
      if (o.rug !== false) k.patch(sx, sz + 1.1, .9, '128,84,60', .4);
    };
    return k;
  }
  // two scenes side by side in one picture, a thin white line between: the left and the right half of the image
  function shoot2(makeA, makeB) {
    const one = (make, x) => {
      const scene = new T.Scene(), bg = sky(scene), cam = make(api(scene)) || {};
      light(scene, cam);
      const camera = new T.PerspectiveCamera((cam.fov || 30) * 1.18, (P3_W / 2) / P3_H, .05, 600); camera.position.set(...(cam.pos || [15, 8.5, 19])); camera.lookAt(V(...(cam.at || [0, 4, 0])));
      const rt = mirror(scene, camera);
      R.setViewport(x, 0, P3_W / 2, P3_H); R.setScissor(x, 0, P3_W / 2, P3_H); R.render(scene, camera);
      clean(scene, bg); if (rt) rt.dispose();
    };
    R.setScissorTest(true); one(makeA, 0); one(makeB, P3_W / 2);
    R.setViewport(P3_W / 2 - 2, 0, 4, P3_H); R.setScissor(P3_W / 2 - 2, 0, 4, P3_H); R.setClearColor(0xffffff, 1); R.clear();
    R.setScissorTest(false); R.setViewport(0, 0, P3_W, P3_H);
    return R.domElement.toDataURL('image/jpeg', .9);
  }
  return {shoot, shoot2};
}

// ---------- the scenes: one per answer; each returns its camera {pos, at, fov, sun, shadow} ----------
const P3_ROOM_CAM = {pos: [2.1, 1.75, 3.6], at: [-.6, 1.3, -1.2], fov: 46, sun: [6, 9, 10], shadow: 8};
const P3_SCENES = {
  alarm: {
    sinks(k) {  // D1 or D6: the building leans, the ground cracks and steps down beside it
      k.ground('paving'); k.street(9);
      k.block({x: -10.5, floors: 3, color: 0xd9cdb6});
      const piv = k.group(); piv.position.set(4, 0, 0); k.block({x: -4, floors: 3, color: 0xc9d3d6, parent: piv}); piv.rotation.z = .085;
      k.line([4.25, 0, 3.7], [4.25, 11, 3.7]);
      k.person(7.5, 6.5);
      for (const [a, b, sd] of [[[1.5, .02, 4.2], [6.5, .02, 7.8], 3], [[5, .02, 4.4], [9.5, .02, 5.6], 8]]) k.crack(a, b, {n: [0, 1, 0], w: .14, seed: sd});
      return {pos: [5, 7, 27], at: [-1.5, 4.8, 0], fov: 32};
    },
    falls(k) {  // D2 or D5: part of the building has come down, a slab hangs
      k.ground('paving'); k.street(9);
      const b = k.block({floors: 2, color: 0xd5c8b0, parapet: false, rebar: true});
      const con = k.surf('concrete'), L = k.box(4.3, .24, 7.2, -2, 6.6, 0, con), Rr = k.box(4.3, .24, 7.2, 2, 6.6, 0, con);
      L.rotation.z = -.46; Rr.rotation.z = .42; L.position.y = 6.0; Rr.position.y = 6.05;
      k.box(.32, 1.3, .32, -3.84, 6.65, 3.5, con); k.box(.32, 1.6, .32, 3.84, 6.8, 3.5, con);
      k.rubble(1.5, 5.2, 2.2, 40, 5); k.rubble(-3.2, 4.6, 1.2, 16, 9);
      return {pos: [14, 9, 18], at: [0, 4, 1], fov: 32};
    },
    bars(k) {  // D3: a concrete column crushed near its foot: the concrete broken out between the stub and the part above,
      // the bars bent outwards, a tie burst open, the crushed concrete inside and on the floor in its dust
      k.room({w: 5, d: 4, wall: 'plaster', ceiling: true}); k.lamp(-1.4, 2.55, -1);
      const C = .4, lo = .3, hi = .74, Hc = 2.41, con = k.surf('concrete'), h = C / 2 - .055;
      const up = (seed) => k.face(C, Hc - hi, {seed}).spall([[0, 0], [.4, 0], [.4, .13], [.34, .2], [.25, .12], [.15, .27], [.06, .17], [0, .22]], {bars: [.055, .2, .345], ties: [.1]})
        .crack([.15, .26], [.19, .78], .006, {branches: 1}).crack([.33, .19], [.3, .6], .005).crack([.06, .2], [.03, .48], .004);
      const top = k.group(); top.position.set(.012, 0, .008); top.rotation.z = -.012;  // the part above has come down a little, leaning
      k.pbox(C, Hc - hi, C, 0, hi + (Hc - hi) / 2, 0, [up(31).mat(), con, con, con, up(37).mat(), con], top);
      const dn = (seed) => k.face(C, lo, {seed}).spall([[0, lo], [0, .17], [.11, .21], [.2, .12], [.3, .2], [.4, .15], [.4, lo]], {bars: [.055, .2, .345]});
      k.pbox(C, lo, C, 0, lo / 2, 0, [dn(41).mat(), con, con, con, dn(43).mat(), con]);
      k.box(5.4, .42, .32, 0, 2.62, 0, con);
      // the core crushed: dark gaps and broken pieces packed between the bars
      const core = new k.T.Mesh(new k.T.CylinderGeometry(.13, .145, hi - lo, 9), k.surf('concrete', {color: 0xb4afa6})); core.position.y = (lo + hi) / 2; k.scene.add(core);
      k.chunks({x: 0, z: 0, r: .17, n: 80, seed: 7, s: [.05, .115], y: [lo + .03, hi - .03]});
      // the broken edges: pieces still hanging at the stub's top and the upper part's foot
      for (const [y, sd] of [[lo + .01, 13], [hi - .01, 17]]) k.chunks({x: 0, z: 0, r: .19, n: 10, seed: sd, s: [.035, .065], y: [y - .015, y + .015]});
      // the bars, bent out where the concrete is gone, and the ties around them
      const bars = []; for (const bx of [-h, 0, h]) for (const bz of [-h, 0, h]) if (bx || bz) bars.push([bx, bz]);
      const mid = (lo + hi) / 2, bow = (bx, bz, y, i) => { const L = Math.hypot(bx, bz), t = Math.sin(Math.PI * Math.max(0, Math.min(1, (y - lo) / (hi - lo)))), A = (.028 + (i % 3) * .013) * t, kink = .018 * t * Math.sin(i * 2.1);
        return [bx + bx / L * A - bz / L * kink, y, bz + bz / L * A + bx / L * kink]; };
      bars.forEach(([bx, bz], i) => k.tube([lo - .12, lo, lo + .11, mid - .02, hi - .1, hi, hi + .12].map((y) => bow(bx, bz, y, i)), .009, k.M.steel()));
      const ring = (y) => [[h, h], [0, h], [-h, h], [-h, 0], [-h, -h], [0, -h], [h, -h], [h, 0]].map(([bx, bz]) => { const i = bars.findIndex(([x, z]) => x === bx && z === bz); return bow(bx, bz, y, i); });
      k.tube(ring(lo + .1), .006, k.M.steel(), true);
      const open = ring(hi - .13); open.push([open[7][0] + .08, open[7][1] + .02, open[7][2] + .04]); open.unshift([open[0][0] + .07, open[0][1] - .03, open[0][2] - .03]);  // burst open on the side in view, its hooks out
      k.tube(open, .006, k.M.steel());
      // the floor: the crushed concrete and its dust
      k.patch(.12, .25, .85, '178,172,160', .7);
      k.chunks({x: .12, z: .38, r: .62, n: 48, seed: 11, s: [.025, .13]}); k.chunks({x: -.3, z: .1, r: .3, n: 12, seed: 19, s: [.02, .06]});
      return {pos: [1.2, 1.08, 1.85], at: [.02, .66, 0], fov: 50, sun: [5, 7, 9]};
    },
    xcol(k) {  // D4: an X crack through a concrete column: two diagonal cracks crossing, going on round the corner; where they
      // cross the cover has fallen off and the bars and ties are bare; its pieces on the floor below
      k.room({w: 5, d: 4, wall: 'plaster', ceiling: true}); k.lamp(-1.4, 2.55, -1);
      const C = .45, Hc = 2.41, con = k.surf('concrete');
      const front = k.face(C, Hc, {seed: 23})
        .crack([-.03, 1.8], [.48, .98], .022, {branches: 1, jag: .28}).crack([.48, 1.78], [-.03, 1.0], .02, {branches: 1, jag: .28})
        .crack([.1, 2.02], [.36, 1.74], .005, {jag: .3}).crack([.12, .92], [.4, .66], .005, {jag: .3})
        .spall([[.1, 1.38], [.15, 1.49], [.23, 1.55], [.32, 1.48], [.36, 1.37], [.31, 1.26], [.22, 1.21], [.14, 1.27]], {bars: [.225], ties: [1.3, 1.46]});
      const side = k.face(C, Hc, {seed: 29})
        .crack([-.01, 1.03], [.34, .66], .019, {branches: 1, jag: .28}).crack([-.01, 1.73], [.36, 2.06], .018, {branches: 1, jag: .28});
      k.pbox(C, Hc, C, 0, Hc / 2, 0, [side.mat(), con, con, con, front.mat(), con]);
      k.box(5.4, .42, .32, 0, 2.62, 0, con);
      k.chunks({x: .1, z: .48, r: .32, n: 22, seed: 4, s: [.02, .085]}); k.chunks({x: .45, z: .2, r: .16, n: 7, seed: 9, s: [.02, .05]}); k.patch(.12, .4, .5, '178,172,160', .45);
      return {pos: [1.05, 1.32, 2.75], at: [.02, 1.14, 0], fov: 50, sun: [5, 7, 9]};
    },
    loose(k) {
      k.ground('paving'); k.street(10);
      k.block({floors: 3, color: 0xcfc3a6, parapet: false});
      const wall = k.surf('plaster', {color: 0xcfc3a6}), top = 9;
      k.box(8.3, .9, .14, 0, top + .45, -3.58, wall); k.box(.14, .9, 7.3, 4.08, top + .45, 0, wall); k.box(.14, .9, 7.3, -4.08, top + .45, 0, wall);
      const piv = k.group(); piv.position.set(0, top, 3.58); k.box(8.3, .9, .2, 0, .45, 0, k.surf('brick'), piv); piv.rotation.x = .75;
      k.rubble(1.2, 5.6, .9, 12, 7, k.surf('brick'));
      const zone = k.box(9, .02, 3, 0, .02, 5.2, k.plain(0xd8283b, {transparent: true, opacity: .28})); zone.castShadow = false;
      k.person(-1.2, 5.6, {ry: .6});
      return {pos: [12, 4.5, 19], at: [0, 6, 2], fov: 34};
    },
    danger(k) {  // D7, D8: what makes it unsafe now: the room under brown water, a cable torn out of the electric box with
      // its live end sparking over the water, the gas bottle's hose off the cooker
      const r = k.room({w: 5, d: 4, h: 2.8, wall: 'plaster', ceiling: true}), T = k.T, lv = .3, X = -r.w / 2, Z = -r.d / 2;
      k.flood(lv, r.w + .4, r.d + .4);
      const wet = k.plain(0x6a604c, {roughness: 1, transparent: true, opacity: .42});  // the walls wet above it
      k.box(r.w, .16, .004, 0, lv + .08, Z + .003, wet).castShadow = false; k.box(.004, .16, r.d, X + .003, lv + .08, 0, wet).castShadow = false;
      // the electric box on the left wall: open, its cover hanging, the wires out of it
      const ez = -.85, ey = 1.55;
      k.box(.12, .46, .36, X + .06, ey, ez, k.plain(0xdedbd3, {roughness: .5}));
      k.box(.004, .4, .3, X + .122, ey, ez, k.plain(0x26282a));
      for (let i = 0; i < 6; i++) k.box(.03, .08, .035, X + .12, ey + .07, ez - .11 + i * .045, k.plain(i === 2 ? 0x1e1f20 : 0xf1f0ea, {roughness: .4}));
      const lid = k.group(); lid.position.set(X + .125, ey, ez - .18); lid.rotation.y = 2.6; lid.rotation.z = .12; k.box(.012, .44, .34, 0, -.02, .17, k.plain(0xdedbd3, {roughness: .5}), lid);
      const wire = (col, pts, r = .011) => k.tube(pts, r, k.plain(col, {roughness: .45}));
      wire(0xc0281e, [[X + .12, ey - .12, ez - .02], [X + .26, ey - .3, ez + .05], [X + .42, 1.0, ez + .18], [X + .5, .62, ez + .26], [X + .52, lv + .1, ez + .3]]);
      wire(0x18191a, [[X + .12, ey - .1, ez + .04], [X + .3, ey - .28, ez + .14], [X + .33, 1.05, ez + .3], [X + .3, .82, ez + .38]]);
      wire(0x2c5fb0, [[X + .12, ey - .14, ez - .08], [X + .2, ey - .4, ez - .1], [X + .14, ey - .62, ez - .2], [X + .1, ey - .66, ez - .3]], .009);
      wire(0xc9b021, [[X + .12, ey + .12, ez], [X + .22, ey + .24, ez + .12], [X + .16, ey + .02, ez + .26], [X + .24, ey - .2, ez + .3]], .009);
      const cu = k.plain(0xd08a4a, {roughness: .3, metalness: .7});
      k.tube([[X + .3, .82, ez + .38], [X + .29, .78, ez + .4]], .006, cu); k.tube([[X + .52, lv + .1, ez + .3], [X + .52, lv + .06, ez + .31]], .006, cu);
      // the spark at the live end, just over the water, and its rings on the water
      const sx = X + .52, sy = lv + .055, sz = ez + .31, hot = k.plain(0xfff2c0, {emissive: 0xffd77a, emissiveIntensity: 5});
      k.glow(sx, sy, sz, .95); k.glow(sx, sy, sz, .28, '255,250,225');
      for (let i = 0; i < 12; i++) { const a = i * 2.4, e = (i % 4) * .4 - .5, L = .05 + (i % 3) * .045, ray = new T.Mesh(new T.BoxGeometry(L, .005, .005), hot);
        ray.position.set(sx + Math.cos(a) * Math.cos(e) * L * .6, sy + Math.abs(Math.sin(e)) * L * .7, sz + Math.sin(a) * Math.cos(e) * L * .6); ray.rotation.set(0, -a, e); k.scene.add(ray); }
      for (const [r0, op] of [[.09, .6], [.18, .4], [.28, .25], [.4, .14]]) { const ring = new T.Mesh(new T.RingGeometry(r0, r0 + .012, 40), k.plain(0xf3efe0, {transparent: true, opacity: op})); ring.rotation.x = -Math.PI / 2; ring.position.set(sx, lv + .003, sz); k.scene.add(ring); }
      // the cooker against the back wall, in the water; the gas bottle beside it, its hose come off and hanging loose
      const cx = -1.15, white = k.plain(0xeeeeea, {roughness: .35});
      k.box(.6, .86, .56, cx, .43, Z + .3, white); k.box(.6, .03, .56, cx, .875, Z + .3, k.plain(0x2b2c2e, {roughness: .4}));
      for (const [dx, dz] of [[-.14, -.13], [.14, -.13], [-.14, .13], [.14, .13]]) { const b = new T.Mesh(new T.CylinderGeometry(.075, .075, .025, 20), k.plain(0x161616)); b.position.set(cx + dx, .9, Z + .3 + dz); k.scene.add(b); }
      for (let i = 0; i < 4; i++) { const kn = new T.Mesh(new T.CylinderGeometry(.022, .022, .03, 14), k.plain(0x2b2c2e)); kn.rotation.x = Math.PI / 2; kn.position.set(cx - .2 + i * .13, .78, Z + .59); k.scene.add(kn); }
      const bx = -.45, bz = Z + .3, orange = k.plain(0xe0661f, {roughness: .35, metalness: .1});
      const body = new T.Mesh(new T.CylinderGeometry(.15, .15, .5, 28), orange); body.position.set(bx, .25, bz); k.scene.add(body);
      const dome = new T.Mesh(new T.SphereGeometry(.15, 28, 10, 0, 6.283, 0, Math.PI / 2), orange); dome.position.set(bx, .5, bz); k.scene.add(dome);
      const collar = new T.Mesh(new T.TorusGeometry(.085, .016, 8, 24), orange); collar.rotation.x = Math.PI / 2; collar.position.set(bx, .66, bz); k.scene.add(collar);
      const valve = new T.Mesh(new T.CylinderGeometry(.035, .04, .08, 14), k.plain(0x8d9196, {roughness: .3, metalness: .7})); valve.position.set(bx, .66, bz); k.scene.add(valve);
      k.tube([[bx, .7, bz], [bx + .06, .8, bz + .1], [bx + .22, .74, bz + .26], [bx + .33, .52, bz + .32], [bx + .38, .4, bz + .36]], .013, k.plain(0xc98a2c, {roughness: .6}));
      k.tube([[bx + .38, .4, bz + .36], [bx + .385, .37, bz + .365]], .017, k.plain(0x8d9196, {roughness: .3, metalness: .7}));
      // things floating
      const plank = k.box(.7, .035, .13, .35, lv + .012, -.2, k.M.wood()); plank.rotation.y = .6;
      const bucket = new T.Mesh(new T.CylinderGeometry(.13, .1, .22, 20, 1, true), k.plain(0x2f74b8, {roughness: .5, side: T.DoubleSide})); bucket.position.set(-.3, lv + .05, .55); bucket.rotation.set(.5, 0, .3); k.scene.add(bucket);
      return {pos: [.55, 1.5, 1.05], at: [-1.55, .78, -1.2], fov: 50, sun: [4, 6, 8]};
    },
  },
  past: {  // D255: each answer's sign large and plain, in a street with neighbours
    added(k) {  // two old floors, a new one in bare brick on top, and the next one begun: posts with their bars out
      k.ground('paving'); k.street(9); k.town({bf: 3});
      k.block({floors: 2, wall: 'plasterOld', color: 0xd9c7a6, parapet: false});
      const g = k.group(); g.position.y = 6; k.block({floors: 1, wall: 'brick', parent: g, parapet: false, windows: false});
      const g2 = k.group(); g2.position.y = 9; k.block({floors: 1, parent: g2, parapet: false, windows: false, faces: [], rebar: true, fh: 1.4});
      k.box(.06, 4.2, .5, 4.35, 8.4, 2.6, k.M.wood()); for (let i = 0; i < 9; i++) k.box(.08, .05, .5, 4.4, 6.6 + i * .45, 2.6, k.M.wood());  // a ladder
      k.person(1.2, 1.8, {y: 9.2, shirt: 0x3d6e8f, pants: 0x3a3a3a, skin: 0x8a5a3c, hold: 'block', ry: .4});
      k.person(6.4, 5.6, {shirt: 0x8f3d3d, pants: 0x2f3440, skin: 0x7a4e33, ry: -.6});
      return {pos: [15, 9.5, 20], at: [0, 5.6, 0], fov: 34};
    },
    openfloor(k) {  // the ground floor gone to thin posts: cars and a motorbike under the floors above
      k.ground('paving'); k.street(9); k.town();
      k.block({floors: 3, fh: 3.2, color: 0xd2c7b3, open: true, door: false, cw: .24});
      k.car(-1.6, .6, {color: 0x6f7b85}); k.car(2.3, -1.4, {color: 0xb23a2e, ry: .1});
      k.person(4.8, 4.6, {shirt: 0xd8b24a, pants: 0x30343c, skin: 0x7a4e33, ry: -.4});
      return {pos: [14, 6, 18], at: [0, 3.4, 0], fov: 33};
    },
    quake(k) {  // X cracks on both faces, the parapet thrown down, the pavement split
      k.ground('paving'); k.street(9); k.town({pole: false});
      k.block({floors: 3, color: 0xd8ccb2, parapet: false});
      const wall = k.surf('plaster', {color: 0xd8ccb2});
      k.box(8.3, .9, .14, -2.4, 9.45, -3.58, wall); k.box(.14, .9, 7.3, -4.08, 9.45, 0, wall); k.box(3.2, .9, .14, -2.6, 9.45, 3.58, wall);  // what is left of the parapet
      for (const [x, y, s] of [[-.75, 1.4, 2], [.75, 1.4, 5], [-.75, 4.4, 7], [.75, 4.4, 11]]) { k.crack([x - .55, y + 1.1, 3.55], [x + .55, y - 1.1, 3.55], {seed: s, w: .13}); k.crack([x + .55, y + 1.1, 3.55], [x - .55, y - 1.1, 3.55], {seed: s + 1, w: .13}); }
      for (const [z, y, s] of [[-1.2, 1.4, 21], [1.2, 4.4, 23]]) { k.crack([4.05, y + 1.1, z - .6], [4.05, y - 1.1, z + .6], {n: [1, 0, 0], seed: s, w: .12}); k.crack([4.05, y + 1.1, z + .6], [4.05, y - 1.1, z - .6], {n: [1, 0, 0], seed: s + 1, w: .12}); }
      k.chunks({n: 26, x: 1.8, z: 5.2, r: 2.2, s: [.12, .45], m: wall, seed: 5});  // the parapet, broken on the pavement
      k.crack([-9, .01, 8.5], [9, .01, 5.6], {n: [0, 1, 0], seed: 31, w: .22, depth: 6});  // the ground split
      k.person(7.2, 7.2, {shirt: 0x3d6e8f, pants: 0x30343c, skin: 0x8a5a3c, ry: .9, step: .35, left: [.6, .5, .4, 0], right: [.3, .3, .2, 0]});
      return {pos: [13, 7, 19], at: [0, 4, 1.5], fov: 34};
    },
    heavier(k) {  // D256: the weight itself: the roof loaded with water tanks, bricks and sacks, big red arrows pressing down on it,
      // the floors under it bending a little and cracked where the load comes down
      k.ground('paving'); k.street(9);
      k.block({floors: 3, color: 0xd9cfbf, parapet: false});
      const top = 9, steel = k.plain(0x55595e, {metalness: .6, roughness: .45});
      k.box(3.4, .12, 2.2, -1.9, top + 1.0, -1.6, steel); for (const [x, z] of [[-3.5, -2.6], [-.3, -2.6], [-3.5, -.6], [-.3, -.6]]) k.box(.1, 1, .1, x, top + .5, z, steel);  // the tank stand
      for (const [x, z] of [[-2.8, -2.1], [-1.0, -2.1], [-2.8, -1.1], [-1.0, -1.1]]) k.tank(x, top + 1.06, z);
      for (let i = 0; i < 3; i++) for (let l = 0; l < 3; l++) k.box(1.1, .45, .9, 1.4 + i * 1.15, top + .23 + l * .46, -1.8, k.surf('brick'));  // pallets of bricks
      const sack = k.plain(0xd6c7a1, {roughness: 1}); for (let i = 0; i < 4; i++) for (let l = 0; l < 3; l++) k.box(.85, .3, .55, -2.9 + i * .9, top + .16 + l * .31, 1.6, sack);
      k.box(1.6, 1.1, 1.2, 2.3, top + .55, 1.4, k.surf('concrete'));  // a block of concrete
      const red = k.plain(0xe0483e, {emissive: 0xe0483e, emissiveIntensity: .35, roughness: .5});
      const arrow = (x, z, y0, L) => { const sh = new k.T.Mesh(new k.T.CylinderGeometry(.16, .16, L, 16), red); sh.position.set(x, y0 + .7 + L / 2, z); k.scene.add(sh);
        const hd = new k.T.Mesh(new k.T.ConeGeometry(.45, .8, 20), red); hd.rotation.x = Math.PI; hd.position.set(x, y0 + .4, z); k.scene.add(hd); };
      arrow(-1.9, -1.6, top + 2.4, 1.6); arrow(2.5, -1.8, top + 1.5, 1.8); arrow(-1.5, 1.6, top + 1.0, 1.8); arrow(2.3, 1.4, top + 1.2, 1.6);
      k.crack([-1.2, 8.7, 3.57], [-.4, 6.6, 3.57], {seed: 14, w: .1}); k.crack([1.6, 8.7, 3.57], [.9, 6.8, 3.57], {seed: 15, w: .09});  // where the load comes down
      k.person(5.4, 5.6, {shirt: 0x5c7a3a, pants: 0x30343c, skin: 0x7a4e33, hair: 0x1d1a18, ry: -.6, right: [1.6, .2, .2, 0]});
      return {pos: [12, 15, 17], at: [0, 7.8, 0], fov: 40, shadow: 24};
    },
    damaged(k) {  // fire at the top (flames, soot), a window blown out in the middle, the flood's brown line below
      k.ground('paving'); k.street(9); k.town({pole: false});
      k.block({floors: 3, color: 0xd5cdbd});
      k.hole(-1.33, 7.55, 3.55); k.soot(-1.33, 9.0, 3.72, 3.0, 3.4); k.fire(-1.33, 7.5, 3.75, 1.35);
      k.hole(1.33, 7.55, 3.55); k.soot(1.33, 8.9, 3.72, 2.0, 2.6);
      k.hole(1.33, 4.55, 3.55, 1.2, 1.3, {shards: true}); k.crack([.5, 6, 3.56], [-.3, 3.6, 3.56], {seed: 4, w: .1});
      k.floodline(0, 0, 3.62, 8.2, 1.2); k.floodline(4.12, 0, 0, 7.2, 1.2, Math.PI / 2);
      k.water(0, .03, 6.5, 16, 5, k.plain(0x6f6648, {roughness: .1, metalness: .4, transparent: true, opacity: .8}));
      k.box(4.2, .04, 1.4, -.6, .02, 4.4, k.M.dark());  // mud left by the water
      return {pos: [12, 6.3, 19], at: [0, 4.4, 1.5], fov: 34};
    },
    opened(k) {  // two rooms made one: the wall between broken out, its brick ends raw, the rubble and the hammer still there
      const r = k.room({w: 6, d: 4, h: 2.8, wall: 'plaster', back: false});
      const wall = k.surf('plaster'), bri = k.surf('brick');
      k.box(1.3, 2.8, .2, -2.4, 1.4, -2.1, wall); k.box(1.1, 2.8, .2, 2.5, 1.4, -2.1, wall); k.box(3.6, .45, .2, .05, 2.58, -2.1, wall);
      k.box(.12, 2.35, .21, -1.69, 1.17, -2.1, bri); k.box(.12, 2.35, .21, 1.89, 1.17, -2.1, bri);  // the raw brick at the cut
      k.box(6.4, 2.8, .2, 0, 1.4, -5.3, k.surf('plaster', {color: 0xd8d0c0})); k.box(6.4, .1, 3.2, 0, -.05, -3.6, k.surf('floor'));
      k.box(1.2, .8, .5, -1.6, .4, -4.9, k.M.wood()); k.box(.9, 1.6, .04, 1.6, 1.4, -5.19, k.plain(0x8aa0ad));  // the room behind: a chest, a picture
      k.rubble(.1, -1.3, 1.0, 34, 17, wall); k.chunks({n: 18, x: .1, z: -1.6, r: .9, s: [.05, .14], m: bri, seed: 12}); k.patch(.1, -1.3, 1.6, '200,192,178', .6);
      const h = k.group(); h.position.set(1.2, .05, -.6); h.rotation.set(0, .5, Math.PI / 2); k.box(.05, 1, .05, 0, 0, 0, k.M.wood(), h); k.box(.12, .12, .3, 0, .5, 0, k.plain(0x3a3d40, {metalness: .6, roughness: .4}), h);
      k.lamp(.2, 2.5, -.4); r;
      return {pos: [2.2, 1.7, 3.2], at: [-.1, 1.2, -2], fov: 48, sun: [6, 9, 10], shadow: 9};
    },
  },
  age: {
    fresh(k) {  // D255: new: clean white walls, big glass, a balcony rail, a young tree, a new car
      k.ground('paving'); k.street(9); const b = k.block({floors: 3, color: 0xf6f4ef}); k.tree(-6.5, 3, 4.2); k.car(8.8, 1.8, {color: 0x2f5d8a, ry: -.25});
      for (const y of [3, 6]) { k.box(7.6, .05, .05, 0, y + 1.05, 3.75, k.plain(0x9aa4aa, {metalness: .6, roughness: .3})); k.box(7.6, .9, .03, 0, y + .55, 3.74, k.plain(0xbfd6e0, {transparent: true, opacity: .45, roughness: .1})); }
      k.ac(3.1, 4.6, 3.55); k.person(-2.8, 5.4, {shirt: 0x3d6e8f, pants: 0x30343c, skin: 0x8a5a3c, hair: 0x1d1a18, ry: .3}); b;
      return {pos: [14, 7, 18], at: [0, 4, 0], fov: 32}; },
    old(k) {  // D255: old: stained and broken plaster, the brick showing through, rust running, wires everywhere
      k.ground('paving'); k.street(9); k.block({floors: 2, wall: 'plasterRuin', fh: 3.4, color: 0xc9b896});
      const bri = k.surf('brick'); for (const [x, y, w, h] of [[-2.6, 1.0, 1.4, .8], [2.2, 4.9, 1.1, .7], [3.0, .5, .9, .6], [-.4, 5.9, .8, .5]]) k.box(w, h, .03, x, y, 3.56, bri);
      for (const x of [-3.4, .9, 3.6]) k.box(.08, 1.6, .02, x, 2.0, 3.58, k.plain(0x7a4a2c, {transparent: true, opacity: .55}));  // rust running from the bars
      k.crack([-.9, 6.1, 3.57], [-.5, 3.8, 3.57], {seed: 5, w: .1}); k.crack([2.9, 3.2, 3.57], [3.4, 1.4, 3.57], {seed: 9, w: .08});
      for (const dy of [0, .25, .45]) k.tube([[-4.3, 6.2 + dy, 3.7], [-1, 5.7 + dy, 3.75], [2, 6 + dy, 3.7], [4.3, 5.6 + dy, 3.72]], .015, k.M.dark());
      k.person(5.5, 5.4, {shirt: 0x8f3d3d, pants: 0x3a3a3a, skin: 0x7a4e33, hair: 0x1d1a18, ry: -.5});
      return {pos: [14, 6.5, 18], at: [0, 3.6, 0], fov: 32}; },
  },
  built: {
    firm(k) {  // a company, with an expert and drawings: the expert in a white helmet reads the plan, a site worker
      // in his vest points at the frame going up, behind them the crane, the fence and the site office
      k.ground('soil'); const con = k.surf('concrete'), yel = k.plain(0xd9a52a, {roughness: .5});
      k.block({floors: 4, wall: 'plaster', faces: [], windows: false, door: false, parapet: false, rebar: true, z: -3});
      k.box(.8, 16, .8, -7.5, 8, -7, yel); k.box(18, .7, .7, -3.5, 15.6, -7, yel); k.box(6, .7, .7, -12.5, 15.6, -7, yel); k.box(1.4, 1.6, 1.4, -13, 14.6, -7, con);
      for (let x = -8; x <= 8; x += 2) k.box(.06, 2, .06, x, 1, 3.4, k.plain(0x8c9399)); k.box(16, 1.3, .03, 0, 1.25, 3.4, k.plain(0x3f6f8f));
      k.box(6, 2.6, 2.4, 9, 1.3, 1, k.plain(0xeeeeee, {roughness: .6})); k.box(1.2, 2, .05, 7.6, 1.1, 2.22, k.M.wood());
      k.person(1.0, 6.6, {ry: .5, helmet: 0xf4f4f0, shirt: 0x6f8fb3, pants: 0x2c3440, skin: 0xa87a5a, vest: 0xc8e03a, hold: 'plan', left: [1.05, .12, .55, .35], right: [1.05, .12, .55, .35]});
      k.person(2.3, 7.1, {ry: -1.9, helmet: true, shirt: 0x8b8f93, pants: 0x3b3f45, skin: 0x8c5f43, vest: 0xf07a1e, right: [2.1, .1, .05, 0], left: [.1, .1, .2, 0]});
      return {pos: [4.6, 1.75, 11.6], at: [.4, 2.5, 4.2], fov: 50, shadow: 22};
    },
    mason(k) {  // a local builder, no drawings: alone at a block wall going up crooked, its courses uneven, a part
      // leaning; blocks and a bucket lying about; no plan anywhere; he shrugs
      k.ground('soil'); const blk = k.surf('block');
      k.box(3.2, 1.2, .2, -1.3, .6, -.6, blk); k.box(2.4, .8, .2, 1.5, .4, -.6, blk);
      const lean = k.box(2.6, 1.6, .2, -1.2, .8, -.62, blk); lean.position.y = 1.47; lean.rotation.z = .06; lean.scale.y = .38;
      const side = k.box(.2, 1.4, 3, -2.95, .7, .8, blk); side.rotation.y = .06;
      k.box(.2, .9, 2.2, 2.8, .45, .5, blk).rotation.y = -.1;
      for (const [x, z, r] of [[1.6, 1.5, .3], [2.1, 1.9, 1.2], [-.4, 2.2, .7], [.5, 2.6, 2.1], [2.4, 1.2, .1]]) { const b = k.box(.4, .2, .2, x, .1, z, blk); b.rotation.y = r; }
      for (let i = 0; i < 6; i++) k.box(.4, .2, .2, -2.1 + (i % 3) * .42, .1 + Math.floor(i / 3) * .2, 2.4, blk);
      const sand = new k.T.Mesh(new k.T.ConeGeometry(.8, .6, 18), k.plain(0xc9ad7c)); sand.position.set(-1.9, .3, 1.5); sand.castShadow = sand.receiveShadow = true; k.scene.add(sand);
      const bucket = new k.T.Mesh(new k.T.CylinderGeometry(.14, .11, .26, 16), k.plain(0x2f2f2f, {roughness: .6})); bucket.position.set(1.2, .13, 1.9); bucket.rotation.z = 1.4; k.scene.add(bucket);
      k.person(.35, 1.45, {ry: .25, shirt: 0x9a6b4a, pants: 0x4a4f55, skin: 0x9c6b4c, hair: 0x1d1a17, left: [.15, .32, 1.35, -.55], right: [.15, .32, 1.35, -.55]});
      return {pos: [2.6, 1.75, 6.4], at: [-.1, 1.0, .5], fov: 42, shadow: 10};
    },
    family(k) {  // the family, with friends: a small brick house going up, everyone working; a man carries a block, a
      // woman hands up a brick, a child brings a bucket, a friend shovels sand
      k.ground('soil');
      k.block({w: 6, d: 5, floors: 1, wall: 'brick', rebar: true, parapet: false});
      const sand = new k.T.Mesh(new k.T.ConeGeometry(1.2, .9, 20), k.plain(0xc9ad7c)); sand.position.set(4.6, .45, 3.4); sand.castShadow = sand.receiveShadow = true; k.scene.add(sand);
      for (let i = 0; i < 8; i++) k.box(.9, .4, .5, -4.6 + (i % 2) * .95, .2 + Math.floor(i / 2) * .41, 3.4, k.surf('brick'));
      k.person(-2.4, 4.6, {ry: .6, shirt: 0xb34a3c, pants: 0x3a4660, skin: 0x8c5f43, hair: 0x1d1a17, hold: 'block', left: [1.15, .1, 1.0, .5], right: [1.15, .1, 1.0, .5], step: .2});
      k.person(-.6, 5.1, {ry: -.5, h: 1.62, shirt: 0xd9b53a, pants: 0x4b4a5a, skin: 0x8c5f43, hair: 0x231b16, hold: 'brick', right: [1.3, .1, .4, 0], left: [.1, .12, .3, 0]});
      k.person(.9, 5.6, {ry: -.3, h: 1.15, shirt: 0x3c8f7a, pants: 0x2f3f5a, skin: 0x8c5f43, hair: 0x1d1a17, hold: 'bucket', right: [.05, .12, .1, 0], step: .25});
      k.person(3.4, 4.3, {ry: -1.2, shirt: 0xe8e2d4, pants: 0x55504a, skin: 0x9c6b4c, hair: 0x5b5048, hold: 'shovel', left: [.75, .1, .9, .55], right: [.6, .15, .5, .45]});
      k.person(1.9, 3.1, {ry: Math.PI - .3, shirt: 0x5a6f9a, pants: 0x30343a, skin: 0x8c5f43, hair: 0x1d1a17, left: [1.6, .2, .2, 0], right: [1.6, .2, .2, 0]});
      return {pos: [4.4, 2.2, 10.2], at: [-.2, 1.3, 3.8], fov: 46, shadow: 12};
    },
    aid(k) {  // the government or an aid group: the town hall with its flag behind, and in front the row of the same
      // small houses it had built
      k.ground('paving'); k.street(6.5, 6);
      const W = 0xe9e4d8, white = k.plain(W, {roughness: .7}), hallZ = -9;
      k.block({w: 16, d: 7, floors: 2, fh: 3.6, color: W, z: hallZ, door: false});
      for (let i = 0; i < 4; i++) { const c = new k.T.Mesh(new k.T.CylinderGeometry(.32, .36, 6.4, 18), white); c.position.set(-2.7 + i * 1.8, 3.2, hallZ + 4.6); c.castShadow = c.receiveShadow = true; k.scene.add(c); }
      k.box(7.2, .6, 2.2, 0, 6.7, hallZ + 4.4, white);
      const tri = new k.T.Shape([new k.T.Vector2(-3.8, 0), new k.T.Vector2(3.8, 0), new k.T.Vector2(0, 1.7)]), ped = new k.T.Mesh(new k.T.ExtrudeGeometry(tri, {depth: 2.2, bevelEnabled: false}), white);
      ped.position.set(0, 7, hallZ + 3.3); ped.castShadow = true; k.scene.add(ped);
      for (let i = 0; i < 3; i++) k.box(7.6 - i * .4, .18, 1.2 - i * .3, 0, .09 + i * .18, hallZ + 6.1 - i * .3, k.surf('concrete'));
      k.box(1.6, 2.6, .06, 0, 1.3, hallZ + 3.56, k.M.wood());
      k.box(.1, 11, .1, 9.5, 5.5, hallZ + 5, k.plain(0xb9bcc0, {metalness: .6, roughness: .4}));
      const flag = k.box(2.2, 1.4, .03, 10.65, 10.2, hallZ + 5, k.plain(0x3f86c9, {roughness: .7})); flag.rotation.y = .12;
      for (let i = 0; i < 3; i++) k.block({x: 7.5 + i * 6.5, z: 1.5 - i * 1.2, w: 5.4, d: 5, floors: 1, color: 0xdfe3e0, fh: 3.1, parapet: false});
      k.person(3.5, 3.6, {ry: -.6, shirt: 0x3f86c9, pants: 0x2c3440, skin: 0x8c5f43, hold: 'plan', left: [1.05, .12, .55, .35], right: [1.05, .12, .55, .35]});
      return {pos: [11, 5.2, 24], at: [1.5, 4.2, -3], fov: 42, shadow: 26};
    },
  },
  upper: {
    same(k) { k.ground('paving'); k.block({floors: 4, color: 0xd6ccb7}); return {pos: [15, 9, 20], at: [0, 5.5, 0], fov: 32}; },
    less(k) { k.ground('paving'); k.block({w: 10, d: 8, floors: 2, color: 0xd6ccb7}); const g = k.group(); g.position.set(-1, 6, -1); k.block({w: 6, d: 5, floors: 2, color: 0xd6ccb7, parent: g, door: false}); return {pos: [16, 10, 21], at: [0, 5.5, 0], fov: 32}; },
    out(k) { k.ground('paving'); k.street(7); k.block({w: 8, d: 5, z: -1, floors: 1, color: 0xd6ccb7}); const g = k.group(); g.position.set(0, 3, .5); k.block({w: 8, d: 8, floors: 3, color: 0xd6ccb7, parent: g, door: false}); k.person(2, 4.2); k.person(5.5, 6.2, {ry: -.8}); return {pos: [19, 5, 10], at: [0, 5.2, 1.5], fov: 34}; },
    tower(k) { k.ground('paving'); k.block({w: 16, d: 12, floors: 1, fh: 3.6, color: 0xcdd3d3}); const g = k.group(); g.position.y = 3.6; k.block({w: 6, d: 6, floors: 6, color: 0xcdd3d3, parent: g, door: false}); return {pos: [24, 15, 30], at: [0, 9, 0], fov: 32, shadow: 26}; },
    steps(k) { k.ground('paving'); k.block({w: 12, d: 9, floors: 1, color: 0xd6ccb7}); let g = k.group(); g.position.set(-1.5, 3, -1.5); k.block({w: 9, d: 6, floors: 1, color: 0xd6ccb7, parent: g, door: false}); g = k.group(); g.position.set(-3, 6, -3); k.block({w: 6, d: 3, floors: 1, color: 0xd6ccb7, parent: g, door: false}); return {pos: [18, 11, 22], at: [0, 3.5, 0], fov: 32}; },
  },
  flats: {  // D255: how many homes, as four sizes of building in the same street
    one(k) { k.ground('paving'); k.street(8); k.block({w: 6, d: 6, floors: 1, fh: 3, color: 0xe2d3b5}); k.tree(-5, 2.5, 4.5); k.person(3.6, 4.6, {shirt: 0x3d6e8f, pants: 0x30343c, skin: 0x8a5a3c, hair: 0x1d1a18, ry: -.4}); return {pos: [11, 5, 14], at: [0, 1.8, 0], fov: 34}; },
    few(k) { k.ground('paving'); k.street(9); k.block({w: 9, d: 7, floors: 2, color: 0xd9cdb4}); k.ac(2.4, 4.5, 3.55); k.person(5.2, 5.2, {shirt: 0x8f3d3d, pants: 0x30343c, skin: 0x7a4e33, hair: 0x1d1a18, ry: -.5}); return {pos: [14, 6, 18], at: [0, 3, 0], fov: 32}; },
    some(k) { k.ground('paving'); k.street(9); k.block({w: 11, d: 8, floors: 5, color: 0xcfd6d4}); for (const y of [4.5, 7.5, 10.5]) k.ac(-3.2, y, 4.05); return {pos: [20, 11, 26], at: [0, 7, 0], fov: 34, shadow: 26}; },
    many(k) { k.ground('paving'); k.street(12); k.block({x: -5, w: 10, d: 9, floors: 8, color: 0xd9cfbf}); k.block({x: 8, z: -3, w: 10, d: 9, floors: 6, color: 0xc6ced0}); return {pos: [26, 16, 34], at: [1, 10, 0], fov: 36, shadow: 32}; },
  },
  others: {
    next(k) {  // D255: the cracked wall and the one beside it, in a lived-in room
      const r = k.room({w: 5, d: 4, wall: 'plaster', ceiling: true}); k.furnish(r, {sx: .9, table: false}); k.lamp(.2, 2.5, -.4);
      k.crack([-1.2, 2.5, -1.99], [-.5, .1, -1.99], {seed: 3, w: .06}); k.crack([-2.49, 2.4, -.9], [-2.49, .5, .5], {n: [1, 0, 0], seed: 8, w: .06}); return P3_ROOM_CAM; },
    floor(k) {  // D255: many cracks in one room
      const r = k.room({w: 7, d: 4, wall: 'plaster', ceiling: true}); k.furnish(r, {sx: 1.2, sofa: false}); k.lamp(-.6, 2.5, -.4);
      for (const [x, s] of [[-2.4, 2], [-.6, 5], [1.2, 9], [2.6, 13]]) k.crack([x, 2.6, -1.99], [x + .5, .3, -1.99], {seed: s, w: .06, branches: 1});
      k.crack([-3.49, 2.3, -.9], [-3.49, .8, .7], {n: [1, 0, 0], seed: 4, w: .06}); return {pos: [2.4, 1.7, 3.8], at: [-.8, 1.3, -1.4], fov: 50, sun: [6, 9, 10], shadow: 9}; },
    floors(k) {  // D255: a crack on every floor, each with its red ring of attention
      k.ground('paving'); k.street(9); k.block({floors: 3, color: 0xd9cdb4});
      for (const [x, y, s] of [[-.95, 2.6, 2], [.55, 5.6, 6], [-.9, 8.5, 9]]) k.crack([x, y, 3.57], [x + .45, y - 2.1, 3.57], {seed: s, w: .15});
      k.person(5.8, 5.6, {shirt: 0x5c7a3a, pants: 0x30343c, skin: 0x8a5a3c, hair: 0x1d1a18, ry: -.6, right: [1.3, .2, .2, 0]});
      return {pos: [12, 6.5, 19], at: [0, 4.5, 1], fov: 32}; },
    outside(k) {  // D255: the cracks on the outer walls, seen from the street
      k.ground('paving'); k.street(9); k.block({floors: 2, color: 0xcfd3cf});
      k.crack([4.07, 5.4, -1.5], [4.07, 3.1, .8], {n: [1, 0, 0], seed: 3, w: .15}); k.crack([-.9, 2.7, 3.57], [-.4, .2, 3.57], {seed: 7, w: .15}); k.crack([2.6, 5.6, 3.57], [3.1, 3.6, 3.57], {seed: 12, w: .12});
      k.person(6.8, 5.5, {shirt: 0x8f3d3d, pants: 0x30343c, skin: 0x7a4e33, hair: 0x1d1a18, ry: -.7, right: [1.3, .2, .2, 0]}); return {pos: [14, 5.5, 17], at: [0, 3, 1], fov: 32}; },
  },
  side: {
    inside(k) {  // D255: a crack on the wall of a lived-in room, someone looking at it
      const r = k.room({w: 5, d: 4, wall: 'plaster', color: 0xe6dfcf, ceiling: true}); k.furnish(r, {sx: 1.2, table: false}); k.lamp(.2, 2.5, -.4);
      k.crack([-.8, 2.6, -1.99], [-.2, .3, -1.99], {seed: 3, w: .07, branches: 2}); k.person(.2, -.6, {shirt: 0x3d6e8f, pants: 0x30343c, skin: 0x8a5a3c, hair: 0x1d1a18, ry: -2.6, right: [1.2, .2, .3, 0]}); return P3_ROOM_CAM; },
    outside(k) {  // D255: a crack on the outside wall, someone pointing at it from the street
      k.ground('paving'); k.street(8); k.block({floors: 2, color: 0xd6cab2}); k.crack([.55, 2.7, 3.57], [1.05, .2, 3.57], {seed: 9, w: .15, branches: 2});
      k.person(3.3, 5.3, {shirt: 0xd8b24a, pants: 0x30343c, skin: 0x7a4e33, hair: 0x1d1a18, ry: -.6, right: [1.3, .3, .2, 0]}); return {pos: [11, 4.2, 15], at: [0, 2.6, 2], fov: 32}; },
  },
  ground: {
    flat(k) { k.ground('grass'); k.block({floors: 2, color: 0xd6ccb7}); k.tree(-6, 3, 5); return {pos: [14, 6.5, 18], at: [0, 3.4, 0], fov: 32}; },
    slope(k) {
      // the slope's top: y = .467 + .309 x (a 60 m box turned .3 about its centre)
      const hill = k.box(60, 20, 40, 0, -10, 0, k.surf('grass')); hill.rotation.z = .3; hill.receiveShadow = true;
      const y = (x) => .467 + .309 * x;
      k.block({floors: 2, color: 0xd6ccb7, y: -.5}); k.box(8.4, 1.6, 7.4, 0, -1.3, 0, k.surf('concrete'));
      k.block({x: -12, w: 6, d: 6, floors: 1, color: 0xcbd2d0, y: y(-9) - .3}); k.tree(9.5, 2, 5).position.y = y(9.5); k.tree(14, -3, 6).position.y = y(14);
      return {pos: [3, 5, 27], at: [0, 2.6, 0], fov: 36};
    },
    cut(k) {  // the hill cut straight down behind the building: a raw face of earth and rock, the slope going on above it
      const n = (x, z) => .5 * Math.sin(x * .45 + 1) * Math.sin(z * .38) + .3 * Math.sin(x * 1.3 - z * .9) + .12 * Math.sin(x * 3.1) * Math.sin(z * 2.7);
      const h = (x, z) => { const t = Math.max(0, Math.min(1, (-z - 4.7) / 1.3)), s = t * t * (3 - 2 * t);
        return .04 * n(x, z) + s * (7.2 + .9 * n(x * .7, z)) + Math.max(0, -z - 6) * .32 + s * (1 - s) * 1.6 * n(x * 2.2, z * 1.7); };
      k.terrain(h, 60, 200);
      for (const [x, z, r, sd] of [[-3, -5, .5, 1], [-1.2, -5.2, .35, 2], [2.4, -5, .6, 3], [5.5, -5.1, .45, 4], [-6.5, -5.2, .7, 5]]) k.rock(x, r * .4, z, r, sd);
      for (const [x, z] of [[-9, -12], [-3, -14], [4, -11], [10, -13]]) k.tree(x, z, 5).position.y = h(x, z) - .3;
      k.block({floors: 2, color: 0xd6ccb7}); return {pos: [13, 7.5, 19], at: [0, 3.8, -2], fov: 36};
    },
    top(k) {  // the building on the edge of a drop: the ground breaks off beside it, ten metres down
      const n = (x, z) => .5 * Math.sin(x * .5) * Math.sin(z * .4 + 1) + .25 * Math.sin(x * 1.7 + z * 1.2);
      const edge = (z) => 5.4 + .9 * Math.sin(z * .4) + .4 * Math.sin(z * 1.3 + 2);
      const h = (x, z) => { const t = Math.max(0, Math.min(1, (x - edge(z)) / 2.6)), s = t * t * (3 - 2 * t);
        return .04 * n(x, z) - s * (10 + n(x, z)) + s * (1 - s) * 2.2 * Math.sin(z * 2.1 + x * 1.4) + Math.max(0, x - 18) * .25; };
      k.terrain(h, 70, 200);
      for (const [z, r, sd] of [[-4, .5, 1], [-1, .35, 2], [2.5, .6, 3], [5, .4, 4]]) k.rock(edge(z) - .3, .15, z, r, sd);
      for (const [x, z] of [[14, -6], [17, 3], [21, -2]]) k.tree(x, z, 6).position.y = h(x, z);
      k.block({x: -1.5, floors: 2, color: 0xd6ccb7}); return {pos: [17, 7, 21], at: [2, -1.5, 0], fov: 40};
    },
    low(k) {
      k.ground('soil', 160, -3);
      k.box(60, 3, 8, 0, -1.5, 9, k.surf('soil')); k.street(9, 6);
      k.block({floors: 2, color: 0xd6ccb7, y: -3}); k.car(-2, 9.5, {color: 0x7b8792});
      return {pos: [12, 6, 22], at: [0, 0, 2], fov: 34};
    },
    fill(k) {
      k.ground('mud');
      k.block({floors: 2, color: 0xd6ccb7, y: -.15});
      for (const [x, z, w, d] of [[4, 5, 3, 2], [-4.5, 5.5, 2.4, 1.6], [6.5, -1, 2, 3]]) k.water(x, .03, z, w, d);
      k.rubble(-6, 2, 1.6, 22, 21); k.rubble(6.5, 6.5, 1.1, 14, 23);
      return {pos: [14, 6.5, 18], at: [0, 3, 1], fov: 32};
    },
  },
  form: {},
};
// the shapes seen from above (builder.js FORMS), as blocks on the ground
function p3forms(FORMS) {
  for (const key of Object.keys(FORMS)) P3_SCENES.form[key] = (k) => {
    k.ground('paving');
    const [outer, hole] = FORMS[key], sh = new k.T.Shape(outer.map(([x, y]) => new k.T.Vector2(x * .9, y * .9)));
    if (hole) sh.holes.push(new k.T.Path(hole.map(([x, y]) => new k.T.Vector2(x * .9, y * .9))));
    const me = new k.T.Mesh(new k.T.ExtrudeGeometry(sh, {depth: 6, bevelEnabled: false}), k.surf('plaster', {color: 0xd9d0bd}));
    me.rotation.x = -Math.PI / 2; me.castShadow = me.receiveShadow = true; k.scene.add(me);
    return {pos: [12, 24, 16], at: [0, 1.5, 0], fov: 38, shadow: 20, sun: [-10, 20, 8]};
  };
}
// inside and outside, side by side: the crack goes through the wall
P3_SCENES.side.both = [P3_SCENES.side.inside, P3_SCENES.side.outside];
