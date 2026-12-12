// The crack's two photos, taken in the page (spec/features/building_builder.md): the phone's camera full screen with
// brackets where the bank card should be. Photo 1: brackets as large as a card looks from about 70 cm (an arm's length),
// so the resident stands that close, the card flat beside the crack. Photo 2: from about 5 m, so the whole column, beam
// or wall is in the picture; there a card is a few pixels on the screen, so a window in the card's shape shows the
// middle of the picture enlarged, the card filling it when the distance is right (a loupe, sizes kept true to each
// other). The brackets turn blue when the card fills them (cardFit, below), and a word says closer or back. Each photo
// is sent as soon as it is taken; the answers come after the second. The sizes rest on the phone's usual main camera
// (CAM_FOV_DEG, an assumption, illustrative until calibrated); the measure in mm comes from the card in the photo, found
// on the server, never from the brackets. Without the camera in the page (no permission, an old phone) the phone's own
// camera opens instead, with the same words.
const CARD_MM = [85.6, 53.98];  // ISO/IEC 7810 ID-1, the size of a bank card
const CAM_FOV_DEG = 54;  // assumption: the main camera's angle across the photo's short side (26 mm equivalent, 4:3)
const CARD_RATIO = CARD_MM[1] / CARD_MM[0];

// Is the card where the brackets ask for it, and how large? Around that place, look for a card's four edges: a
// rectangle in a card's proportions whose four sides are edges of one sign (the card lighter, or darker, than the wall
// all round), from half to twice the brackets' size. src: a video or canvas (sw x sh pixels); (cx, cy) and wV: the
// brackets' middle and width in its pixels; cv: a canvas to work on. Returns {size: the card's width over the brackets'
// (1 = it fills them), sure: how far its edges stand out of the wall's own} or null. Only a guide on the screen.
const FIT_PX = 56;  // the brackets' width in the picture looked at
function cardFit(src, sw, sh, cx, cy, wV, cv) {
  const s = FIT_PX / wV, AW = Math.round(FIT_PX * 2.6), AH = Math.round(FIT_PX * CARD_RATIO * 2.6);
  const x0 = cx - AW / 2 / s, y0 = cy - AH / 2 / s, a0 = Math.max(0, x0), b0 = Math.max(0, y0), a1 = Math.min(sw, x0 + AW / s), b1 = Math.min(sh, y0 + AH / s);
  if (a1 - a0 < 4 || b1 - b0 < 4) return null;
  if (cv.width !== AW || cv.height !== AH) { cv.width = AW; cv.height = AH; }
  const g = cv.getContext('2d', {willReadFrequently: true}); g.fillStyle = '#808080'; g.fillRect(0, 0, AW, AH);
  g.drawImage(src, a0, b0, a1 - a0, b1 - b0, (a0 - x0) * s, (b0 - y0) * s, (a1 - a0) * s, (b1 - b0) * s);
  const d = g.getImageData(0, 0, AW, AH).data, N = AW * AH, I = new Float32Array(N), B = new Float32Array(N), GX = new Float32Array(N), GY = new Float32Array(N);
  for (let i = 0; i < N; i++) I[i] = .299 * d[i * 4] + .587 * d[i * 4 + 1] + .114 * d[i * 4 + 2];
  for (let y = 1; y < AH - 1; y++) for (let x = 1; x < AW - 1; x++) { let t = 0; for (let j = -AW; j <= AW; j += AW) t += I[y * AW + x + j - 1] + I[y * AW + x + j] + I[y * AW + x + j + 1]; B[y * AW + x] = t / 9; }
  let sum = 0;
  for (let y = 2; y < AH - 2; y++) for (let x = 2; x < AW - 2; x++) { const i = y * AW + x; GX[i] = B[i + 1] - B[i - 1]; GY[i] = B[i + AW] - B[i - AW]; sum += Math.abs(GX[i]) + Math.abs(GY[i]); }
  const mean = sum / (2 * (AW - 4) * (AH - 4));
  const at = (G, x, y, dx, dy) => { let v = 0; for (let k = -1; k <= 1; k++) { const q = G[Math.round(y + k * dy) * AW + Math.round(x + k * dx)]; if (Math.abs(q) > Math.abs(v)) v = q; } return v; };
  const side = (G, xa, ya, xb, yb, dx, dy) => { let t = 0; for (let k = 0; k < 10; k++) { const u = .15 + .7 * k / 9; t += at(G, xa + (xb - xa) * u, ya + (yb - ya) * u, dx, dy); } return t / 10; };
  let best = null;
  for (let sc = .5; sc <= 2; sc *= 1.055) {
    const w = FIT_PX * sc, h = w * CARD_RATIO, step = Math.max(2, w * .05), reach = FIT_PX * .28;
    for (let oy = -reach; oy <= reach; oy += step) for (let ox = -reach; ox <= reach; ox += step) {
      const l = AW / 2 + ox - w / 2, r = l + w, t = AH / 2 + oy - h / 2, b = t + h;
      if (l < 3 || t < 3 || r > AW - 4 || b > AH - 4) continue;
      const L = side(GX, l, t, l, b, 1, 0), R = side(GX, r, t, r, b, 1, 0), Tp = side(GY, l, t, r, t, 0, 1), Bt = side(GY, l, b, r, b, 0, 1);
      const score = Math.max(Math.min(L, Tp, -R, -Bt), Math.min(-L, -Tp, R, Bt));  // a light card, or a dark one
      if (!best || score > best.score) best = {score, size: sc};
    }
  }
  if (!best) return null;
  const sure = best.score / (mean + 3);
  return best.score > 7 && sure > 2.4 ? {size: best.size, sure} : null;
}
// D243: a photo chosen from the gallery: is there a card, and as large as at the step's distance? The same check as the
// brackets (cardFit), searched around the middle of the photo: anywhere in the middle for the close photo, near the very
// middle for the far one (the card is tiny there). {ok, why: 'none' | 'far' | 'near', metres: the distance it was taken
// from, read from the card's size (CAM_FOV_DEG, an assumption)}. Only a guide: the server finds and measures the card.
function cardIn(img, metres, cv) {
  const w = img.naturalWidth || img.width, h = img.naturalHeight || img.height, short = Math.min(w, h);
  const across = 2 * metres * Math.tan(CAM_FOV_DEG / 2 * Math.PI / 180), want = CARD_MM[0] / 1000 / across * short;
  let best = null;
  for (const k of [.35, 1, 2.8]) {  // cardFit looks from half to twice its size: these three cover a sixth to six times
    const wV = want * k, step = .5 * wV / short, span = Math.min(.22, 6 * step);  // steps of half a card: cardFit reaches a quarter each way
    for (let fy = -span; fy <= span + 1e-9; fy += step) for (let fx = -span; fx <= span + 1e-9; fx += step) {
      let f = null; try { f = cardFit(img, w, h, w / 2 + fx * short, h / 2 + fy * short, wV, cv); } catch (e) {}
      if (f && (!best || f.sure > best.sure)) best = {sure: f.sure, px: f.size * wV};
    }
  }
  if (!best) return {ok: false, why: 'none', metres: null};
  const r = best.px / want, at = metres / r;  // illustrative until calibrated: within about a third of the distance asked
  return {ok: r >= .72 && r <= 1.4, why: r < .72 ? 'far' : r > 1.4 ? 'near' : null, metres: at};
}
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
// steps: [{title, how, metres}], send(n, dataURL), done(), quit()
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
  let stream = null, n = 0, busy = false, lens = null, raf = 0, geo = null, fitAt = 0, hist = [], fits = false;
  const fitCv = document.createElement('canvas');
  const stop = () => { if (stream) stream.getTracks().forEach((t) => t.stop()); stream = null; };
  const close = () => { stop(); cancelAnimationFrame(raf); box.remove(); removeEventListener('resize', guide); };
  const dots = () => box.querySelectorAll('.dots b').forEach((b, i) => { b.className = i < n ? 'sent' : i === n ? 'on' : ''; });
  function words() {
    const s = steps[n]; box.querySelector('.top i').textContent = trf('Photo {a} of {b}', {a: n + 1, b: steps.length});
    box.querySelector('.top b').textContent = tr(s.title); box.querySelector('.top span').textContent = tr(s.how);
    box.querySelector('.alt-t').textContent = tr(s.title); box.querySelector('.alt-h').textContent = tr(s.how); hist = []; fits = false; dots(); guide();
  }
  // where the card goes: brackets as large as the card looks on the picture the camera really takes, at the step's
  // distance. Far away (a card under 24 px on the screen) a window in the card's shape shows that part of the picture
  // z times larger, the brackets around it: the card fills the window when the distance is right
  function guide() {
    const W = box.clientWidth, H = box.clientHeight, vw = video.videoWidth || 3, vh = video.videoHeight || 4;
    const k = Math.min(W / vw, H / vh), fw = vw * k, fh = vh * k, short = Math.min(fw, fh);
    const across = 2 * steps[n].metres * Math.tan(CAM_FOV_DEG / 2 * Math.PI / 180);  // metres the short side covers
    const cw = Math.max(2, CARD_MM[0] / 1000 / across * short), cx = W / 2, cy = H * .52;
    const z = cw < 24 ? Math.min(14, Math.max(3, Math.round(120 / cw))) : 1;
    const w = cw * z, h = w * CARD_RATIO, x = cx - w / 2, y = cy - h / 2, ox = (W - fw) / 2, oy = (H - fh) / 2;
    geo = {cx: (cx - ox) / k, cy: (cy - oy) / k, wV: cw / k};  // the card's place and width on the video
    lens = z > 1 ? {z, x, y, w, h, k, ox, oy, cw} : null;
    if (lens) Object.assign(lup.style, {display: 'block', left: x + 'px', top: y + 'px', width: w + 'px', height: h + 'px', borderRadius: w * .045 + 'px'});
    else lup.style.display = 'none';
    const e = 6, l = Math.min(20, w * .26), X0 = x - e, Y0 = y - e, X1 = x + w + e, Y1 = y + h + e;
    const br = `M${X0} ${Y0 + l}V${Y0}H${X0 + l}M${X1 - l} ${Y0}H${X1}V${Y0 + l}M${X1} ${Y1 - l}V${Y1}H${X1 - l}M${X0 + l} ${Y1}H${X0}V${Y1 - l}`;
    svg.innerHTML = `<path d="${br}" fill="none" stroke="rgba(0,0,0,.45)" stroke-width="6" stroke-linecap="round"/><path class="br" d="${br}" fill="none" stroke="#ffffff" stroke-width="3.5" stroke-linecap="round"/>`
      + (lens ? `<text x="${X1 + 4}" y="${Y0 - 4}" fill="#ffffff" font-size="13" font-weight="700" style="paint-order:stroke" stroke="rgba(0,0,0,.65)" stroke-width="3">\u00d7${z}</text>` : '')
      + `<text class="hint" x="${cx}" y="${Y1 + 24}" text-anchor="middle" fill="#ffffff" font-size="14" font-weight="600" style="paint-order:stroke" stroke="rgba(0,0,0,.6)" stroke-width="3"></text>`;
    paint(null);
  }
  // the brackets white, blue when the card fills them; a word under them
  function paint(f) {
    const b = svg.querySelector('.br'), t = svg.querySelector('.hint'); if (!b || !t) return;
    b.setAttribute('stroke', fits ? '#3b8bff' : '#ffffff');
    t.textContent = tr(fits ? 'It fits. Hold still and take the photo.' : !f ? 'The card here' : f.size < 1 ? 'Come closer' : 'Step back a little');
    t.setAttribute('fill', fits ? '#8fc0ff' : '#ffffff');
  }
  // on each frame: the window from the live picture; a few times a second: is the card in the brackets?
  function loupe(now) {
    raf = requestAnimationFrame(loupe);
    if (!video.videoWidth || box.classList.contains('noview')) return;
    if (lens) {
      const {w, h, k, cw} = lens, dpr = Math.min(3, devicePixelRatio || 1), pw = Math.round(w * dpr), ph = Math.round(h * dpr);
      if (lup.width !== pw || lup.height !== ph) { lup.width = pw; lup.height = ph; }
      const sw = cw / k, sh = sw * CARD_RATIO, vx = Math.max(0, Math.min(video.videoWidth - sw, geo.cx - sw / 2)), vy = Math.max(0, Math.min(video.videoHeight - sh, geo.cy - sh / 2));
      try { lup.getContext('2d').drawImage(video, vx, vy, sw, sh, 0, 0, pw, ph); } catch (e) {}
    }
    if (!geo || now - fitAt < 160) return; fitAt = now;
    let f = null; try { f = cardFit(video, video.videoWidth, video.videoHeight, geo.cx, geo.cy, geo.wV, fitCv); } catch (e) {}
    hist.push(f); if (hist.length > 3) hist.shift();
    const inside = (r, lo, hi) => r && r.size >= lo && r.size <= hi;  // it fits: two of the last three, a margin to leave it again
    fits = fits ? hist.filter((r) => inside(r, .8, 1.22)).length >= 2 : hist.filter((r) => inside(r, .86, 1.16)).length >= 2;
    paint(f);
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
    if (busy || !video.videoWidth) return; busy = true; shut.disabled = true;
    try { taken(jpeg(video, video.videoWidth, video.videoHeight)); } catch (e) { busy = false; shut.disabled = false; msg.textContent = tr('The photo did not work. Try again.'); }
  };
  box.querySelector('.x').onclick = () => { close(); if (quit) quit(n); };
  // D243: from the gallery, one photo or both at once: each is checked for the card at its step's distance before it is
  // sent; when it does not fit, a short reason and a retake. Two photos chosen in the other order are swapped.
  const gal = box.querySelector('input.galin'), whyBox = box.querySelector('.why');
  const why = (t, h) => { whyBox.querySelector('b').textContent = t; whyBox.querySelector('p').textContent = h; whyBox.classList.add('on'); msg.textContent = ''; busy = false; shut.disabled = false; };
  const away = (m) => (m < 1 ? trf('about {n} cm', {n: Math.round(m * 10) * 10}) : trf('about {n} m', {n: (Math.round(m * 2) / 2).toLocaleString(LANG)}));
  const reason = (c, st) => {
    const at = st.metres < 1 ? tr("about 70 cm, an arm's length") : tr('about 5 m');
    if (c.why === 'none') return tr(st.metres < 1 ? 'No bank card found near the middle of this photo. Put the card flat on the wall right beside the crack, and take the photo again from {at}.' : 'No bank card found in the middle of this photo. Keep the card on the wall beside the crack, in the middle of the photo, and take it again from {at}.').replace('{at}', at);
    return trf(c.why === 'far' ? 'The card is too small in this photo: it was taken from {d}. Take it again from {at}.' : 'The card is too large in this photo: it was taken from {d}. Take it again from {at}.', {d: away(c.metres), at});
  };
  const load = (f) => new Promise((ok, no) => { const img = new Image(), url = URL.createObjectURL(f); img.onload = () => { URL.revokeObjectURL(url); ok(img); }; img.onerror = () => { URL.revokeObjectURL(url); no(new Error('image')); }; img.src = url; });
  const openGal = () => { whyBox.classList.remove('on'); gal.click(); };
  box.querySelector('.gal').onclick = openGal; box.querySelector('.pick2').onclick = openGal;
  whyBox.querySelector('.re').onclick = () => whyBox.classList.remove('on');
  whyBox.querySelector('.ag').onclick = openGal;
  gal.onchange = async () => {
    const fs = Array.from(gal.files || []).slice(0, steps.length - n); gal.value = ''; if (!fs.length || busy) return;
    busy = true; shut.disabled = true; msg.textContent = tr('Checking the photo…');
    let imgs; try { imgs = await Promise.all(fs.map(load)); } catch (e) { why(tr('Please take this photo again'), tr('The photo did not work. Try again.')); return; }
    await new Promise((r) => setTimeout(r, 40));  // the words show before the check
    let checks = imgs.map((im, i) => cardIn(im, steps[n + i].metres, fitCv));
    if (imgs.length === 2 && !checks[0].ok) {  // chosen the other way round?
      const sw = [cardIn(imgs[1], steps[n].metres, fitCv), cardIn(imgs[0], steps[n + 1].metres, fitCv)];
      if (sw[0].ok) { imgs.reverse(); checks = sw; }
    }
    msg.textContent = '';
    for (let i = 0; i < imgs.length; i++) {
      if (!checks[i].ok) { why(trf('Please take photo {a} again', {a: n + 1}), reason(checks[i], steps[n])); return; }
      taken(jpeg(imgs[i], imgs[i].naturalWidth, imgs[i].naturalHeight));
    }
  };
  // without the camera in the page: the phone's own camera, one photo after the other
  const input = box.querySelector('input.cap'); box.querySelector('.pick').onclick = () => input.click();
  input.onchange = () => {
    const f = input.files && input.files[0]; if (!f) return; const img = new Image(), url = URL.createObjectURL(f);
    img.onload = () => { const d = jpeg(img, img.naturalWidth, img.naturalHeight); URL.revokeObjectURL(url); input.value = ''; taken(d); };
    img.onerror = () => { msg.textContent = tr('The photo did not work. Try again.'); }; img.src = url;
  };
  addEventListener('resize', guide); video.addEventListener('loadedmetadata', guide);
  words(); raf = requestAnimationFrame(loupe);
  const md = navigator.mediaDevices;
  if (!md || !md.getUserMedia) { box.classList.add('noview'); return; }
  md.getUserMedia({audio: false, video: {facingMode: {ideal: 'environment'}, width: {ideal: 4032}, height: {ideal: 3024}}})
    .then((s) => { stream = s; video.srcObject = s; const p = video.play(); if (p && p.catch) p.catch(() => {}); })
    .catch(() => { box.classList.add('noview'); });
}
