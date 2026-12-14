// D254 (Luis, 12 Dec 2026), D256 (13 Dec): the way in is short and still, one dissolve from the wall to the globe. A light concrete wall fills the screen, a thin crack draws
// itself through it from top to bottom (the logo's own crack, logo.py CRACK), the word mark comes up in front of it, and
// after about two seconds all of it fades away while the globe (D219) grows out of the middle. No shaking, no flight,
// no flash. A touch, scroll or key goes on at once. Once a session; never with "reduce motion". A drawing, not a real
// wall or crack; only the look: no answer, no level. (D230's film into the crack is deleted.)
// Luis, 14 Dec 2026: with a real photo (builder.py intro_photo) the real crack grows into a real wall instead: the wall
// retouched without it below, the photo above, shown only along the crack's own centre line as it runs down.
/*INTRO*/
const T_GROW = 1700;  // ms: the real crack runs from top to bottom
const INTRO_KEY = 'sl-intro-1';
const T_CRACK = 120, T_LOGO = 320, T_HAND = 2700, T_FADE = 1800, T_FLY = 1500;  // ms: the crack starts, the name comes, the globe takes over, the wall's fade, the name's flight (D256: a second longer)
const CYAN = '#22d3ee';  // the app's scan cyan (theme.py, logo.py GREY)
// the logo's own drawing, in its 50 x 50 box (logo.py FRAME and CRACK; a test keeps them equal)
const LOGO_FRAME = 'M5 18 L5 5 L18 5 M32 5 L45 5 L45 18 M45 32 L45 45 L32 45 M18 45 L5 45 L5 32';
const LOGO_CRACK = 'M25 2 L22 10 L27 17 L23 25 L28 33 L24 40 L26 48';
const INTRO_CSS = `
.bb{position:relative}
.bb .intro{position:fixed;inset:0;width:100vw;height:100vh;height:100dvh;z-index:2147483000;overflow:hidden;cursor:pointer;touch-action:none;-webkit-user-select:none;user-select:none}
.bb .intro .iwall{position:absolute;inset:0;background:#d9dcda center/cover no-repeat;transition:opacity ${T_FADE}ms cubic-bezier(.4,0,.2,1)}
.bb .intro .iwall::after{content:"";position:absolute;inset:0;pointer-events:none;background:radial-gradient(120% 90% at 50% 45%,rgba(255,255,255,0) 40%,rgba(40,46,50,.22) 100%)}
.bb .intro.gone{pointer-events:none;cursor:default}
.bb .intro.gone .iwall{opacity:0}
.bb.flying .gs .gslogo{opacity:0}
.bb .intro svg.icrack{position:absolute;inset:0;width:100%;height:100%;overflow:visible;filter:drop-shadow(0 0 1px rgba(0,0,0,.25))}
.bb .intro .icrack path{fill:none;stroke-linecap:round;stroke-linejoin:round;stroke-dasharray:1;stroke-dashoffset:1;animation:icr 900ms cubic-bezier(.5,0,.2,1) ${T_CRACK}ms forwards}
.bb .intro .icrack .lip{stroke:rgba(255,255,255,.7);stroke-width:1.2;transform:translate(1.2px,0)}
.bb .intro .icrack .core{stroke:#25292c;stroke-width:2.4}
.bb .intro .icrack .hair{stroke:#3a3f43;stroke-width:1;animation-delay:${T_CRACK + 500}ms}
@keyframes icr{to{stroke-dashoffset:0}}
.bb .intro svg.iphoto{position:absolute;inset:0;width:100%;height:100%;transform-origin:50% 40%;animation:izoom ${T_HAND + T_FADE}ms cubic-bezier(.2,.6,.3,1) forwards}
.bb .intro .iphoto .grow{fill:none;stroke:#fff;stroke-linecap:butt;stroke-linejoin:round;stroke-dasharray:1 1;stroke-dashoffset:1;animation:icr ${T_GROW}ms cubic-bezier(.6,0,.3,1) ${T_CRACK}ms forwards}
@keyframes izoom{from{transform:scale(1.07)}to{transform:scale(1)}}
.bb .intro .ilogo{position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);z-index:2;pointer-events:none;white-space:nowrap;
  font:700 clamp(46px,12vw,110px)/1 "Inter Wall",-apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif;letter-spacing:-.03em;color:#111213;
  opacity:0;filter:blur(8px);will-change:transform;animation:ilg 650ms cubic-bezier(.2,.7,.2,1) ${T_LOGO}ms forwards}
.bb .intro .ilogo .logo-oo .oo-a .oo-frame{stroke:#0c9aab}.bb .intro .ilogo .logo-oo .oo-b .oo-frame{stroke:#111213}
@keyframes ilg{to{opacity:1;filter:none}}
.bb.framed::after{position:absolute;pointer-events:none;--k:${CYAN};--l:26px;--w:3px;background:
linear-gradient(var(--k),var(--k)) top left/var(--l) var(--w) no-repeat,linear-gradient(var(--k),var(--k)) top left/var(--w) var(--l) no-repeat,
linear-gradient(var(--k),var(--k)) top right/var(--l) var(--w) no-repeat,linear-gradient(var(--k),var(--k)) top right/var(--w) var(--l) no-repeat,
linear-gradient(var(--k),var(--k)) bottom left/var(--l) var(--w) no-repeat,linear-gradient(var(--k),var(--k)) bottom left/var(--w) var(--l) no-repeat,
linear-gradient(var(--k),var(--k)) bottom right/var(--l) var(--w) no-repeat,linear-gradient(var(--k),var(--k)) bottom right/var(--w) var(--l) no-repeat}
.bb.framed::after{content:"";inset:6px;z-index:5;--l:22px}
.bb.playing::after{display:none}
.bb.playing > :not(.intro):not(style):not(.gs){display:none}
/* D211: the answers fade in from a blur, one after another; D255: no numbers on them */
.bb .pic{position:relative}
.bb .q .grid .pic,.bb .q .plain,.bb .q .go{animation:slin .55s cubic-bezier(.2,.7,.2,1) both}
.bb .q .grid .pic:nth-child(2){animation-delay:.05s}.bb .q .grid .pic:nth-child(3){animation-delay:.1s}.bb .q .grid .pic:nth-child(4){animation-delay:.15s}
.bb .q .grid .pic:nth-child(5){animation-delay:.2s}.bb .q .grid .pic:nth-child(6){animation-delay:.25s}.bb .q .grid .pic:nth-child(n+7){animation-delay:.3s}
.bb .q .go,.bb .q .plain{animation-delay:.25s}
@keyframes slin{from{opacity:0;transform:translateY(10px);filter:blur(6px)}to{opacity:1;transform:none;filter:none}}
@media (prefers-reduced-motion:reduce){.bb .q *{animation:none!important}}
`;

