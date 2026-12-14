"""D196: the wall's map with MapLibre GL instead of pydeck: one world, a globe (D198) that turns slowly by itself
and spins by hand, or the flat 2D world from the switch at the bottom right, never zoomed out past the whole globe, seen from far as the real Earth
in black and white (D199: NASA's Blue Marble, lit from the top left, rings around), the dark street map close in. The points glow softly on
and off. D197: a click on a point flies down to it in 3D, among the real buildings (OpenStreetMap heights through
OpenFreeMap), its own building lit in cyan; a second click on the point or that building opens the crack card, and
closing the card flies back to the flat world. The map is drawn in the page itself, not in a
frame: in the component's frame the page has no origin, and MapLibre's workers do not start there (a black map).
The map tiles come from CARTO (OpenStreetMap data); the points are the shared results only, as before."""

from __future__ import annotations

import hashlib
import json

import streamlit.components.v2 as components_v2

STYLE_URL = "https://basemaps.cartocdn.com/gl/dark-matter-gl-style/style.json"
MAPLIBRE = "https://unpkg.com/maplibre-gl@5.6.0/dist/maplibre-gl"

CSS = """
.slmap-root { position: relative; width: 100%; background: transparent; }  /* not clipped: the legend hangs under the map */
/* D252: flat and seen from far, the water is the page itself: the black sea is added to a dark page (screen) or, turned
   to its negative, taken from a light one (multiply), and the map thins out at its edges, so no picture frame shows */
.slmap-root.blend, .slmap-root.blend .slmap, .slmap-root.blend .maplibregl-map { overflow: visible; background: none; }
.slmap-root.blend .slmap { z-index: auto; }
.slmap-root.blend .maplibregl-canvas { mix-blend-mode: screen;
  -webkit-mask: linear-gradient(90deg, transparent, #000 9%, #000 91%, transparent), linear-gradient(transparent, #000 12%, #000 84%, transparent);
  mask: linear-gradient(90deg, transparent, #000 9%, #000 91%, transparent), linear-gradient(transparent, #000 12%, #000 84%, transparent);
  -webkit-mask-composite: source-in; mask-composite: intersect; }
.slmap-root.blend.light .maplibregl-canvas { mix-blend-mode: multiply; filter: invert(1); }
.slmap-root .slshade { position: absolute; border-radius: 50%; pointer-events: none; opacity: 0;
  background: radial-gradient(circle at 28% 24%, rgba(255,255,255,.10) 0%, rgba(0,0,0,0) 38%, rgba(0,0,0,.22) 64%,
    rgba(0,0,0,.55) 88%, rgba(0,0,0,.7) 100%);
  box-shadow: inset 7px 7px 16px -4px rgba(255,255,255,.75), inset 2px 2px 3px rgba(255,255,255,.6),
    -14px -16px 46px -8px rgba(255,255,255,.28), 0 0 26px rgba(255,255,255,.10); }
.slmap-root .slrings { position: absolute; left: 50%; top: 50%; width: calc(var(--gr, 400px) * 2); height: calc(var(--gr, 400px) * 2);
  transform: translate(-50%, -50%); pointer-events: none; opacity: 0; transition: opacity .8s; z-index: 0;
  fill: none; stroke: rgba(255,255,255,.18); stroke-width: .18; animation: slturn 240s linear infinite; }
.slmap-root.light .slrings { stroke: rgba(0,0,0,.3); }
.slmap-root.space .slrings { opacity: 1; }
.slmap-root .slsky { position: absolute; inset: 0; pointer-events: none; clip-path: inset(0 0 -48px 0); }  /* the rings stop at the page's line */
.slmap-root .slstars { position: absolute; inset: 0; pointer-events: none; opacity: 0; transition: opacity .8s; z-index: 0; }
.slmap-root.space .slstars { opacity: 1; }  /* D205: the cosmos in both modes */
.slmap-root .slmap { z-index: 1; border-radius: 14px; overflow: hidden; }
@keyframes slturn { from { transform: translate(-50%, -50%) rotate(0deg); } to { transform: translate(-50%, -50%) rotate(360deg); } }
@media (prefers-reduced-motion: reduce) { .slmap-root .slrings { animation: none; } }
.slmap-root .slmap { position: absolute; inset: 0; }
.slmap-root .slworld { position: absolute; left: 12px; top: 12px; z-index: 3; padding: 7px 12px; border-radius: 3px;
  background: #111418; color: #eef1f5; border: 1px solid rgba(255,255,255,.2); cursor: pointer;
  font: 600 12px/1 -apple-system, BlinkMacSystemFont, "SF Pro Display", "Segoe UI", "Noto Sans", Helvetica, Arial, sans-serif; letter-spacing: .05em; text-transform: uppercase; }
.slmap-root .slworld:hover { border-color: #fff; }
/* D257: the map's legend, one row under it on the right, near the page's line, one look: the levels (one level's dots alone, or all), then 2D / 3D */
.slmap-root .slbar { position: absolute; right: 0; bottom: -44px; z-index: 3; display: flex; gap: 8px; }
.slmap-root .slbar > div { display: flex; border-radius: 3px; overflow: hidden; border: 1px solid rgba(255,255,255,.2); background: #111418; }
.slmap-root .slbar > div[hidden] { display: none; }
.slmap-root .slbar button { display: flex; align-items: center; gap: 6px; padding: 7px 10px; border: 0; background: transparent;
  color: #9aa4b1; cursor: pointer; white-space: nowrap;
  font: 600 12px/1 -apple-system, BlinkMacSystemFont, "SF Pro Display", "Segoe UI", "Noto Sans", Helvetica, Arial, sans-serif; }
.slmap-root .slbar button:hover { color: #ffffff; }
.slmap-root .slbar button[aria-pressed="true"] { background: #ffffff; color: #111213; }
.slmap-root .slfilter i { width: 8px; height: 8px; border-radius: 50%; background: var(--c); }
.slmap-root .slfilter b { font-weight: 500; opacity: .75; }
/* D256: small from far, so many cases in one area stay apart; they grow on the way down (--s, set by dots()) */
.slmap-root .pt { width: var(--s, 7px); height: var(--s, 7px); box-sizing: border-box; border-radius: 50%;
  border: calc(var(--s, 7px) * .13) solid #fff; cursor: pointer; box-shadow: 0 0 0 1px rgba(0,0,0,.45), 0 0 5px currentColor; }
.slmap-root .pt::before { content: ""; position: absolute; inset: -5px; border-radius: 50%; }  /* easier to hit than it looks */
.slmap-root .pt:hover { z-index: 2; }
.slmap-root .pt::after { content: ""; position: absolute; inset: calc(var(--s, 7px) * -.5); border-radius: 50%; background: currentColor;
  opacity: 0; pointer-events: none; animation: slglow 2.6s ease-in-out infinite; animation-delay: var(--d, 0s); }
@keyframes slglow { 0%, 100% { opacity: 0; transform: scale(.55); } 50% { opacity: .38; transform: scale(1.25); } }
@media (prefers-reduced-motion: reduce) { .slmap-root .pt::after { animation: none; } }
.slmap-root .pt:hover { outline: 2px solid rgba(255,255,255,.6); outline-offset: 2px; }
.slmap-root .maplibregl-popup-content { background: #111418; color: #eef1f5; border-radius: 8px; padding: 8px 10px;
  font: 12px/1.45 -apple-system,BlinkMacSystemFont,"SF Pro Display","Segoe UI","Noto Sans",Helvetica,Arial,sans-serif; border: 1px solid rgba(255,255,255,.15); }
.slmap-root .maplibregl-popup-tip { display: none; }
.slmap-root .maplibregl-ctrl-attrib { background: none !important; color: #7d8791; font-size: 11px; }
.slmap-root .maplibregl-ctrl-attrib a { color: inherit; text-decoration: underline; }
.slmap-root .maplibregl-ctrl-group { background: #111418 !important; border: 1px solid rgba(255,255,255,.15); }
.slmap-root .maplibregl-ctrl-group button + button { border-top-color: rgba(255,255,255,.15) !important; }
.slmap-root .maplibregl-ctrl-group button .maplibregl-ctrl-icon { filter: invert(1); }
"""

