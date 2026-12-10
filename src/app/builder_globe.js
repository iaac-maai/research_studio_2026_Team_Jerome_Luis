// D219: the way in is the wall's globe (world_map.py, D196 to D199): the real Earth in black and white, stars, rings,
// turning slowly. A white button "Share my location" (its arrow moves on hover); while the phone looks for its place a
// cyan ring turns around the globe; then the map flies down to the place, in 3D, and the questions start there.
// MapLibre GL from unpkg, as on the wall; without it (offline) the button still works over the stars.
const GL_LIB = 'https://unpkg.com/maplibre-gl@5.6.0/dist/maplibre-gl';
const GL_STYLE = 'https://basemaps.cartocdn.com/gl/dark-matter-gl-style/style.json';
const GL_EARTH = 'https://gibs.earthdata.nasa.gov/wmts/epsg3857/best/BlueMarble_NextGeneration/default/'
  + 'GoogleMapsCompatible_Level8/{z}/{y}/{x}.jpeg';
const GL_BUILDINGS = 'https://tiles.openfreemap.org/planet';
const GS_FIT = 1.6;  // the globe about 0.8 of the panel's height, as on the wall

function glLoad() {
  if (window.maplibregl) return Promise.resolve();
  if (!window.__slMapLib) window.__slMapLib = new Promise((ok, no) => {
    const s = document.createElement('script'); s.src = GL_LIB + '.js'; s.onload = ok; s.onerror = no;
    document.head.appendChild(s); });
  return window.__slMapLib;
}

