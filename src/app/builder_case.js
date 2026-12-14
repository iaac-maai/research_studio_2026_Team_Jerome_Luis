// The drawn building for the engineer, on the wall (spec/features/building_builder.md). Same drawings and same model as
// the resident's page (builder_art.js, builder.js); nothing to fill in, only to read. Joined by building_view.py.
const CASE_CSS = `
.bb.case{background:transparent;border:0;box-shadow:none;border-radius:0;overflow:visible;-webkit-user-select:text;user-select:text}
.case .bar{display:flex;align-items:baseline;gap:8px;flex-wrap:wrap;margin:0 0 10px}
.case .bar b{font-size:18px;font-weight:600}.case .bar span{font-size:13px;color:var(--mut)}
.case .path{border:1px solid var(--bd);border-radius:14px;background:var(--tile);margin-bottom:10px;overflow:hidden}
.case .path div{display:grid;grid-template-columns:120px 1fr;gap:10px;padding:7px 12px;font-size:15px;line-height:1.35}
.case .path div+div{border-top:1px solid var(--bd)}
.case .path small{font-size:13px;color:var(--mut);padding-top:1px}.case .path b{font-weight:600}
.case .path .hot b{color:#ff4d6a}.bb.lite.case .path .hot b{color:#d6334f}
.case details{margin-top:14px;border:1px solid var(--bd);border-radius:14px;background:var(--tile)}
.case summary{cursor:pointer;padding:11px 12px;font-size:14px;font-weight:600}
.case details .facts{padding:0 10px 10px}
.case .stage{border:1px solid var(--bd);border-radius:16px;overflow:hidden}
.case .pane{height:290px}
.case .two{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-top:10px}
.case .fig{border:1px solid var(--bd);border-radius:16px;background:var(--pic);overflow:hidden;position:relative;min-width:0}
.case .fig canvas{display:block;width:100%;height:270px}
.case .fig svg.draw{border:0;border-radius:0;height:270px;max-height:270px!important}
.case .fig p{margin:0;padding:8px 10px;font-size:13px;color:var(--mut);border-top:1px solid var(--bd);background:var(--tile);line-height:1.4}
.case .fig p b{color:var(--fg);font-weight:600}
.case h4{font-size:14px;font-weight:600;margin:16px 0 8px;padding:0;color:var(--fg)}
.case .signs,.case .facts{display:grid;grid-template-columns:repeat(auto-fill,minmax(132px,1fr));gap:8px}
.case .tile{border:1px solid var(--bd);border-radius:14px;background:var(--tile);overflow:hidden}
.case .tile svg{display:block;width:100%;height:auto}
.case .tile div{padding:7px 9px 9px;font-size:14px;font-weight:600;line-height:1.25}
.case .tile small{display:block;font-size:11.5px;font-weight:400;color:var(--mut);margin-bottom:1px}
.case .signs .tile{border-color:var(--gh-attention,#ffb224)}
.case .none{font-size:13.5px;color:var(--mut);margin:0;line-height:1.5}
.case .key{display:inline-flex;align-items:center;gap:5px;margin-right:9px;white-space:nowrap}.case .key i{width:11px;height:11px;border-radius:3px;display:inline-block}
@media (max-width:420px){.case .two{grid-template-columns:1fr}.case .pane{height:220px}}
`;
const own = (o, k) => typeof k === 'string' && Object.prototype.hasOwnProperty.call(o, k);
const COMPASS = ['east', 'north-east', 'north', 'north-west', 'west', 'south-west', 'south', 'south-east'];
// which side, in words: the compass when the outline comes from the map (north is up there), else from the street
function sideWord(S, j) {
  if (typeof j !== 'number' || !S.outline || !S.outline[j]) return '';
  if (j === S.street) return 'street side';
  const n = outOf(S.outline, j).n;
  if (S.formFrom === 'map') return COMPASS[(Math.round(Math.atan2(n[1], n[0]) / (Math.PI / 4)) + 8) % 8] + ' side';
  if (S.street === null) return '';
  const r = rot(n, turn(S));  // the street is at the bottom of the drawing
  return Math.abs(r[1]) >= Math.abs(r[0]) ? (r[1] > 0 ? 'back' : 'front') : r[0] > 0 ? 'right, seen on the plan' : 'left, seen on the plan';
}
function fromCase(b) {
  const S = Object.assign(fresh(), {ground: b.ground, soil: b.soil});
  'lat lon from outline hole street use blocks age base upper roof frame stairs room side spot nexts kind built front deep people core made part start flats stairsn people_est'.split(' ').forEach((k) => { S[k] = b[k] ?? null; });
  ['has', 'past', 'state', 'alarm', 'near', 'touch', 'tall', 'posts', 'others', 'nearby', 'since'].forEach((k) => { S[k] = b[k] || []; S[k + 'Said'] = b[k] !== null && b[k] !== undefined; });
  return Object.assign(S, {around: b.around || [], level: typeof b.level === 'number' ? b.level : null, floors: b.floors || 1, floorsSaid: !!b.floors, under: b.under || 0, floorUse: b.floor_use || {}, nearAt: b.near_at || {},
    added: b.added || [], addedSaid: b.added_said, mapFloors: b.floors_map, mapYear: b.year_map, formFrom: b.outline_from});
}