_JS = """
const LIB = '__LIB__', STYLE = '__STYLE__', CSS = __CSS__;
function loadLib() {
  if (window.maplibregl) return Promise.resolve();
  if (!window.__slMapLib) window.__slMapLib = new Promise((ok, no) => {
    const s = document.createElement('script'); s.src = LIB + '.js'; s.onload = ok; s.onerror = no;
    document.head.appendChild(s); });
  return window.__slMapLib;
}
// D199: seen from far, the real Earth in black and white: NASA's Blue Marble (public domain), grey, its contrast
// raised, lit from the top left with the night side to the bottom right and a white rim and glow; around it faint
// rings turning slowly (white on a dark page, grey on a light one) and a few stars, white or dark grey (D205). Closer in
// (zoom 3.5 to 7) it turns back into the dark street map, so the fly-in to the building reads as before.
const FAR = (far, near) => ['interpolate', ['linear'], ['zoom'], 3.5, far, 7, near];
const EARTH = 'https://gibs.earthdata.nasa.gov/wmts/epsg3857/best/BlueMarble_NextGeneration/default/'
  + 'GoogleMapsCompatible_Level8/{z}/{y}/{x}.jpeg';
function rng(seed) { return () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647; }; }
function colours(map) {
  map.getStyle().layers.forEach((l) => { try {
    if (l.type === 'background') map.setPaintProperty(l.id, 'background-color', FAR('#000000', '#262b31'));
    else if (l.type === 'fill' && /water|ocean|sea/.test(l.id)) map.setPaintProperty(l.id, 'fill-color', FAR('#000000', '#090b0e'));
    else if (l.type === 'line' && /boundary|admin/.test(l.id)) map.setPaintProperty(l.id, 'line-opacity', FAR(0, 1));
    else if (l.type === 'symbol') {
      map.setPaintProperty(l.id, 'text-color', '#aab3bf');
      map.setPaintProperty(l.id, 'text-opacity', FAR(0, 1));
      map.setPaintProperty(l.id, 'icon-opacity', FAR(0, 1));
    }
  } catch (e) {} });
  const under = map.getStyle().layers.find((l) => l.type === 'symbol');
  if (!map.getSource('sl-earth')) map.addSource('sl-earth', {type: 'raster', tiles: [EARTH], tileSize: 256, maxzoom: 8,
    attribution: 'Blue Marble: NASA Earth Observatory (GIBS)'});
  if (!map.getLayer('sl-earth')) map.addLayer({id: 'sl-earth', type: 'raster', source: 'sl-earth',
    paint: {'raster-saturation': -1, 'raster-contrast': 0.2, 'raster-brightness-min': 0.1,
            'raster-opacity': FAR(1, 0), 'raster-fade-duration': 300}}, under && under.id);
}
function sea(map, flat) {  // flat: the land in an even grey and the sea pure black on top of it, so only the land shows
  if (!map.getLayer('sl-earth')) return;
  const ls = map.getStyle().layers, under = ls.find((l) => l.type === 'symbol'), to = under && under.id;
  map.setPaintProperty('sl-earth', 'raster-brightness-min', flat ? 0.24 : 0.1);
  map.setPaintProperty('sl-earth', 'raster-brightness-max', flat ? 0.72 : 1);
  if (flat) ls.filter((l) => l.type === 'fill' && /water|ocean|sea/.test(l.id)).forEach((l) => map.moveLayer(l.id, to));
  else map.moveLayer('sl-earth', to);
}
const LEVELS = ['Category 3', 'Expert needed', 'Category 2', 'Category 1'];
function filter(root) {  // D257: only hides dots on this map; nothing changes on the cases or in the lists
  const box = root.querySelector('.slfilter'), P = root._pts || [], n = (l) => P.filter((p) => p.level === l).length;
  if (root._level && !n(root._level)) root._level = null;  // its last case went away: all again
  box.hidden = !P.length; box.textContent = '';
  [null, ...LEVELS.filter(n)].forEach((l) => {
    const b = document.createElement('button'), t = document.createElement('span'), c = document.createElement('b');
    b.type = 'button'; b.setAttribute('aria-pressed', String((root._level || null) === l));
    const i = document.createElement('i'); i.style.setProperty('--c', l ? P.find((p) => p.level === l).colour : 'currentColor');
    t.textContent = l === 'Expert needed' ? 'Not sure yet' : l || 'All cases'; c.textContent = l ? n(l) : P.length; b.append(i, t, c);
    b.onclick = () => { root._level = l; root._pop && root._pop.remove(); filter(root); };
    box.appendChild(b);
  });
  (root._marks || []).forEach((m, i) => { m.getElement().style.display = !root._level || P[i].level === root._level ? '' : 'none'; });
}
function dots(root) {  // D256: 7 px from the world view, 16 px at street level
  const z = root._map.getZoom(), k = Math.max(0, Math.min(1, (z - 3) / 9));
  root.style.setProperty('--s', (7 + 9 * k).toFixed(1) + 'px');
}
function shade(root) {  // light from the top left over the globe, the night side bottom right: placed on the globe itself
  const m = root._map, el = root.querySelector('.slshade'); if (!m || !el) return;
  const z = m.getZoom(), k = root._flat ? 0 : Math.max(0, Math.min(1, (3.5 - z) / 1.2));
  el.style.opacity = k; if (!k) return;
  const c = m.getCenter(), o = m.project(c), lat = c.lat * Math.PI / 180, lon = c.lng * Math.PI / 180;
  let r = 0;  // the globe's edge on screen: the farthest a point east of the centre goes, out to a quarter turn
  for (let d = 40; d <= 90; d += 1) {
    const a = d * Math.PI / 180, la = Math.asin(Math.sin(lat) * Math.cos(a));
    const lo = lon + Math.atan2(Math.sin(a) * Math.cos(lat), Math.cos(a) - Math.sin(lat) * Math.sin(la));
    const q = m.project([lo * 180 / Math.PI, la * 180 / Math.PI]); r = Math.max(r, Math.hypot(q.x - o.x, q.y - o.y));
  }
  Object.assign(el.style, {left: (o.x - r) + 'px', top: (o.y - r) + 'px', width: 2 * r + 'px', height: 2 * r + 'px'});
  root.style.setProperty('--gr', (2 * r) + 'px');
}
const RINGS = '<svg class="slrings" viewBox="-100 -100 200 200" aria-hidden="true">'
  + [1.1, 1.22, 1.38, 1.6].map((k, i) => `<circle r="${50 * k}" stroke-dasharray="${i % 2 ? '1 3' : '14 4 2 4'}"/>`).join('')
  + Array.from({length: 72}, (_, i) => { const a = i * 5 * Math.PI / 180, r0 = 50 * 1.28, r1 = r0 + (i % 6 ? 2 : 6);
      return `<line x1="${(r0 * Math.cos(a)).toFixed(1)}" y1="${(r0 * Math.sin(a)).toFixed(1)}" x2="${(r1 * Math.cos(a)).toFixed(1)}" y2="${(r1 * Math.sin(a)).toFixed(1)}"/>`; }).join('')
  + '</svg>';
function stars(root) {  // a still field of stars behind the globe, drawn once for the map's size and the mode
  const c = root.querySelector('.slstars'), w = root.clientWidth, h = root.clientHeight;
  const light = root.classList.contains('light');  // D205: on a white page the stars are dark grey dots
  if (!c || !w || (c.width === w && c.height === h && c._light === light)) return;
  c.width = w; c.height = h; c._light = light; const g = c.getContext('2d'), r = rng(23);
  for (let i = 0; i < w * h / 1800; i++) {
    const a = 0.15 + 0.75 * Math.pow(r(), 3), big = r(), s = big < 0.03 || (light && big < 0.12) ? 2 : 1;
    g.fillStyle = light ? `rgba(30,34,40,${(0.35 + 0.6 * (a - 0.15) / 0.75).toFixed(2)})` : `rgba(255,255,255,${a.toFixed(2)})`;
    g.fillRect(Math.floor(r() * w), Math.floor(r() * h), s, s);
  }
}
function lightPage() {  // the wall's own theme, read from its background: rings grey on a light page
  const app = document.querySelector('.stApp') || document.body;
  const m = getComputedStyle(app).backgroundColor.match(/[0-9.]+/g);
  return !!m && (0.299 * m[0] + 0.587 * m[1] + 0.114 * m[2]) > 150;
}
function space(root) {  // the rings and stars, only while it is a globe seen from far
  const m = root._map, far = !root._flat && m.getZoom() < 3.5;
  const blend = !!root._flat && m.getZoom() < 4.5;  // D252: flat and far, the sea is the page
  if (root.classList.contains('blend') !== blend) {
    root.classList.toggle('blend', blend);
    sea(m, blend);
  }
  root.classList.toggle('space', far); shade(root);
}
// D197: real buildings in 3D around the case, from OpenStreetMap (OpenFreeMap's tiles, OpenMapTiles heights)
const BUILDINGS = 'https://tiles.openfreemap.org/planet';
function buildings3d(map) {
  if (map.getSource('ofm')) return;
  map.addSource('ofm', {type: 'vector', url: BUILDINGS});
  map.addLayer({id: 'bld3d', type: 'fill-extrusion', source: 'ofm', 'source-layer': 'building', minzoom: 14,
    paint: {'fill-extrusion-color': '#3a414a', 'fill-extrusion-opacity': 0.92,
            'fill-extrusion-height': ['coalesce', ['get', 'render_height'], 6],
            'fill-extrusion-base': ['coalesce', ['get', 'render_min_height'], 0]}});
  map.addSource('case-bld', {type: 'geojson', data: {type: 'FeatureCollection', features: []}});
  map.addLayer({id: 'case-bld', type: 'fill-extrusion', source: 'case-bld',
    paint: {'fill-extrusion-color': '#22d3ee', 'fill-extrusion-opacity': 0.9,
            'fill-extrusion-height': ['coalesce', ['get', 'render_height'], 8],
            'fill-extrusion-base': ['coalesce', ['get', 'render_min_height'], 0]}});
}
function light(root, p) {  // the case's own building, in cyan, as tall as its floors (3 m each; 1 when not told)
  if (!p.outline || p.outline.length < 3) return;  // D262: never an invented box: only the real building's own outline
  const ky = 1 / 111320, kx = 1 / (111320 * Math.cos(p.lat * Math.PI / 180));
  const ring = p.outline.concat([p.outline[0]]).map((q) => [p.lon + q[0] * 1.03 * kx, p.lat + q[1] * 1.03 * ky]);  // just over the grey one
  root._map.getSource('case-bld').setData({type: 'FeatureCollection', features: [{type: 'Feature',
    geometry: {type: 'Polygon', coordinates: [ring]}, properties: {render_height: 3.66 * (p.floors || 1) + 1}}]});
}
function focus(root, p) {  // click 1: down into the place, in 3D
  if (root._keep) root._keep('focus', p.number);  // D200: the wall marks its country under the map
  const map = root._map; root._focus = p.number; root.querySelector('.slworld').hidden = false;
  map.getSource('case-bld') && map.getSource('case-bld').setData({type: 'FeatureCollection', features: []});
  map.flyTo({center: [p.lon, p.lat], zoom: 17.6, pitch: 62, bearing: -28, duration: 4200, curve: 1.6, essential: true});
  light(root, p);
}
function worldZoom(el) {  // 3D: the globe a little less tall than the map; 2D: the flat world once across its width
  const root = el.closest ? el.closest('.slmap-root') || el : el;
  return root._flat ? Math.log2(el.clientWidth / 512)
                    : Math.log2(Math.min(el.clientWidth, el.clientHeight) / 512) + GLOBE_FIT;
}
function lowest(el) { const r = el.closest('.slmap-root'); return worldZoom(el) - (r && r._flat ? 0 : 0.3); }
function setProj(root, flat) {  // the 2D / 3D switch, bottom right
  root._flat = flat; root.classList.toggle('flat', flat); if (root._map) space(root);
  root.querySelectorAll('.slproj button').forEach((b) => b.setAttribute('aria-pressed', String((b.dataset.p === '2d') === flat)));
  const map = root._map; if (!map || !map.isStyleLoaded()) return;
  map.setProjection({type: flat ? 'mercator' : 'globe'});
  const el = root.querySelector('.slmap'); map.setMinZoom(lowest(el));
  if (root._focus == null) map.jumpTo({center: [10, 24], zoom: worldZoom(el), pitch: 0, bearing: 0});
}
const GLOBE_FIT = 1.6;  // the globe about 0.8 of the map's height
function world(root) {  // back to the flat world, the whole of it
  const map = root._map; if (!map) return;
  if (root._keep && root._focus != null) root._keep('focus', 0);
  root._focus = null; root.querySelector('.slworld').hidden = true;
  map.getSource('case-bld') && map.getSource('case-bld').setData({type: 'FeatureCollection', features: []});
  map.flyTo({center: [10, 24], zoom: worldZoom(root.querySelector('.slmap')), pitch: 0, bearing: 0,
             duration: 2800, essential: true});
}
function build(root, P) {
  const el = root.querySelector('.slmap');
  const worldZ = () => worldZoom(el);  // the whole globe in the map, never smaller
  let map = root._map;
  if (!map) {
    map = root._map = new maplibregl.Map({container: el, style: STYLE, center: [10, 24], zoom: worldZ(),
      minZoom: lowest(el), maxZoom: 19, maxPitch: 70, renderWorldCopies: false,
      attributionControl: false});
    map.addControl(new maplibregl.AttributionControl({compact: true}), 'bottom-left');
    map.addControl(new maplibregl.NavigationControl({showCompass: false}), 'top-right');
    new ResizeObserver(() => { map.resize(); map.setMinZoom(lowest(el)); }).observe(el);
    map.on('style.load', () => { map.setProjection({type: root._flat ? 'mercator' : 'globe'}); colours(map); buildings3d(map);
      if (root._focus == null) map.jumpTo({zoom: worldZ()}); });  // the globe changes the zoom for its latitude: set it back
    root.querySelectorAll('.slproj button').forEach((b) => { b.onclick = () => setProj(root, b.dataset.p === '2d'); });
    // the globe does not always redraw by itself when its tiles arrive (a blank globe): ask for it
    const sh = document.createElement('div'); sh.className = 'slshade';
    map.getCanvasContainer().insertBefore(sh, map.getCanvas().nextSibling);
    map.on('move', () => { space(root); dots(root); }); dots(root); map.on('load', () => space(root)); map.on('resize', () => space(root));
    map.on('sourcedata', (e) => { if (e.tile || e.isSourceLoaded) map.triggerRepaint(); });
    map.on('click', 'case-bld', () => { if (root._focus != null && root._send) root._send('picked', root._focus); });
    map.on('mouseenter', 'case-bld', () => { map.getCanvas().style.cursor = 'pointer'; });
    map.on('mouseleave', 'case-bld', () => { map.getCanvas().style.cursor = ''; });
    root.querySelector('.slworld').onclick = () => world(root);
    root._pop = new maplibregl.Popup({closeButton: false, closeOnClick: false, offset: 14});
    // the globe turns slowly by itself while nobody touches it and no place is open; any touch stops it a while
    let still = 0;
    ['mousedown', 'touchstart', 'wheel', 'dragstart'].forEach((ev) => map.on(ev, () => { still = performance.now(); }));
    const calm = !matchMedia('(prefers-reduced-motion: reduce)').matches;
    let frames = 0;
    const spin = () => {
      if (calm && !root._flat && root._focus == null && !map.isMoving() && performance.now() - still > 4000
          && map.getZoom() < worldZ() + 0.6) {
        const c = map.getCenter(); map.setCenter([c.lng + 0.025, c.lat]);
      }
      if (++frames % 30 === 0 && map.getZoom() < worldZ() + 2) map.triggerRepaint();  // see 'sourcedata' above
      requestAnimationFrame(spin);
    };
    requestAnimationFrame(spin);
  }
  (root._marks || []).forEach((m) => m.remove());
  root._marks = P.map((p, i) => {
    const d = document.createElement('div'); d.className = 'pt';
    d.style.background = p.colour; d.style.color = p.colour; d.style.setProperty('--d', (i * 0.37 % 2.6) + 's');
    d.onmouseenter = () => root._pop.setLngLat([p.lon, p.lat]).setHTML(p.tip).addTo(map);
    d.onmouseleave = () => root._pop.remove();
    d.onclick = (e) => { e.stopPropagation(); root._pop.remove();  // click 1: fly down in 3D; click 2: the crack card
      if (root._focus === p.number) { if (root._send) root._send('picked', p.number); } else focus(root, p); };
    return new maplibregl.Marker({element: d, opacityWhenCovered: '0'}).setLngLat([p.lon, p.lat]).addTo(map);
  });
  root._pts = P; filter(root);
}
export default function (component) {
  const { data, parentElement, setTriggerValue, setStateValue } = component;
  let root = parentElement.querySelector('.slmap-root');
  if (!root) {  // the parent is a shadow root: build with elements, not HTML strings
    const link = document.createElement('link'); link.rel = 'stylesheet'; link.href = LIB + '.css';
    const style = document.createElement('style'); style.textContent = CSS;
    root = document.createElement('div'); root.className = 'slmap-root'; root.setAttribute('role', 'region');
    root.setAttribute('aria-label', 'Map of the shared places');
    root.innerHTML = '<canvas class="slstars"></canvas><div class="slsky">' + RINGS + '</div><div class="slmap"></div><button class="slworld" type="button" hidden>&larr; World</button>'
      + '<div class="slbar"><div class="slfilter" role="group" aria-label="Show on the map" hidden></div>'
      + '<div class="slproj" role="group" aria-label="Map view"><button type="button" data-p="2d" aria-pressed="false">2D</button>'
      + '<button type="button" data-p="3d" aria-pressed="true">3D</button></div></div>';
    root._flat = false;
    parentElement.appendChild(link); parentElement.appendChild(style); parentElement.appendChild(root);
  }
  root.style.height = data.height + 'px';
  root.classList.toggle('light', lightPage()); requestAnimationFrame(() => stars(root));
  root._send = setTriggerValue; root._keep = setStateValue;
  const go = () => {
    if (root.dataset.key !== data.key) { root.dataset.key = data.key; build(root, data.points); }
    if (root._open && !data.open) world(root);  // the crack card closed: back to the flat world
    root._open = data.open || null;
  };
  loadLib().then(go);
}
"""
_component = None


