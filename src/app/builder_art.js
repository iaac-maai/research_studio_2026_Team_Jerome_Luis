// The drawings of the building builder (spec/features/building_builder.md). All ours, drawn in code, viewBox 160 x 120.
// Every crack type = the element's own drawing + the crack in red, so nothing is named by a technical word.
const C = {pick: '#0a6cff', red: '#e0112b', amb: '#d29a4a', ink: '#23282d', mut: '#6b747d'};
// D163: technical drawings: neutral paper ground, "yours" in the scan cyan (not orange), grass and glass muted
const K = {f: '#d5d9db', t: '#eef0f1', d: '#aeb5ba', sky: '#edf0f2', soil: '#b08a5e', soil2: '#8e6b43', wood: '#d8c4a4', glass: '#b9d6e4', grass: '#a3b592', hi: '#c6eef5', hid: '#7fd3e3', room: '#f4f2ee', rust: '#b5561d', wet: '#8fb3c7', steel: '#7b4a22'};
// the same drawings in the app's dark look: each light colour and what it becomes (theme.py, PHONE_DARK_TOKENS)
const DARK = {'#d29a4a': '#b9894a', '#8fb3c7': '#2f5566', '#edf0f2': '#141a21', '#b9d6e4': '#2a4a5a', '#a3b592': '#3c4b37', '#c6eef5': '#123c46', '#7fd3e3': '#22d3ee', '#23282d': '#e6ebf1', '#6b747d': '#8f99a6', '#0a6cff': '#22d3ee', '#e0112b': '#ff4d6a', '#f08a00': '#ffb224', '#fffffe': '#0b0d11',
  '#dbeaf4': '#161d26', '#f4f2ee': '#1b2027', '#d5d9db': '#4b5663', '#eef0f1': '#5d6977', '#aeb5ba': '#36404b', '#c9c4ba': '#272d36', '#59636b': '#333c46', '#eaf1f6': '#161d26',
  '#b08a5e': '#5e4930', '#8e6b43': '#8a6a45', '#d8c4a4': '#4a4032', '#9fd0ea': '#2b7f9c', '#7fae5a': '#4b7438', '#ffb13d': '#ffb224', '#e08a10': '#c98718', '#5b93b8': '#3aa0d0', '#7b4a22': '#d59a63',
  '#c98f6b': '#94583c', '#8c5c3c': '#5a3522', '#8d959b': '#707b88', '#3d444a': '#10141a', '#e6f0ff': '#15252c', '#e3edf3': '#465362', '#e9f2f6': '#465362', '#e7e4de': '#282e37', '#e9e6df': '#282e37',
  '#f4f5f6': '#465260', '#e5d5bd': '#54462f', '#b7a183': '#7d6a4e', '#8b8378': '#241f1c', '#c59a63': '#96733f', '#c59a6a': '#96734a', '#8a6535': '#5c4322', '#b98b5e': '#84603c', '#c9bfa8': '#857b64', '#7c7260': '#4a4335',
  '#9aa1a6': '#59646f', '#5f676d': '#343d47', '#ecd9a6': '#a08c58', '#cbb06a': '#75632f', '#a78a45': '#5d4b1f', '#6f4d2c': '#3c2814', '#8a7350': '#4f422d', '#9aa7b0': '#66717d', '#c3c9cd': '#333c46',
  '#f0f1f2': '#1d232b', '#b6bec4': '#39424d', '#7f8a92': '#46505b', '#eadfce': '#33291f', '#fff6e3': '#262c35', '#dcead0': '#2c4125', '#9aa4ad': '#566170', '#b35f00': '#ffb224',
  'rgba(35,40,45,': 'rgba(228,234,241,', 'rgba(255,255,255,.35)': 'rgba(255,255,255,.05)', 'rgba(10,108,255,': 'rgba(34,211,238,', 'rgba(130,150,165,': 'rgba(120,190,215,'};
