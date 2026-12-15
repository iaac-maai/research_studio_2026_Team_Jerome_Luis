// D219: the way in is the wall's globe (world_map.py, D196 to D199): the real Earth in black and white, stars, rings,
// turning slowly. A white button "Share my location" (its arrow moves on hover); while the phone looks for its place a
// cyan ring turns around the globe; then the map flies down to the place, in 3D, and the questions start there.
// MapLibre GL from unpkg, as on the wall; without it (offline) the button still works over the stars.
const GL_LIB = 'https://unpkg.com/maplibre-gl@5.6.0/dist/maplibre-gl';
const GL_STYLE = 'https://basemaps.cartocdn.com/gl/dark-matter-gl-style/style.json';
const GL_EARTH = 'https://gibs.earthdata.nasa.gov/wmts/epsg3857/best/BlueMarble_NextGeneration/default/'
  + 'GoogleMapsCompatible_Level8/{z}/{y}/{x}.jpeg';
const GL_BUILDINGS = 'https://tiles.openfreemap.org/planet';
// Luis, 15 Dec 2026: a phone (touch, small screen) draws the maps at most at twice its points, not three times, and
// keeps less of Google's 3D in memory (builder_stage.js): a phone's browser closes a page that takes too much
const GL_PHONE = matchMedia('(pointer: coarse)').matches && Math.min(screen.width, screen.height) <= 820;
const GL_RATIO = Math.min(window.devicePixelRatio || 1, GL_PHONE ? 2 : 3);
const GL_IOS = /iP(hone|ad|od)/.test(navigator.userAgent) || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);
// the light the crack opens into (builder_intro.js): the globe's page has its colour, so the one becomes the other
const GS_LIGHT = 'radial-gradient(circle at 50% 48%,#ffffff 0%,#f1fcfe 38%,#dcf3f7 78%,#cbe9ef 100%)';

function glLoad() {
  if (window.maplibregl) return Promise.resolve();
  if (!window.__slMapLib) window.__slMapLib = new Promise((ok, no) => {
    const s = document.createElement('script'); s.src = GL_LIB + '.js'; s.onload = ok; s.onerror = no;
    document.head.appendChild(s); });
  return window.__slMapLib;
}

