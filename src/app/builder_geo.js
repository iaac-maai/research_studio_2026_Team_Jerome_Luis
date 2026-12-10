// D221: once the building is chosen on the map, the two views at the top are the real place: an aerial photo (Esri
// World Imagery, as aerial.py) with the buildings around in 3D (OpenStreetMap heights, OpenFreeMap), turning slowly,
// and the same photo from above. On it the resident's building is drawn in colour from the answers: its floors in
// cyan (3 m each, an assumption), the floor with the crack in red, the street side blue, the sides that touch brown,
// the crack's place as a red post. Shown only: nothing is read from the pictures (rules 5, 6, 8). Google's
// photorealistic 3D (Map Tiles API) can replace the photo later, with a key; MapLibre is the wall's (world_map.py).
const GEO_SAT = 'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}';
const GEO_CREDIT = 'Esri, Maxar, Earthstar Geographics';
const GEO_FLOOR_M = 3;  // assumption: one floor is about 3 m
const GEO_CSS = `
.bb .pane .geo{position:absolute;inset:0;opacity:0;transition:opacity 1.2s;background:#0b0d10}
.bb .pane .geo.on{opacity:1}
.bb.geoon .pane > canvas{visibility:hidden}
.bb.geoon .pane .tag{color:#fff;text-shadow:0 1px 3px rgba(0,0,0,.8);z-index:2}
.bb .pane .geo .cr{position:absolute;left:6px;right:6px;bottom:4px;z-index:2;font:500 8px/1.2 -apple-system,BlinkMacSystemFont,"SF Pro Display","Segoe UI","Noto Sans",Helvetica,Arial,sans-serif;color:rgba(255,255,255,.85);text-shadow:0 1px 2px #000;pointer-events:none}
`;

function geoStyle() {
  return {version: 8, sources: {
    sat: {type: 'raster', tiles: [GEO_SAT], tileSize: 256, maxzoom: 19, attribution: GEO_CREDIT},
    ofm: {type: 'vector', url: GL_BUILDINGS},
    me: {type: 'geojson', data: {type: 'FeatureCollection', features: []}},
    edge: {type: 'geojson', data: {type: 'FeatureCollection', features: []}},
    spot: {type: 'geojson', data: {type: 'FeatureCollection', features: []}}},
  layers: [{id: 'sat', type: 'raster', source: 'sat', paint: {'raster-saturation': -0.15}}]};
}

function geoLL(g, p) {  // metres east and north of the building's centre -> [lon, lat]
  return [g[1] + p[0] / (111320 * Math.cos(g[0] * Math.PI / 180)), g[0] + p[1] / 110540];
}

function geoData(S) {  // the resident's answers as map features
  const g = S.geo, ring = (o) => { const r = o.map((p) => geoLL(g, p)); r.push(r[0]); return r; };
  const out = S.outline, n = out.length, floors = Math.max(1, S.floors || 1), feats = [];
  for (let i = 0; i < floors; i++) {
    feats.push({type: 'Feature', geometry: {type: 'Polygon', coordinates: [ring(out)]},
      properties: {base: i * GEO_FLOOR_M + 0.15, top: (i + 1) * GEO_FLOOR_M - 0.15, colour: S.level === i ? '#e0112b' : '#22d3ee'}});
  }
  const edges = [];  // thin walls along the street side and the sides that touch, the building's full height
  const side = (j, colour) => {
    const a = out[j], b = out[(j + 1) % n], L = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1;
    const nx = (b[1] - a[1]) / L * 0.45, ny = -(b[0] - a[0]) / L * 0.45;
    edges.push({type: 'Feature', geometry: {type: 'Polygon', coordinates: [ring([[a[0] - nx, a[1] - ny], [b[0] - nx, b[1] - ny], [b[0] + nx, b[1] + ny], [a[0] + nx, a[1] + ny]])]},
      properties: {top: floors * GEO_FLOOR_M + 0.3, colour}});
  };
  (S.touch || []).forEach((j) => side(j, '#8e6b43'));
  if (S.street !== null && S.street !== undefined) side(S.street, '#0a6cff');
  const spot = [];
  if (S.spot && typeof S.level === 'number' && S.level >= 0) {
    const s = 0.7, x = S.spot.x, y = S.spot.y;
    spot.push({type: 'Feature', geometry: {type: 'Polygon', coordinates: [ring([[x - s, y - s], [x + s, y - s], [x + s, y + s], [x - s, y + s]])]},
      properties: {base: S.level * GEO_FLOOR_M, top: (S.level + 1) * GEO_FLOOR_M + 0.6}});
  }
  const fc = (f) => ({type: 'FeatureCollection', features: f});
  return {me: fc(feats), edge: fc(edges), spot: fc(spot)};
}