function showCase(component) {
  const {parentElement: root, data} = component;
  let el = root.querySelector('.case');
  if (!el) {
    el = document.createElement('div'); el.className = 'bb case'; root.appendChild(el);
    const V = {yaw: .6, pitch: .45, auto: true, calm: window.matchMedia('(prefers-reduced-motion: reduce)').matches}; el.__view = V; el.__paint = el.__paint3 = el.__draw = () => {};
    let drag = null;
    el.addEventListener('pointerdown', (e) => { if (!e.target.classList.contains('v3')) return; drag = {x: e.clientX, y: e.clientY, yaw: V.yaw, pitch: V.pitch}; V.auto = false; e.target.setPointerCapture(e.pointerId); });
    el.addEventListener('pointermove', (e) => { if (!drag) return; V.yaw = drag.yaw + (e.clientX - drag.x) * .012; V.pitch = Math.max(.1, Math.min(1.3, drag.pitch + (e.clientY - drag.y) * .008)); el.__paint3(); });
    const stop = () => { drag = null; }; el.addEventListener('pointerup', stop); el.addEventListener('pointercancel', stop);
    let was = false;
    (function loop() { if (el.isConnected) was = true; else if (was) return; if (el.isConnected && V.auto && !V.calm && !document.hidden) { V.yaw += .005; el.__paint3(); } requestAnimationFrame(loop); })();
    if (window.ResizeObserver) new ResizeObserver(() => el.__paint()).observe(el);
    new MutationObserver(() => { if (el.isConnected) el.__draw(); }).observe(document.documentElement, {attributes: true, attributeFilter: ['data-sl-mode']});
  }
  el.__draw = () => {
    const S = fromCase(data.b), c = data.crack || {}, low = (t) => t.toLowerCase(), esc = (t) => String(t).replace(/[&<>"]/g, (x) => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[x]));
    const w = (o, k) => (own(o, k) ? o[k][0] : ''), above = typeof S.level === 'number' && S.floorsSaid ? S.floors - 1 - S.level : null;
    const spot = S.spot ? (S.spot.kind === 'inside' ? 'inside' : S.spot.kind === 'corner' ? 'corner' : 'outer wall') + (S.spot.street ? ', street side' : '') + (S.spot.touch ? ', against the neighbour' : '') : '';
    const floors = S.floorsSaid ? S.floors + ' floor' + (S.floors > 1 ? 's' : '') + (S.under ? ' + ' + S.under + ' underground' : '') : '';
    const sideOf = (k) => sideWord(S, S.nearAt[k]);
    // the five steps
    const step = (t, v, hot) => `<div class="${hot ? 'hot' : ''}"><small>${t}</small><b>${v || 'not known'}</b></div>`;
    const nearKeys = S.near.filter((k) => own(NEARS, k));
    const path_ = step('City', data.demo ? esc(data.demo) + ' (demo place)' : S.lat !== null && S.lat !== undefined ? S.lat.toFixed(4) + ', ' + S.lon.toFixed(4) : 'place not shared')
      + step('Around', nearKeys.length ? nearKeys.map((k) => low(w(NEARS, k)).split(',')[0] + (sideOf(k) ? ' (' + sideOf(k) + ')' : '')).join(', ') : S.nearSaid ? 'nothing told' : '')
      + step('Building', [w(USES, S.use), floors].filter(Boolean).join(', '))
      + step('Floor', typeof S.level === 'number' ? levelWords(S) + (above !== null ? ', ' + above + ' above' : '') : '', true)
      + step('Element and crack', [c.element, c.type, c.width].filter(Boolean).map(esc).join(', '), true);
    // what the resident told that an engineer may want to look at (no ranking, nothing here moves a level)
    const tile = (art, small, words) => `<div class="tile">${art}<div>${small ? `<small>${small}</small>` : ''}${words}</div></div>`;
    const pics = (o, ks, small) => ks.filter((k) => own(o, k)).map((k) => tile(pic0(o[k][1]), typeof small === 'function' ? small(k) : small, o[k][0])).join('');
    const names = (a) => a.map(floorName).join(', ');
    const fl = (mode, words, small) => tile(facade(S, mode).replace('class="draw"', 'class="draw" data-x="1"').replace('style="max-height:560px"', 'style="height:104px;border:0;border-radius:0"'), small, words);
    const signs = pics(ALARMS, S.alarm || [], 'RED FLAG') + pics(STATES, S.state, 'now') + pics(PAST, S.past, 'happened') + pics(OTHERS, S.others, 'also cracked') + pics(NEARBY, S.nearby, 'near the crack') + pics(SINCE, S.since, 'since then') + (S.added.length ? fl('added', 'Built later: ' + names(S.added), 'floors') : '') + (S.tall.length ? fl('tall', 'Higher floor: ' + names(S.tall), 'floors') : '')
      + (['open', 'cars', 'stilts'].includes(S.base) ? pics(BASES, [S.base], 'bottom') : '') + pics(NEARS, nearKeys, (k) => sideOf(k) || 'around')
      + (['slope', 'cut', 'top', 'low'].includes(S.ground) ? pics(GROUNDS, [S.ground], 'land') : '') + (S.upper === 'out' || S.upper === 'tower' ? pics(UPPERS, [S.upper], 'form') : '');
    const facts = [['building', USES, S.use], ['parts', BLOCKS, S.blocks], ['age', AGES, S.age], ['carried by', FRAMES, S.frame], ['bottom', BASES, ['open', 'cars', 'stilts'].includes(S.base) ? null : S.base], ['form', UPPERS, S.upper === 'out' || S.upper === 'tower' ? null : S.upper], ['roof', ROOFS, S.roof], ['land', GROUNDS, ['slope', 'cut', 'top', 'low'].includes(S.ground) ? null : S.ground], ['ground', SOILS, S.soil],
      ['next door', NEXTS, S.nexts], ['room', ROOMS, S.room], ['crack seen', SIDES, S.side], ['kind', KINDS, S.kind], ['built by', BUILDERS, S.built], ['front', PACES, S.front], ['side', PACES, S.deep], ['people', PEOPLE, S.people], ['stairs', CORES, S.core], ['crack on', PARTS, S.part], ['crack starts', STARTS, S.start], ['cracked part', MADE, S.made]].map(([t, o, k]) => (own(o, k) ? tile(pic0(o[k][1]), t, o[k][0] + (t === 'people' && S.people_est ? ' (estimate: about ' + S.people_est + ', from the homes, D172)' : '')) : '')).join('') + (typeof S.flats === 'number' ? tile('', 'homes', ({one: '1', few: '2 to 5', some: '6 to 20', many: 'more than 20'}[S.flats_band] || String(S.flats)) + (S.people_est ? ', about ' + S.people_est + ' people (estimate)' : '')) : '') + (typeof S.stairsn === 'number' ? tile('', 'staircases', String(S.stairsn)) : '') + pics(HAS, S.has, 'has');
    const unknown = [['place', S.lat === null || S.lat === undefined], ['floors', !S.floorsSaid], ['use of each floor', !Object.keys(S.floorUse).length], ['floors built later', !['yes', 'no'].includes(S.addedSaid)], ['higher floor', !S.tallSaid], ['age', !own(AGES, S.age)], ['what carries it', !own(FRAMES, S.frame)],
      ['bottom', !own(BASES, S.base)], ['roof', !own(ROOFS, S.roof)], ['ground', !own(SOILS, S.soil)], ['land', !own(GROUNDS, S.ground)], ['what is around', !S.nearSaid], ['sides that touch', !S.touchSaid], ['street side', S.street === null], ['stairs', !S.stairs && typeof S.stairsn !== 'number'], ['what happened', !S.pastSaid], ['how it is now', !S.stateSaid],
      ['floor of the crack', typeof S.level !== 'number'], ['inside or outside', !own(SIDES, S.side) && !own(ROOMS, S.room)], ['place on the floor', !S.spot], ['posts', !S.postsSaid],
      ['kind of building', !own(KINDS, S.kind)], ['who built it', !own(BUILDERS, S.built)], ['size', !own(PACES, S.front) && !own(PACES, S.deep)], ['people', !own(PEOPLE, S.people)], ['what the cracked part is made of', !own(MADE, S.made)], ['other cracks', !S.othersSaid]].filter((x) => x[1]).map((x) => x[0]);
    const used = Object.keys(FUSES).filter((k) => Object.values(S.floorUse).includes(k)).map((k) => `<span class="key"><i style="background:${FUSES[k][1]}"></i>${FUSES[k][0]}</span>`).join('');
    const touch = S.touchSaid ? (S.touch.length ? 'Touches: ' + S.touch.map((j) => sideWord(S, j) || 'one side').join(', ') + (own(NEXTS, S.nexts) ? ' (' + low(w(NEXTS, S.nexts)) + ')' : '') : 'Stands alone') : 'Neighbours not known';
    // D181: what the map suggested for the street, the touching sides and what is around, and whether the resident kept it
    const fm = data.b && data.b.from_map, same = (a, b) => JSON.stringify([...(a || [])].sort()) === JSON.stringify([...(b || [])].sort());
    const mapWords = fm ? '<br><em>From the map (OpenStreetMap): ' + [fm.street !== null ? 'street side' + (fm.street === S.street ? ' kept' : ' changed by the resident') : '',
      'touching sides' + (same(fm.touch, S.touch) ? ' kept' : ' changed'), (fm.near || []).length ? 'around: ' + fm.near.map((k) => NEARS[k] ? low(NEARS[k][0]) : k).join(', ') + (same(fm.near, S.near) ? ', kept' : ', changed') : 'nothing around found',
      typeof fm.street_m === 'number' ? 'street ' + fm.street_m + ' m from the wall' : '', typeof fm.close_m === 'number' ? 'next building ' + fm.close_m + ' m away' : ''].filter(Boolean).join(' · ') + '</em>' : '';
    // D240, D241: the land from the elevation model and the map, pre-filled in question 2, and what the resident did with it
    const lm = data.b && data.b.land_map;
    const landWords = lm && (lm.ground || lm.soil) ? '<br><em>Land from ' + (lm.from.includes('elevation') ? 'elevation data (Mapzen terrain tiles, about 30 m)' : 'OpenStreetMap') + ': ' + [own(GROUNDS, lm.ground) ? low(GROUNDS[lm.ground][0]) : '', own(SOILS, lm.soil) ? low(SOILS[lm.soil][0]) : ''].filter(Boolean).join(', ')
      + (typeof lm.grade === 'number' ? ', about ' + Math.round(lm.grade * 100) + ' % slope' : '') + (typeof lm.elevation_m === 'number' ? ', ' + Math.round(lm.elevation_m) + ' m above the sea' : '') + (lm.said ? ' · ' + (lm.said === 'map' ? 'not asked: from the data alone' : lm.said === 'kept' ? 'kept by the resident' : 'changed by the resident') : '') + '</em>' : '';
    el.classList.toggle('lite', !isDark());
    el.innerHTML = `<style>${CSS}${CASE_CSS}</style>` + tint(`<div class="bar"><b>${data.demo ? 'DEMO: the building at ' + esc(data.demo) : 'The building, drawn by the resident'}</b><span>${data.demo ? 'a real building from the map, at a place chosen by the team; the answers were filled by the team, not told by a resident' : ''} ${S.formFrom === 'map' ? 'outline from the map' : S.formFrom === 'you' ? 'shape chosen by the resident' : 'shape not known'} · not to scale · told, not checked</span></div>
      <div class="path">${path_}</div>
      <div class="stage"><div class="pane"><canvas class="v3" aria-label="The building in 3D, drag to turn"></canvas><span class="tag">drag to turn${S.floorsSaid ? '' : ' · floors not told'}</span></div><div class="pane"><canvas class="vp" aria-label="The floor with the crack"></canvas><span class="tag">${levelWords(S)}</span></div></div>
      <div class="two"><div class="fig">${S.floorsSaid ? facade(S, 'case') : '<p>Floors not told</p>'}<p><b>${floors || 'Floors not known'}</b>${S.mapFloors ? ' · the map says ' + S.mapFloors : ''}${S.mapYear ? ' · built ' + S.mapYear + ' (map)' : ''}<br>${used}</p></div>
      <div class="fig"><canvas class="vs" aria-label="What is around"></canvas><p><b>What is around</b> · ${touch}${mapWords}${landWords}</p></div></div>
      <h4>On the floor</h4><p class="none">${[w(ROOMS, S.room), w(SIDES, S.side), spot ? 'crack: ' + spot : '', above !== null ? above + ' floor' + (above === 1 ? '' : 's') + ' above it' : '', S.postsSaid ? S.posts.length + ' posts shown by the resident' : ''].filter(Boolean).join(' · ') || 'Not known'}</p>
      <h4>${data.demo ? 'Signs filled by the team (demo)' : 'Signs the resident told'}</h4>${signs ? `<div class="signs">${signs}</div>` : '<p class="none">None told. It does not mean there is none.</p>'}
      ${facts ? `<details><summary>More about the building, in pictures</summary><div class="facts">${facts}</div></details>` : ''}
      ${unknown.length ? `<h4>Not known: ask</h4><p class="none">${unknown.join(' · ')}</p>` : ''}
      ${(data.worse || []).length ? `<h4>Not known, so read on the worse side (D158)</h4><p class="none">${data.worse.map(esc).join(' · ')}</p>` : ''}
      ${(data.quake || []).length ? `<h4>The earthquake at this place (from the place and the date, D215)</h4><p class="none">${data.quake.map(esc).join('<br>')}</p>` : ''}
      ${data.code ? `<p class="none" style="margin-top:8px">${esc(data.code)}</p>` : ''}
      <p class="none" style="margin-top:12px">${data.demo ? 'Demo: filled by the team, or from the map where said; the crack photo was not taken there.' : 'Told by the resident, or from the map where said.'} It is context for the engineer: it never lowers the level.</p>`);
    el.querySelectorAll('[data-f]').forEach((n) => { n.style.cursor = 'default'; });
    const q = (s) => el.querySelector(s);
    el.__paint3 = () => { const cv = q('.v3'); if (cv) draw3d(cv, S, el.__view); };
    el.__paint = () => { el.__paint3(); if (q('.vp')) drawPlan(q('.vp'), S, {pad: 40, big: true, quiet: true, north: true}); if (q('.vs')) drawPlan(q('.vs'), S, {pad: 62, big: true, noSpot: true, level: 0, north: true}); };
    el.__paint();
  };
  el.__draw();
  return () => {};
}