const GS_CSS = `
.bb.globing > :not(.gs):not(style):not(link){display:none}
.gs{position:relative;height:min(84vh,760px);min-height:520px;border-radius:14px;overflow:hidden;background:#000;color:#eef1f5;
  font-family:-apple-system, BlinkMacSystemFont, "SF Pro Display", "Segoe UI", "Noto Sans", Helvetica, Arial, sans-serif}
.gs .gsmap,.gs .gsstars{position:absolute;inset:0}
.gs .gsstars{pointer-events:none}
.gs .gsrings{position:absolute;left:50%;top:50%;width:var(--gd,520px);height:var(--gd,520px);transform:translate(-50%,-50%);
  pointer-events:none;fill:none;stroke:rgba(255,255,255,.18);stroke-width:.18;animation:gsturn 240s linear infinite;transition:opacity .8s}
.gs .gsload{position:absolute;left:50%;top:50%;width:calc(var(--gd,520px) * .64);height:calc(var(--gd,520px) * .64);
  transform:translate(-50%,-50%);pointer-events:none;opacity:0;transition:opacity .5s}
.gs .gsload circle{fill:none;stroke-linecap:round}
.gs .gsload .arc{stroke:#22d3ee;stroke-width:1.6;stroke-dasharray:60 254;filter:drop-shadow(0 0 4px #22d3ee);
  transform-origin:50% 50%;animation:gsspin 1.4s linear infinite}
.gs .gsload .arc2{stroke:rgba(34,211,238,.35);stroke-width:.6;stroke-dasharray:4 6;transform-origin:50% 50%;animation:gsspin 9s linear infinite reverse}
.gs.seeking .gsload{opacity:1}
.gs.down .gsrings,.gs.down .gsstars{opacity:0}
@keyframes gsturn{from{transform:translate(-50%,-50%) rotate(0)}to{transform:translate(-50%,-50%) rotate(360deg)}}
@keyframes gsspin{to{transform:rotate(360deg)}}
.gs .gshead{position:absolute;left:18px;right:18px;top:16px;display:flex;justify-content:space-between;font-size:11px;
  letter-spacing:.12em;text-transform:uppercase;color:#9aa4b1;z-index:3;pointer-events:none}
.bb .gs .gstitle{color:#fff;font-weight:700;padding:0;position:absolute;left:18px;right:18px;top:44px;z-index:3;font:700 30px/1.05 -apple-system,BlinkMacSystemFont,"SF Pro Display","Segoe UI","Noto Sans",Helvetica,Arial,sans-serif;
  letter-spacing:-.02em;margin:0;pointer-events:none;transition:opacity .6s}
.gs .gstitle em{font-style:normal;color:#22d3ee}
.gs .gsact{position:absolute;left:0;right:0;bottom:46px;z-index:3;display:flex;flex-direction:column;align-items:center;gap:10px;transition:opacity .5s}
.gs .gsgo{display:inline-flex;align-items:center;gap:14px;background:#fff;color:#0b0d10;border:0;border-radius:999px;
  padding:16px 18px 16px 24px;font:700 15px/1 -apple-system,BlinkMacSystemFont,"SF Pro Display","Segoe UI","Noto Sans",Helvetica,Arial,sans-serif;cursor:pointer;
  box-shadow:0 0 0 1px rgba(255,255,255,.4),0 10px 40px rgba(34,211,238,.18);transition:transform .25s,box-shadow .25s}
.gs .gsgo .ar{display:inline-grid;place-items:center;width:30px;height:30px;border-radius:50%;background:#0b0d10;color:#fff;overflow:hidden;position:relative}
.gs .gsgo .ar svg{transition:transform .35s cubic-bezier(.6,0,.2,1)}
.gs .gsgo .ar svg+svg{position:absolute;transform:translateX(-30px)}
.gs .gsgo:hover,.gs .gsgo:focus-visible{transform:translateY(-1px);box-shadow:0 0 0 1px #fff,0 14px 50px rgba(34,211,238,.35)}
.gs .gsgo:hover .ar svg:first-child,.gs .gsgo:focus-visible .ar svg:first-child{transform:translateX(30px)}
.gs .gsgo:hover .ar svg+svg,.gs .gsgo:focus-visible .ar svg+svg{transform:translateX(0)}
.gs .gsgo:not(:hover) .ar svg:first-child{animation:gsnudge 2.4s ease-in-out infinite}
@keyframes gsnudge{0%,70%,100%{transform:translateX(0)}80%{transform:translateX(4px)}90%{transform:translateX(0)}}
.gs .gsalt{display:flex;gap:18px}
.gs .gsalt button{background:none;border:0;color:#cfd6de;font:600 12px/1 -apple-system, BlinkMacSystemFont, "SF Pro Display", "Segoe UI", "Noto Sans", Helvetica, Arial, sans-serif;letter-spacing:.08em;
  text-transform:uppercase;cursor:pointer;padding:6px 2px;border-bottom:1px solid rgba(255,255,255,.3)}
.gs .gsalt button:hover{color:#22d3ee;border-color:#22d3ee}
.gs .gsaddr{display:flex;width:min(330px,86%);background:#fff;border-radius:999px;padding:5px 5px 5px 20px;box-shadow:0 0 0 1px rgba(255,255,255,.4),0 10px 40px rgba(34,211,238,.18)}
.gs .gsaddr[hidden]{display:none}
.gs .gsaddr input{flex:1;min-width:0;border:0;outline:0;background:transparent;color:#0b0d10;font:600 15px/1 -apple-system,BlinkMacSystemFont,"SF Pro Display","Segoe UI","Noto Sans",Helvetica,Arial,sans-serif}
.gs .gsaddr button{width:40px;height:40px;border-radius:50%;border:0;background:#0b0d10;color:#fff;display:grid;place-items:center;cursor:pointer}
.gs.seeking .gsaddr{opacity:.55;pointer-events:none}
.gs.typing .gsgo{display:none}
.gs.down .gsaddr{display:none}
.gs .gsmsg{min-height:16px;font-size:12px;color:#cfd6de;text-align:center;padding:0 16px}
.gs.seeking .gsgo,.gs.down .gsact{pointer-events:none}
.gs.seeking .gsgo{opacity:.55}
.gs.down .gsact,.gs.down .gstitle{opacity:0}
.gs.down .gsgo,.gs.down .gsalt{display:none}
.gs.down .gsact{bottom:112px}
.gs.down .gsmsg{background:rgba(0,0,0,.6);padding:6px 12px;border-radius:999px}
.gs .gspin{width:16px;height:16px;border-radius:50%;background:#22d3ee;border:3px solid #fff;box-shadow:0 0 0 6px rgba(34,211,238,.25),0 0 24px #22d3ee}
.gs .maplibregl-ctrl-attrib{background:rgba(0,0,0,.55)!important;color:#9aa4b1;font-family:-apple-system,BlinkMacSystemFont,"SF Pro Display","Segoe UI","Noto Sans",Helvetica,Arial,sans-serif}
.gs .maplibregl-ctrl-attrib a{color:#22d3ee}
@media (prefers-reduced-motion:reduce){.gs .gsrings,.gs .gsload .arc,.gs .gsload .arc2,.gs .gsgo .ar svg{animation:none!important;transition:none!important}}
`;