def points(raw: list[dict]) -> list[dict]:
    """number, lat, lon, colour (hex), tip (HTML, already escaped)."""
    return [{"number": int(p["number"]), "lat": float(p["lat"]), "lon": float(p["lon"]), "colour": str(p["colour"]),
             "tip": str(p["tip"]), "floors": int(p.get("floors") or 0), "level": str(p.get("level") or ""),
             "outline": [[float(x), float(y)] for x, y in p.get("outline") or []]} for p in raw]


def show(raw: list[dict], key: str, height: int, open_item: int | None = None) -> tuple[int | None, int | None]:
    """The map; returns (the number of the point just clicked to open, the number of the place the map is down at),
    each None when there is none (D200: the second marks that place's country under the map)."""
    global _component
    if _component is None:
        js = _JS.replace("__LIB__", MAPLIBRE).replace("__STYLE__", STYLE_URL).replace("__CSS__", json.dumps(CSS))
        _component = components_v2.component("sl_world_map", js=js)
    pts = points(raw)
    r = _component(data={"points": pts, "key": hashlib.sha1(json.dumps(pts).encode()).hexdigest()[:16],
                         "height": height, "open": open_item}, key=key, on_picked_change=lambda: None,
                   on_focus_change=lambda: None)
    picked = getattr(r, "picked", None) if r is not None else None
    focus = getattr(r, "focus", None) if r is not None else None
    as_int = lambda v: int(v) if isinstance(v, (int, float)) and v else None  # noqa: E731
    return as_int(picked), as_int(focus)
