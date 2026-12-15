// concrete, drawn on a canvas: the grey of cast concrete, clouded at every scale, a few small air holes, the panels of
// the formwork (each cast a little lighter or darker, the joints with a thin fin and a seep below; tie holes only when
// asked), rain stains from the top and dirt at the foot. Real enough to read as a wall, not a photo.
function concreteCanvas(w, h, o = {}) {
  const c = document.createElement('canvas'); c.width = w; c.height = h; const g = c.getContext('2d');
  let s = o.seed || 7; const rnd = () => { s = (s * 16807) % 2147483647; return s / 2147483647; };
  const base = o.base || [176, 174, 168];
  g.fillStyle = `rgb(${base})`; g.fillRect(0, 0, w, h);
  const blot = (n, r0, r1, a0, a1, spread) => { for (let i = 0; i < n; i++) {
    const x = rnd() * w, y = rnd() * h, r = r0 + rnd() * (r1 - r0), d = (rnd() - .5) * spread, gr = g.createRadialGradient(x, y, 0, x, y, r);
    const col = base.map((v) => Math.round(Math.max(0, Math.min(255, v + d))));
    gr.addColorStop(0, `rgba(${col},${a0 + rnd() * (a1 - a0)})`); gr.addColorStop(1, `rgba(${col},0)`); g.fillStyle = gr; g.fillRect(x - r, y - r, 2 * r, 2 * r);
  } };
  const k = w / 1024;
  const A = k * k * h / w; blot(Math.round(90 * A), 120 * k, 360 * k, .25, .5, 34); blot(Math.round(500 * A), 18 * k, 70 * k, .18, .35, 26); blot(Math.round(1200 * A), 3 * k, 12 * k, .15, .3, 30);
  // the grain: a fixed noise, laid over in "overlay"
  const n = document.createElement('canvas'); n.width = n.height = 256; const ng = n.getContext('2d'), im = ng.createImageData(256, 256);
  for (let i = 0; i < im.data.length; i += 4) { const v = 128 + (rnd() - .5) * 70; im.data[i] = im.data[i + 1] = im.data[i + 2] = v; im.data[i + 3] = 255; }
  ng.putImageData(im, 0, 0); g.globalCompositeOperation = 'overlay'; g.globalAlpha = o.grain ?? .55; g.fillStyle = g.createPattern(n, 'repeat'); g.fillRect(0, 0, w, h);
  g.globalCompositeOperation = 'source-over'; g.globalAlpha = 1;
  if (o.stains) for (let i = 0; i < o.stains; i++) {  // rain from the top: darker streaks that fade downwards
    const x = rnd() * w, len = h * (.15 + rnd() * .55), sw = (4 + rnd() * 26) * k, gr = g.createLinearGradient(0, 0, 0, len);
    gr.addColorStop(0, `rgba(58,56,50,${.1 + rnd() * .16})`); gr.addColorStop(1, 'rgba(58,56,50,0)'); g.fillStyle = gr;
    g.beginPath(); g.moveTo(x, 0); for (let y = 0; y <= len; y += 8 * k) g.lineTo(x + Math.sin(y * .02 + i) * 3 * k, y); g.lineTo(x + sw, len); g.lineTo(x + sw, 0); g.fill();
  }
  if (o.foot) { const gr = g.createLinearGradient(0, h * (1 - o.foot), 0, h); gr.addColorStop(0, 'rgba(70,64,54,0)'); gr.addColorStop(1, 'rgba(70,64,54,.32)'); g.fillStyle = gr; g.fillRect(0, h * (1 - o.foot), w, h * o.foot); }
  if (o.panel) {  // formwork: each panel a little lighter or darker, the joints between them, the tie holes if asked
    const [pw, ph] = o.panel; g.lineWidth = 1.6 * k;
    for (let x = 0; x < w; x += pw) for (let y = 0; y < h; y += ph) {
      const d = (rnd() - .5) * 2, gr = g.createLinearGradient(0, y, 0, y + ph);  // a pour: darker where the paste settled
      gr.addColorStop(0, `rgba(${d < 0 ? '46,44,40' : '236,232,222'},${Math.abs(d) * .07})`); gr.addColorStop(1, `rgba(46,44,40,${.04 + rnd() * .05})`); g.fillStyle = gr; g.fillRect(x, y, pw, ph);
    }
    for (let x = pw; x < w; x += pw) { const gr = g.createLinearGradient(x, 0, x + 9 * k, 0); gr.addColorStop(0, 'rgba(48,46,42,.16)'); gr.addColorStop(1, 'rgba(48,46,42,0)'); g.fillStyle = gr; g.fillRect(x, 0, 9 * k, h);
      g.strokeStyle = 'rgba(40,40,38,.3)'; g.beginPath(); g.moveTo(x, 0); g.lineTo(x, h); g.stroke(); g.strokeStyle = 'rgba(255,255,255,.12)'; g.beginPath(); g.moveTo(x + 1.5 * k, 0); g.lineTo(x + 1.5 * k, h); g.stroke(); }
    for (let y = ph; y < h; y += ph) { const gr = g.createLinearGradient(0, y, 0, y + 14 * k); gr.addColorStop(0, 'rgba(48,46,42,.14)'); gr.addColorStop(1, 'rgba(48,46,42,0)'); g.fillStyle = gr; g.fillRect(0, y, w, 14 * k);
      g.strokeStyle = 'rgba(40,40,38,.26)'; g.beginPath(); g.moveTo(0, y); g.lineTo(w, y); g.stroke(); }
    if (o.ties) for (let x = pw / 4; x < w; x += pw / 2) for (let y = ph / 4; y < h; y += ph / 2) {
      g.fillStyle = 'rgba(44,42,38,.75)'; g.beginPath(); g.arc(x, y, 4.2 * k, 0, 7); g.fill(); g.strokeStyle = 'rgba(255,255,255,.22)'; g.lineWidth = 1.2 * k; g.beginPath(); g.arc(x + .8 * k, y + .8 * k, 5 * k, .2, 2.6); g.stroke();
    }
  }
  for (let i = 0; i < (o.pores ?? 900) * k * k * (h / w) * 2; i++) {  // air holes of cast concrete
    const x = rnd() * w, y = rnd() * h, r = (.35 + Math.pow(rnd(), 4) * (o.poreSize ?? 1.6)) * k;
    g.fillStyle = `rgba(52,50,46,${.45 + rnd() * .4})`; g.beginPath(); g.arc(x, y, r, 0, 7); g.fill();
    g.fillStyle = 'rgba(255,255,255,.18)'; g.beginPath(); g.arc(x + r * .35, y + r * .45, r * .7, 0, 3.2); g.fill();
  }
  return c;
}
// the question settles in, letter by letter, left to right (D211). Never with "reduce motion".
function scramble(node, ms = 600) {
  // Luis, 15 Dec 2026: letter by letter, without random signs (they read as a typing error in the videos): the letters
  // not yet shown keep their place, unseen, so the lines do not move
  if (!node || window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  const texts = []; const walk = (n) => { for (const c of n.childNodes) { if (c.nodeType === 3) { if (c.textContent.trim()) texts.push(c); } else walk(c); } }; walk(node);
  const parts = texts.map((c) => { const s = c.textContent, a = document.createTextNode(''), b = document.createElement('span'); b.style.opacity = '0'; b.textContent = s; c.replaceWith(a, b); return [a, b, s, c]; });
  const t0 = performance.now(), id = (node.dataset.scr = String(Math.random()));
  const end = () => parts.forEach(([a, b, s, c]) => { if (a.parentNode) { c.textContent = s; a.replaceWith(c); b.remove(); } });
  (function tick(now) {
    if (node.dataset.scr !== id) { end(); return; }
    const k = Math.min(1, (now - t0) / ms);
    for (const [a, b, s] of parts) { const fixed = Math.floor(s.length * k); a.textContent = s.slice(0, fixed); b.textContent = s.slice(fixed); }
    if (k < 1) requestAnimationFrame(tick); else end();
  })(t0);
}