const isDark = () => document.documentElement.dataset.slMode !== 'light';  // dark is the app's default (theme.py, MODE_JS)
const tint = (s) => (isDark() ? s.replace(/#[0-9a-fA-F]{6}\b|rgba\(35,40,45,|rgba\(255,255,255,\.35\)|rgba\(10,108,255,|rgba\(130,150,165,/g, (c) => DARK[c] || c) : s);
// D170: the drawings as line work, after sui.io: thin lines on the page's own ground, faces only a shade apart, one
// accent (the scan cyan) for "yours", red for cracks only. Every drawing passes through wire() at draw time, so no
// drawing is redrawn by hand; colours are matched by role, then by lightness.
const WIRE = {
  dark: {bg: 'rgba(11,13,17,1)', faces: ['rgba(23,27,33,1)', 'rgba(30,35,43,1)', 'rgba(40,46,56,1)'], line: 'rgba(160,170,184,1)', mut: 'rgba(88,97,110,1)', acc: 'rgba(34,211,238,1)', accF: 'rgba(34,211,238,.13)', glass: 'rgba(34,211,238,.07)', wet: 'rgba(34,211,238,.18)'},
  light: {bg: 'rgba(251,252,253,1)', faces: ['rgba(255,255,255,1)', 'rgba(243,245,247,1)', 'rgba(228,232,237,1)'], line: 'rgba(48,56,66,1)', mut: 'rgba(160,167,177,1)', acc: 'rgba(12,154,171,1)', accF: 'rgba(12,154,171,.11)', glass: 'rgba(12,154,171,.06)', wet: 'rgba(12,154,171,.16)'}};
const W_GROUND = new Set(['#edf0f2', '#f4f2ee', '#e6f0ff', '#eaf1f6', '#dbeaf4', '#fff', '#ffffff']);
const W_ACC = new Set(['#0a6cff', '#c6eef5', '#7fd3e3', '#22d3ee', '#9fd0ea']);
const W_KEEP = new Set(['#e0112b', '#d29a4a', '#b5561d', '#7b4a22', '#f08a00', '#ffb13d', '#e08a10', '#b35f00']);
const W_GLASS = new Set(['#b9d6e4', '#5b93b8']);
const lum = (h) => { const n = parseInt(h.slice(1), 16); return (.299 * (n >> 16) + .587 * ((n >> 8) & 255) + .114 * (n & 255)) / 255; };
function wire(svg, dark = isDark()) {
  const P = dark ? WIRE.dark : WIRE.light;
  const full = (h) => (h.length === 4 ? '#' + [...h.slice(1)].map((c) => c + c).join('') : h).toLowerCase();
  return svg.replace(/(fill|stroke)="(#[0-9a-fA-F]{3,6})"/g, (m, attr, raw) => {
    const h = full(raw);
    if (attr === 'stroke') {
      if (h === '#fffffe') return `stroke="${P.bg}"`;  // the halo around a crack
      if (W_KEEP.has(h)) return m;
      if (W_ACC.has(h)) return `stroke="${P.acc}"`;
      return `stroke="${h === C.mut || lum(h) > .45 ? P.mut : P.line}"`;
    }
    if (W_KEEP.has(h)) return h === C.red ? `fill="${P.faces[2]}"` : m;  // red fills are awnings, not cracks
    if (h === C.ink) return `fill="${P.line}"`;  // scale figures, wheels
    if (h === C.mut) return `fill="${P.mut}"`;
    if (W_GROUND.has(h)) return 'fill="none"';
    if (W_ACC.has(h)) return `fill="${P.accF}" stroke="${P.acc}"`;
    if (W_GLASS.has(h)) return `fill="${P.glass}"`;
    if (h === K.wet || h === '#8fb3c7') return `fill="${P.wet}"`;
    const L = lum(h);
    return `fill="${L > .84 ? P.faces[0] : L > .66 ? P.faces[1] : P.faces[2]}"`;
  });
}
const pic0 = (inner, label) => wire(`<svg viewBox="0 0 160 120" fill="none" stroke="${C.ink}" stroke-width="1" stroke-linecap="round" stroke-linejoin="round" ${label ? `role="img" aria-label="${label}"` : 'aria-hidden="true"'}>${inner}</svg>`);
const rc = (x, y, w, h, f, o = '') => `<rect x="${x}" y="${y}" width="${w}" height="${h}" fill="${f}" ${o}/>`;
const pl = (pts, f, o = '') => `<path d="M${pts}z" fill="${f}" ${o}/>`;
const ln = (d, c = C.ink, w = 1.3, o = '') => `<path d="${d}" stroke="${c}" stroke-width="${w > 2 ? +(1.3 + (w - 2) * .45).toFixed(2) : w}" ${o}/>`;
const cr = (d, w = 3.6) => `<path d="${d}" stroke="#fffffe" stroke-width="${w + 4}" opacity=".75"/><path d="${d}" stroke="${C.red}" stroke-width="${w}"/>`;
const rust = (d, w = 11) => `<path d="${d}" stroke="${K.rust}" stroke-width="${w}" opacity=".5"/>`;
const hole = (d) => `<path d="${d}" fill="#8b8378" stroke="${C.red}" stroke-width="3"/>`;
const bars = (d) => `<path d="${d}" stroke="${K.steel}" stroke-width="5"/>`;
const wet = (d) => `<path d="${d}" fill="${K.wet}" fill-opacity=".55" stroke="none"/>`;
const white = (d) => `<path d="${d}" stroke="#fff" stroke-width="9" opacity=".95"/>`;
const arrow = (d) => `<path d="${d}" stroke="${C.pick}" stroke-width="2.2"/>`;
// D163: an architect's scale figure (about 1.75 m to the drawing's floor height), not a stick man
const man = (x, y, s = 1) => `<g transform="translate(${x} ${y}) scale(${s})" stroke="none" fill="${C.ink}"><circle cx="0" cy="-33.6" r="3.3"/><path d="M-4-29.4h8l1.6 13.6h-2.3l-.9 15.8h-2.5l-.6-11.2-.6 11.2h-2.5l-.9-15.8h-2.3z" fill-opacity=".88"/></g>`;
const tree = (x, y) => `<path d="M${x} ${y}v-12" stroke="${C.mut}" stroke-width="1.3"/><circle cx="${x}" cy="${y - 18}" r="8" fill="${K.grass}" fill-opacity=".7" stroke="${C.mut}" stroke-width="1"/>`;
const net = (x, y, w, h) => { const p = (a, b) => `${(x + a * w).toFixed(1)} ${(y + b * h).toFixed(1)}`;
  return `M${p(0, .3)}L${p(.22, .38)}L${p(.3, .05)}M${p(.22, .38)}L${p(.18, .72)}L${p(.02, .85)}M${p(.18, .72)}L${p(.42, .85)}L${p(.4, 1)}M${p(.42, .85)}L${p(.56, .55)}L${p(.22, .38)}M${p(.56, .55)}L${p(.62, .2)}L${p(.3, .05)}M${p(.62, .2)}L${p(.82, 0)}M${p(.56, .55)}L${p(.8, .7)}L${p(.76, 1)}M${p(.8, .7)}L${p(1, .6)}M${p(.62, .2)}L${p(.9, .32)}L${p(1, .28)}M${p(.9, .32)}L${p(.8, .7)}`; };

// ---------- the elements: base drawing, the box to tap (x0, y0, x1, y1), words ----------
const ROOM = rc(0, 0, 160, 120, K.room, 'stroke="none"');
const roomBack = (wall) => pl('0 0L14 16H146L160 0', K.t) + pl('0 120L14 104H146L160 120', K.wood) + pl('0 0L14 16V104L0 120', K.d) + pl('160 0L146 16V104L160 120', K.d) + rc(14, 16, 132, 88, wall);
const CEIL = (f = K.f) => rc(0, 0, 160, 120, K.room, 'stroke="none"') + pl('0 0H6L36 84V120H0', K.d) + pl('160 0H154L124 84V120H160', K.d) + rc(36, 84, 88, 36, '#e7e4de') + pl('6 4H154L124 84H36', f);
const FLOORB = (f, back) => back + pl('36 36H124L154 114H6', f);
const E = {
  wall: {w: 'Wall', box: [14, 16, 146, 104], b: (f = K.f) => ROOM + roomBack(f)},
  post: {w: 'Post (column)', box: [56, 12, 104, 108], b: (f = K.f) => ROOM + pl('0 0H160V12H0', K.t) + pl('0 108H160V120H0', K.wood) + rc(56, 12, 36, 96, f) + pl('92 12H104V108H92', f === K.f ? K.d : K.hid)},
  beam: {w: 'Beam (thick line above your head)', box: [6, 20, 154, 58], b: (f = K.f) => ROOM + pl('0 8H160V20H0', K.t) + rc(6, 58, 20, 58, K.d) + rc(134, 58, 20, 58, K.d) + pl('26 58H134L128 66H32', f === K.f ? '#8d959b' : K.hid) + rc(6, 20, 148, 38, f)},
  ceil: {w: 'Ceiling', box: [6, 4, 154, 84], b: (f = K.f) => CEIL(f)},
  stairs: {w: 'Stairs', box: [12, 24, 154, 110], b: (f = K.f) => ROOM + pl('0 110H160V120H0', K.wood) + `<path d="M12 110V94H36V77H60V60H84V43H108V26H154V44H120L34 110z" fill="${f}"/>` + (f === K.f ? '' : man(48, 76, .8))},
  balcony: {w: 'Balcony', box: [44, 60, 152, 78], b: (f = K.f) => rc(0, 0, 160, 120, K.sky, 'stroke="none"') + rc(4, 2, 42, 116, K.t) + rc(14, 26, 22, 36, K.glass) + rc(46, 62, 106, 14, f) + ln('M54 62V32M78 62V32M102 62V32M126 62V32M148 62V32M50 32H152', C.mut, 3) + (f === K.f ? '' : man(114, 62, .85))},
  roof: {w: 'Flat roof', box: [6, 36, 154, 114], b: (f = K.f) => FLOORB(f, rc(0, 0, 160, 120, K.sky, 'stroke="none"') + pl('30 26H130V36H30', K.d)) + pl('6 114L30 36V26L0 100V114', K.d) + pl('154 114L130 36V26L160 100V114', K.d)},
  unknown: {w: 'Not known', box: [14, 16, 146, 104], b: () => ROOM + rc(14, 16, 132, 88, K.f)},
};
// ---------- the cracks, per element: [key, plain words, drawing] ----------
const G1 = 1, G2 = 2, G3 = 3;

const CRACKS = {
  wall: [
    [G1, 'w_up', 'Straight up', cr('M82 18l-4 20 5 22-4 20 3 22')],
    [G1, 'w_flat', 'Flat, in the middle', cr('M16 60l28-4 26 6 30-5 44 4')],
    [G1, 'w_slant', 'Slanted', cr('M24 98L52 76l20-8 24-26 38-22')],
    [G2, 'w_net', 'Like a net', cr(net(18, 20, 124, 80), 3)],
    [G3, 'w_fallen', 'Plaster has fallen', hole('M48 34l26-10 34 8 10 28-18 28-38 4-22-22z')],
  ],
  post: [
    [G1, 'p_slant', 'Slanted', cr('M58 82l14-18 18-26')],
    [G1, 'p_flat', 'Flat, in the middle', cr('M58 60l12-3 10 5 12-3 10 1')],
    [G1, 'p_along', 'Straight up, along it', cr('M74 14l3 30-4 30 3 32')],
    [G2, 'p_net', 'Like a net', cr(net(58, 22, 32, 76), 2.6)],
    [G3, 'p_fallen', 'A piece has fallen', hole('M56 46l18-6 18 8 2 24-16 10-22-6z')],
  ],
  beam: [
    [G1, 'b_slant', 'Slanted, near one end', cr('M28 57l16-14 18-20')],
    [G1, 'b_mid', 'Up from below, in the middle', cr('M80 58l3-12-4-10 2-8')],
    [G1, 'b_along', 'Flat, along the bottom', cr('M12 52l36 1 34-3 40 3 26-2')],
    [G2, 'b_net', 'Like a net', cr(net(34, 22, 92, 34), 2.6)],
    [G3, 'b_fallen', 'A piece has fallen from below', hole('M50 66l4-18 24-6 28 6 6 18z')],
  ],
  ceil: [
    [G2, 'c_net', 'Like a net', cr(net(44, 12, 72, 62), 2.6)],
    [G3, 'c_fallen', 'A piece has fallen', hole('M54 26l30-12 28 12 4 24-30 16-34-10z')],
  ],
};
const crackOf = (part, key) => (CRACKS[part] || []).find((c) => c[1] === key) || null;

// ---------- the building: what it is ----------
const win = (x, y, w, h, n, gap, f = K.glass) => Array.from({length: n}, (_, i) => rc(x + i * gap, y, w, h, f, 'stroke-width="1.5"')).join('');
// D163: the ground as on a section: a firm line and the earth hatch under it
const EARTH = (y = 104) => ln(Array.from({length: 22}, (_, i) => `M${i * 8 - 6} ${y + 14}l12-12`).join(''), C.mut, .8, `opacity=".7"`);
// D170: the ground as a dashed plan grid seen at an angle, as on sui.io, under a firm ground line
const GRID = ln('M0 116L52 104M160 116L108 104M18 120L60 104M142 120L100 104', C.mut, .7, 'stroke-dasharray="2 3"');
const LAND = rc(0, 0, 160, 120, K.sky, 'stroke="none"') + GRID + ln('M0 104H160', C.ink, 1.2);
const CAR = (x, y, f = K.d) => `<path d="M${x} ${y}v-8l6-2 5-8h16l6 8 5 2v8z" fill="${f}"/><circle cx="${x + 9}" cy="${y}" r="4" fill="${C.ink}"/><circle cx="${x + 29}" cy="${y}" r="4" fill="${C.ink}"/>`;
const AWN = (x, y, w) => `<path d="M${x} ${y}h${w}v8h-${w}z" fill="${C.red}" fill-opacity=".75"/>`;
const USES = {
  house: ['House', LAND + rc(50, 58, 62, 46, K.t) + pl('42 60L81 28L120 60', K.d) + rc(74, 80, 14, 24, '#8e6b43') + rc(56, 70, 12, 12, K.glass) + rc(94, 70, 12, 12, K.glass) + tree(26, 104)],
  flats: ['Flats', LAND + rc(44, 12, 72, 92, K.t) + [18, 36, 54, 72].map((y) => win(52, y, 12, 11, 4, 15)).join('') + rc(72, 88, 16, 16, '#8e6b43') + ln('M44 33H116M44 51H116M44 69H116M44 86H116', C.mut, 1.5)],
  mixed: ['Shops below, homes above', LAND + rc(38, 14, 84, 90, K.t) + [20, 40].map((y) => win(48, y, 13, 12, 4, 18)).join('') + rc(44, 72, 34, 32, K.glass) + rc(84, 72, 32, 32, K.glass) + AWN(40, 64, 80)],
  market: ['Row of shops, market', LAND + rc(6, 54, 148, 50, K.t) + [10, 47, 84, 121].map((x) => rc(x, 72, 29, 32, K.glass) + AWN(x - 1, 62, 31)).join('')],
  mall: ['Mall, shopping centre', LAND + rc(6, 34, 148, 70, K.t) + rc(50, 22, 60, 82, '#e3edf3') + pl('50 22L80 10L110 22', K.glass) + rc(62, 66, 36, 38, K.glass) + ln('M80 66V104') + win(14, 44, 28, 16, 1, 0) + win(118, 44, 28, 16, 1, 0) + win(14, 74, 28, 30, 1, 0) + win(118, 74, 28, 30, 1, 0) + man(40, 112, .5) + man(116, 114, .5)],
  office: ['Offices', LAND + rc(48, 6, 64, 98, K.glass) + ln('M64 6V104M80 6V104M96 6V104M48 22H112M48 38H112M48 54H112M48 70H112M48 86H112', C.ink, 1.5)],
  school: ['School', LAND + rc(10, 46, 140, 58, K.t) + pl('60 46L80 28L100 46', K.d) + ln('M80 28V8') + pl('80 8L98 13L80 18', C.red) + [56, 80].map((y) => win(18, y, 14, 14, 2, 20) + win(108, y, 14, 14, 2, 20)).join('') + rc(70, 76, 20, 28, '#8e6b43')],
  clinic: ['Hospital, clinic', LAND + rc(24, 28, 112, 76, K.t) + rc(70, 36, 20, 20, '#fff') + ln('M80 39V53M73 46H87', C.red, 5) + [42, 66].map((y) => win(32, y, 12, 12, 2, 18) + win(98, y, 12, 12, 2, 18)).join('') + rc(70, 78, 20, 26, K.glass)],
  prayer: ['Place of prayer', LAND + rc(44, 54, 72, 50, K.t) + `<path d="M56 54C56 26 104 26 104 54z" fill="${K.d}"/>` + rc(122, 22, 14, 82, K.t) + pl('120 22L129 6L138 22', K.d) + `<path d="M70 104V82q10-14 20 0v22z" fill="#8e6b43"/>`],
  hall: ['Big hall: cinema, sports, weddings', LAND + `<path d="M8 104V58Q80 6 152 58V104z" fill="${K.t}"/>` + rc(64, 72, 32, 32, '#8e6b43') + ln('M80 72V104') + ln('M8 58Q80 6 152 58', C.ink, 5)],
  factory: ['Factory, workshop', LAND + rc(12, 56, 136, 48, K.t) + pl('12 56V36L46 56V36L80 56V36L114 56V36L148 56', K.d) + rc(120, 8, 12, 40, K.d) + win(22, 68, 18, 12, 4, 30)],
  parking: ['Parking', LAND + rc(14, 20, 132, 84, K.t) + [24, 52, 80].map((y) => rc(14, y, 132, 22, '#59636b')).join('') + CAR(30, 44) + CAR(88, 72, C.amb) + CAR(34, 100, '#fff') + CAR(94, 100)],
  hotel: ['Hotel', LAND + rc(34, 8, 92, 96, K.t) + [14, 30, 46, 62].map((y) => win(42, y, 11, 9, 5, 16)).join('') + ln('M62 82c0-6 8-6 8 0M60 94V80M60 90H100V94M100 90v-6H74', C.ink, 3)],
  storage: ['Storage', LAND + rc(14, 40, 132, 64, K.t) + pl('8 42L80 20L152 42', K.d) + rc(40, 56, 80, 48, '#8d959b') + ln('M40 66H120M40 76H120M40 86H120M40 96H120', C.ink, 1.5)],
  building: ['Not finished yet', LAND + [26, 52, 78].map((y) => rc(30, y, 92, 6, K.f)).join('') + [32, 58, 86, 114].map((x) => rc(x, 26, 7, 78, K.f)).join('') + ln('M34 26V10M60 26V8M89 26V10M118 26V8', K.steel, 3)],
  empty: ['Empty, abandoned', LAND + rc(40, 20, 80, 84, K.f) + [28, 52].map((y) => win(50, y, 16, 14, 4, 18, '#3d444a')).join('') + rc(70, 78, 20, 26, '#3d444a') + cr('M112 22l-6 16 8 20-6 26', 2.4)],
};
const BASES = {
  closed: ['Walls and a door', LAND + rc(30, -4, 100, 50, K.f) + rc(30, 46, 100, 58, K.t) + rc(70, 64, 20, 40, '#8e6b43') + win(40, 62, 18, 16, 1, 0) + win(102, 62, 18, 16, 1, 0)],
  shop: ['Shops, big glass', LAND + rc(30, -4, 100, 50, K.f) + rc(30, 46, 100, 58, K.t) + AWN(30, 48, 100) + rc(36, 62, 40, 42, K.glass) + rc(84, 62, 40, 42, K.glass)],
  open: ['Open, only posts', LAND + rc(30, -4, 100, 50, K.f) + rc(30, 40, 100, 8, K.d) + [32, 62, 92, 120].map((x) => rc(x, 48, 8, 56, K.f)).join('') + man(80, 104, 1)],
  cars: ['Parking between posts', LAND + rc(30, -4, 100, 50, K.f) + rc(30, 40, 100, 8, K.d) + [32, 76, 120].map((x) => rc(x, 48, 8, 56, K.f)).join('') + CAR(40, 100) + CAR(84, 100, C.amb)],
  stilts: ['On posts in water or mud', rc(0, 0, 160, 120, K.sky, 'stroke="none"') + rc(34, 16, 92, 48, K.t) + [40, 66, 90, 114].map((x) => rc(x, 64, 6, 50, '#8e6b43')).join('') + wet('M0 96H160V120H0z')],
};
const UPPERS = {
  same: ['Same size all the way up', LAND + rc(48, 14, 64, 90, K.t) + ln('M48 36H112M48 58H112M48 80H112')],
  less: ['Smaller at the top', LAND + rc(36, 58, 88, 46, K.t) + rc(54, 14, 52, 44, K.t) + ln('M36 80H124M54 36H106')],
  out: ['Sticks out above the street', LAND + rc(54, 78, 60, 26, K.t) + rc(34, 14, 92, 64, K.t) + ln('M34 36H126M34 58H126') + arrow('M50 92H36m7-6l-7 6 7 6')],
  tower: ['A tower on a wide base', LAND + rc(10, 72, 140, 32, K.t) + rc(56, 4, 46, 68, K.t) + ln('M10 88H150M56 26H102M56 48H102')],
  steps: ['In steps, like a terrace', LAND + rc(20, 76, 120, 28, K.t) + rc(20, 46, 86, 30, K.t) + rc(20, 16, 50, 30, K.t)],
};
const FRAMES = {
  concrete: ['Concrete frame: posts, beams, floors', rc(0, 0, 160, 120, K.sky, 'stroke="none"') + [14, 50, 86].map((y) => rc(14, y, 132, 9, K.f)).join('') + [16, 74, 132].map((x) => rc(x, 14, 12, 100, K.f)).join('')],
  infill: ['Concrete frame, brick or block walls between', rc(0, 0, 160, 120, K.sky, 'stroke="none"') + rc(14, 14, 132, 100, '#c98f6b') + ln('M14 34H146M14 46H146M14 72H146M14 84H146M14 98H146M44 23V50M60 34V50M100 23V50M116 34V50M44 59V86M100 59V86M58 72V86M116 72V86M44 95V114M104 95V114', '#8c5c3c', 1.5) + [14, 50, 86].map((y) => rc(14, y, 132, 9, K.f)).join('') + [16, 74, 132].map((x) => rc(x, 14, 12, 100, K.f)).join('')],
  brick: ['Brick or block walls, no concrete posts', rc(0, 0, 160, 120, K.sky, 'stroke="none"') + rc(14, 12, 132, 102, '#c98f6b') + ln('M14 26H146M14 40H146M14 54H146M14 68H146M14 82H146M14 96H146' + [12, 40, 68, 96].map((y) => `M44 ${y}v14M80 ${y}v14M116 ${y}v14`).join('') + [26, 54, 82].map((y) => `M28 ${y}v14M62 ${y}v14M98 ${y}v14M132 ${y}v14`).join(''), '#8c5c3c', 1.5)],
  shear: ['Concrete walls, no posts', rc(0, 0, 160, 120, K.sky, 'stroke="none"') + rc(14, 12, 132, 102, K.f) + rc(34, 34, 26, 26, '#3d444a') + rc(100, 34, 26, 26, '#3d444a') + rc(66, 78, 28, 36, '#3d444a')],
  stone: ['Stone, earth or mud walls', rc(0, 0, 160, 120, K.sky, 'stroke="none"') + rc(14, 12, 132, 102, '#c9bfa8') + ln('M14 38l36 4 30-6 36 6 30-4M14 66l30-4 40 6 34-6 28 4M14 92l40 4 34-6 58 4M50 12l-4 30M104 12l4 30M36 40l4 24M84 36l-2 32M124 42l-4 22M60 66l4 28M104 64l-6 28M44 94l-4 20M110 92l6 22', '#7c7260', 2)],
  wood: ['Steel, wood or metal sheets', rc(0, 0, 160, 120, K.sky, 'stroke="none"') + rc(20, 40, 120, 74, '#c59a63') + ln('M38 40V114M56 40V114M74 40V114M92 40V114M110 40V114M128 40V114', '#8a6535', 2) + pl('10 42L26 18H150L134 42', '#9aa7b0')],
};
const HAS = {
  lift: ['Lift', rc(0, 0, 160, 120, K.room, 'stroke="none"') + rc(48, 12, 64, 102, K.d) + rc(56, 24, 22, 90, K.t) + rc(82, 24, 22, 90, K.t) + arrow('M124 50V28m-7 8l7-8 7 8M124 70v22m-7-8l7 8 7-8')],
  void: ['Big open hall through the floors', rc(0, 0, 160, 120, K.room, 'stroke="none"') + pl('8 10H60V22H8M100 10H152V22H100M8 48H48V60H8M112 48H152V60H112M8 88H48V100H8M112 88H152V100H112', K.f) + ln('M60 10H100', K.glass, 6) + man(80, 116, .9) + arrow('M80 78V30m-8 9l8-9 8 9')],
  balconies: ['Balconies', rc(0, 0, 160, 120, K.sky, 'stroke="none"') + rc(34, 4, 60, 116, K.t) + [28, 64, 100].map((y) => rc(94, y, 44, 7, K.f) + ln(`M100 ${y}v-14M118 ${y}v-14M136 ${y}v-14M96 ${y - 14}H138`, C.mut, 2)).join('')],
  tank: ['Water tank on the roof', rc(0, 0, 160, 120, K.sky, 'stroke="none"') + rc(20, 76, 120, 44, K.t) + rc(58, 34, 44, 34, K.wet) + ln('M62 68V76M98 68V76M58 46H102')],
  mast: ['Antenna, big sign on the roof', rc(0, 0, 160, 120, K.sky, 'stroke="none"') + rc(20, 82, 120, 38, K.t) + ln('M50 82L62 10L74 82M54 62H70M57 42H67') + rc(92, 40, 40, 24, C.amb) + ln('M98 64V82M126 64V82')],
  garden: ['Garden or earth on the roof', rc(0, 0, 160, 120, K.sky, 'stroke="none"') + rc(20, 76, 120, 44, K.t) + rc(28, 62, 104, 14, K.soil) + tree(46, 62) + tree(80, 62) + tree(114, 62)],
  shed: ['Light roof or room on top', rc(0, 0, 160, 120, K.sky, 'stroke="none"') + rc(20, 78, 120, 42, K.t) + rc(50, 46, 60, 32, '#c59a63') + pl('42 48L52 34H120L110 48', '#9aa7b0')],
  machine: ['Heavy machines', rc(0, 0, 160, 120, K.room, 'stroke="none"') + rc(8, 100, 144, 14, K.f) + rc(34, 50, 92, 50, '#7f8a92') + `<circle cx="62" cy="74" r="14" fill="${K.t}"/>` + `<circle cx="62" cy="74" r="4" fill="${C.ink}"/>` + rc(90, 60, 24, 10, C.amb) + ln('M14 40q6-8 12 0M134 40q6-8 12 0')],
  pool: ['Pool', rc(0, 0, 160, 120, K.room, 'stroke="none"') + pl('30 40H130L152 106H8', K.wet) + ln('M52 64q8-8 16 0t16 0M70 86q8-8 16 0t16 0', '#fff', 3)],
  outstair: ['Stairs outside', rc(0, 0, 160, 120, K.sky, 'stroke="none"') + rc(96, 8, 56, 104, K.t) + `<path d="M8 112V98H26V84H44V70H62V56H80V42H96V112z" fill="${K.f}"/>`],
};
const ROOMS = {
  living: ['Living room, bedroom', ROOM + roomBack(K.t) + rc(36, 66, 88, 22, C.pick) + rc(30, 56, 14, 34, C.pick) + rc(116, 56, 14, 34, C.pick)],
  kitchen: ['Kitchen', ROOM + roomBack(K.t) + rc(26, 70, 108, 32, K.d) + rc(84, 58, 30, 12, '#59636b') + ln('M46 70v-10q8-8 12 0')],
  bath: ['Bathroom', ROOM + roomBack('#e3edf3') + `<path d="M30 72H112q0 28-20 28H50q-20 0-20-28z" fill="#fff"/>` + ln('M40 72V38h16v8') + ln('M50 52v4M56 52v4M62 52v4', K.wet, 3)],
  stair: ['Stairs', E.stairs.b()],
  corridor: ['Corridor', rc(0, 0, 160, 120, K.room, 'stroke="none"') + pl('0 0L56 34V88L0 120', K.d) + pl('160 0L104 34V88L160 120', K.d) + rc(56, 34, 48, 54, K.t) + pl('0 120L56 88H104L160 120', K.wood) + rc(72, 52, 16, 36, '#8e6b43') + pl('14 34L34 42V98L14 108', '#8e6b43') + pl('146 34L126 42V98L146 108', '#8e6b43')],
  shopr: ['Shop', ROOM + roomBack(K.t) + [36, 56].map((y) => ln(`M22 ${y}H138`, C.ink, 4) + [28, 48, 68, 88, 108].map((x) => rc(x, y - 12, 12, 12, x % 40 ? C.amb : C.pick)).join('')).join('') + rc(96, 76, 44, 28, '#8e6b43')],
  hallr: ['Big hall', rc(0, 0, 160, 120, K.room, 'stroke="none"') + pl('0 0H160L130 24H30', K.t) + rc(30, 24, 100, 66, '#e9e6df') + pl('0 120L30 90H130L160 120', K.wood) + [22, 58, 94, 130].map((x) => rc(x, 10, 8, 98, K.f)).join('') + man(80, 112, .55)],
  garage: ['Parking', ROOM + pl('0 0H160V16H0', K.f) + pl('0 104H160V120H0', '#59636b') + [12, 74, 136].map((x) => rc(x, 16, 12, 88, K.f)).join('') + CAR(28, 102) + CAR(90, 102, C.amb)],
  store: ['Storage, cellar', ROOM + roomBack(K.d) + rc(34, 66, 34, 36, '#c59a63') + rc(72, 76, 28, 26, '#c59a63') + rc(44, 44, 22, 22, '#c59a63')],
  work: ['Workshop, office, class', ROOM + roomBack(K.t) + rc(40, 26, 80, 30, '#3d6b52') + ln('M34 84H126M42 84V104M118 84V104', C.ink, 4)],
  balc: ['Balcony', E.balcony.b() + man(110, 62, .9)],
  outside: ['Outside, on the front', LAND + rc(54, 4, 86, 100, K.t) + win(64, 14, 14, 14, 4, 18) + win(64, 44, 14, 14, 4, 18) + rc(88, 78, 18, 26, '#8e6b43') + man(24, 110, 1.2) + arrow('M36 76h14m-6-5l6 5-6 5')],
  rooft: ['On the roof', E.roof.b() + man(80, 90, 1.1)],
};
// D213: where the crack is seen, instead of the room
const SIDES = {
  inside: ['Inside', ROOMS.living[1]],
  outside: ['Outside', ROOMS.outside[1]],
  both: ['Both sides of the wall', rc(0, 0, 160, 120, K.room, 'stroke="none"') + rc(68, 0, 24, 120, K.t) + cr('M82 8l-6 32 8 30-6 42') + man(34, 110, 1) + man(126, 110, 1)],
};
const AGES = {  // two answers: the rules read before or after 1980 (score.py AGE_BEFORE_1980)
  fresh: ['Quite new: built after 1980, probably', LAND + rc(50, 26, 60, 78, '#fff') + [36, 60].map((y) => win(60, y, 14, 14, 2, 26)).join('') + rc(72, 82, 16, 22, '#8e6b43') + ln('M126 18l3 9 9 3-9 3-3 9-3-9-9-3 9-3z', C.amb, 2.5, `fill="${C.amb}"`) + ln('M30 34l2 6 6 2-6 2-2 6-2-6-6-2 6-2z', C.amb, 2.5, `fill="${C.amb}"`)],
  old: ['Quite old: built before 1980, probably', LAND + rc(74, 20, 70, 84, K.d) + [30, 54].map((y) => win(86, y, 14, 14, 2, 30)).join('') + pl('74 20h26l-8 12-10 4-8 12z', '#8b8378') + man(28, 106, 1.6) + ln('M44 78l6 28', C.ink, 4)],
};
const NEARS = {
  river: ['River, sea or lake', rc(0, 0, 160, 120, K.sky, 'stroke="none"') + rc(16, 26, 46, 60, K.t) + pl('0 86H70L84 120H0', K.grass) + wet('M70 86H160V120H84z') + ln('M92 98q8-7 16 0t16 0M110 110q8-7 16 0t16 0', '#fff', 3)],
  hill: ['Hill above it', rc(0, 0, 160, 120, K.sky, 'stroke="none"') + pl('0 104H70L130 8L160 30V120H0', K.grass) + rc(16, 46, 44, 58, K.t)],
  cliff: ['Steep edge below it', rc(0, 0, 160, 120, K.sky, 'stroke="none"') + pl('0 64H84L94 120H0', K.soil) + rc(26, 14, 46, 50, K.t) + ln('M0 64H84', K.grass, 5)],
  road: ['Big road, trucks', LAND + rc(0, 92, 160, 28, '#59636b') + ln('M8 106h18M42 106h18M76 106h18M110 106h18M144 106h12', '#fff', 4) + rc(14, 26, 44, 66, K.t) + rc(80, 70, 40, 22, C.amb) + pl('120 78h14l8 8v6h-22', C.pick) + `<circle cx="92" cy="94" r="6" fill="${C.ink}"/><circle cx="130" cy="94" r="6" fill="${C.ink}"/>`],
  rail: ['Train or metro', LAND + rc(14, 26, 44, 66, K.t) + rc(70, 64, 86, 32, C.pick, 'rx="8"') + win(80, 70, 14, 12, 4, 19) + ln('M62 102H160', C.ink, 4) + `<circle cx="86" cy="98" r="5" fill="${C.ink}"/><circle cx="140" cy="98" r="5" fill="${C.ink}"/>`],
  site: ['Building site, digging', rc(0, 0, 160, 120, K.sky, 'stroke="none"') + rc(14, 26, 46, 58, K.t) + pl('0 84H76L86 112H126L138 84H160V120H0', K.soil) + ln('M110 100V10M84 20H146M110 10l-26 10M110 10l36 10M134 20v24', C.amb, 5)],
  trees: ['Big trees', LAND + rc(14, 26, 50, 78, K.t) + [94, 128].map((x) => ln(`M${x} 104V70`, K.soil2, 8) + `<circle cx="${x}" cy="54" r="24" fill="${K.grass}"/>`).join('') + ln('M92 106q-14 8-30 4', K.soil2, 6)],
  pipe: ['Broken pipe, water on the ground', LAND + rc(14, 26, 50, 78, K.t) + ln('M160 92H112', C.mut, 12) + wet('M66 104q20-12 46-10 22 2 30 14v12H60z') + ln('M108 90l-10-12M104 94l-14-4M108 98l-8 8', K.wet, 4)],
  lane: ['Other homes very close', LAND + rc(6, 16, 64, 88, K.t) + rc(82, 10, 72, 94, K.f) + win(14, 28, 14, 14, 2, 28) + win(92, 24, 14, 14, 2, 32) + win(14, 56, 14, 14, 2, 28) + win(92, 54, 14, 14, 2, 32) + man(76, 106, .62)],
  field: ['Empty land, fields', rc(0, 0, 160, 120, K.sky, 'stroke="none"') + rc(0, 76, 160, 44, K.grass, 'stroke="none"') + rc(58, 34, 44, 46, K.t) + ln('M10 92l12 4M36 106l12 4M112 94l12 4M134 108l12 4', '#5f8a3e', 3)],
  factory: ['Factory, loud machines', LAND + rc(10, 26, 44, 78, K.t) + rc(74, 62, 82, 42, K.f) + pl('74 62V44L100 62V44L126 62V44L152 62', K.d) + rc(136, 14, 12, 36, K.d) + ln('M60 44q8-8 0-16M66 50q14-14 0-28', C.red, 4)],
  hold: ['Wall that holds the earth', rc(0, 0, 160, 120, K.sky, 'stroke="none"') + pl('92 40H160V120H92', K.soil) + rc(82, 34, 14, 70, K.f) + rc(0, 104, 92, 16, '#c9c4ba') + rc(14, 40, 48, 64, K.t) + ln('M96 40H160', K.grass, 5) + arrow('M134 74h-28m9-8l-9 8 9 8')],
  flood: ['Water stays after rain', LAND + rc(50, 22, 56, 82, K.t) + wet('M0 92q40-8 80 0t80 0v28H0z') + ln('M22 14l-5 12M44 8l-5 12M124 10l-5 12M146 18l-5 12', K.wet, 4)],
  rubbish: ['Rubbish or filled ground', LAND + rc(14, 26, 50, 78, K.t) + pl('72 104q10-30 26-26 14-22 30 0 16 4 24 26', K.soil2) + rc(92, 86, 12, 10, C.pick) + rc(116, 80, 12, 14, C.red) + rc(130, 94, 10, 8, '#fff')],
};
const CAMERA = rc(0, 0, 160, 120, '#eaf1f6', 'stroke="none"') + rc(30, 36, 100, 62, '#fff', 'rx="10"') + pl('62 36L70 24H90L98 36', '#fff') + `<circle cx="80" cy="66" r="21" fill="${K.glass}"/><circle cx="80" cy="66" r="10" fill="${C.pick}"/>`;
// where each thing around is drawn, and its colour on the plan and the model
const NEAR_TONE = {river: '91,147,184', hill: '127,174,90', cliff: '142,107,67', road: '89,99,107', rail: '10,108,255', site: '240,138,0', trees: '70,130,60', pipe: '60,160,200', lane: '150,150,160', field: '170,200,120', factory: '120,90,150', hold: '170,130,90', rubbish: '110,80,50'};
const NEAR_SHORT = {river: 'water', hill: 'hill', cliff: 'edge', road: 'big road', rail: 'train', site: 'digging', trees: 'trees', pipe: 'pipe', lane: 'homes', field: 'field', factory: 'factory', hold: 'holding wall', rubbish: 'filled'};
const GROUNDS = {
  flat: ['Flat', LAND + rc(50, 34, 60, 70, K.t) + win(60, 46, 14, 14, 2, 26)],
  slope: ['On a slope', rc(0, 0, 160, 120, K.sky, 'stroke="none"') + rc(44, 10, 64, 90, K.t) + win(54, 22, 14, 14, 2, 28) + pl('0 62L160 106V120H0', K.grass)],
  cut: ['Cut into a hill', rc(0, 0, 160, 120, K.sky, 'stroke="none"') + pl('70 104V30L110 18L160 8V120H0V104', K.soil) + rc(18, 30, 52, 74, K.t) + win(26, 42, 12, 12, 2, 22) + ln('M70 30L110 18L160 8', K.grass, 5)],
  top: ['On the edge of a drop', rc(0, 0, 160, 120, K.sky, 'stroke="none"') + pl('0 66H104L118 120H0', K.soil) + rc(44, 10, 52, 56, K.t) + ln('M0 66H104', K.grass, 5)],
  low: ['In a hollow, lower than the street', rc(0, 0, 160, 120, K.sky, 'stroke="none"') + pl('0 60H34L50 104H110L126 60H160V120H0', K.soil) + rc(56, 34, 48, 70, K.t) + ln('M0 60H34M126 60H160', C.mut, 6)],
};
const SOILS = {
  rock: ['Rock', rc(0, 0, 160, 120, '#9aa1a6', 'stroke="none"') + ln('M0 40l30-10 34 14 40-18 56 12M20 120l14-40 40-10 20 50M104 26l10 44 46 10M74 70l40 0', '#5f676d', 4)],
  sand: ['Sand', rc(0, 0, 160, 120, '#ecd9a6', 'stroke="none"') + ln('M0 40q20-12 40 0t40 0 40 0 40 0M0 76q20-12 40 0t40 0 40 0 40 0', '#cbb06a', 4) + ln('M20 20h1M60 24h1M108 16h1M140 58h1M34 60h1M90 62h1M60 98h1M120 100h1M16 104h1', '#a78a45', 5)],
  clay: ['Sticky mud, cracks when dry', rc(0, 0, 160, 120, '#b98b5e', 'stroke="none"') + ln(net(6, 6, 148, 108), '#6f4d2c', 4)],
  wetland: ['Wet, soft ground', rc(0, 0, 160, 120, '#8a7350', 'stroke="none"') + wet('M0 70q40-14 80 0t80 0v50H0z') + ln('M30 70V34M38 70V44M110 70V30M120 70V42M128 70V36', '#4f7a35', 4)],
  fill: ['Soft: wet, or filled with rubble', rc(0, 0, 160, 120, K.soil2, 'stroke="none"') + rc(16, 20, 30, 18, '#c98f6b') + rc(70, 44, 26, 26, K.f) + rc(112, 16, 30, 22, C.pick) + rc(28, 78, 34, 22, K.d) + rc(108, 82, 34, 18, '#c98f6b') + `<circle cx="88" cy="96" r="10" fill="#fff"/>`],
  paved: ['All covered, I cannot see it', rc(0, 0, 160, 120, '#9aa1a6', 'stroke="none"') + ln('M0 40H160M0 80H160M40 0V40M100 0V40M70 40V80M130 40V80M30 80V120M90 80V120', '#5f676d', 3)],
};
const NEXTS = {
  lower: ['Lower than mine', LAND + rc(80, 16, 60, 88, K.hi) + rc(20, 62, 58, 42, K.t)],
  same: ['As high as mine', LAND + rc(80, 30, 60, 74, K.hi) + rc(20, 30, 58, 74, K.t)],
  taller: ['Higher than mine', LAND + rc(80, 56, 60, 48, K.hi) + rc(20, 10, 58, 94, K.t)],
  mixed: ['Some lower, some higher', LAND + rc(56, 40, 48, 64, K.hi) + rc(6, 66, 48, 38, K.t) + rc(106, 12, 48, 92, K.t)],
};
const BLOCKS = {
  one: ['One building', LAND + rc(48, 24, 64, 80, K.hi)],
  two: ['Two parts joined', LAND + rc(20, 44, 60, 60, K.hi) + rc(80, 20, 60, 84, K.t)],
  many: ['Many parts joined', LAND + rc(6, 54, 38, 50, K.t) + rc(44, 26, 36, 78, K.hi) + rc(80, 44, 36, 60, K.t) + rc(116, 34, 38, 70, K.t)],
  gap: ['Parts with a thin gap between', LAND + rc(22, 24, 54, 80, K.hi) + rc(84, 24, 54, 80, K.t) + ln('M80 18V104', C.red, 3, 'stroke-dasharray="5 6"')],
  bridge: ['Joined by a bridge', LAND + rc(14, 24, 46, 80, K.hi) + rc(100, 24, 46, 80, K.t) + rc(60, 44, 40, 14, K.f)],
  yard: ['Several around a yard', rc(0, 0, 160, 120, K.grass, 'stroke="none"') + rc(26, 12, 108, 26, K.t) + rc(26, 82, 108, 26, K.hi) + rc(26, 44, 26, 32, K.t) + rc(108, 44, 26, 32, K.t)],
};
const ROOFS = {
  flat: ['Flat', LAND + rc(38, 42, 84, 62, K.t) + rc(34, 36, 92, 8, K.hi)],
  pitched: ['Like a tent', LAND + rc(42, 56, 76, 48, K.t) + pl('32 58L80 18L128 58', K.hi)],
  sheet: ['Metal sheets, tilted', LAND + rc(42, 52, 76, 52, K.t) + pl('34 52L126 34V44L34 62', K.hi) + ln('M50 56V50M66 53V47M82 50V44M98 46V40M114 43V37')],
  dome: ['Round', LAND + rc(42, 60, 76, 44, K.t) + `<path d="M42 60C42 14 118 14 118 60z" fill="${K.hi}"/>`],
  bars: ['Bars stick up, more floors to come', LAND + rc(38, 44, 84, 60, K.t) + ln('M44 44V16M50 44V20M78 44V16M84 44V20M110 44V16M116 44V20', K.steel, 4)],
  cover: ['Wood and earth', LAND + rc(42, 50, 76, 54, K.t) + rc(34, 38, 92, 14, '#b98b5e') + ln('M44 52v6M64 52v6M84 52v6M104 52v6', K.soil2, 5)],
};
// D174: what happened (07) and how it is now (08), drawn as an architect's elevation of one building: walls and slabs
// in line, openings with sills, the ground as a section; only the event itself is drawn on top of it.
const FH = 18;
const BLD = (x, w, n, f = K.t) => {
  const top = 104 - n * FH, k = Math.max(1, Math.round(w / 22)), g = w / k;
  let o = rc(x, top, w, n * FH, f, 'stroke-width="1.3"');
  for (let i = 1; i < n; i++) o += ln(`M${x - 2} ${104 - i * FH}H${x + w + 2}`, C.ink, 2.4);
  for (let i = 0; i < n; i++) for (let j = 0; j < k; j++) {
    const wx = x + g * (j + .5) - 4, wy = 104 - (i + 1) * FH + 5;
    o += i === 0 && j === Math.floor(k / 2) ? rc(wx - 1, 104 - FH + 4, 10, FH - 4, K.wood, 'stroke-width="1"') : rc(wx, wy, 8, 8, K.glass, 'stroke-width="1"') + ln(`M${wx - 1.5} ${wy + 8}h11`, C.ink, 1.2);
  }
  return o + ln(`M${x - 2} ${top}H${x + w + 2}M${x - 2} ${top}v-4M${x + w + 2} ${top}v-4`, C.ink, 2.4);
};
const SEC = (y = 104) => rc(0, 0, 160, 120, K.sky, 'stroke="none"') + rc(0, y, 160, 120 - y, K.soil, 'stroke="none" fill-opacity=".25"') + EARTH(y) + ln(`M0 ${y}H160`, C.ink, 1.6);
const BOTH = (d) => arrow(d);
const PAST = {
  added: ['Floors were built on top later', rc(0, 0, 160, 120, K.sky, 'stroke="none"') + rc(46, 54, 68, 60, K.t) + rc(46, 18, 68, 36, K.f, 'stroke-dasharray="6 4"') + rc(0, 112, 160, 8, K.grass, 'stroke="none"')],  // D188: was its own question
  openfloor: ['Ground floor opened up: only posts, cars or a shop', BASES.open[1]],  // D188: for the soft-storey rule (two_risks.py)
  quake: ['Earthquake', rc(0, 0, 160, 120, K.sky, 'stroke="none"') + EARTH(104) + BLD(52, 56, 4) + ln('M0 104q10-5 20 0t20 0 20 0 20 0 20 0 20 0 20 0 20 0', C.ink, 1.6) + BOTH('M24 114H136m-8-5l8 5-8 5M32 109l-8 5 8 5') + cr('M60 68l9 9-3 6 8 8', 2.6) + cr('M100 50l-8 8 3 5', 2.2)],
  heavier: ['Its use changed, more weight', SEC() + BLD(48, 64, 3) + rc(56, 38, 18, 14, K.d) + rc(78, 32, 26, 20, K.wet, 'fill-opacity=".7"') + arrow('M40 30v22m-6-7l6 7 6-7M120 30v22m-6-7l6 7 6-7')],
  damaged: ['Damaged before: fire, flood, a blast, cracks', SEC() + BLD(44, 72, 4) + cr('M58 52l8 10-3 6 8 10', 2.6) + rc(92, 66, 18, 14, K.d, 'stroke-dasharray="3 2"') + ln('M120 30h24M132 18v24', C.mut, 1.6)],  // D216: earlier damage
  opened: ['A wall was removed or cut', rc(0, 0, 160, 120, K.room, 'stroke="none"') + rc(8, 8, 144, 10, C.ink, 'fill-opacity=".85"') + rc(8, 102, 144, 10, C.ink, 'fill-opacity=".85"') + rc(18, 18, 14, 84, K.d) + rc(128, 18, 14, 84, K.d) + `<rect x="62" y="18" width="36" height="84" stroke="${C.red}" stroke-width="2" stroke-dasharray="6 4"/>` + ln('M62 18L98 102M98 18L62 102', C.red, 2.6) + arrow('M80 30v18m-6-6l6 6 6-6')],
};
const STATES = {  // D231: asked once as red flags (ALARMS): "It leans" (lean), "The ground around it went down" and "One side went down" (ground), "Pieces fall off" (loose)
  split: ['Gap opened to the next building', SEC() + BLD(16, 52, 4) + `<g transform="rotate(4 74 104)">${BLD(74, 58, 4)}</g>` + `<path d="M68 104L68 32L78 32z" fill="${C.red}" fill-opacity=".18" stroke="${C.red}" stroke-width="1.6"/>`],
  basement: ['Water in the basement', (rc(0, 0, 160, 120, K.sky, 'stroke="none"') + rc(0, 58, 160, 62, K.soil, 'stroke="none" fill-opacity=".25"') + EARTH(58) + ln('M0 58H160', C.ink, 1.6) + rc(46, 18, 68, 40, K.t) + ln('M44 38H116', C.ink, 2.4) + rc(46, 58, 68, 48, K.room) + ln('M44 58H116M44 106H116', C.ink, 2.4) + wet('M46 88q11-4 22 0t23 0 23 0V106H46z') + ln('M46 82H114', C.mut, 1, 'stroke-dasharray="3 3"'))],
  drips: ['Water comes through the roof', rc(0, 0, 160, 120, K.sky, 'stroke="none"') + rc(30, 20, 100, 10, C.ink, 'fill-opacity=".85"') + rc(30, 30, 100, 74, K.room) + ln('M30 104H130', C.ink, 2.4) + `<path d="M70 30q6 8 0 14q-6-6 0-14z" fill="${K.wet}" fill-opacity=".6" stroke="none"/>` + ln('M56 34v10M56 52v8M84 34v8M84 50v10M108 34v12M108 56v8', K.wet, 3) + rc(96, 30, 26, 6, K.wet, 'stroke="none" fill-opacity=".35"')],
  shakes: ['It shakes when trucks pass', SEC() + BLD(70, 52, 4) + CAR(16, 104, K.d) + ln('M62 40q-5 6 0 12t0 12M130 40q5 6 0 12t0 12M60 96q-4 4 0 8', C.red, 1.6)],
};
// ---------- D216: Enrique's red flags (D1 to D8), one question; any one tapped is Category 3 (src/triage/red_flags.py) ----------
const POSTX = (x, y, h, f = K.f) => rc(x, y, 18, h, f);
const ALARMS = {
  sinks: ['It leans or sinks, or the ground cracks or slides', SEC() + `<g transform="rotate(7 60 104)">${BLD(60, 50, 5)}</g>` + ln('M60 104V10', C.red, 1.4, 'stroke-dasharray="4 4"')],  // D1 and D6 (red_flags.py)
  falls: ['Part fell down, a floor sags, or the stairs broke away', SEC() + BLD(30, 50, 4) + pl('80 104L84 70L104 62L128 80L132 104', K.d) + ln('M30 52Q55 66 80 52', C.red, 3)],  // D2 and D5
  bars: ['A post or wall crushed: bent bars, broken concrete', ROOM + POSTX(64, 8, 104, K.f) + hole('M62 46l22-4 2 30-24 4z') + ln('M68 42q8 18 0 34M78 42q-8 18 0 34', K.steel, 4)],  // D3
  xcol: ['A post with an X crack, pieces falling off', ROOM + POSTX(64, 8, 104, K.f) + cr('M66 30L82 74M82 30L66 74', 2.6) + pl('100 88l6-2 2 6-6 2', K.d) + pl('108 102l5-1 1 5-5 1', K.d) + ln('M104 76v8', C.red, 1.6)],  // D4
  loose: ['Loose parapet, chimney, gable or wall panel', SEC() + BLD(40, 70, 4) + rc(40, 34, 70, 10, K.d) + `<g transform="rotate(14 110 40)">${rc(96, 22, 14, 22, K.d)}</g>` + ln('M118 50v10M124 58v8', C.red, 2) + man(132, 104, .8)],  // D7: that area is red
  danger: ['Gas smell, live wires, or flooding', rc(0, 0, 160, 120, K.room, 'stroke="none"') + rc(0, 88, 160, 32, K.wood) + wet('M0 94q10-4 20 0t20 0 20 0 20 0 20 0 20 0 20 0 20 0V120H0z') + ln('M30 10v30l-8 10m8-10l8 10', C.ink, 2) + ln('M18 54l-6 6M42 54l6 6M30 58v8', C.amb, 2.4) + `<path d="M104 30q-8 10 0 20t0 20" stroke="${C.mut}" stroke-width="3" fill="none"/><path d="M120 26q-8 10 0 20t0 20" stroke="${C.mut}" stroke-width="3" fill="none"/>`],  // D8
};
const FUSES = {home: ['Homes', '#f6c453'], shop: ['Shops', '#5aa9e6'], work: ['Work, school', '#9b8cd9'], crowd: ['Many people', '#e57a9a'], park: ['Cars', '#a3adb8'], store: ['Storage', '#cf9d66'], void: ['Empty', '#ffffff']};

// ---------- D158: Enrique Corres Sojo's context (call of 30 Nov 2026), asked as drawings ----------
// What kind of building, how big (in steps), who built it, how many people, the stairs' box, what the cracked part is made
// of, other cracks (the shaking comes from the place and the date since D219). Context for the engineer; since D219 some of it counts in the score (src/triage/score.py) (rule 8).
const panes = (x, y, w, h, n, m) => { let s = ''; for (let i = 0; i < n; i++) for (let j = 0; j < m; j++) s += rc(x + 6 + i * (w - 12) / n, y + 5 + j * (h - 6) / m, (w - 12) / n - 6, h / m - 9, K.glass); return s; };
// ---------- D170: isometric line drawings, as on sui.io: boxes on a dashed plan grid ----------
// x runs right and down, y left and down, z up; the visible faces are the top, x = max (right) and y = max (left).
const ip = (x, y, z, o) => [+(o.ox + (x - y) * .866 * o.s).toFixed(1), +(o.oy + (x + y) * .5 * o.s - z * o.s).toFixed(1)];
const ipath = (pts, o, close = true) => 'M' + pts.map((p) => ip(p[0], p[1], p[2], o).join(' ')).join('L') + (close ? 'Z' : '');
const iface = (pts, f, o, x = '') => `<path d="${ipath(pts, o)}" fill="${f}" ${x}/>`;
const iline = (pts, o, c = C.ink, w = 1, x = '') => ln(ipath(pts, o, false), c, w, x);
function ibox(x, y, z, w, d, h, o, f = {}) {
  const [t, l, r] = f.acc ? [K.hi, K.hi, K.hi] : [f.t || K.t, f.l || K.f, f.r || K.d], X = f.x || '';
  return iface([[x, y + d, z], [x + w, y + d, z], [x + w, y + d, z + h], [x, y + d, z + h]], l, o, X)
    + iface([[x + w, y, z], [x + w, y + d, z], [x + w, y + d, z + h], [x + w, y, z + h]], r, o, X)
    + iface([[x, y, z + h], [x + w, y, z + h], [x + w, y + d, z + h], [x, y + d, z + h]], t, o, X);
}
// lines across the two visible faces: floors (horizontal) and posts (vertical)
const ifloors = (x, y, z, w, d, h, n, o, c = C.ink) => Array.from({length: n - 1}, (_, i) => { const zz = z + h * (i + 1) / n; return iline([[x, y + d, zz], [x + w, y + d, zz], [x + w, y, zz]], o, c, .8); }).join('');
const iposts = (x, y, z, w, d, h, n, o, c = C.ink) => Array.from({length: n - 1}, (_, i) => iline([[x + w * (i + 1) / n, y + d, z], [x + w * (i + 1) / n, y + d, z + h]], o, c, .8) + iline([[x + w, y + d * (i + 1) / n, z], [x + w, y + d * (i + 1) / n, z + h]], o, c, .8)).join('');
const igrid = (o, n = 6) => { let d = ''; for (let i = -n; i <= n; i += 2) d += ipath([[i, -n, 0], [i, n, 0]], o, false) + ipath([[-n, i, 0], [n, i, 0]], o, false); return ln(d, C.mut, .6, 'stroke-dasharray="1.5 3"'); };
// a gable roof along x on a box (x, y, z, w, d), ridge r high
const igable = (x, y, z, w, d, r, o, f = K.d) => iface([[x, y + d, z], [x + w, y + d, z], [x + w, y + d / 2, z + r], [x, y + d / 2, z + r]], K.t, o) + iface([[x + w, y, z], [x + w, y + d, z], [x + w, y + d / 2, z + r]], f, o);
// a flight of steps climbing away from the viewer, along -x (or -y), the far, high steps drawn first
const istairs = (x0, y, n, run, rise, wd, o, f = {}) => Array.from({length: n}, (_, j) => { const i = n - 1 - j; return ibox(x0 - (i + 1) * run, y, 0, run, wd, rise * (i + 1), o, f); }).join('');
const istairsY = (x, y0, n, run, rise, wd, o, f = {}) => Array.from({length: n}, (_, j) => { const i = n - 1 - j; return ibox(x, y0 - (i + 1) * run, 0, wd, run, rise * (i + 1), o, f); }).join('');
// a frame of posts and slabs: bays along x and y, floors up
function iframe(x, y, bx, by, bay, floors, fh, o, infill) {
  let s = '';
  for (let k = 0; k < floors; k++) {
    const z = k * fh;
    if (infill) s += ibox(x, y, z + .3, bx * bay, by * bay, fh - .3, o, {t: K.t, l: '#c98f6b', r: '#8c5c3c'}) + iposts(x, y, z + .3, bx * bay, by * bay, fh - .3, bx, o, C.mut);
    else for (let i = 0; i <= bx; i++) for (let j = 0; j <= by; j++) s += ibox(x + i * bay - .2, y + j * bay - .2, z + .3, .4, .4, fh - .3, o);
    s += ibox(x - .3, y - .3, z + fh, bx * bay + .6, by * bay + .6, .3, o, {t: K.t, l: K.f, r: K.d});
  }
  return ibox(x - .3, y - .3, 0, bx * bay + .6, by * bay + .6, .3, o) + s;
}
// s: px per unit; xy: the largest x + y drawn, so the nearest corner sits just above the card's foot
const IO = (s, xy, ox = 80) => ({s, ox, oy: 110 - xy * .5 * s});
const ISOKINDS = {
  house: () => { const o = IO(9, 4); return igrid(o) + ibox(-2, -2, 0, 4, 4, 2.6, o, {acc: 1}) + igable(-2, -2, 2.6, 4, 4, 2, o) + iface([[-.5, 2, 0], [.5, 2, 0], [.5, 2, 1.6], [-.5, 2, 1.6]], K.wood, o); },
  row: () => { const o = IO(7.5, 7.5); return igrid(o, 8) + ibox(-6, -1.5, 0, 4, 3, 3, o) + ibox(-2, -1.5, 0, 4, 3, 3.8, o, {acc: 1}) + ibox(2, -1.5, 0, 4, 3, 2.6, o) + iline([[-2, 1.5, 0], [-2, 1.5, 3]], o, C.ink, 2) + iline([[2, 1.5, 0], [2, 1.5, 2.6]], o, C.ink, 2); },
  frame: () => { const o = IO(6.2, 6.6); return igrid(o, 8) + iframe(-3, -3, 2, 2, 3, 3, 3, o, true); },
  open: () => { const o = IO(6.4, 6.6); let s = igrid(o, 8); for (const [i, j] of [[0, 0], [1, 0], [0, 1], [1, 1]]) s += ibox(-3 + i * 6 - .25, -3 + j * 6 - .25, 0, .5, .5, 3, o); return s + ibox(-3.3, -3.3, 3, 6.6, 6.6, 6, o, {acc: 1}) + ifloors(-3.3, -3.3, 3, 6.6, 6.6, 6, 2, o, '#22d3ee'); },
  tall: () => { const o = IO(5, 5); return igrid(o, 10) + ibox(-8, 2, 0, 4, 4, 3, o) + ibox(-2.5, -2.5, 0, 5, 5, 15, o, {acc: 1}) + ifloors(-2.5, -2.5, 0, 5, 5, 15, 7, o, '#22d3ee'); },
  grown: () => { const o = IO(7.4, 6); return igrid(o) + ibox(-3, -3, 0, 6, 6, 2.6, o) + ibox(-2.5, -2.5, 2.6, 5, 5, 2.4, o) + ibox(-2, -2, 5, 4, 4, 2.2, o, {acc: 1, x: 'stroke-dasharray="3 2"'}) + [[-2, -2], [2, -2], [2, 2], [-2, 2]].map(([a, b]) => iline([[a, b, 7.2], [a, b, 8.4]], o, C.amb, 1.4)).join(''); },
  hall: () => { const o = IO(6.4, 9.5); return igrid(o, 10) + ibox(-6, -3.5, 0, 12, 7, 3, o, {acc: 1}) + igable(-6, -3.5, 3, 12, 7, 1.4, o) + iface([[-1, 3.5, 0], [1, 3.5, 0], [1, 3.5, 2], [-1, 3.5, 2]], K.wood, o); },
};
const ISOFRAMES = {
  concrete: () => { const o = IO(6.5, 6.6); return igrid(o, 8) + iframe(-3, -3, 2, 2, 3, 2, 3.4, o, false); },
  infill: () => { const o = IO(6.5, 6.6); return igrid(o, 8) + iframe(-3, -3, 2, 2, 3, 2, 3.4, o, true); },
  brick: () => { const o = IO(7, 7); const b = ibox(-3.5, -3.5, 0, 7, 7, 6, o, {t: K.t, l: '#c98f6b', r: '#8c5c3c'}); let c = ''; for (let z = .75; z < 6; z += .75) c += iline([[-3.5, 3.5, z], [3.5, 3.5, z], [3.5, -3.5, z]], o, C.mut, .6); return igrid(o) + b + c; },
  stone: () => { const o = IO(7, 7); let c = ''; [[.9, .2], [1.9, -.2], [2.9, .25], [3.9, -.15], [4.9, .2]].forEach(([z, k]) => { c += iline([[-3.5, 3.5, z], [-1, 3.5, z + k], [1.5, 3.5, z - k], [3.5, 3.5, z], [3.5, 1, z + k], [3.5, -1.5, z - k], [3.5, -3.5, z]], o, C.mut, .7); }); return igrid(o) + ibox(-3.5, -3.5, 0, 7, 7, 5.6, o, {t: K.t, l: '#c9bfa8', r: '#9aa1a6'}) + c; },
  wood: () => { const o = IO(7.5, 6.4); let c = ''; for (let t = -2.5; t < 3; t += 1) c += iline([[t, 3, 0], [t, 3, 4.2]], o, C.mut, .7) + iline([[3, t, 0], [3, t, 4.2 + (3 - t) * .15]], o, C.mut, .7); return igrid(o) + ibox(-3, -3, 0, 6, 6, 4.2, o, {t: K.t, l: '#e5d5bd', r: '#b7a183'}) + c + iface([[-3.4, 3.4, 4.2], [3.4, 3.4, 4.2], [3.4, -3.4, 5.4], [-3.4, -3.4, 5.4]], K.d, o); },
  shear: () => { const o = IO(7, 7); return igrid(o) + ibox(-3.5, -3.5, 0, 7, 7, 6, o) + ifloors(-3.5, -3.5, 0, 7, 7, 6, 2, o) + iface([[-1, 3.5, .4], [1, 3.5, .4], [1, 3.5, 2.2], [-1, 3.5, 2.2]], K.glass, o) + iface([[3.5, -1, 3.4], [3.5, 1, 3.4], [3.5, 1, 5.2], [3.5, -1, 5.2]], K.glass, o); },
};
const ISOCORES = {
  box: () => { const o = IO(8, 5); return igrid(o) + ibox(-3, -2, 0, 6, 4, 7, o, {t: K.t, l: K.f, r: K.d}) + iline([[-3, 2, 3.5], [3, 2, 3.5], [3, -2, 3.5]], o, C.mut, .6) + iface([[-1.2, 2, 0], [1.2, 2, 0], [1.2, 2, 2.2], [-1.2, 2, 2.2]], K.hi, o); },
  open: () => { const o = IO(8.5, 4.4); return igrid(o) + ibox(-6, -1.2, 4.32, 2, 2.4, .3, o) + istairs(3, -1.2, 7, 1, .66, 2.4, o, {acc: 1}); },
  brick: () => { const o = IO(8, 5); let c = ''; for (let z = .7; z < 7; z += .7) c += iline([[-3, 2, z], [3, 2, z], [3, -2, z]], o, C.mut, .6); return igrid(o) + ibox(-3, -2, 0, 6, 4, 7, o, {t: K.t, l: '#c98f6b', r: '#8c5c3c'}) + c + iface([[-1.2, 2, 0], [1.2, 2, 0], [1.2, 2, 2.2], [-1.2, 2, 2.2]], K.hi, o); },
  outside: () => { const o = IO(7, 5.6); return igrid(o, 8) + ibox(-5, -3, 0, 6, 6, 6, o) + ifloors(-5, -3, 0, 6, 6, 6, 2, o) + istairsY(1, 3, 6, .8, .9, 1.6, o, {acc: 1}); },
  none: () => { const o = IO(9, 5); return igrid(o) + ibox(-2.5, -2.5, 0, 5, 5, 2.6, o, {acc: 1}); },
};
const KINDS = {
  house: ['One house: its walls carry it', LAND + rc(46, 58, 68, 46, K.hi) + pl('38 60L80 28L122 60', K.d) + rc(72, 78, 16, 26, K.wood)],
  row: ['Houses in a row, sharing walls', LAND + rc(8, 54, 48, 50, K.t) + rc(56, 48, 48, 56, K.hi) + rc(104, 58, 48, 46, K.t) + ln('M56 48V104M104 48V104', C.ink, 3)],
  frame: ['Posts and beams, walls between, 2 to 4 floors', LAND + rc(34, 26, 92, 78, '#c98f6b') + [26, 52, 78].map((y) => rc(34, y, 92, 6, K.f)).join('') + [34, 76, 118].map((x) => rc(x, 26, 8, 78, K.f)).join('')],
  open: ['On open posts at the bottom', LAND + rc(34, 22, 92, 56, K.hi) + panes(34, 22, 92, 56, 3, 2) + [34, 76, 118].map((x) => rc(x, 78, 8, 26, K.f)).join('') + man(60, 104, .7)],
  tall: ['Tall block, 5 floors or more', LAND + rc(54, 6, 52, 98, K.hi) + panes(54, 6, 52, 98, 2, 7) + rc(18, 70, 30, 34, K.t)],
  grown: ['Built bit by bit, floors added', LAND + rc(44, 70, 72, 34, K.t) + rc(48, 46, 64, 24, K.hi) + rc(52, 26, 50, 20, '#c98f6b') + ln('M56 26V10M70 26V12M86 26V10M98 26V14', K.steel, 3)],
  hall: ['One big hall, a wide roof', LAND + rc(14, 58, 132, 46, K.hi) + pl('8 60L80 40L152 60', K.d) + rc(66, 80, 28, 24, K.wood)],
};
const pace = (n) => LAND + ln(`M14 92H${14 + n}`, C.pick, 4) + ln(`M14 86V98M${14 + n} 86V98`, C.pick, 3) + rc(14, 92 - Math.min(60, 10 + n * .4), n, Math.min(60, 10 + n * .4), K.hi, 'opacity=".55"') + man(150, 104, .7);
const PACES = {
  tiny: ['Under 5 steps', pace(16)], small: ['5 to 10 steps', pace(34)], mid: ['10 to 20 steps', pace(62)],
  big: ['20 to 40 steps', pace(96)], huge: ['More than 40 steps', pace(124)],
};
const crowd = (n, x0 = 16) => { let s = LAND; for (let i = n - 1; i >= 0; i--) s += man(x0 + (i % 8) * 18, 102 - Math.floor(i / 8) * 30, .62); return s; };
const PEOPLE = {few: ['Up to 5', crowd(3, 56)], family: ['6 to 20', crowd(8)], many: ['21 to 100', crowd(16)],
  crowd: ['More than 100', crowd(14) + ln('M136 26h18M145 17v18', C.ink, 4)]};
const BUILDERS = {
  firm: ['A company, with an engineer and drawings', LAND + rc(80, 34, 62, 70, K.t) + panes(80, 34, 62, 70, 2, 3) + rc(18, 40, 40, 30, '#fff6e3') + ln('M24 48h28M24 56h20M24 62h24', C.pick, 2) + man(38, 104, .8)],
  mason: ['A local builder, no drawings', LAND + rc(76, 60, 70, 44, '#c98f6b') + ln('M76 74H146M76 88H146M98 60v14M120 60v14M88 74v14M110 74v14M132 74v14', '#8c5c3c', 1.5) + man(44, 104, .9)],
  family: ['The family, with friends', LAND + rc(92, 64, 56, 40, K.hi) + man(24, 104, .8) + man(48, 104, .7) + man(70, 104, .6)],
  aid: ['The government or an aid group', LAND + rc(56, 44, 60, 60, K.t) + ln('M40 104V20', C.ink, 3) + pl('40 20H66V36H40', C.pick)],
};
const CORES = {
  box: ['Solid concrete walls all around them', rc(0, 0, 160, 120, K.room, 'stroke="none"') + rc(40, 10, 80, 100, '#59636b') + rc(52, 22, 56, 76, K.t) + ln('M56 90h16v-14h16v-14h16v-14', C.ink, 3)],
  open: ['Open, no walls around them', rc(0, 0, 160, 120, K.room, 'stroke="none"') + `<path d="M24 110V94H48V77H72V60H96V43H120V26H146V40H126L42 110z" fill="${K.f}"/>`],
  brick: ['Brick or block walls around them', rc(0, 0, 160, 120, K.room, 'stroke="none"') + rc(40, 10, 80, 100, '#c98f6b') + rc(52, 22, 56, 76, K.t) + ln('M56 90h16v-14h16v-14h16v-14', C.ink, 3)],
  outside: ['Outside the building', LAND + rc(30, 24, 70, 80, K.t) + ln('M100 104l12-12h12l12-12h12', C.ink, 4) + ln('M100 70l16-16h16l12-12', C.ink, 4)],
  none: ['No stairs, one floor', LAND + rc(40, 60, 80, 44, K.hi)],
};
const MADE = {
  concrete: ['Smooth grey concrete', rc(0, 0, 160, 120, K.f, 'stroke="none"') + `<circle cx="40" cy="40" r="2" fill="${C.mut}"/><circle cx="110" cy="70" r="2" fill="${C.mut}"/><circle cx="76" cy="96" r="1.6" fill="${C.mut}"/>`],
  brick: ['Red bricks', rc(0, 0, 160, 120, '#c98f6b', 'stroke="none"') + ln('M0 20H160M0 40H160M0 60H160M0 80H160M0 100H160' + [0, 40, 80].map((y) => `M30 ${y}v20M70 ${y}v20M110 ${y}v20M150 ${y}v20`).join('') + [20, 60, 100].map((y) => `M10 ${y}v20M50 ${y}v20M90 ${y}v20M130 ${y}v20`).join(''), '#8c5c3c', 2)],
  block: ['Grey blocks', rc(0, 0, 160, 120, K.d, 'stroke="none"') + ln('M0 40H160M0 80H160M50 0v40M120 0v40M20 40v40M90 40v40M50 80v40M120 80v40', C.mut, 2) + [[14, 12], [64, 12], [134, 12], [34, 52], [104, 52]].map(([x, y]) => rc(x, y, 14, 16, '#7f8a92')).join('')],
  stone: ['Stone', rc(0, 0, 160, 120, '#c9bfa8', 'stroke="none"') + ln('M0 38l36 4 30-6 36 6 58-4M0 78l30-4 40 6 34-6 56 4M50 0l-4 38M104 0l4 36M36 40l4 36M84 36l-2 42M124 42l-4 34M60 78l4 42M110 76l6 44', '#7c7260', 2)],
  mud: ['Earth, mud', rc(0, 0, 160, 120, '#c59a6a', 'stroke="none"') + ln('M20 30q10-6 20 0M90 50q12-6 24 0M40 90q10-6 22 0', '#8a6535', 2)],
  plaster: ['Covered by plaster: I cannot tell', rc(0, 0, 160, 120, '#e8e2d6', 'stroke="none"') + `<path d="M98 50l20-8 14 10-6 18-18 4z" fill="#c98f6b"/>` + ln('M98 50l20-8 14 10-6 18-18 4z', C.mut, 2)],
  board: ['Wood, board, metal sheet', rc(0, 0, 160, 120, '#c59a63', 'stroke="none"') + ln('M20 0V120M44 0V120M68 0V120M92 0V120M116 0V120M140 0V120', '#8a6535', 2)],
};
const OTHERS = {
  next: ['The wall next to it, or behind it', rc(0, 0, 160, 120, K.room, 'stroke="none"') + roomBack(K.f) + cr('M40 30l10 30-6 30') + cr('M150 20l-6 40 4 40', 2.6)],
  floor: ['Many on this floor', rc(0, 0, 160, 120, K.room, 'stroke="none"') + roomBack(K.f) + cr('M30 30l8 30') + cr('M80 24l-6 26 6 30') + cr('M120 40l10 34')],
  floors: ['On other floors too', LAND + rc(46, 8, 68, 96, K.t) + ln('M46 40H114M46 72H114', C.ink, 2) + cr('M60 14l6 20') + cr('M96 48l-4 18') + cr('M70 80l8 18')],
  outside: ['On the outside walls too', LAND + rc(40, 20, 80, 84, K.hi) + cr('M56 28l10 30-6 34') + cr('M102 40l-8 26')],
};

// ---------- D169: the questions after the photo, asked here as drawings instead (questions.py keys) ----------
const PARTS = {wall: [E.wall.w, E.wall.b()], post: [E.post.w, E.post.b()], beam: [E.beam.w, E.beam.b()], ceil: [E.ceil.w, E.ceil.b()]};
const STARTS = {
  opening: ['At the corner of a window or door', ROOM + roomBack(K.f) + rc(52, 34, 44, 40, K.glass) + ln('M74 34V74M52 54H96', C.ink, 1) + cr('M96 34l12-8 8-10', 2.6)],
  joint: ['Where the wall meets the floor, the ceiling or a post', ROOM + roomBack(K.f) + rc(112, 16, 18, 88, K.d) + cr('M20 98l26-3 30 2 34-2', 2.6) + cr('M108 22l3 30-2 26', 2.6)],
  middle: ['In the middle, away from both', ROOM + roomBack(K.f) + cr('M78 40l6 18-5 20 4 12', 2.6)],
};
// D189: a frame seen from the front: two columns, a beam, the wall between; the crack in magenta
const FR = ROOM + rc(0, 108, 160, 12, K.wood) + rc(34, 36, 92, 72, K.f) + rc(18, 20, 16, 88, K.d) + rc(126, 20, 16, 88, K.d) + rc(18, 20, 124, 16, K.d);
const NEARBY = {
  // D189: where the crack is, by element and place (what an engineer reads first); each answer feeds questions.py's
  // "on", "near_opening" and "near_joint" through builder.WHERE (sources: FEMA 306 [93], EMS-98 [119] p. 16)
  col_end: ['On a column, near its top or bottom', FR + cr('M18 98l16-6', 2.6) + cr('M18 44l16 5', 2.6)],
  col_mid: ['On a column, halfway up', FR + cr('M18 64l8 2 8-1', 2.6)],
  joint: ['Where a beam meets a column (the knot)', FR + cr('M28 22l5 9-3 8 6 6', 2.6)],
  beam_mid: ['Under a beam, in the middle', FR + cr('M80 36l1-7-2-6', 2.6) + cr('M96 36l-1-6', 2)],
  beam_end: ['Slanted on a beam, near a column', FR + cr('M38 36l7-8 6-6', 2.6)],
  slab: ['On the ceiling (the slab)', CEIL() + cr('M48 26l24 18 30-4 18 14', 2.6)],
  wall_x: ['Slanted or in an X across a wall', FR + cr('M40 44l36 26 42 32M118 44l-36 26-40 32', 2.4)],
  opening: ['From the corner of a window or door', FR + rc(62, 52, 36, 30, K.glass) + cr('M98 52l10-8 8-6', 2.6) + cr('M62 82l-10 10-8 6', 2.6)],
  wall_edge: ['Along the edge of a wall, at a column or beam', FR + cr('M36 40l1 30-1 34', 2.4) + cr('M38 38l30 1 30-1', 2.4)],
  corner: ['At a corner of the building', LAND + pl('40 104V34H104V104', K.t) + pl('104 34L124 24V96L104 104', K.d) + cr('M104 36l-8 14 4 12-6 14', 2.6)],
  wall_mid: ['In the middle of a wall, away from all these', FR + cr('M78 50l5 16-4 16 3 10', 2.4)],
  // what is seen near it
  sticking: ['Doors or windows stick, or no longer close', ROOM + roomBack(K.f) + rc(56, 34, 48, 70, K.d) + pl('60 104V46L100 38V104', K.wood, `stroke="${C.ink}" stroke-width="1.3"`) + pl('60 38H100L60 46', C.red) + rc(92, 72, 4, 7, C.ink)],
  damp: ['Damp, water marks or drips at it', ROOM + roomBack(K.f) + wet('M40 30q20-8 40 0t40 4v40q-20 10-40 4t-40-4z') + cr('M78 34l4 20-4 18', 2.4) + ln('M70 88v8M90 92v8', K.wet, 2.4)],
  sags: ['A beam, the floor or the ceiling above sags', ROOM + pl('0 0H160V18H0', K.t) + ln('M10 30H150', C.mut, 1, 'stroke-dasharray="4 4"') + `<path d="M10 30Q80 54 150 30V20Q80 44 10 20z" fill="${K.t}" stroke="${C.ink}" stroke-width="1.6"/>` + ln('M80 44v14m-5-5l5 5 5-5', C.red, 2.4) + rc(6, 30, 10, 90, K.d) + rc(144, 30, 10, 90, K.d)],
};
const SINCE = {
  grown: ['It became longer or wider', ROOM + roomBack(K.f) + ln('M70 28l8 22-5 22 4 22', C.mut, 1.4, 'stroke-dasharray="4 4"') + cr('M70 28l8 22-5 22', 2.6) + arrow('M96 50v34m-6-6l6 6 6-6')],
  quake: ['An earthquake came', PAST.quake[1]],
};

// D170: the building types, the frames and the stairs as isometric line drawings (the words stay)
for (const [set, iso] of [[KINDS, ISOKINDS], [FRAMES, ISOFRAMES], [CORES, ISOCORES]]) for (const k in iso) if (set[k]) set[k][1] = iso[k]();

// D170: the events, the state now and the builders, isometric too
// a block from its 4 bottom and 4 top corners (x0y0, x1y0, x1y1, x0y1): leaning or sinking shapes
const iblock = (b, t, o, f = {}) => { const [T, L, R] = f.acc ? [K.hi, K.hi, K.hi] : [K.t, K.f, K.d];
  return iface([b[3], b[2], t[2], t[3]], L, o) + iface([b[1], b[2], t[2], t[1]], R, o) + iface(t, T, o); };
const sq = (x, y, w, d, z) => [[x, y, z], [x + w, y, z], [x + w, y + d, z], [x, y + d, z]];
const iwave = (o, y, c = C.red) => iline(Array.from({length: 11}, (_, i) => [-1.5 + i * .9, y, i % 2 ? .7 : 0]), o, c, 1.4);  // a ground wave, up and down
const imen = (pts, o, s = .55) => pts.map(([x, y]) => { const p = ip(x, y, 0, o); return man(p[0], p[1], s); }).join('');
const ibits = (pts, o) => pts.map(([x, y, z]) => ibox(x, y, z, .7, .7, .7, o)).join('');
const B0 = (o, h = 5, f = {}) => ibox(-3, -3, 0, 6, 6, h, o, f) + ifloors(-3, -3, 0, 6, 6, h, Math.round(h / 2.5), o);
const ISOBUILDERS = {
  firm: () => { const o = IO(6.8, 6.6); return igrid(o, 8) + B0(o, 6) + iface([[-6, 3.4, 0], [-3.8, 3.4, 0], [-3.8, 3.4, 1.6], [-6, 3.4, 1.6]], K.t, o) + [.4, .8, 1.2].map((z) => iline([[-5.6, 3.4, z], [-4.2, 3.4, z]], o, '#22d3ee', .8)).join('') + imen([[4.4, 4.4]], o); },
  mason: () => { const o = IO(7, 6.6); let c = ''; for (let z = .6; z < 3; z += .6) c += iline([[-3, 3, z], [3, 3, z], [3, -3, z]], o, C.mut, .6); return igrid(o, 8) + ibox(-3, -3, 0, 6, 6, 3, o, {t: K.t, l: '#c98f6b', r: '#8c5c3c'}) + c + ibits([[3.8, 2.6, 0], [3.8, 3.4, 0], [3.8, 3, .7]], o) + imen([[5, 5]], o); },
  family: () => { const o = IO(7.4, 6.6); return igrid(o, 8) + ibox(-3, -3, 0, 5, 5, 3.4, o, {acc: 1}) + igable(-3, -3, 3.4, 5, 5, 1.6, o) + imen([[3.6, 4.4], [4.8, 3], [5.6, 1.6]], o, .5); },
  aid: () => { const o = IO(6.6, 7); return igrid(o, 8) + [[-6, -3], [-1.5, -3], [3, -3]].map(([x, y]) => ibox(x, y, 0, 3.6, 5, 2.6, o, x === -1.5 ? {acc: 1} : {})).join('') + iline([[-6, 2.4, 2.6], [-6, 2.4, 5]], o, C.ink, 1) + iface([[-6, 2.4, 4.2], [-6, .8, 4.6], [-6, 2.4, 5]], C.amb, o, 'stroke="none"'); },
};
// D174: what happened and how it is now keep their elevations (above), not the isometric boxes
for (const [set, iso] of [[BUILDERS, ISOBUILDERS]]) for (const k in iso) if (set[k]) set[k][1] = iso[k]();
SINCE.quake[1] = PAST.quake[1];

// D170: where in the room, in 3D: a room corner (floor and two walls) with the element in question in the accent
const icr = (pts, o, w = 2.6) => cr(ipath(pts, o, false), w);
const IROOM = (o, wallAcc) => iface(sq(-4, -4, 8, 8, 0), K.t, o) + iface([[-4, -4, 0], [-4, 4, 0], [-4, 4, 5.4], [-4, -4, 5.4]], K.d, o)
  + iface([[-4, -4, 0], [4, -4, 0], [4, -4, 5.4], [-4, -4, 5.4]], wallAcc ? K.hi : K.f, o);
const RO = () => IO(7, 7.6);  // the room's near floor corner just above the card's foot
const ISOPARTS = {
  wall: () => { const o = RO(); return IROOM(o, true); },
  post: () => { const o = RO(); return IROOM(o) + ibox(-.7, -4, 0, 1.4, 1.4, 5.4, o, {acc: 1}); },
  beam: () => { const o = RO(); return IROOM(o) + ibox(-4, -4, 0, 1.2, 1.2, 4.4, o) + ibox(2.8, -4, 0, 1.2, 1.2, 4.4, o) + ibox(-4, -4, 4.4, 8, 1.2, 1, o, {acc: 1}); },
  ceil: () => { const o = RO(); return IROOM(o) + iface(sq(-4, -4, 8, 8, 5.4), K.hi, o, 'fill-opacity=".7"'); },
};
const ISOSTARTS = {
  opening: () => { const o = RO(); return IROOM(o) + iface([[-1.6, -4, 1.6], [1.4, -4, 1.6], [1.4, -4, 4], [-1.6, -4, 4]], K.glass, o) + icr([[1.4, -4, 4], [2.2, -4, 4.5], [2.6, -4, 5.3]], o); },
  joint: () => { const o = RO(); return IROOM(o) + icr([[-3.6, -4, .2], [-1, -4, .3], [1.4, -4, .15], [3.8, -4, .3]], o) + icr([[-4, -3.8, .3], [-4, -1, 2], [-4, -2, 4]], o); },
  middle: () => { const o = RO(); return IROOM(o) + icr([[0, -4, 4], [.5, -4, 3], [-.1, -4, 2], [.4, -4, 1.2]], o); },
};
const ISONEARBY = {
  sticking: () => { const o = RO(); return IROOM(o) + iface([[-4, -1, 0], [-4, 1.4, 0], [-4, 1.4, 4], [-4, -1, 4]], K.wood, o) + iface([[-4, -1, 4], [-4, 1.4, 4], [-4, 1.4, 4.4], [-4, -1, 4.3]], C.amb, o, 'stroke="none"'); },
  damp: () => { const o = RO(); return IROOM(o) + iface([[-2.4, -4, .6], [2, -4, .4], [2.6, -4, 3.4], [-1.6, -4, 3.8]], K.wet, o, 'stroke="none"') + icr([[0, -4, 3.6], [.4, -4, 2.4], [0, -4, 1.2]], o, 2.2); },
  sags: () => { const o = RO(); return IROOM(o) + ibox(-4, -4, 0, 1.2, 1.2, 4.4, o) + ibox(2.8, -4, 0, 1.2, 1.2, 4.4, o) + iline([[-4, -2.8, 4.4], [4, -2.8, 4.4]], o, C.ink, .9, 'stroke-dasharray="3 3"') + iline([[-2.8, -2.8, 4.4], [-1, -2.8, 3.8], [0, -2.8, 3.6], [1, -2.8, 3.8], [2.8, -2.8, 4.4]], o, C.amb, 1.8) + ibox(-4, -4, 4.4, 8, 1.2, 1, o, {acc: 1}); },
};
for (const [set, iso] of [[PARTS, ISOPARTS], [STARTS, ISOSTARTS], [NEARBY, ISONEARBY]]) for (const k in iso) if (set[k]) set[k][1] = iso[k]();
SINCE.grown[1] = (() => { const o = RO(); return IROOM(o) + iline([[0, -4, 4.8], [.5, -4, 3.4], [-.1, -4, 2], [.4, -4, .6]], o, C.mut, 1.2, 'stroke-dasharray="3 3"') + icr([[0, -4, 4.8], [.5, -4, 3.4], [-.1, -4, 2.4]], o) + iline([[2, -4, 3], [2, -4, 1]], o, '#22d3ee', 1.4) + iline([[1.6, -4, 1.5], [2, -4, 1], [2.4, -4, 1.5]], o, '#22d3ee', 1.4); })();

// D172: a photo in place of a drawing, where photos/credits.json has one (builder.py inlines them here)
// D172: a photo for an answer; an answer that stands for two or three (FRAME_PAIRS) shows them side by side
const FRAME_PAIRS = {stone: ['stone', 'mud'], wood: ['wood', 'steel', 'metal']};
// what carries the building, cut out of each photo (pixels of its 480 x 360 file): the walls, posts or frame, not the
// sky and the grass around; a part of a pair or a three is upright
const FRAME_CROP = {brick: [0, 68, 220, 165], concrete: [20, 40, 420, 315], shear: [0, 0, 480, 360], infill: [10, 0, 460, 345],
  stone: [140, 30, 200, 300], mud: [44, 86, 160, 240], wood: [40, 0, 190, 354], steel: [120, 30, 180, 300], metal: [0, 30, 210, 320]};
const cropped = (src, crop, x, y, w, h) => { const [a, b, c, d] = crop || [0, 0, 480, 360];
  return `<svg x="${x}" y="${y}" width="${w}" height="${h}" viewBox="${a} ${b} ${c} ${d}" preserveAspectRatio="xMidYMid slice"><image href="${src}" x="0" y="0" width="480" height="360"/></svg>`; };
function usePhotos(o, ph) {
  const crop = o === FRAMES ? FRAME_CROP : {};
  for (const k in ph) if (o[k]) { o[k][1] = cropped(ph[k].src, crop[k], 0, 0, 160, 120); o[k].credit = ph[k].credit; }
  if (o === FRAMES) for (const [k, keys] of Object.entries(FRAME_PAIRS)) if (o[k] && keys.every((p) => ph[p])) {
    const w = 160 / keys.length;
    o[k][1] = keys.map((p, i) => cropped(ph[p].src, crop[p], i * w, 0, w, 120)).join('') + keys.slice(1).map((_, i) => `<path d="M${(i + 1) * w} 0V120" stroke="#ffffff" stroke-width="2"/>`).join('');
    o[k].credit = keys.map((p) => ph[p].credit).join('; ');
  }
}
/*PHOTOS*/