const GS_RINGS = '<svg class="gsrings" viewBox="-100 -100 200 200" aria-hidden="true">'
  + [1.1, 1.22, 1.38, 1.6].map((k, i) => `<circle r="${50 * k}" stroke-dasharray="${i % 2 ? '1 3' : '14 4 2 4'}"/>`).join('')
  + Array.from({length: 72}, (_, i) => { const a = i * 5 * Math.PI / 180, r0 = 64, r1 = r0 + (i % 6 ? 2 : 6);
      return `<line x1="${(r0 * Math.cos(a)).toFixed(1)}" y1="${(r0 * Math.sin(a)).toFixed(1)}" x2="${(r1 * Math.cos(a)).toFixed(1)}" y2="${(r1 * Math.sin(a)).toFixed(1)}"/>`; }).join('')
  + '</svg>';
const GS_LOAD = '<svg class="gsload" viewBox="0 0 104 104" aria-hidden="true"><circle class="arc2" cx="52" cy="52" r="50"/>'
  + '<circle class="arc" cx="52" cy="52" r="50"/></svg>';
const GS_ARROW = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12h14M13 6l6 6-6 6"/></svg>';

function gsStars(c) {
  const w = c.clientWidth, h = c.clientHeight; if (!w) return;
  c.width = w; c.height = h; const g = c.getContext('2d'); let seed = 23;
  const r = () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647; };
  for (let i = 0; i < w * h / 1800; i++) {
    const a = 0.15 + 0.75 * Math.pow(r(), 3), s = r() < 0.03 ? 2 : 1;
    g.fillStyle = `rgba(255,255,255,${a.toFixed(2)})`; g.fillRect(Math.floor(r() * w), Math.floor(r() * h), s, s);
  }
}

