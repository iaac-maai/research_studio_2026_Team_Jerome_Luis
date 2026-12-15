// D232: the resident's page in five languages (six since D247: Arabic, read from the right). One table (src/app/i18n.json, joined in by builder.py), English as the
// key. Every text on the page that is a key is shown in the chosen language, also what appears later (a watcher on the
// page); texts made of parts (a number, a place) are put together from their translated parts (tr, trf). The phone's
// language first, the choice kept on the phone. Machine translations: to be checked by a native speaker (assumption).
/*I18N*/
const LANGS = (typeof I18N === 'object' && I18N.languages) || {en: 'English'};
let LANG = (() => {
  try { const s = localStorage.getItem('sl-lang'); if (s && LANGS[s]) return s; } catch (e) {}
  return 'en';  // Luis, 15 Dec 2026: English first (the video, the presentation); the button at the top changes it
})();
const tr = (s) => (s == null || LANG === 'en' ? s : ((I18N[LANG] || {})[s] ?? s));
const trf = (s, v) => tr(s).replace(/\{(\w+)\}/g, (_, k) => (v[k] ?? ''));
const LANG_ATTRS = ['aria-label', 'placeholder', 'title', 'alt'];
const LANG_SRC = new WeakMap();  // a text node or an element -> its English and what we last wrote

function trText(n) {  // one text node: from its English, kept beside it, so a later change of language works too
  const t = n.nodeValue; if (!t || !t.trim()) return;
  let o = LANG_SRC.get(n); if (!o || o.out !== t) o = {src: t};
  const core = o.src.trim(), out = core ? o.src.replace(core, tr(core)) : o.src;
  o.out = out; LANG_SRC.set(n, o); if (t !== out) n.nodeValue = out;
}
function trAttrs(e) {
  let m = LANG_SRC.get(e);
  for (const a of LANG_ATTRS) {
    const v = e.getAttribute && e.getAttribute(a); if (!v) continue;
    m = m || {}; let o = m[a]; if (!o || o.out !== v) o = {src: v};
    o.out = tr(o.src); m[a] = o; if (v !== o.out) e.setAttribute(a, o.out);
  }
  if (m) LANG_SRC.set(e, m);
}
function trTree(root) {
  if (!root) return;
  if (root.nodeType === 3) { trText(root); return; }
  if (root.nodeType !== 1 || root.tagName === 'STYLE' || root.tagName === 'SCRIPT') return;
  trAttrs(root);
  const w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT | NodeFilter.SHOW_ELEMENT, {acceptNode: (n) =>
    (n.nodeType === 1 && (n.tagName === 'STYLE' || n.tagName === 'SCRIPT') ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT)});
  for (let n = w.nextNode(); n; n = w.nextNode()) { if (n.nodeType === 3) trText(n); else trAttrs(n); }
}
// the watcher: whatever is added or changed on the page is shown in the chosen language
const LANG_ROOTS = [];  // the page may sit in a shadow root: the roots watched, not the document
function langWatch(root) {
  LANG_ROOTS.push(root); trTree(root);
  new MutationObserver((list) => {
    for (const r of list) {
      if (r.type === 'characterData') trText(r.target);
      else if (r.type === 'attributes') trAttrs(r.target);
      else for (const n of r.addedNodes) if (!(n.nodeType === 1 && n.closest && n.closest('svg.stl'))) trTree(n);
    }
  }).observe(root, {subtree: true, childList: true, characterData: true, attributes: true, attributeFilter: LANG_ATTRS});
}
const LANG_HOOKS = [];
function setLang(code) {
  if (!LANGS[code] || code === LANG) return;
  LANG = code; try { localStorage.setItem('sl-lang', code); } catch (e) {}
  LANG_ROOTS.forEach(trTree);
  LANG_HOOKS.forEach((f) => f(code));
}
const LANG_CSS = `
.bb.rtl .qs,.bb.rtl .gshead,.bb.rtl .gsact,.bb.rtl .gsmsg,.bb.rtl .gsalt{direction:rtl;text-align:right}
.sllang{position:relative;pointer-events:auto;font:600 11px/1 ui-monospace,"SF Mono",Menlo,monospace;letter-spacing:.1em;text-transform:uppercase}
.sllang > button{display:inline-flex;align-items:center;gap:7px;height:34px;padding:0 11px;border:1px solid rgba(255,255,255,.35);background:rgba(6,9,13,.72);color:#fff;font:inherit;letter-spacing:inherit;cursor:pointer;border-radius:999px}
.sllang > button:hover,.sllang > button:focus-visible{border-color:#22d3ee;color:#22d3ee}
.sllang ul{position:absolute;right:0;top:40px;z-index:20;min-width:170px;margin:0;padding:6px;list-style:none;background:#0b0e13;border:1px solid rgba(255,255,255,.18);box-shadow:0 14px 40px rgba(0,0,0,.5)}
.sllang ul[hidden]{display:none}
.sllang li button{width:100%;display:flex;justify-content:space-between;gap:12px;padding:10px 10px;border:0;background:none;color:#eef1f5;font:600 14px/1.2 -apple-system,"Helvetica Neue",Arial,sans-serif;letter-spacing:0;text-transform:none;cursor:pointer;text-align:left}
.sllang li button:hover,.sllang li button:focus-visible{background:rgba(34,211,238,.14);color:#22d3ee}
.sllang li button[aria-current="true"]::after{content:"●";color:#22d3ee}
`;
// the button: the usual sign for language (the "translate" icon of Google's Material Icons, Apache 2.0, as on Google's
// and Wikipedia's pages; Luis, 15 Dec 2026) and the language's code; a list of the languages in their own words (its CSS, LANG_CSS, is in
// the builder's own styles: the page sits in a shadow root)
function langButton() {
  const w = document.createElement('div'); w.className = 'sllang';
  const draw = () => {
    w.innerHTML = `<button type="button" aria-haspopup="true" aria-expanded="false" aria-label="Language"><svg width="18" height="18" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M12.87 15.07l-2.54-2.51.03-.03c1.74-1.94 2.98-4.17 3.71-6.53H17V4h-7V2H8v2H1v1.99h11.17C11.5 7.92 10.44 9.75 9 11.35 8.07 10.32 7.3 9.19 6.69 8h-2c.73 1.63 1.73 3.17 2.98 4.56l-5.09 5.02L4 19l5-5 3.11 3.11.76-2.04zM18.5 10h-2L12 22h2l1.12-3h4.75L21 22h2l-4.5-12zm-2.62 7l1.62-4.33L19.12 17h-3.24z"/></svg>${LANG.toUpperCase()}</button>`
      + `<ul hidden>${Object.entries(LANGS).map(([c, n]) => `<li><button type="button" lang="${c}" data-lang="${c}" aria-current="${c === LANG}">${n}</button></li>`).join('')}</ul>`;
    const b = w.firstElementChild, ul = w.querySelector('ul');
    b.onclick = (e) => { e.stopPropagation(); ul.hidden = !ul.hidden; b.setAttribute('aria-expanded', String(!ul.hidden)); };
    ul.querySelectorAll('[data-lang]').forEach((x) => { x.onclick = (e) => { e.stopPropagation(); setLang(x.dataset.lang); }; });
  };
  draw(); LANG_HOOKS.push(draw);
  document.addEventListener('click', () => { const ul = w.querySelector('ul'); if (ul) ul.hidden = true; });
  ['pointerdown', 'touchstart', 'wheel'].forEach((ev) => w.addEventListener(ev, (e) => e.stopPropagation(), {passive: true}));
  return w;
}
