// The crack's two photos, taken in the page (spec/features/building_builder.md): the phone's camera full screen with
// brackets for the bank card. Photo 1: close, the card flat beside the crack, about 70 cm away (an arm's length).
// Photo 2: farther, the whole column, beam or wall in the picture, the card still on it. Luis, 15 Dec 2026: the
// brackets find the card where it lies in the picture and close around it (cardFind, below), blue when the card is as
// large as on the team's field photos for that step (the steps' card sizes); on photo 2 a small card is shown enlarged
// in a window in its own place (a loupe). A word says closer or back. Each photo is sent as soon as it is taken; the
// answers come after the second. The measure in mm comes from the card in the photo, found on the server, never from
// the brackets. Without the camera in the page (no permission, an old phone) the phone's own camera opens instead,
// with the same words.
const CARD_MM = [85.6, 53.98];  // ISO/IEC 7810 ID-1, the size of a bank card
const CARD_RATIO = CARD_MM[1] / CARD_MM[0];

// Luis, 15 Dec 2026: where is the card in the live picture, and how large? The brackets go to it, wherever it lies,
// instead of asking for it in the middle. The picture is looked at small (its short side FIND_PX); a card is a
// rectangle in a card's proportions whose four sides are edges of one sign (the card lighter, or darker, than the wall
// all round). Near the card seen last it is looked for a few times a second; over the whole picture when it is lost.
// sizes: [smallest, largest] card width over the picture's short side to look for. Returns {x, y, w} (its middle and
// width, in the video's pixels) and sure (how far its edges stand out of the wall's own), or null. Only a guide on the
// screen: the measure in mm comes from the card found on the server.
const FIND_PX = 220;
function cardFind(src, sw, sh, cv, sizes, near) {
  const s = FIND_PX / Math.min(sw, sh), AW = Math.round(sw * s), AH = Math.round(sh * s);
  if (cv.width !== AW || cv.height !== AH) { cv.width = AW; cv.height = AH; }
  const g = cv.getContext('2d', {willReadFrequently: true}); g.drawImage(src, 0, 0, sw, sh, 0, 0, AW, AH);
  const d = g.getImageData(0, 0, AW, AH).data, N = AW * AH, I = new Float32Array(N), B = new Float32Array(N), GX = new Float32Array(N), GY = new Float32Array(N);
  for (let i = 0; i < N; i++) I[i] = .299 * d[i * 4] + .587 * d[i * 4 + 1] + .114 * d[i * 4 + 2];
  for (let y = 1; y < AH - 1; y++) for (let x = 1; x < AW - 1; x++) { let t = 0; for (let j = -AW; j <= AW; j += AW) t += I[y * AW + x + j - 1] + I[y * AW + x + j] + I[y * AW + x + j + 1]; B[y * AW + x] = t / 9; }
  let sum = 0;
  for (let y = 2; y < AH - 2; y++) for (let x = 2; x < AW - 2; x++) { const i = y * AW + x; GX[i] = B[i + 1] - B[i - 1]; GY[i] = B[i + AW] - B[i - AW]; sum += Math.abs(GX[i]) + Math.abs(GY[i]); }
  const mean = sum / (2 * (AW - 4) * (AH - 4));
  const at = (G, x, y, dx, dy) => { let v = 0; for (let k = -1; k <= 1; k++) { const q = G[Math.round(y + k * dy) * AW + Math.round(x + k * dx)]; if (Math.abs(q) > Math.abs(v)) v = q; } return v; };
  const side = (G, xa, ya, xb, yb, dx, dy) => { let t = 0; for (let k = 0; k < 8; k++) { const u = .15 + .7 * k / 7; t += at(G, xa + (xb - xa) * u, ya + (yb - ya) * u, dx, dy); } return t / 8; };
  const short = Math.min(AW, AH);
  let w0 = Math.max(8, sizes[0] * short), w1 = sizes[1] * short, X0 = 3, Y0 = 3, X1 = AW - 4, Y1 = AH - 4;
  if (near) {  // near the card seen last: a little smaller or larger, a little beside
    const nw = near.w * s; w0 = Math.max(8, nw * .8); w1 = nw * 1.25;
    X0 = Math.max(3, near.x * s - nw * 1.4); X1 = Math.min(AW - 4, near.x * s + nw * 1.4); Y0 = Math.max(3, near.y * s - nw * 1.2); Y1 = Math.min(AH - 4, near.y * s + nw * 1.2);
  }
  let best = null;
  for (let w = w0; w <= w1; w *= 1.07) {
    const h = w * CARD_RATIO, step = Math.max(2, w * (near ? .05 : .1));
    for (let t = Y0; t + h <= Y1; t += step) for (let l = X0; l + w <= X1; l += step) {
      const r = l + w, b = t + h;
      const L = side(GX, l, t, l, b, 1, 0), R = side(GX, r, t, r, b, 1, 0), Tp = side(GY, l, t, r, t, 0, 1), Bt = side(GY, l, b, r, b, 0, 1);
      const score = Math.max(Math.min(L, Tp, -R, -Bt), Math.min(-L, -Tp, R, Bt));  // a light card, or a dark one
      if (!best || score > best.score) best = {score, x: (l + w / 2) / s, y: (t + h / 2) / s, w: w / s};
    }
  }
  if (!best) return null;
  const sure = best.score / (mean + 3);
  return best.score > 7 && sure > 2.4 ? {x: best.x, y: best.y, w: best.w, sure} : null;
}
// Luis, 14 Dec 2026: a photo from the gallery is sent as it is. The card may lie anywhere in it and the photo may be
// taken a little closer or farther: the server finds and measures the card, and says when a photo cannot be read.
// The brackets are only a guide for the camera in the page.
const CAM_CSS = `
.slcam{position:fixed;inset:0;z-index:2147483200;background:#000;color:#fff;font-family:-apple-system,"Helvetica Neue",Arial,sans-serif;touch-action:none;-webkit-user-select:none;user-select:none}
.slcam video{position:absolute;inset:0;width:100%;height:100%;object-fit:contain;background:#000}
.slcam svg.guide{position:absolute;inset:0;width:100%;height:100%;pointer-events:none}
.slcam canvas.loupe{position:absolute;display:none;pointer-events:none;background:#000;box-shadow:0 0 0 1px rgba(0,0,0,.5),0 6px 22px rgba(0,0,0,.45)}
.slcam .top{position:absolute;left:0;right:0;top:0;padding:max(14px,env(safe-area-inset-top)) 16px 26px;background:linear-gradient(rgba(0,0,0,.78),transparent)}
.slcam .top i{display:block;font:600 11px/1.2 ui-monospace,"SF Mono",Menlo,monospace;letter-spacing:.14em;text-transform:uppercase;color:#22d3ee;font-style:normal}
.slcam .top b{display:block;font-size:20px;line-height:1.2;margin:5px 0 4px}
.slcam .top span{display:block;font-size:14px;line-height:1.4;color:#dfe6ec;max-width:520px}
.slcam .bot{position:absolute;left:0;right:0;bottom:0;padding:22px 16px max(22px,env(safe-area-inset-bottom));display:grid;grid-template-columns:1fr auto 1fr;align-items:center;background:linear-gradient(transparent,rgba(0,0,0,.8))}
.slcam .shut{width:78px;height:78px;border-radius:50%;border:4px solid #fff;background:rgba(255,255,255,.18);cursor:pointer;padding:0;position:relative}
.slcam .shut::after{content:"";position:absolute;inset:6px;border-radius:50%;background:#fff;transition:transform .15s}
.slcam .shut:active::after{transform:scale(.88)}
.slcam .shut:disabled{opacity:.4}
.slcam .x{justify-self:start;background:none;border:0;color:#fff;font:600 15px/1 -apple-system,sans-serif;padding:12px 6px;cursor:pointer}
.slcam .dots{display:flex;gap:8px;align-items:center;font:600 12px/1 ui-monospace,monospace;color:#cfd6de}
.slcam .rt{justify-self:end;display:flex;flex-direction:column;align-items:center;gap:10px}
.slcam .gal{width:54px;height:54px;border-radius:12px;border:2px solid #fff;background:rgba(255,255,255,.12);color:#fff;cursor:pointer;display:grid;place-items:center;padding:0}
.slcam .gal span{display:block;font:600 10px/1 -apple-system,sans-serif;margin-top:2px}
.slcam .why{display:none;position:absolute;left:14px;right:14px;bottom:150px;padding:16px 16px 14px;border-radius:14px;background:rgba(18,20,24,.94);border:1px solid #f0b45a;text-align:left;z-index:3}
.slcam .why.on{display:block}
.slcam .why b{display:block;font-size:16px;color:#ffd18a;margin-bottom:6px}
.slcam .why p{margin:0 0 12px;font-size:14px;line-height:1.4;color:#eef1f5}
.slcam .why button{min-height:44px;padding:0 16px;margin:0 8px 0 0;border-radius:999px;border:0;font:700 14px/1 -apple-system,sans-serif;cursor:pointer}
.slcam .why .re{background:#22d3ee;color:#04222a}.slcam .why .ag{background:rgba(255,255,255,.14);color:#fff}
.slcam .dots b{width:10px;height:10px;border-radius:50%;border:1.5px solid #fff}
.slcam .dots b.on{background:#22d3ee;border-color:#22d3ee}
.slcam .dots b.sent{background:#fff}
.slcam .flash{position:absolute;inset:0;background:#fff;opacity:0;pointer-events:none;transition:opacity .35s}
.slcam .flash.on{opacity:.85;transition:none}
.slcam .msg{position:absolute;left:16px;right:16px;bottom:130px;text-align:center;font-size:14px;color:#ffe08a}
.slcam .alt{display:none;position:absolute;inset:0;place-items:center;text-align:center;padding:30px}
.slcam.noview .alt{display:grid}
.slcam .alt button{margin-top:18px;min-height:56px;padding:0 26px;border-radius:999px;border:0;background:#22d3ee;color:#04222a;font:700 16px/1 -apple-system,sans-serif;cursor:pointer}
`;
// steps: [{title, how, card: [smallest, usual, largest] card width over the short side, loupe}], send(n, dataURL), done(), quit()
function camShoot(steps, send, done, quit) {
  const box = document.createElement('div'); box.className = 'slcam'; box.setAttribute('role', 'dialog'); box.setAttribute('aria-label', 'Camera');
  box.innerHTML = `<style>${CAM_CSS}</style><video playsinline muted autoplay></video><canvas class="loupe" aria-hidden="true"></canvas><svg class="guide" aria-hidden="true"></svg><div class="flash"></div>
    <div class="top"><i></i><b></b><span></span></div><p class="msg" role="status"></p>
    <div class="alt"><div><b class="alt-t"></b><p class="alt-h"></p><button type="button" class="pick">Open the camera</button> <button type="button" class="pick2">Choose from the gallery</button><input type="file" class="cap" accept="image/*" capture="environment" hidden></div></div>
    <input type="file" class="galin" accept="image/*" multiple hidden>
    <div class="why" role="alert"><b></b><p></p><button type="button" class="re">Retake with the camera</button><button type="button" class="ag">Choose another photo</button></div>
    <div class="bot"><button type="button" class="x">Cancel</button><button type="button" class="shut" aria-label="Take the photo"></button><div class="rt"><button type="button" class="gal" aria-label="Choose from the gallery"><div><svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="4" width="18" height="16" rx="2"/><circle cx="9" cy="10" r="2"/><path d="M21 17l-5-5-9 8"/></svg><span>Gallery</span></div></button><span class="dots">${steps.map(() => '<b></b>').join('')}</span></div></div>`;
  (document.fullscreenElement || document.body).appendChild(box);
  try { if (typeof langWatch === 'function') langWatch(box); } catch (e) {}
  const video = box.querySelector('video'), svg = box.querySelector('svg.guide'), msg = box.querySelector('.msg'), shut = box.querySelector('.shut');
  const lup = box.querySelector('canvas.loupe');
  let stream = null, n = 0, busy = false, lens = null, raf = 0, fitAt = 0, hist = [], fits = false, seenAt = 0;
  const fitCv = document.createElement('canvas');
  const stop = () => { if (stream) stream.getTracks().forEach((t) => t.stop()); stream = null; };
  const close = () => { stop(); cancelAnimationFrame(raf); box.remove(); removeEventListener('resize', guide); };
  const dots = () => box.querySelectorAll('.dots b').forEach((b, i) => { b.className = i < n ? 'sent' : i === n ? 'on' : ''; });
  function words() {
    const s = steps[n]; box.querySelector('.top i').textContent = trf('Photo {a} of {b}', {a: n + 1, b: steps.length});
    box.querySelector('.top b').textContent = tr(s.title); box.querySelector('.top span').textContent = tr(s.how);
    box.querySelector('.alt-t').textContent = tr(s.title); box.querySelector('.alt-h').textContent = tr(s.how); hist = []; fits = false; found = null; lastF = null; seenAt = 0; dots(); guide();
  }
  // Luis, 15 Dec 2026: the brackets lie around the card where it is (cardFind), blue when it is as large as on the
  // team's field photos for that step (steps[n].card: [smallest, usual, largest] width over the picture's short side,
  // from the Barcelona set, illustrative until calibrated). No card seen: the brackets wait in the middle, at the usual
  // size. On the far photo a small card is shown enlarged in a window in its own place (a loupe, z times)
  const view = () => { const W = box.clientWidth, H = box.clientHeight, vw = video.videoWidth || 3, vh = video.videoHeight || 4, k = Math.min(W / vw, H / vh); return {W, H, vw, vh, k, ox: (W - vw * k) / 2, oy: (H - vh * k) / 2}; };
  let shown = null, found = null, lastF = null;
  function guide() { shown = null; draw(); }
  function target() {  // where the brackets should be on the screen: {x, y, w} (the card's middle and width), z
    const v = view(), c = found || lastF;
    if (c) return {x: v.ox + c.x * v.k, y: v.oy + c.y * v.k, w: c.w * v.k};
    return {x: v.W / 2, y: v.H * .52, w: steps[n].card[1] * Math.min(v.vw, v.vh) * v.k};
  }
  function draw() {
    const t = target(), e_ = shown ? .3 : 1;
    shown = shown ? {x: shown.x + (t.x - shown.x) * e_, y: shown.y + (t.y - shown.y) * e_, w: shown.w + (t.w - shown.w) * e_} : t;
    const z = steps[n].loupe && shown.w < 56 ? Math.min(6, Math.max(2, Math.round(84 / shown.w))) : 1;
    const w = shown.w * z, h = w * CARD_RATIO, x = shown.x - w / 2, y = shown.y - h / 2;
    lens = z > 1 && (found || lastF) ? {z, x, y, w, h} : null;
    if (lens) Object.assign(lup.style, {display: 'block', left: x + 'px', top: y + 'px', width: w + 'px', height: h + 'px', borderRadius: w * .045 + 'px'});
    else lup.style.display = 'none';
    const e = 6, l = Math.min(20, w * .26), X0 = x - e, Y0 = y - e, X1 = x + w + e, Y1 = y + h + e;
    const br = `M${X0} ${Y0 + l}V${Y0}H${X0 + l}M${X1 - l} ${Y0}H${X1}V${Y0 + l}M${X1} ${Y1 - l}V${Y1}H${X1 - l}M${X0 + l} ${Y1}H${X0}V${Y1 - l}`;
    const H = box.clientHeight, below = Y1 + 24 < H - 150, ty = below ? Y1 + 24 : Y0 - 12;
    svg.innerHTML = `<path d="${br}" fill="none" stroke="rgba(0,0,0,.45)" stroke-width="6" stroke-linecap="round"/><path class="br" d="${br}" fill="none" stroke="${fits ? '#3b8bff' : '#ffffff'}" stroke-width="3.5" stroke-linecap="round"/>`
      + (lens ? `<text x="${X1 + 4}" y="${Y0 - 4}" fill="#ffffff" font-size="13" font-weight="700" style="paint-order:stroke" stroke="rgba(0,0,0,.65)" stroke-width="3">×${z}</text>` : '')
      + `<text class="hint" x="${Math.max(120, Math.min(box.clientWidth - 120, shown.x))}" y="${ty}" text-anchor="middle" fill="${fits ? '#8fc0ff' : '#ffffff'}" font-size="14" font-weight="600" style="paint-order:stroke" stroke="rgba(0,0,0,.6)" stroke-width="3"></text>`;
    paint();
  }
  // the word by the brackets
  function paint() {
    const t = svg.querySelector('.hint'); if (!t) return;
    const lost = !found && seenAt && performance.now() - seenAt > 3000;  // UX round (14 Dec 2026): no card for 3 s, said plainly
    const v = view(), f = found ? found.w / Math.min(v.vw, v.vh) : null, c = steps[n].card;
    t.textContent = tr(fits ? 'It fits. Hold still and take the photo.' : lost ? 'No card seen: put it flat beside the crack' : f === null ? 'The card here' : f < c[0] ? 'Come closer' : 'Step back a little');
  }
  // on each frame: the brackets glide to the card, the window from the live picture; a few times a second: the card
  let whole = 0;
  function loupe(now) {
    raf = requestAnimationFrame(loupe);
    if (!video.videoWidth || box.classList.contains('noview')) return;
    draw();
    if (lens) {
      const {w, h, z} = lens, v = view(), dpr = Math.min(3, devicePixelRatio || 1), pw = Math.round(w * dpr), ph = Math.round(h * dpr);
      if (lup.width !== pw || lup.height !== ph) { lup.width = pw; lup.height = ph; }
      const sw = w / z / v.k, sh = sw * CARD_RATIO, cx = (shown.x - v.ox) / v.k, cy = (shown.y - v.oy) / v.k;
      const vx = Math.max(0, Math.min(video.videoWidth - sw, cx - sw / 2)), vy = Math.max(0, Math.min(video.videoHeight - sh, cy - sh / 2));
      try { lup.getContext('2d').drawImage(video, vx, vy, sw, sh, 0, 0, pw, ph); } catch (e) {}
    }
    if (now - fitAt < 160) return;
    const c = steps[n].card, near = found || null;
    if (!near && now - whole < 420) return;  // the whole picture: less often
    fitAt = now; if (!near) whole = now;
    let f = null; try { f = cardFind(video, video.videoWidth, video.videoHeight, fitCv, [c[0] * .6, c[2] * 1.5], near); } catch (e) {}
    if (!f && near) { try { f = cardFind(video, video.videoWidth, video.videoHeight, fitCv, [c[0] * .6, c[2] * 1.5], null); } catch (e) {} whole = now; }
    found = f; if (f) lastF = f; if (f || !seenAt) seenAt = now;
    const short = Math.min(video.videoWidth, video.videoHeight), r = f ? f.w / short : null;
    hist.push(r); if (hist.length > 3) hist.shift();
    const inside = (q, lo, hi) => q !== null && q >= lo && q <= hi;  // it fits: two of the last three, a margin to leave it again
    fits = fits ? hist.filter((q) => inside(q, c[0] * .9, c[2] * 1.1)).length >= 2 : hist.filter((q) => inside(q, c[0], c[2])).length >= 2;
  }
  // a photo as a JPEG data URL, at most 4000 px on its long side
  const jpeg = (src, w, h) => { const s = Math.min(1, 4000 / Math.max(w, h)), c = document.createElement('canvas'); c.width = Math.round(w * s); c.height = Math.round(h * s);
    c.getContext('2d').drawImage(src, 0, 0, c.width, c.height); return c.toDataURL('image/jpeg', .9); };
  function taken(data) {
    const f = box.querySelector('.flash'); f.classList.add('on'); requestAnimationFrame(() => requestAnimationFrame(() => f.classList.remove('on')));
    send(n + 1, data); n += 1;
    if (n >= steps.length) { setTimeout(() => { close(); done(); }, 350); return; }
    whyBox.classList.remove('on'); msg.textContent = tr('Sent. Now the second photo.'); setTimeout(() => { msg.textContent = ''; }, 2600); busy = false; shut.disabled = false; words();
  }
  shut.onclick = () => {
    if (busy || !video.videoWidth) return;
    busy = true; shut.disabled = true;
    try { taken(jpeg(video, video.videoWidth, video.videoHeight)); } catch (e) { busy = false; shut.disabled = false; msg.textContent = tr('The photo did not work. Try again.'); }
  };
  box.querySelector('.x').onclick = () => { close(); if (quit) quit(n); };
  // D243: from the gallery, one photo or both at once: each is checked for the card at its step's distance before it is
  // sent; when it does not fit, a short reason and a retake. Two photos chosen in the other order are swapped.
  const gal = box.querySelector('input.galin'), whyBox = box.querySelector('.why');
  const why = (t, h) => { whyBox.querySelector('b').textContent = t; whyBox.querySelector('p').textContent = h; whyBox.classList.add('on'); msg.textContent = ''; busy = false; shut.disabled = false; };
  const load = (f) => new Promise((ok, no) => { const img = new Image(), url = URL.createObjectURL(f); img.onload = () => { URL.revokeObjectURL(url); ok(img); }; img.onerror = () => { URL.revokeObjectURL(url); no(new Error('image')); }; img.src = url; });
  const asIs = async (f) => {
    if (f.type === 'image/jpeg' && f.size <= 9.5e6) return await new Promise((ok, no) => { const r = new FileReader(); r.onload = () => ok(String(r.result).replace(/^data:[^,]*,/, 'data:image/jpeg;base64,')); r.onerror = () => no(new Error('read')); r.readAsDataURL(f); });
    const im = await load(f), d = jpeg(im, im.naturalWidth, im.naturalHeight); im.src = ''; return d;
  };
  const openGal = () => { whyBox.classList.remove('on'); stop(); gal.click(); };  // Luis, 15 Dec 2026: the live camera off while the gallery is open (the phone lagged)
  gal.addEventListener('cancel', () => live());
  box.querySelector('.gal').onclick = openGal; box.querySelector('.pick2').onclick = openGal;
  whyBox.querySelector('.re').onclick = () => whyBox.classList.remove('on');
  whyBox.querySelector('.ag').onclick = openGal;
  gal.onchange = async () => {
    const fs = Array.from(gal.files || []).slice(0, steps.length - n); gal.value = ''; if (!fs.length || busy) return;
    busy = true; shut.disabled = true;
    // Luis, 15 Dec 2026: a photo from the gallery goes as it is, not drawn and saved again in the phone (that froze it):
    // Safari hands a JPEG; only another kind or a very large file is still drawn again. One after the other.
    try { for (const f of fs) taken(await asIs(f)); } catch (e) { why(tr('Please take this photo again'), tr('The photo did not work. Try again.')); live(); return; }
    if (n < steps.length) live();
  };
  // without the camera in the page: the phone's own camera, one photo after the other
  const input = box.querySelector('input.cap'); box.querySelector('.pick').onclick = () => { stop(); input.click(); };
  input.addEventListener('cancel', () => live());
  input.onchange = () => {
    const f = input.files && input.files[0]; if (!f) return; input.value = '';
    asIs(f).then((d) => { taken(d); if (n < steps.length) live(); }, () => { msg.textContent = tr('The photo did not work. Try again.'); live(); });
  };
  addEventListener('resize', guide); video.addEventListener('loadedmetadata', guide);
  words(); raf = requestAnimationFrame(loupe);
  live();
  function live() {
    const md = navigator.mediaDevices;
    if (!md || !md.getUserMedia) { box.classList.add('noview'); return; }
    if (stream || !box.isConnected) return;
    md.getUserMedia({audio: false, video: {facingMode: {ideal: 'environment'}, width: {ideal: 4032}, height: {ideal: 3024}}})
      .then((s) => { if (!box.isConnected) { s.getTracks().forEach((t) => t.stop()); return; } stream = s; video.srcObject = s; const p = video.play(); if (p && p.catch) p.catch(() => {}); })
      .catch(() => { box.classList.add('noview'); });
  }
}