function geoLayers(map, threeD) {
  if (threeD) {
    map.addLayer({id: 'me', type: 'fill-extrusion', source: 'me', paint: {'fill-extrusion-color': ['get', 'colour'],
      'fill-extrusion-opacity': 0.92, 'fill-extrusion-base': ['get', 'base'], 'fill-extrusion-height': ['get', 'top']}});
    map.addLayer({id: 'edge', type: 'fill-extrusion', source: 'edge', paint: {'fill-extrusion-color': ['get', 'colour'],
      'fill-extrusion-opacity': 0.95, 'fill-extrusion-base': 0, 'fill-extrusion-height': ['get', 'top']}});
    map.addLayer({id: 'spot', type: 'fill-extrusion', source: 'spot', paint: {'fill-extrusion-color': '#ff2d55',
      'fill-extrusion-opacity': 1, 'fill-extrusion-base': ['get', 'base'], 'fill-extrusion-height': ['get', 'top']}});
    // the buildings around, from OpenStreetMap, after ours and see-through: ours is drawn first, so the map's own copy
    // of it (often taller than the floors answered so far) only veils it instead of hiding it
    map.addLayer({id: 'ofm', type: 'fill-extrusion', source: 'ofm', 'source-layer': 'building', minzoom: 14,
      paint: {'fill-extrusion-color': '#c3c9cf', 'fill-extrusion-opacity': 0.3,
              'fill-extrusion-height': ['coalesce', ['get', 'render_height'], 6], 'fill-extrusion-base': ['coalesce', ['get', 'render_min_height'], 0]}});
  } else {
    map.addLayer({id: 'me', type: 'fill', source: 'me', filter: ['==', ['get', 'base'], 0.15],
      paint: {'fill-color': '#22d3ee', 'fill-opacity': 0.42}});
    map.addLayer({id: 'me-line', type: 'line', source: 'me', filter: ['==', ['get', 'base'], 0.15],
      paint: {'line-color': '#22d3ee', 'line-width': 2.5}});
    map.addLayer({id: 'edge', type: 'fill', source: 'edge', paint: {'fill-color': ['get', 'colour'], 'fill-opacity': 1}});
    map.addLayer({id: 'edge-line', type: 'line', source: 'edge', paint: {'line-color': ['get', 'colour'], 'line-width': 5}});
    map.addLayer({id: 'spot', type: 'circle', source: 'spot', paint: {'circle-color': '#e0112b', 'circle-radius': 7,
      'circle-stroke-color': '#fff', 'circle-stroke-width': 2.5}});  // a polygon's centre is drawn for a circle layer
  }
}