function intro(el, done) {
  let seen = false;
  try { seen = sessionStorage.getItem(INTRO_KEY) === '1'; } catch (e) {}
  if (seen || window.matchMedia('(prefers-reduced-motion: reduce)').matches) return false;
  const box = document.createElement('div'); box.className = 'intro'; box.setAttribute('role', 'img'); box.tabIndex = 0;
  box.setAttribute('aria-label', 'A crack in a concrete wall. Touch the screen, scroll or press a key to begin.');
  // the crack: the logo's line over the screen's height, in pixels, each stretch broken the way concrete breaks (fixed
  // seed: the same crack every time), with two short hairlines off it
  const W = innerWidth, H = innerHeight, P = LOGO_CRACK.match(/-?\d+(\.\d+)?/g).map(Number), K = [];
  for (let i = 0; i < P.length; i += 2) K.push([W / 2 + (P[i] - 25) * Math.min(W, H) * .022, i ? (P[i + 1] - 2) / 46 * (H + 40) - 20 : -20]);
  let r = 5; const rnd = () => ((r = (r * 16807) % 2147483647) / 2147483647 - .5);
  const pts = [K[0]];
  for (let i = 1; i < K.length; i++) { const a = K[i - 1], b = K[i]; for (let k = 1; k <= 5; k++) { const f = k / 5; pts.push(k === 5 ? b : [a[0] + (b[0] - a[0]) * f + rnd() * 7, a[1] + (b[1] - a[1]) * f + rnd() * 4]); } }
  const line = (q) => q.map((p, i) => `${i ? 'L' : 'M'}${p[0].toFixed(1)} ${p[1].toFixed(1)}`).join(' ');
  const hair = (j, dx, dy) => { const a = pts[j], q = [a]; for (let k = 1; k <= 4; k++) q.push([a[0] + dx * k / 4 + rnd() * 4, a[1] + dy * k / 4 + rnd() * 3]); return line(q); };
  const path = line(pts), hairs = [hair(Math.round(pts.length * .3), -46, 22), hair(Math.round(pts.length * .68), 38, 30)];
  const logo = typeof SL_LOGO === 'object' ? SL_LOGO.html : 'Second Look', css = typeof SL_LOGO === 'object' ? `<style>${SL_LOGO.css}</style>` : '';
  const R = typeof INTRO_PHOTO === 'object' && INTRO_PHOTO ? INTRO_PHOTO : null;
  const real = R ? `<svg class="iphoto" viewBox="0 0 ${R.w} ${R.h}" preserveAspectRatio="xMidYMid slice" aria-hidden="true"><defs><filter id="ifz" x="-20%" y="-5%" width="140%" height="110%"><feGaussianBlur stdDeviation="${Math.round(R.w / 60)}"/></filter>`
    + `<mask id="imk" maskUnits="userSpaceOnUse" x="0" y="0" width="${R.w}" height="${R.h}"><path class="grow" pathLength="1" stroke-width="${R.spread + Math.round(R.w / 12)}" filter="url(#ifz)" d="${line(R.line)}"/></mask></defs>`
    + `<image href="${R.clean}" width="${R.w}" height="${R.h}"/><image href="${R.crack}" width="${R.w}" height="${R.h}" mask="url(#imk)"/></svg>` : '';
  const drawn = `<svg class="icrack" viewBox="0 0 ${W} ${H}" aria-hidden="true"><path class="lip" pathLength="1" d="${path}"/><path class="core" pathLength="1" d="${path}"/>${hairs.map((h) => `<path class="hair" pathLength="1" d="${h}"/>`).join('')}</svg>`;
  box.innerHTML = `${css}<div class="iwall">${R ? real : drawn}</div><div class="ilogo">${logo}</div>`;
  if (!R) try { box.querySelector('.iwall').style.backgroundImage = `url(${concreteCanvas(1024, 1024, {base: [214, 216, 213], seed: 3}).toDataURL('image/jpeg', .82)})`; } catch (e) {}
  el.prepend(box); el.classList.add('playing');
  let handed = false, over = false;
  // D256: one dissolve: the wall and its crack fade slowly while the globe grows from small to large under them, and
  // the name, flat, glides to its place in the bar at the top left, where it stays
  function hand() {
    if (handed) return; handed = true; unhook(); clearTimeout(t1);
    try { sessionStorage.setItem(INTRO_KEY, '1'); } catch (e) {}
    el.classList.remove('playing'); el.classList.add('flying'); if (done) done();
    const lg = box.querySelector('.ilogo'), to = el.querySelector('.gs .gshead .gslogo .logo') || el.querySelector('.gs .gshead .gslogo');
    lg.style.animation = 'none'; lg.style.opacity = 1; lg.style.filter = 'none'; void lg.offsetWidth;
    requestAnimationFrame(() => {
      box.classList.add('gone');
      lg.style.transition = `transform ${T_FLY}ms cubic-bezier(.45,0,.2,1)`;
      const r = to && to.getBoundingClientRect();
      if (r && r.width) {
        const k = r.width / lg.offsetWidth, dx = r.left + r.width / 2 - innerWidth / 2, dy = r.top + r.height / 2 - innerHeight / 2;
        lg.style.transform = `translate(${dx}px,${dy}px) translate(-50%,-50%) scale(${k})`;
      } else { lg.style.transition += `, opacity ${T_FLY}ms ease`; lg.style.opacity = 0; }
    });
    setTimeout(end, Math.max(T_FADE, T_FLY) + 60);
  }
  function end() { if (over) return; over = true; el.classList.remove('flying'); box.remove(); }
  const t1 = setTimeout(hand, T_HAND);
  const go = (e) => { if (e && e.type === 'keydown' && ['Shift', 'Control', 'Alt', 'Meta', 'Tab'].includes(e.key)) return; hand(); };
  const tries = [['pointerdown', box], ['wheel', window], ['touchstart', window], ['keydown', window]];
  tries.forEach(([ev, on]) => on.addEventListener(ev, go, {passive: true}));
  const unhook = () => tries.forEach(([ev, on]) => on.removeEventListener(ev, go));
  box.focus({preventScroll: true});
  return true;
}