function gsColours(map) {  // as the wall (D199): the Earth in grey far out, the dark street map close in
  const FAR = (far, near) => ['interpolate', ['linear'], ['zoom'], 3.5, far, 7, near];
  map.getStyle().layers.forEach((l) => { try {
    if (l.type === 'background') map.setPaintProperty(l.id, 'background-color', FAR('#000000', '#262b31'));
    else if (l.type === 'fill' && /water|ocean|sea/.test(l.id)) map.setPaintProperty(l.id, 'fill-color', FAR('#000000', '#090b0e'));
    else if (l.type === 'line' && /boundary|admin/.test(l.id)) map.setPaintProperty(l.id, 'line-opacity', FAR(0, 1));
    else if (l.type === 'symbol') { map.setPaintProperty(l.id, 'text-color', '#aab3bf'); map.setPaintProperty(l.id, 'text-opacity', FAR(0, 1)); map.setPaintProperty(l.id, 'icon-opacity', FAR(0, 1)); }
  } catch (e) {} });
  const under = map.getStyle().layers.find((l) => l.type === 'symbol');
  map.addSource('gs-earth', {type: 'raster', tiles: [GL_EARTH], tileSize: 256, maxzoom: 8, attribution: 'Blue Marble: NASA Earth Observatory (GIBS)'});
  map.addLayer({id: 'gs-earth', type: 'raster', source: 'gs-earth', paint: {'raster-saturation': -1, 'raster-contrast': 0.2,
    'raster-brightness-min': 0.1, 'raster-opacity': FAR(1, 0), 'raster-fade-duration': 300}}, under && under.id);
  map.addSource('gs-ofm', {type: 'vector', url: GL_BUILDINGS});
  map.addLayer({id: 'gs-bld', type: 'fill-extrusion', source: 'gs-ofm', 'source-layer': 'building', minzoom: 14,
    paint: {'fill-extrusion-color': '#3a414a', 'fill-extrusion-opacity': 0.92,
            'fill-extrusion-height': ['coalesce', ['get', 'render_height'], 6], 'fill-extrusion-base': ['coalesce', ['get', 'render_min_height'], 0]}});
}