const GS_CSS = `
.bb.globing > :not(.gs):not(style):not(link):not(.intro){display:none}
.gs{position:relative;height:min(84vh,760px);min-height:520px;border-radius:14px;overflow:hidden;background:#000;color:#eef1f5;
  font-family:ui-monospace,"SF Mono",Menlo,monospace}
/* the way in fills the whole screen, in the light of the crack, until the place is given */
.bb.globing{border:0;background:transparent}
.bb.globing::after{display:none}
.bb.globing > .gs{position:fixed;inset:0;width:100vw;height:100vh;height:100dvh;min-height:0;border-radius:0;z-index:2147482000;background:${GS_LIGHT};color:#0b1418}
.bb.globing > .gs .gsrings{stroke:rgba(8,46,58,.22)}
.bb.globing > .gs .gshead{color:#47575f}
.bb.globing > .gs .gstitle{color:#0b1418}
.bb.globing > .gs .gstitle em{color:#0597ae}
.bb.globing > .gs .gsgo{background:#0b0d10;color:#fff;box-shadow:0 0 0 1px rgba(0,0,0,.2),0 14px 40px rgba(5,60,75,.25)}
.bb.globing > .gs .gsgo .ar{background:#22d3ee;color:#04222a}
.bb.globing > .gs .gsgo:hover,.bb.globing > .gs .gsgo:focus-visible{box-shadow:0 0 0 1px #0b0d10,0 18px 50px rgba(5,90,110,.35)}
.bb.globing > .gs .gsalt button{color:#13232a;border-bottom-color:rgba(0,0,0,.35)}
.bb.globing > .gs .gsalt button:hover{color:#0597ae;border-color:#0597ae}
.bb.globing > .gs .gsaddr{box-shadow:0 0 0 1px rgba(0,0,0,.18),0 14px 40px rgba(5,60,75,.2)}
.bb.globing > .gs .gsmsg{color:#24353d}
.bb.globing > .gs.down .gsmsg{background:rgba(255,255,255,.85)}
/* Luis, 15 Dec 2026: on a phone the line under the buttons sat behind the browser's bar, so a refused location looked
   like a dead button: what the page says now stands above the button, on a card, readable */
.bb.globing > .gs:not(.down) .gsmsg:not(:empty){order:-1;max-width:330px;margin:0 16px 4px;padding:11px 15px;border-radius:14px;background:rgba(255,255,255,.94);
  color:#0b1418;font:500 14px/1.4 "Inter Wall",-apple-system,sans-serif;letter-spacing:0;box-shadow:0 0 0 1px rgba(0,0,0,.08),0 10px 30px rgba(5,60,75,.18)}
.bb.globing > .gs .maplibregl-ctrl-attrib{background:rgba(255,255,255,.7)!important;color:#47575f}
.bb.globing > .gs .maplibregl-ctrl-attrib a{color:#0597ae}
.bb.globing > .gs .sllang > button{background:rgba(255,255,255,.75);color:#0b1418;border-color:rgba(0,0,0,.25)}
@media (max-width:560px){.bb .gs .gstitle{font-size:27px}.gs .gsact{bottom:34px}}
/* made under the crack's film (builder_intro.js) and shown as its light fades: the globe grows out of the light */
.gs .gshead{transition:opacity 1s ease .4s}.bb .gs .gstitle,.gs .gsact{transition:opacity 1s ease 1.3s}  /* D256: they come up while the wall dissolves */
.gs.waiting .gshead,.bb .gs.waiting .gstitle,.gs.waiting .gsact,.gs.waiting .gsrings{opacity:0}
.gs .gsmap,.gs .gsstars{position:absolute;inset:0}
.gs .gsstars{pointer-events:none}
.gs .gsrings{position:absolute;left:50%;top:var(--gy,50%);width:var(--gd,520px);height:var(--gd,520px);transform:translate(-50%,-50%);
  pointer-events:none;fill:none;stroke:rgba(255,255,255,.18);stroke-width:.18;animation:gsturn 240s linear infinite;transition:opacity .8s}
.gs .gsload{position:absolute;left:50%;top:var(--gy,50%);width:calc(var(--gd,520px) * .64);height:calc(var(--gd,520px) * .64);
  transform:translate(-50%,-50%);pointer-events:none;opacity:0;transition:opacity .5s}
.gs .gsload circle{fill:none;stroke-linecap:round}
.gs .gsload .arc{stroke:#22d3ee;stroke-width:1.6;stroke-dasharray:60 254;filter:drop-shadow(0 0 4px #22d3ee);
  transform-origin:50% 50%;animation:gsspin 1.4s linear infinite}
.gs .gsload .arc2{stroke:rgba(34,211,238,.35);stroke-width:.6;stroke-dasharray:4 6;transform-origin:50% 50%;animation:gsspin 9s linear infinite reverse}
.gs.seeking .gsload{opacity:1}
.gs.down .gsrings,.gs.down .gsstars{opacity:0}
@keyframes gsturn{from{transform:translate(-50%,-50%) rotate(0)}to{transform:translate(-50%,-50%) rotate(360deg)}}
@keyframes gsspin{to{transform:rotate(360deg)}}
.gs .gsr{display:flex;align-items:center;gap:12px}
.gs .gshead{position:absolute;left:18px;right:18px;top:16px;display:flex;align-items:center;justify-content:space-between;font-size:11px;
  letter-spacing:.12em;text-transform:uppercase;color:#9aa4b1;z-index:3;pointer-events:none}
.bb .gs .gstitle{color:#fff;font-weight:700;padding:0;position:absolute;left:18px;right:18px;top:44px;z-index:3;font:700 30px/1.05 -apple-system,"Helvetica Neue",Arial,sans-serif;
  letter-spacing:-.02em;margin:0;pointer-events:none;transition:opacity .6s}
.gs .gstitle em{font-style:normal;color:#22d3ee}
.gs .gsact{position:absolute;left:0;right:0;bottom:46px;z-index:3;display:flex;flex-direction:column;align-items:center;gap:10px;transition:opacity .5s,transform .25s;transform:translateY(calc(-1 * var(--kb,0px)))}
.gs .gsgo{display:inline-flex;align-items:center;gap:14px;background:#fff;color:#0b0d10;border:0;border-radius:999px;
  padding:16px 18px 16px 24px;font:700 15px/1 -apple-system,"Helvetica Neue",Arial,sans-serif;cursor:pointer;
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
.gs .gsalt button{background:none;border:0;color:#cfd6de;font:600 12px/1 ui-monospace,"SF Mono",Menlo,monospace;letter-spacing:.08em;
  text-transform:uppercase;cursor:pointer;padding:6px 2px;border-bottom:1px solid rgba(255,255,255,.3)}
.gs .gsalt button:hover{color:#22d3ee;border-color:#22d3ee}
.gs .gsaddr{display:flex;width:min(330px,86%);background:#fff;border-radius:999px;padding:5px 5px 5px 20px;box-shadow:0 0 0 1px rgba(255,255,255,.4),0 10px 40px rgba(34,211,238,.18)}
.gs .gsaddr[hidden]{display:none}
.gs .gsaddr input{flex:1;min-width:0;border:0;outline:0;background:transparent;color:#0b0d10;font:600 16px/1 -apple-system,"Helvetica Neue",Arial,sans-serif}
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
.gs .maplibregl-ctrl-attrib{background:rgba(0,0,0,.55)!important;color:#9aa4b1;font-family:-apple-system,sans-serif}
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
    g.fillStyle = `rgba(${c.dataset.ink || '255,255,255'},${(a * (c.dataset.ink ? .35 : 1)).toFixed(2)})`; g.fillRect(Math.floor(r() * w), Math.floor(r() * h), s, s);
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

// el: the builder's card; h: {place(lat, lon, acc), find(text), skip(), adopt(box, map)}. o.hidden: made under the
// crack's film and shown by reveal(), the globe growing out of the light
/*LOGO*/
function globeStart(el, h, o = {}) {
  const box = document.createElement('div'); box.className = 'gs'; box.setAttribute('role', 'region'); box.setAttribute('aria-label', 'Start: share your location');
  box.innerHTML = `<canvas class="gsstars"></canvas>${GS_RINGS}<div class="gsmap"></div>${GS_LOAD}
    <div class="gshead"><span class="gslogo">${typeof SL_LOGO === 'object' ? SL_LOGO.html : 'Second Look'}</span><span class="gsr"><span>Step 1 · your place</span></span></div>
    <h2 class="gstitle">Every crack<br>has a place. <em>Start with yours.</em></h2>
    <div class="gsact"><button class="gsgo" type="button">Share my location<span class="ar">${GS_ARROW}${GS_ARROW}</span></button>
      <form class="gsaddr" hidden><input type="text" enterkeyhint="search" aria-label="Street and city" placeholder="Street and city" maxlength="200" autocomplete="street-address"><button type="submit" aria-label="Find">${GS_ARROW}</button></form>
      <div class="gsalt"><button type="button" data-k="type">Write the address</button><button type="button" data-k="skip">Skip</button></div>
      <p class="gsmsg" role="status"></p></div>`;
  const st = document.createElement('style'); st.textContent = GS_CSS; box.prepend(st);
  box.querySelector('.gsr').appendChild(langButton());  // D232: the language, at the top, before anything is asked
  if (o.hidden) box.classList.add('waiting');
  el.prepend(box); el.classList.add('globing');
  const mapEl = box.querySelector('.gsmap'), msg = box.querySelector('.gsmsg'), calm = !matchMedia('(prefers-reduced-motion: reduce)').matches;
  let map = null, dead = false, seeking = false, shown = !o.hidden;
  box.querySelector('.gsstars').dataset.ink = '8,46,58';
  requestAnimationFrame(() => gsStars(box.querySelector('.gsstars')));
  // the globe fills the page: about .62 of its long side, at most 1.3 times its short side (it may pass the edges of a phone)
  // Luis, 15 Dec 2026: the globe stands in the free space between the title and the buttons, never behind the words
  // (a long title, as in German, or a message over the buttons, ran over it on a phone); a little out of the sides is fine
  const gap = () => {
    const b = box.getBoundingClientRect(), t = box.querySelector('.gstitle').getBoundingClientRect(), a = box.querySelector('.gsact').getBoundingClientRect();
    if (!b.height || !t.height || !a.height) return null;
    const top = t.bottom - b.top + 14, bot = a.top - b.top - 14;
    return bot - top > 120 ? {top, bot} : null;
  };
  const diam = () => {
    const w = box.clientWidth || innerWidth, h = box.clientHeight || innerHeight, d = Math.max(240, Math.min(Math.max(w, h) * .62, Math.min(w, h) * 1.3)), g = gap();
    return g ? Math.max(160, Math.min(d, g.bot - g.top)) : d;
  };
  const place = () => {  // the globe's middle in the gap: the map's padding moves its centre, the rings follow
    const h = box.clientHeight || innerHeight, g = gap(), y = g ? (g.top + g.bot) / 2 : h / 2;
    box.style.setProperty('--gy', y + 'px');
    if (map && !box.classList.contains('down')) map.setPadding(y < h / 2 ? {top: 0, bottom: h - 2 * y, left: 0, right: 0} : {top: 2 * y - h, bottom: 0, left: 0, right: 0});
  };
  const size = () => {
    const was = box.style.getPropertyValue('--gd'); box.style.setProperty('--gd', diam() * 1.22 + 'px'); place();
    if (map && was && was !== box.style.getPropertyValue('--gd') && !box.classList.contains('down') && !map.isMoving()) map.jumpTo({zoom: worldZ()});
  };
  size(); new ResizeObserver(size).observe(box); new ResizeObserver(size).observe(box.querySelector('.gsact'));
  const worldZ = () => Math.log2(diam() * Math.PI / 512), smallZ = () => worldZ() - 3.4;  // out of the crack's light: small, then large
  const finish = (f) => { if (dead) return; dead = true; el.classList.remove('globing'); box.remove(); if (map) map.remove(); f(); };
  // D229: landed at the place, the globe's box and map stay and become the scene of the building (builder_stage.js)
  let pinM = null;
  // Luis, 15 Dec 2026: no jump at the landing: the box glides from the full screen to its place under the logo's bar
  // (FLIP: where it was, where it is now, then eased from the one to the other); its head and words fade out
  const glide = (r0) => requestAnimationFrame(() => {
    const r1 = box.getBoundingClientRect(); if (!calm || !r1.width || !r1.height) return;
    const sx = r0.width / r1.width, sy = r0.height / r1.height, dx = r0.left - r1.left, dy = r0.top - r1.top;
    if (Math.abs(dx) + Math.abs(dy) < 1 && Math.abs(sx - 1) + Math.abs(sy - 1) < .01) return;
    box.style.transformOrigin = '0 0'; box.style.transition = 'none'; box.style.transform = `translate(${dx}px,${dy}px) scale(${sx},${sy})`;
    void box.offsetWidth;
    box.style.transition = 'transform 900ms cubic-bezier(.22,.7,.2,1)'; box.style.transform = '';
    setTimeout(() => { box.style.transition = ''; box.style.transformOrigin = ''; }, 950);
  });
  const give = (f) => {
    if (dead) return; if (!map || !h.adopt) { finish(f); return; }
    const r0 = box.getBoundingClientRect();
    dead = true; box.classList.remove('seeking'); box.classList.add('landing'); setTimeout(() => box.classList.remove('landing'), 1000);
    if (pinM) pinM.remove(); h.adopt(box, map); el.classList.remove('globing'); f(); glide(r0);
  };
  glLoad().then(() => {
    if (dead) return;
    const link = document.createElement('link'); link.rel = 'stylesheet'; link.href = GL_LIB + '.css'; box.prepend(link);
    // Luis, 15 Dec 2026: a phone keeps fewer map tiles and parses them in two background threads, not three
    if (GL_PHONE && !window.__slWorkers) { window.__slWorkers = 1; try { maplibregl.setWorkerCount(2); } catch (e) {} }
    map = new maplibregl.Map({container: mapEl, style: GL_STYLE, center: [10, 24], zoom: shown ? worldZ() : smallZ(), maxZoom: 19, maxPitch: 70,
      renderWorldCopies: false, attributionControl: false, interactive: true, pixelRatio: GL_RATIO,
      ...(GL_PHONE ? {maxTileCacheSize: 32, maxTileCacheZoomLevels: 3} : {})});
    map.addControl(new maplibregl.AttributionControl({compact: true}), 'bottom-right');
    map.on('style.load', () => {
      map.setProjection({type: 'globe'}); gsColours(map); place();
      if (box.classList.contains('down')) return;  // never into the flight to the place
      if (!shown) map.jumpTo({zoom: smallZ()}); else if (!map.isMoving()) map.easeTo({zoom: worldZ(), duration: calm ? 1400 : 0});
    });
    map.on('sourcedata', (e) => { if (e.tile || e.isSourceLoaded) map.triggerRepaint(); });
    let still = 0; ['mousedown', 'touchstart', 'wheel'].forEach((ev) => map.on(ev, () => { still = performance.now(); }));
    const spin = () => {
      if (dead) return;
      if (calm && shown && !box.classList.contains('down') && !map.isMoving() && performance.now() - still > 3000) {
        const c = map.getCenter(); map.setCenter([c.lng + (seeking ? 0.12 : 0.025), c.lat]);  // faster while looking
      }
      requestAnimationFrame(spin);
    };
    requestAnimationFrame(spin);
  }).catch(() => {});  // offline: the stars, the rings and the button are enough
  // the flight down to the place, then `then`. It counts as arrived also when the move was cut short (a touch, the map's
  // style loading late) or there was none ("reduce motion"), and at the latest a little after its time: the camera is
  // then put at the place. (Waiting for the move's end alone left the phone on the map, without the questions.)
  const fly = (lat, lon, then) => {
    box.classList.remove('seeking'); box.classList.add('down');
    if (!map) { then(); return; }
    map.setPadding({top: 0, bottom: 0, left: 0, right: 0});  // the flight down to the middle of the screen again
    const pin = document.createElement('div'); pin.className = 'gspin';
    if (pinM) pinM.remove(); pinM = new maplibregl.Marker({element: pin}).setLngLat([lon, lat]).addTo(map);
    if (h.prime) try { h.prime(map, lat, lon); } catch (e) { console.warn('prime:', e); }  // Luis, 15 Dec 2026: Google's 3D comes in on the way down
    // it lands where the first question's view is (builder_stage.js frameOf 'pick': about 70 m across, from 52°), so the
    // scene that takes the map over needs no second move
    const phone = innerWidth <= 820, W = box.clientWidth || innerWidth, H = box.clientHeight || innerHeight, px = phone ? Math.min(W, H * .62) : Math.min(W * .6, H - 70);
    const z = Math.max(16, Math.min(19.5, Math.log2(78271.5 * Math.cos(lat * Math.PI / 180) * px / 70)));
    const at = {center: [lon, lat], zoom: z, pitch: 52, bearing: -24}, dur = calm ? 6500 : 0;
    let over = false, t = 0;
    const end = () => {
      if (over || dead) return; over = true; clearTimeout(t); map.off('moveend', end);
      if (map.getZoom() < 16) map.jumpTo(at);
      msg.textContent = 'Finding your building…'; box.querySelector('.gsact').style.opacity = 1; then();
    };
    if (!dur) { map.once('moveend', end); map.flyTo(Object.assign({duration: 0, essential: true}, at)); t = setTimeout(end, 2500); return; }  // without motion the move ends at once, inside flyTo
    // Luis, 15 Dec 2026: in two moves: the flight to just above the roofs, still moving at its end, then a slow last
    // descent (2.4 s) while Google's 3D dissolves in (builder_stage.js prime), so the landing is no switch
    const mid = Object.assign({}, at, {zoom: at.zoom - 1.6, pitch: 40, bearing: -10}), D1 = dur - 1800, D2 = 2400;
    map.flyTo(Object.assign({duration: D1, curve: 1.5, essential: true, easing: (x) => .5 * x + .5 * x * x * (3 - 2 * x)}, mid));
    map.once('moveend', () => { if (over || dead) return; map.easeTo(Object.assign({duration: D2, essential: true, easing: (x) => 1 - Math.pow(1 - x, 3)}, at)); map.once('moveend', end); });
    t = setTimeout(end, D1 + D2 + 2500);
  };
  // Luis, 15 Dec 2026: when the phone gives no place, the address field opens at once and the words say what to do
  const toAddress = (say) => { typing(true, false); msg.textContent = say; };
  box.querySelector('.gsgo').onclick = () => {
    if (seeking) return;
    if (!navigator.geolocation) { if (h.diag) h.diag('geo', {no: 'api'}); toAddress('This phone does not give its place here. Write the address.'); return; }
    // browsers give the place only on a secure link (a secure link, or localhost on this computer): say so plainly
    if (!window.isSecureContext) { if (h.diag) h.diag('geo', {no: 'insecure'}); toAddress('This link cannot ask for your place (it is not a secure link). Write the address, or skip.'); return; }
    seeking = true; box.classList.add('seeking'); msg.textContent = 'Looking for your place…';
    // first the precise place (GPS); indoors that often fails or takes too long: then the network's place, coarser
    const locate = (high) => navigator.geolocation.getCurrentPosition((p) => {
      seeking = false; msg.textContent = ''; const la = p.coords.latitude, lo = p.coords.longitude, acc = Math.round(p.coords.accuracy);
      if (h.diag) h.diag('geo', {ok: true, acc});
      fly(la, lo, () => h.place(la, lo, acc));
    }, (e) => {
      if (e.code !== 1 && high) { msg.textContent = 'Still looking…'; locate(false); return; }
      seeking = false; box.classList.remove('seeking');
      if (h.diag) h.diag('geo', {code: e.code, message: String(e.message || '').slice(0, 120)});
      toAddress(e.code !== 1 ? 'The phone did not find its place. Write the address, or skip.'
        : GL_IOS ? 'Location is off for this page. On the iPhone: Settings › Privacy & Security › Location Services › Safari Websites › While Using the App. Or write the address.'
        : "The phone did not allow it. Allow the location for this browser in the phone's settings, or write the address.");
    }, high ? {enableHighAccuracy: true, timeout: 12000, maximumAge: 60000} : {enableHighAccuracy: false, timeout: 20000, maximumAge: 600000});
    locate(true);
  };
  const form = box.querySelector('.gsaddr'), input = form.querySelector('input'), typeBtn = box.querySelector('.gsalt [data-k=type]');
  function typing(on, focus = true) {  // the address on the globe itself; the button goes back to the location
    box.classList.toggle('typing', on); form.hidden = !on;
    typeBtn.textContent = on ? 'Use my location' : 'Write the address'; msg.textContent = ''; if (on && focus) input.focus();
  }
  typeBtn.onclick = () => typing(!box.classList.contains('typing'));
  // D244: on a phone the keyboard covers the bottom of the screen: the field and its words move up above it
  const vv = window.visualViewport, lift = () => { const k = vv ? Math.max(0, innerHeight - vv.height - vv.offsetTop) : 0; box.style.setProperty('--kb', (k > 80 ? k - 24 : 0) + 'px'); };
  if (vv) { vv.addEventListener('resize', lift); vv.addEventListener('scroll', lift); }
  input.addEventListener('focus', () => setTimeout(lift, 350)); input.addEventListener('blur', () => setTimeout(lift, 100));
  form.onsubmit = (e) => {
    e.preventDefault(); const t = input.value.trim(); if (t.length < 3 || seeking) return; input.blur();
    seeking = true; box.classList.add('seeking'); msg.textContent = 'Looking for the address…'; h.find(t);
    const asked = t; setTimeout(() => { if (seeking && input.value.trim() === asked) { seeking = false; box.classList.remove('seeking'); msg.textContent = 'The map does not answer now. Try again, or skip.'; } }, 25000);
  };
  box.querySelector('.gsalt [data-k=skip]').onclick = () => finish(h.skip);
  return {
    stop: () => (box.classList.contains('down') ? give : finish)(() => {}),
    say: (t) => { seeking = false; box.classList.remove('seeking'); msg.textContent = t; },  // not found: try again
    land: (lat, lon, then) => {  // the map found it: fly there (unless already down), then the questions
      seeking = false;
      if (box.classList.contains('down') || !map) { give(then); return; }
      fly(lat, lon, () => give(then));  // at once: the questions come with the building, no pause
    },
    reveal: () => {  // the crack's light fades: the globe grows out of it, then the words come
      if (shown) return; shown = true; box.classList.remove('waiting');
      if (map && !box.classList.contains('down')) map.easeTo({zoom: worldZ(), duration: calm ? 1900 : 0, easing: (t) => 1 - Math.pow(1 - t, 3)});  // D254: short and smooth
    },
  };
}