// el: the builder's card; returns {update(S)}; the two maps start when the building has a place on the map
function geoStage(el) {
  const st = document.createElement('style'); st.textContent = GEO_CSS; el.prepend(st);
  const panes = el.querySelectorAll('.stage .pane'), calm = !matchMedia('(prefers-reduced-motion: reduce)').matches;
  let maps = null, key = '', last = null, broken = false;
  const fit = (map, S, threeD) => {
    const pts = S.outline.map((p) => geoLL(S.geo, p)), xs = pts.map((p) => p[0]), ys = pts.map((p) => p[1]);
    const ex = S.outline.map((p) => p[0]), ey = S.outline.map((p) => p[1]);
    const span = Math.max(8, Math.max(...ex) - Math.min(...ex), Math.max(...ey) - Math.min(...ey)), c = map.getContainer();
    const fill = threeD ? 3.2 : 2.1;  // the building about a third (3D) or half (above) of the view
    const z = Math.log2(78271.5 * Math.cos(S.geo[0] * Math.PI / 180) * Math.min(c.clientWidth, c.clientHeight) / (span * fill));
    map.jumpTo({center: [(Math.min(...xs) + Math.max(...xs)) / 2, (Math.min(...ys) + Math.max(...ys)) / 2], zoom: Math.min(19.5, z),
      pitch: threeD ? 55 : 0, bearing: threeD ? map.getBearing() : 0});
  };
  const build = (S) => {
    glLoad().then(() => {
      if (maps || broken) return;
      const link = document.createElement('link'); link.rel = 'stylesheet'; link.href = GL_LIB + '.css'; el.prepend(link);
      maps = [true, false].map((threeD, i) => {
        const box = document.createElement('div'); box.className = 'geo'; panes[i].appendChild(box);
        const map = new maplibregl.Map({container: box, style: geoStyle(), center: geoLL(S.geo, [0, 0]), zoom: 18, pitch: threeD ? 58 : 0,
          bearing: threeD ? -30 : 0, maxPitch: 70, attributionControl: false, interactive: threeD, dragRotate: threeD,
          touchZoomRotate: threeD, scrollZoom: false, renderWorldCopies: false});
        const cr = document.createElement('span'); cr.className = 'cr';
        cr.textContent = threeD ? '© Esri, Maxar, Earthstar Geographics · OpenStreetMap, OpenFreeMap' : '© Esri, Maxar, Earthstar Geographics';
        box.appendChild(cr);
        map.once('style.load', () => { geoLayers(map, threeD); box.classList.add('on'); el.classList.add('geoon'); put(last, true); });
        map.on('sourcedata', (e) => { if (e.tile || e.isSourceLoaded) map.triggerRepaint(); });  // as the wall: ask for the redraw
        map.on('error', (e) => console.warn('geo map:', e && e.error && e.error.message));
        return {map, threeD, box};
      });
      let still = 0; maps[0].map.on('mousedown', () => { still = performance.now(); }); maps[0].map.on('touchstart', () => { still = performance.now(); });
      let frames = 0;
      const spin = () => {  // "turn me": it turns slowly by itself until touched
        if (!maps) return;
        const m = maps[0].map;
        if (calm && !m.isMoving() && performance.now() - still > 4000) m.setBearing(m.getBearing() + 0.06);
        if (++frames % 30 === 0) maps.forEach((x) => x.map.triggerRepaint());
        requestAnimationFrame(spin);
      };
      requestAnimationFrame(spin);
    }).catch(() => { broken = true; });
  };
  const put = (S, refit) => {
    if (!maps || !S) return;
    const d = geoData(S);
    maps.forEach(({map, threeD}) => {
      if (!map.getSource('me') || !map.getLayer('me')) return;
      map.getSource('me').setData(d.me); map.getSource('edge').setData(d.edge);
      map.getSource('spot').setData(threeD ? d.spot : {type: 'FeatureCollection', features: d.spot.features.map((f) => {
        const r = f.geometry.coordinates[0]; return {type: 'Feature', geometry: {type: 'Point', coordinates: [(r[0][0] + r[2][0]) / 2, (r[0][1] + r[2][1]) / 2]}, properties: {}}; })});
      if (refit) fit(map, S, threeD);
    });
  };
  const stop = () => { if (maps) maps.forEach(({map, box}) => { map.remove(); box.remove(); }); maps = null; el.classList.remove('geoon'); };
  return {
    update(S) {
      const ok = S.geo && S.outline && S.outline.length > 2 && S.formFrom === 'map';
      if (!ok) { if (maps) stop(); key = ''; return; }
      const k = S.geo.join(',') + JSON.stringify(S.outline);
      last = S;
      if (!maps) { key = k; build(S); return; }
      put(S, k !== key); key = k;
    },
  };
}