// el: the builder's card; h: {place(lat, lon, acc), type(), skip()}, each called once the globe is gone
function globeStart(el, h) {
  const box = document.createElement('div'); box.className = 'gs'; box.setAttribute('role', 'region'); box.setAttribute('aria-label', 'Start: share your location');
  box.innerHTML = `<canvas class="gsstars"></canvas>${GS_RINGS}<div class="gsmap"></div>${GS_LOAD}
    <div class="gshead"><span>Second Look</span><span>Step 1 · your place</span></div>
    <h2 class="gstitle">Every crack<br>has a place. <em>Start with yours.</em></h2>
    <div class="gsact"><button class="gsgo" type="button">Share my location<span class="ar">${GS_ARROW}${GS_ARROW}</span></button>
      <form class="gsaddr" hidden><input type="text" aria-label="Street and city" placeholder="Street and city" maxlength="200" autocomplete="street-address"><button type="submit" aria-label="Find">${GS_ARROW}</button></form>
      <div class="gsalt"><button type="button" data-k="type">Write the address</button><button type="button" data-k="skip">Skip</button></div>
      <p class="gsmsg" role="status"></p></div>`;
  const st = document.createElement('style'); st.textContent = GS_CSS; box.prepend(st);
  el.prepend(box); el.classList.add('globing');
  const mapEl = box.querySelector('.gsmap'), msg = box.querySelector('.gsmsg'), calm = !matchMedia('(prefers-reduced-motion: reduce)').matches;
  let map = null, dead = false, seeking = false;
  requestAnimationFrame(() => gsStars(box.querySelector('.gsstars')));
  const size = () => { const d = Math.min(box.clientWidth, box.clientHeight) * 1.25; box.style.setProperty('--gd', d + 'px'); };
  size(); new ResizeObserver(size).observe(box);
  const worldZ = () => Math.log2(Math.min(mapEl.clientWidth, mapEl.clientHeight) / 512) + GS_FIT;
  const finish = (f) => { if (dead) return; dead = true; el.classList.remove('globing'); box.remove(); if (map) map.remove(); f(); };
  glLoad().then(() => {
    if (dead) return;
    const link = document.createElement('link'); link.rel = 'stylesheet'; link.href = GL_LIB + '.css'; box.prepend(link);
    map = new maplibregl.Map({container: mapEl, style: GL_STYLE, center: [10, 24], zoom: worldZ(), maxZoom: 19, maxPitch: 70,
      renderWorldCopies: false, attributionControl: false, interactive: true});
    map.addControl(new maplibregl.AttributionControl({compact: true}), 'bottom-right');
    map.on('style.load', () => { map.setProjection({type: 'globe'}); gsColours(map); map.jumpTo({zoom: worldZ()}); });
    map.on('sourcedata', (e) => { if (e.tile || e.isSourceLoaded) map.triggerRepaint(); });
    let still = 0; ['mousedown', 'touchstart', 'wheel'].forEach((ev) => map.on(ev, () => { still = performance.now(); }));
    const spin = () => {
      if (dead) return;
      if (calm && !box.classList.contains('down') && !map.isMoving() && performance.now() - still > 3000) {
        const c = map.getCenter(); map.setCenter([c.lng + (seeking ? 0.12 : 0.025), c.lat]);  // faster while looking
      }
      requestAnimationFrame(spin);
    };
    requestAnimationFrame(spin);
  }).catch(() => {});  // offline: the stars, the rings and the button are enough
  const fly = (lat, lon, acc) => {
    box.classList.remove('seeking'); box.classList.add('down');
    if (!map) { h.place(lat, lon, acc); return; }
    const pin = document.createElement('div'); pin.className = 'gspin';
    new maplibregl.Marker({element: pin}).setLngLat([lon, lat]).addTo(map);
    map.flyTo({center: [lon, lat], zoom: 17.4, pitch: 58, bearing: -24, duration: calm ? 6500 : 0, curve: 1.5, essential: true});
    // down at the place: the builder looks for the building now; the globe stays until the map answers (stop())
    map.once('moveend', () => { msg.textContent = 'Finding your building…'; box.querySelector('.gsact').style.opacity = 1; h.place(lat, lon, acc); });
  };
  box.querySelector('.gsgo').onclick = () => {
    if (seeking) return;
    if (!navigator.geolocation) { msg.textContent = 'This phone does not give its place here. Write the address.'; return; }
    // browsers give the place only on a secure link (https, or localhost on this computer): say so plainly
    if (!window.isSecureContext) { msg.textContent = 'This link cannot ask for your place (it is not https). Write the address, or skip.'; return; }
    seeking = true; box.classList.add('seeking'); msg.textContent = 'Looking for your place…';
    navigator.geolocation.getCurrentPosition((p) => { seeking = false; msg.textContent = ''; fly(p.coords.latitude, p.coords.longitude, Math.round(p.coords.accuracy)); },
      (e) => { seeking = false; box.classList.remove('seeking');
        msg.textContent = e.code === 1 ? 'The phone did not allow it. Write the address, or skip.' : 'The phone did not find its place. Write the address, or skip.'; },
      {enableHighAccuracy: true, timeout: 15000});
  };
  const form = box.querySelector('.gsaddr'), input = form.querySelector('input'), typeBtn = box.querySelector('.gsalt [data-k=type]');
  typeBtn.onclick = () => {  // the address on the globe itself; the button goes back to the location
    const on = !box.classList.contains('typing'); box.classList.toggle('typing', on); form.hidden = !on;
    typeBtn.textContent = on ? 'Use my location' : 'Write the address'; msg.textContent = ''; if (on) input.focus();
  };
  form.onsubmit = (e) => {
    e.preventDefault(); const t = input.value.trim(); if (t.length < 3 || seeking) return;
    seeking = true; box.classList.add('seeking'); msg.textContent = 'Looking for the address…'; h.find(t);
    const asked = t; setTimeout(() => { if (seeking && input.value.trim() === asked) { seeking = false; box.classList.remove('seeking'); msg.textContent = 'The map does not answer now. Try again, or skip.'; } }, 25000);
  };
  box.querySelector('.gsalt [data-k=skip]').onclick = () => finish(h.skip);
  return {
    stop: () => finish(() => {}),
    say: (t) => { seeking = false; box.classList.remove('seeking'); msg.textContent = t; },  // not found: try again
    land: (lat, lon, then) => {  // the map found it: fly there (unless already down), then the questions
      seeking = false;
      if (box.classList.contains('down') || !map) { finish(then); return; }
      h.place = () => {}; fly(lat, lon, null);
      map.once('moveend', () => setTimeout(() => finish(then), 500));
    },
  };
}
