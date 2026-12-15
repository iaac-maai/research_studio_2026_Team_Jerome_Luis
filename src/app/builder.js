// The building, drawn tap by tap (spec/features/building_builder.md). No library, no network: one canvas and SVG.
// The drawings are in builder_art.js (joined to this file by builder.py).
// The resident only shows what they see. Sizes are never asked; the drawing is not to scale.
const FLOOR_M = 4;  // drawing only (4 m a floor, Luis 12 Dec 2026)
const MAX_FLOORS = 30, MAX_UNDER = 6;

// the app's own font and colours (theme.py): the --gh- values follow the page, so light and dark both fit
const CSS = `
.bb{--fg:var(--gh-fg,#eef1f5);--mut:var(--gh-muted,#9aa3af);--bd:var(--gh-border-strong,rgba(255,255,255,.2));--ac:var(--gh-accent,#22d3ee);--on:#04222a;--tile:#1f242c;--pic:#161d26;
font-family:-apple-system,BlinkMacSystemFont,"SF Pro Text","Segoe UI","Noto Sans",Helvetica,Arial,sans-serif;color:var(--fg);background:var(--gh-canvas,rgba(24,28,34,.84));border:1px solid rgba(255,255,255,.08);border-radius:22px;overflow:hidden;box-shadow:0 10px 30px rgba(0,0,0,.3);-webkit-user-select:none;user-select:none}
.bb.lite{--on:#fff;--tile:#fff;--pic:#eaf1f6;border-color:rgba(255,255,255,.75)}
.bb *{box-sizing:border-box}
.bb .stage{display:grid;grid-template-columns:1.25fr 1fr;border-bottom:1px solid var(--bd);background:var(--pic)}
.bb .pane{position:relative;height:250px}
.bb .pane+.pane{border-left:1px solid var(--bd)}
.bb .pane canvas{width:100%;height:100%;display:block;touch-action:none}
.bb .tag{position:absolute;left:10px;top:7px;font-size:13px;font-weight:600;color:var(--mut);pointer-events:none}
.bb .q{padding:14px 18px 18px}
.bb .head{display:flex;align-items:center;gap:10px;margin-bottom:12px}
.bb h2{font-family:inherit;font-size:25px;line-height:1.2;letter-spacing:-.015em;margin:0;flex:1;font-weight:600;color:var(--fg);padding:0}
.bb .say,.bb .back{width:48px;height:48px;flex:none;border-radius:50%;border:1px solid var(--bd);background:var(--tile);color:var(--fg);cursor:pointer;display:grid;place-items:center}
.bb .grid{display:grid;grid-template-columns:1fr 1fr;gap:10px}
.bb .pic{border-radius:16px;border:2px solid var(--bd);background:var(--tile);color:var(--fg);font-family:inherit;font-size:16px;line-height:1.2;font-weight:600;cursor:pointer;padding:0 0 10px;display:flex;flex-direction:column;align-items:center;gap:9px;text-align:center;overflow:hidden}
.bb .pic:active,.bb .pic.on{border-color:var(--ac)}
.bb .pic svg{width:100%;height:auto;display:block}
.bb .pic span{padding:0 7px}
.bb .pic.on{position:relative}
.bb .pic.on::after{content:"✓";position:absolute;right:8px;top:8px;width:34px;height:34px;border-radius:50%;background:var(--ac);color:var(--on);font-size:22px;line-height:34px}
.bb .go{width:100%;min-height:58px;border-radius:999px;border:0;background:var(--ac);color:var(--on);font-family:inherit;font-size:18px;font-weight:700;cursor:pointer;margin-top:12px}
.bb .go:disabled{opacity:.3}
.bb .plain{width:100%;min-height:52px;border-radius:999px;border:1px solid var(--bd);background:var(--tile);color:var(--fg);font-family:inherit;font-size:16px;font-weight:600;cursor:pointer;margin-top:10px}
.bb .chips{display:grid;grid-template-columns:repeat(4,1fr);gap:8px;margin-bottom:10px}
.bb .chips button{min-height:56px;border:3px solid transparent;border-radius:14px;font-family:inherit;font-size:14px;font-weight:700;color:#14181d;cursor:pointer;padding:4px}
.bb .frommap{margin:0 0 10px;padding:8px 10px;border-left:3px solid var(--ac);background:var(--tile);font-size:14px;color:var(--fg)}.bb .sv{margin:0 0 12px}.bb .sv img{display:block;width:100%;aspect-ratio:16/10;object-fit:cover;border:1px solid var(--bd)}.bb .sv figcaption{font-size:12px;color:var(--mut);margin-top:4px}
.bb .chips .on{border-color:var(--fg);box-shadow:0 0 0 2px var(--ac)}
.bb .small{font-size:13px;line-height:1.45;color:var(--mut);margin:12px 0 0}
.bb .size{display:flex;align-items:center;gap:12px;margin:12px 2px 0;font-size:16px;font-weight:700;color:var(--fg)}
.bb .size input{flex:1;height:44px;margin:0;padding:0;border:0;background:none;accent-color:var(--ac)}
.bb input{width:100%;height:54px;border-radius:12px;border:1px solid var(--bd);background:var(--tile);color:var(--fg);font-family:inherit;font-size:17px;padding:0 14px;margin-top:10px}
.bb .draw{display:block;width:100%;border-radius:16px;background:var(--pic);touch-action:manipulation;border:1px solid var(--bd)}
.bb canvas.draw{height:330px;touch-action:none}
.bb .num{font-size:18px;font-weight:600;text-align:center;margin:0 0 8px}
.bb .num b{font-size:34px;color:var(--ac);margin:0 4px 0 12px}
.bb .chain{display:grid;gap:10px}
.bb .card{display:grid;gap:8px;border:1px solid var(--bd);background:var(--tile);border-radius:16px;padding:10px}
.bb .card canvas,.bb .card svg{width:100%;height:190px;border-radius:10px;background:var(--pic)}
.bb .card b{display:block;font-size:18px;font-weight:600;margin-bottom:3px}.bb .card span{display:block;font-size:15px;color:var(--fg);line-height:1.45}
.bb .card i{font-style:normal;color:var(--mut);font-size:13px;display:inline-block;min-width:78px}
.bb .one{display:grid;grid-template-columns:120px 1fr;gap:12px;align-items:center;margin-bottom:10px;font-size:18px}.bb .one svg{width:100%;border-radius:12px;border:1px solid var(--bd)}
.bb .card em{font-style:normal;color:var(--ac);font-size:13px}
.bb .msg{color:var(--gh-attention,#ffb224);font-size:16px;font-weight:600;margin-top:10px;min-height:20px}
.bb button:focus-visible{outline:3px solid var(--ac);outline-offset:2px}
@media (max-width:360px){.bb .pane{height:210px}.bb h2{font-size:21px}}
/* D170: after sui.io: square boxes, thin rules, a numbered head in mono, line drawings on the page's own ground */
.bb{--mono:"SF Mono",ui-monospace,Menlo,Consolas,monospace;--tile:#0b0d11;--pic:#0b0d11;background:#07080b;border:1px solid rgba(255,255,255,.16);border-radius:4px;box-shadow:none}
.bb.lite{--tile:#fbfcfd;--pic:#fbfcfd;--fg:var(--gh-fg,#14181d);--mut:var(--gh-muted,#5b6573);--bd:rgba(20,24,30,.18);background:#fff;border-color:rgba(20,24,30,.18)}
.bb .stage{background:var(--pic)}
.bb .q{position:relative;padding:16px 18px 18px 18px}
.bb .head{gap:12px;padding-bottom:14px;margin-bottom:14px;border-bottom:1px solid var(--bd)}
.bb h2{font-family:var(--mono);font-size:19px;line-height:1.35;letter-spacing:.04em;font-weight:500}
.bb .say,.bb .back{border-radius:2px;width:44px;height:44px;background:transparent}
.bb .grid{gap:8px}
.bb .pic{border-radius:2px;border:1px solid var(--bd);background:var(--tile);font-size:14.5px;font-weight:500;gap:0;padding:0;align-items:stretch;text-align:left}
.bb .pic svg{border-bottom:1px solid var(--bd)}
.bb .pic img.p3{display:block;width:100%;aspect-ratio:4/3;object-fit:cover;border-bottom:1px solid var(--bd);background:#dfe6ea}
.bb .pic span{padding:9px 10px 10px;line-height:1.3}
.bb .pic.on{border-color:var(--ac);box-shadow:0 0 0 1px var(--ac) inset}
.bb .pic.on::after{content:"";right:8px;top:8px;width:14px;height:14px;border-radius:0;background:var(--ac)}
.bb .go{border-radius:2px;min-height:54px;font-family:var(--mono);font-size:15px;letter-spacing:.06em;text-transform:uppercase;font-weight:600}
.bb .plain{border-radius:2px;min-height:48px;background:transparent;font-size:15px}
.bb .card,.bb .draw,.bb input,.bb .one svg,.bb .chips button{border-radius:2px}
.bb .card canvas,.bb .card svg{border-radius:0}
.bb .one3d{position:relative;gap:14px}.bb .one3d canvas.c-all{height:min(70vh,440px);touch-action:none;cursor:grab}.bb .one3d>.tag{position:absolute;top:18px;left:18px}.bb .one3d>div{border-top:1px solid var(--bd);padding-top:10px}
/* D174: a number, typed with buttons: homes, stairs */
.bb .count{display:grid;grid-template-columns:52px 52px 1fr 52px 52px;gap:6px;margin:4px 0 2px}
.bb .count button{min-height:72px;border:1px solid var(--bd);background:var(--tile);color:var(--fg);font-family:var(--mono);font-size:20px;cursor:pointer;border-radius:2px;padding:0}
.bb .count button:active{border-color:var(--ac)}
.bb .count output{display:flex;flex-direction:column;align-items:center;justify-content:center;border:1px solid var(--ac);min-height:72px;gap:4px}
.bb .count output b{font-family:var(--mono);font-size:42px;font-weight:500;color:var(--ac);line-height:1}
.bb .count output span{font-family:var(--mono);font-size:11px;letter-spacing:.08em;text-transform:uppercase;color:var(--mut)}
`;
// D229: the scene sticks (left on a wide screen, on top on a phone) and the questions run beside it, one under the other

// D253: the look of the engineers' wall (wall_look.py, D252), so the two read as one site: Inter and JetBrains Mono,
// the word mark in a floating white bar at the top left, a small label in the accent over a large tight title, cards
// with 12 px corners and a thin line, buttons with small corners, the main one black with a double arrow
const LOOK_CSS = `
.bb.bb{--mono:"JetBrains Wall","SF Mono",ui-monospace,Menlo,Consolas,monospace;font-family:"Inter Wall",-apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif}
.bb.bb h2{font-family:"Inter Wall",-apple-system,"Segoe UI",Helvetica,Arial,sans-serif;font-weight:600;letter-spacing:-.03em;text-transform:none}
.bb.bb .qc.now h2{font-size:20px;line-height:1.18;letter-spacing:-.03em}
.bb.bb .qch{color:var(--gh-accent,#0c9aab);font-family:var(--mono);letter-spacing:.06em}
.bb.bb .qc.done{border-radius:12px;box-shadow:0 1px 3px rgba(17,18,19,.06);transition:border-color .15s,box-shadow .15s}
.bb.bb .qc.done:hover{border-color:var(--fg);box-shadow:0 6px 20px rgba(17,18,19,.10)}
.bb.bb .qc.done .no{border-radius:4px}
.bb.bb .qc.done .tx b{font-weight:500;letter-spacing:-.01em}
.bb.bb .pic{border-radius:8px;overflow:hidden}
.bb.bb .go{border-radius:4px;background:var(--fg);color:var(--gh-page,#fff);font-family:"Inter Wall",-apple-system,sans-serif;font-size:16px;font-weight:500;letter-spacing:0;text-transform:none}
.bb.bb .go::after{content:"\\00a0\\00a0\\00bb";color:#35c9d8}
.bb.bb .go:hover{opacity:.86}
.bb.bb .plain,.bb.bb .count button,.bb.bb .flr .flb,.bb.bb input{border-radius:4px}
.bb.bb .pp-f b{font-family:"Inter Wall",-apple-system,sans-serif;font-weight:500;letter-spacing:-.04em}
.bb.bb .pp-sec,.bb.bb .pp-f{border-radius:8px}
/* the globe's top: the wall's floating bar with the word mark; the title large and tight under it */
.bb .gs .gshead{left:12px;right:12px;top:12px;height:56px;padding:0 12px 0 20px;box-sizing:border-box;background:#fff;border:1px solid #e1e3e6;border-radius:10px;
  box-shadow:0 1px 2px rgba(17,18,19,.10),0 8px 24px rgba(17,18,19,.12);z-index:5;font:500 13px/1 "Inter Wall",-apple-system,sans-serif;letter-spacing:0;text-transform:none;color:#59616a}
.bb .gs .gshead .logo{font:700 24px/1 "Inter Wall",-apple-system,sans-serif;letter-spacing:-.02em;color:#111213;white-space:nowrap}
.bb .gs .gshead .logo-oo .oo-frame{stroke:#0c9aab}
.bb .gs .gshead .logo-oo .oo-b .oo-frame{stroke:#111213}
.bb.bb .gs .gstitle{top:100px;left:24px;font:600 clamp(32px,3.6vw,52px)/1.04 "Inter Wall",-apple-system,sans-serif;letter-spacing:-.048em}
.bb.bb .gs .gstitle em{color:#0c9aab;display:block}
.bb .gs .gsgo{font-family:"Inter Wall",-apple-system,sans-serif;font-weight:500}
.bb .gs .gsalt{flex-direction:column;align-items:center;gap:4px}
.bb.bb .gs .gsalt [data-k=type]{min-height:50px;padding:0 26px;border-radius:999px;border:1.5px solid #0b0d10;background:rgba(255,255,255,.9);color:#0b0d10;font:600 15px/1 "Inter Wall",-apple-system,sans-serif;letter-spacing:0;text-transform:none}
.bb.bb .gs .gsalt [data-k=skip]{min-height:44px;padding:0 18px;border:0;background:none;color:#24353d;font:500 15px/1 "Inter Wall",-apple-system,sans-serif;letter-spacing:0;text-transform:none;text-decoration:underline;text-underline-offset:4px}  /* D255: the address is a real second way in */
@media (max-width:560px){.bb .gs .gshead{height:52px;padding:0 8px 0 14px}.bb .gs .gshead .logo{font-size:21px}.bb .gs .gshead .gsr > span:first-child{display:none}.bb.bb .gs .gstitle{top:84px;left:16px;font-size:32px}}
`;
const QS_CSS = `
.bb.staged.arrive .col{animation:qsin .9s cubic-bezier(.2,.7,.2,1) both}@keyframes qsin{from{opacity:0;transform:translateY(36px)}to{opacity:1;transform:none}}
@media (prefers-reduced-motion:reduce){.bb.staged.arrive .col{animation:none}}
.bb{overflow:clip}
.bb.staged:not(.globing):not(.playing){display:grid;grid-template-columns:minmax(0,1.5fr) minmax(330px,1fr);align-items:start;background:transparent;border:0}
.bb.staged:not(.globing)::after{display:none}
.bb.staged:not(.globing) > .gs{position:sticky;top:58px;height:calc(100vh - 70px);min-height:440px;max-height:1000px;grid-column:1;grid-row:1;border:1px solid rgba(255,255,255,.14);transition:height .9s cubic-bezier(.2,.7,.2,1)}
.bb.staged > .col{grid-column:2;grid-row:1;min-width:0;padding:0 0 45vh 18px}
.bb{--glass:rgba(10,12,16,.82);--glassbd:rgba(255,255,255,.14)}.bb.lite{--glass:rgba(252,253,254,.86);--glassbd:rgba(20,24,30,.14)}
.bb .qs{display:flex;flex-direction:column;gap:7px}
.bb .qch{display:flex;align-items:center;gap:10px;margin:16px 0 1px;font:600 10.5px/1 var(--mono);letter-spacing:.14em;text-transform:uppercase;color:var(--mut)}
.bb .qch:first-child{margin-top:0}
.bb .qch::after{content:"";flex:1;height:1px;background:var(--bd)}
.bb .qc{scroll-margin-top:70px}
.bb .qc.now{position:relative;border:1px solid var(--bd);background:var(--tile)}
.bb .qc.now::after{content:"";position:absolute;inset:-5px;pointer-events:none;--k:var(--ac);--l:18px;--w:2px;background:
linear-gradient(var(--k),var(--k)) top left/var(--l) var(--w) no-repeat,linear-gradient(var(--k),var(--k)) top left/var(--w) var(--l) no-repeat,
linear-gradient(var(--k),var(--k)) top right/var(--l) var(--w) no-repeat,linear-gradient(var(--k),var(--k)) top right/var(--w) var(--l) no-repeat,
linear-gradient(var(--k),var(--k)) bottom left/var(--l) var(--w) no-repeat,linear-gradient(var(--k),var(--k)) bottom left/var(--w) var(--l) no-repeat,
linear-gradient(var(--k),var(--k)) bottom right/var(--l) var(--w) no-repeat,linear-gradient(var(--k),var(--k)) bottom right/var(--w) var(--l) no-repeat}
.bb .qc.fresh{animation:qcin .65s cubic-bezier(.2,.7,.2,1) both}
@keyframes qcin{from{opacity:0;transform:translateY(30px)}to{opacity:1;transform:none}}
.bb .qc.done{display:grid;grid-template-columns:38px minmax(0,1fr) auto;gap:12px;align-items:center;width:100%;text-align:left;padding:9px 12px;border:1px solid var(--bd);background:transparent;color:var(--fg);font-family:inherit;cursor:pointer;transition:border-color .2s,background .2s}
.bb .qc.done:hover,.bb .qc.done:focus-visible{border-color:var(--ac);background:var(--tile)}
.bb .qc.done .no{height:30px;display:grid;place-items:center;border:1px solid var(--bd);font:500 12.5px/1 var(--mono);color:var(--mut)}
.bb .qc.done .no svg{width:16px;height:16px;stroke:currentColor;fill:none;stroke-width:2;stroke-linecap:round;stroke-linejoin:round}
/* Luis, 15 Dec 2026: the choice of the building on a phone: the scene and the question held still on the screen, the
   scene under the logo's bar to the bottom, the question at the very bottom; the fingers move the map, not the page */
@media (max-width:820px){
.bb.staged.pickfix:not(.globing) > .gs{position:fixed;left:0;right:0;top:var(--slbar,52px);bottom:0;height:auto;z-index:20;touch-action:none;overscroll-behavior:none}
.bb.staged.pickfix:not(.globing) > .col{position:fixed;left:0;right:0;bottom:0;padding:0 8px calc(6px + env(safe-area-inset-bottom,0px));z-index:21;overscroll-behavior:none}
.bb.staged.pickfix > .col .qall,.bb.staged.pickfix > .col .qch{display:none}
}
.bb .q > button.nothere,.bb.staged .qc.now .q > button.nothere{background:#c8372d!important;color:#fff!important;border-color:#c8372d!important}
.bb details.cred{margin-top:8px}.bb details.cred summary{list-style:none;width:24px;height:24px;border-radius:12px;border:1px solid var(--bd);display:grid;place-items:center;font:italic 600 13px/1 Georgia,serif;color:var(--mut);cursor:pointer}
.bb details.cred summary::-webkit-details-marker{display:none}
.bb .qc.done .tx span{display:block;font-size:12.5px;line-height:1.3;color:var(--mut)}
.bb .qc.done .tx b{display:block;margin-top:2px;font-size:15px;font-weight:600;line-height:1.3;overflow-wrap:anywhere}
.bb .qc.done .ed{font:600 10.5px/1 var(--mono);letter-spacing:.08em;text-transform:uppercase;color:var(--ac);opacity:.6}
.bb .qc.done:hover .ed,.bb .qc.done:focus-visible .ed{opacity:1}
.bb .qc.skipped .tx b{color:var(--mut);font-weight:500}
.bb .lead3{margin:0 0 6px;font-size:15px;line-height:1.45;color:var(--mut)}
.bb .fl{display:grid;gap:8px;margin:0 0 12px}
.bb .flr{display:grid;grid-template-columns:minmax(0,1fr) 56px 58px 56px;align-items:center;gap:6px;padding:6px 6px 6px 12px;border:1px solid var(--bd);background:var(--tile)}
.bb .flr span{font-size:15px;font-weight:600;line-height:1.25}
.bb .flr .flb{height:54px;border:1px solid var(--bd);border-radius:2px;background:transparent;color:var(--fg);font:500 30px/1 var(--mono);cursor:pointer;padding:0}
.bb .flr .flb:hover:not(:disabled),.bb .flr .flb:focus-visible{border-color:var(--ac);color:var(--ac)}
.bb .flr .flb:disabled{opacity:.22;cursor:default}
.bb .flr output{text-align:center;font:500 30px/1 var(--mono);color:var(--ac)}
/* the phone: the logo's bar stays at the top (--slbar, measured); under it the scene fills the screen, edge to edge,
   and the open question lies in the picture under the building (--slsee: the building's part of the screen), as glass;
   the answers follow under it, over the scene, when the page is scrolled */
@media (max-width:820px){
.bb.staged:not(.globing):not(.playing){--slsee:40vh;--slsee:40dvh;grid-template-columns:minmax(0,1fr);width:100vw;margin-left:calc(50% - 50vw);border:0;border-radius:0;scroll-margin-top:var(--slbar,52px)}
.bb.staged:not(.globing) > .gs{grid-column:1;grid-row:1;position:sticky;top:var(--slbar,52px);height:calc(100vh - var(--slbar,52px));height:calc(100dvh - var(--slbar,52px));min-height:0;max-height:none;z-index:1;border:0}
.bb.staged > .col{grid-column:1;grid-row:1;position:relative;z-index:2;padding:var(--slsee) 8px 34vh;pointer-events:none}
.bb.staged > .col .qs > *{pointer-events:auto}
.bb.staged .qs{gap:6px}
.bb.staged .qc.now{background:var(--glass);border-color:var(--glassbd);backdrop-filter:blur(16px) saturate(1.2);-webkit-backdrop-filter:blur(16px) saturate(1.2);box-shadow:0 18px 50px rgba(0,0,0,.35)}
.bb.staged .qc.now::after{inset:-3px}
.bb.staged .qc.done{background:var(--glass);border-color:var(--glassbd);backdrop-filter:blur(12px);-webkit-backdrop-filter:blur(12px);padding:8px 10px}
.bb.staged .qch{margin:10px 0 0;padding:6px 10px;width:max-content;max-width:100%;background:var(--glass);backdrop-filter:blur(12px);-webkit-backdrop-filter:blur(12px);color:var(--fg)}
.bb.staged .qch::after{display:none}
.bb.staged .qc.fresh{animation:qcup .8s cubic-bezier(.2,.7,.2,1) both}
@keyframes qcup{from{opacity:0;transform:translateY(42vh)}40%{opacity:1}to{opacity:1;transform:none}}
.bb .qc.now .q{padding:12px 12px 14px}.bb .qc.now h2{font-size:15.5px;letter-spacing:.02em}.bb .qc.now .head{gap:8px;padding-bottom:10px;margin-bottom:10px}
.bb .qc.now .say,.bb .qc.now .back{width:36px;min-width:36px;height:36px}
.bb .qc.now .grid{grid-template-columns:repeat(3,minmax(0,1fr));gap:6px}
.bb .qc.now .grid.n2,.bb .qc.now .grid.n4{grid-template-columns:repeat(2,minmax(0,1fr))}
.bb .qc.now .grid.n2 img.p3,.bb .qc.now .grid.n4 img.p3{aspect-ratio:16/9}
.bb .qc.now .pic{font-size:12.5px}.bb .qc.now .pic span{padding:6px 7px 7px;line-height:1.25}
.bb .qc.now .pic::before{left:5px;top:4px;font-size:9px;color:#fff;text-shadow:0 1px 2px rgba(0,0,0,.6)}
.bb .qc.now .go{min-height:48px;margin-top:10px}.bb .qc.now .plain{min-height:44px;margin-top:8px}
.bb .qc.now .lead3{font-size:14px}.bb .qc.now .small{font-size:12px}
.bb .one3d canvas.c-all{height:44vh}
}
/* the building's passport: six facts as tiles, the parts as lists that open; the camera glows under it */
.bb .pp{display:grid;gap:8px;margin:0 0 14px}
.bb .pp-facts{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:6px}
.bb .pp-f{border:1px solid var(--bd);padding:9px 10px 10px;min-height:78px;display:flex;flex-direction:column;gap:3px;background:var(--tile)}
.bb .pp-f span{font:600 9.5px/1.2 var(--mono);letter-spacing:.12em;text-transform:uppercase;color:var(--mut)}
.bb .pp-f b{font:500 21px/1.1 var(--mono);color:var(--fg);overflow-wrap:break-word;-webkit-hyphens:auto;hyphens:auto}
@media (max-width:820px){.bb .pp-f b{font-size:17px}}  /* long German or Spanish words break with a hyphen, not anywhere (15 Dec 2026) */
.bb .pp-f i{font-style:normal;font-size:12px;line-height:1.3;color:var(--mut)}
.bb .pp-f.bad{border-color:#ff3b5c}.bb .pp-f.bad b{color:#ff3b5c}
.bb .pp-sec{border:1px solid var(--bd);background:var(--tile)}
.bb .pp-sec summary{cursor:pointer;list-style:none;padding:11px 12px;font:600 11px/1 var(--mono);letter-spacing:.12em;text-transform:uppercase;color:var(--fg);display:flex;justify-content:space-between}
.bb .pp-sec summary::after{content:"+";color:var(--ac)}.bb .pp-sec[open] summary::after{content:"−"}
.bb .pp-sec summary::-webkit-details-marker{display:none}
.bb .pp-sec dl{margin:0;padding:0 12px 10px}
.bb .pp-r{display:grid;grid-template-columns:minmax(90px,38%) 1fr;gap:10px;padding:7px 0;border-top:1px solid var(--bd);font-size:14px;line-height:1.35}
.bb .pp-r dt{color:var(--mut)}.bb .pp-r dd{margin:0;color:var(--fg)}.bb .pp-r em{font-style:normal;color:var(--ac);font-size:12px}
.bb .shoot{width:100%;display:flex;flex-direction:column;align-items:center;gap:6px;padding:18px 12px 16px;border:1px solid var(--ac);background:linear-gradient(180deg,rgba(34,211,238,.12),rgba(34,211,238,.02));color:var(--fg);cursor:pointer;font-family:inherit;border-radius:2px}
.bb .shoot .lens{width:86px;height:86px;border-radius:50%;display:grid;place-items:center;background:#22d3ee;color:#04222a;box-shadow:0 0 0 0 rgba(34,211,238,.6),0 0 26px rgba(34,211,238,.75);animation:slglow 1.9s ease-out infinite}
.bb .shoot b{font-size:18px;font-weight:700;margin-top:6px}.bb .shoot i{font-style:normal;font-size:13px;color:var(--mut)}
@keyframes slglow{0%{box-shadow:0 0 0 0 rgba(34,211,238,.55),0 0 22px rgba(34,211,238,.7)}70%{box-shadow:0 0 0 22px rgba(34,211,238,0),0 0 34px rgba(34,211,238,.9)}100%{box-shadow:0 0 0 0 rgba(34,211,238,0),0 0 22px rgba(34,211,238,.7)}}
.bb .opt{display:flex;gap:10px;align-items:flex-start;margin:10px 2px 0;font-size:14px;line-height:1.35;color:var(--fg)}
.bb .opt input{width:20px;height:20px;margin:0;flex:none;accent-color:#22d3ee}
.bb .shot-st{display:grid;justify-items:center;gap:8px;padding:18px 12px;border:1px solid var(--ac);text-align:center}
.bb .shot-st b{font-size:16px}.bb .shot-st i{font-style:normal;font-size:13px;color:var(--mut)}
.bb .spin{width:34px;height:34px;border-radius:50%;border:3px solid rgba(34,211,238,.25);border-top-color:#22d3ee;animation:slspin 1s linear infinite}
.bb .spin.ok{animation:none;border-color:#22d3ee;background:#22d3ee}
/* Luis, 15 Dec 2026: sent: a green disc, its tick drawn, a soft ring; then a thin bar while the photos are read */
.bb .shot-st.ok{border-color:#22c55e;background:linear-gradient(180deg,rgba(34,197,94,.14),rgba(34,197,94,.04));gap:10px;padding:24px 14px 20px}
.bb .okmark{width:68px;height:68px;border-radius:50%;background:#22c55e;display:grid;place-items:center;box-shadow:0 10px 30px rgba(34,197,94,.35)}
.bb .okmark svg{width:44px;height:44px;fill:none;stroke:#fff;stroke-width:5;stroke-linecap:round;stroke-linejoin:round}
.bb .shot-st.ok b{font-size:19px;letter-spacing:-.01em}
.bb .shot-st.draw .okmark{animation:okpop .55s cubic-bezier(.2,1.5,.4,1) both,okring 1.4s ease-out .35s}
.bb .shot-st.draw .okmark path{stroke-dasharray:36;stroke-dashoffset:36;animation:okdraw .45s cubic-bezier(.6,0,.3,1) .3s forwards}
.bb .shot-st.draw b{animation:okup .5s ease .35s both}
@keyframes okpop{from{transform:scale(.3);opacity:0}to{transform:none;opacity:1}}
@keyframes okdraw{to{stroke-dashoffset:0}}
@keyframes okring{from{box-shadow:0 0 0 0 rgba(34,197,94,.55),0 10px 30px rgba(34,197,94,.35)}to{box-shadow:0 0 0 22px rgba(34,197,94,0),0 10px 30px rgba(34,197,94,.35)}}
@keyframes okup{from{opacity:0;transform:translateY(6px)}to{opacity:1;transform:none}}
.bb .okbar{display:block;width:min(220px,70%);height:3px;border-radius:2px;background:rgba(34,197,94,.2);overflow:hidden}
.bb .okbar i{display:block;width:40%;height:100%;background:#22c55e;border-radius:2px;animation:okrun 1.3s ease-in-out infinite}
@keyframes okrun{from{transform:translateX(-100%)}to{transform:translateX(250%)}}
@media (prefers-reduced-motion:reduce){.bb .shot-st.draw .okmark,.bb .shot-st.draw b,.bb .okbar i{animation:none}.bb .shot-st.draw .okmark path{animation:none;stroke-dashoffset:0}}
@keyframes slspin{to{transform:rotate(360deg)}}
@media (max-width:380px){.bb .pp-facts{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media (prefers-reduced-motion:reduce){.bb .qc.fresh{animation:none}.bb.staged > .gs{transition:none}.bb .shoot .lens,.bb .spin{animation:none}}
/* UX round (14 Dec 2026): how far and how long; inside or outside on the plan; one more crack; outdoors in the sun:
   darker hints, larger text and taps of at least 48 px */
.bb .head{flex-wrap:wrap}  /* the line under the title wraps, the title keeps its width (15 Dec 2026) */
.bb .eta{flex-basis:100%;order:3;margin:2px 0 0;font-family:var(--mono);font-size:12px;letter-spacing:.06em;color:var(--mut)}
.bb .qbar{flex-basis:100%;order:4;height:4px;margin:6px 0 0;border-radius:2px;background:rgba(127,140,150,.25);overflow:hidden}
.bb .qbar i{display:block;height:100%;width:0;background:#22d3ee;border-radius:2px;transition:width .6s cubic-bezier(.2,.7,.2,1)}
.bb .seg{display:grid;grid-template-columns:repeat(3,1fr);gap:6px;margin:0 0 10px}
.bb .segb{min-height:48px;border:1.5px solid var(--bd);border-radius:2px;background:var(--tile);color:var(--fg);font-family:inherit;font-size:15px;font-weight:600;cursor:pointer}
.bb .segb.on{border-color:#0a6cff;background:#0a6cff;color:#fff}
.bb .go[data-n]::before{content:attr(data-n);display:inline-grid;place-items:center;min-width:22px;height:22px;margin-right:10px;padding:0 6px;border-radius:11px;background:#22d3ee;color:#06121a;font-size:13px;font-weight:700;vertical-align:1px}  /* how many are ticked (Luis, 14 Dec 2026) */
.bb .go.another{background:#0a6cff;color:#fff;margin-top:12px}
.bb.lite{--mut:#3d4650}
.bb .small,.bb .qc.now .small{font-size:14px}
.bb .qc.now .plain{min-height:48px}
/* Luis, 15 Dec 2026: on the phone the open question is see-through: only the question's bar and the answers are solid
   (white in the light look), the building shows between them */
.bb.staged{--solid:#0b0d11}.bb.staged.lite{--solid:#fff}
@media (max-width:820px){
.bb.staged .qc.now{background:none;border-color:transparent;backdrop-filter:none;-webkit-backdrop-filter:none;box-shadow:none}
.bb.staged .qc.now::after{display:none}
.bb.staged .qc.now .q{padding:0}
.bb.staged .qc.now .q > :not(.grid):not(.msg):not(.go):not(.pp):not(.cred){background:var(--solid);border-radius:12px;box-shadow:0 8px 24px rgba(0,0,0,.22)}
.bb.staged .qc.now .head{padding:12px;margin-bottom:8px;border:0}
.bb.staged .qc.now .q > p{padding:8px 10px;margin:8px 0 0}
.bb.staged .qc.now .grid{gap:8px}
.bb.staged .qc.now .pic{background:var(--solid);border-radius:10px;overflow:hidden;box-shadow:0 6px 18px rgba(0,0,0,.25)}
.bb.staged .qc.now .msg:not(:empty){background:var(--solid);border-radius:10px;padding:8px 10px}
/* the building's card at the end: see-through between its boxes too; Start again close under them; the photo on its own */
.bb.staged .qc.now .q > .pp{background:none;box-shadow:none;border-radius:0;margin:0}
.bb.staged .qc.now .pp-facts{background:none}  /* the gaps between the boxes show the building (15 Dec 2026) */
.bb.staged .qc.now .pp-f,.bb.staged .qc.now .pp-sec{background:var(--solid);border-radius:10px;box-shadow:0 6px 18px rgba(0,0,0,.22)}
.bb.staged .qc.now .q > .plain[data-k="again"]{margin-top:8px}
.bb.staged .qc.now .q > .shoot{margin-top:28px}
.bb.staged.at-end > .col{padding-bottom:12px}
.bb.staged .qc.now .q > .cred{width:max-content;max-width:100%;margin:6px 0 0}  /* the photos' credits: a small round (i), not a bar */
.bb.staged .qc.now .q > .cred > summary{background:var(--solid);border-radius:50%;box-shadow:0 4px 12px rgba(0,0,0,.18)}
.bb.staged .qc.now .q > .cred[open]{background:var(--solid);border-radius:12px;padding:6px 10px}
/* the end card, as seen on a phone (15 Dec 2026): Start again stays before the photos (Luis, 12 Dec) but as a quiet
   link, not a button as large as the photo's; the options tap at full height; the consent small and quiet */
.bb.staged .qc.now .q > .plain[data-k="again"]{width:auto;min-height:40px;margin:8px 0 0 auto;display:block;padding:0 14px;border:0;font-size:14px;font-weight:500;color:var(--mut);box-shadow:none}
.bb.staged .qc.now .q > .plain[data-k="again"]::before{content:"↺ "}
.bb.staged .qc.now .q > .opt{min-height:48px;align-items:center;padding:6px 14px;margin:8px 0 0;font-size:15px;border-radius:12px}
.bb.staged .qc.now .q > .opt input{width:24px;height:24px}
.bb.staged .qc.now .q > p.small{font-size:12.5px !important;line-height:1.4;color:var(--mut);padding:8px 12px}
}
.bb .qall{margin-top:10px}
.bb .qall > summary{list-style:none;display:flex;align-items:center;gap:12px;padding:13px 16px;border-radius:12px;background:var(--solid,var(--tile));border:1px solid var(--bd);cursor:pointer;box-shadow:0 8px 24px rgba(0,0,0,.16)}
.bb .qall > summary::-webkit-details-marker{display:none}
.bb .qall > summary::after{content:"";margin-left:auto;flex:none;width:9px;height:9px;border-right:2px solid var(--ac);border-bottom:2px solid var(--ac);transform:rotate(45deg) translateY(-3px);transition:transform .2s}
.bb .qall[open] > summary::after{transform:rotate(225deg)}
.bb .qa-i{flex:none;width:36px;height:36px;border-radius:10px;display:grid;place-items:center;background:rgba(34,211,238,.14);color:var(--ac)}
.bb .qa-i svg{width:20px;height:20px;fill:none;stroke:currentColor;stroke-width:2;stroke-linecap:round}
.bb .qa-t{display:flex;flex-direction:column;gap:2px;text-align:left}
.bb .qa-t b{font-size:16px;font-weight:600;color:var(--fg)}
.bb .qa-t em{font-style:normal;font-size:13px;color:var(--mut)}
.bb .qall-in{display:grid;gap:6px;margin-top:6px}
`;
const I = {
  here: pic0(rc(0, 0, 160, 120, '#e6f0ff', 'stroke="none"') + `<path d="M80 12c-20 0-34 15-34 33 0 25 34 63 34 63s34-38 34-63c0-18-14-33-34-33z" fill="${C.red}"/><circle cx="80" cy="46" r="13" fill="#fff"/>`),
  type: pic0(rc(0, 0, 160, 120, '#e6f0ff', 'stroke="none"') + rc(14, 34, 132, 52, '#fff', 'rx="9"') + [30, 48, 66, 84, 102, 120].map((x) => rc(x, 44, 10, 10, K.d) + rc(x, 58, 10, 10, K.d)).join('') + rc(48, 72, 64, 8, K.d)),
};
const FORMS = {
  block: [[[-6, -5], [6, -5], [6, 5], [-6, 5]]],
  long: [[[-12, -4], [12, -4], [12, 4], [-12, 4]]],
  ell: [[[-8, -7], [8, -7], [8, 0], [0, 0], [0, 7], [-8, 7]]],
  tee: [[[-9, -7], [9, -7], [9, -1], [3, -1], [3, 8], [-3, 8], [-3, -1], [-9, -1]]],
  you: [[[-9, -7], [9, -7], [9, 7], [4, 7], [4, -1], [-4, -1], [-4, 7], [-9, 7]]],
  court: [[[-9, -8], [9, -8], [9, 8], [-9, 8]], [[-4, -3.5], [4, -3.5], [4, 3.5], [-4, 3.5]]],
};  // at most six answers to a question
const FORM_WORDS = {block: 'Block', long: 'Long', ell: 'L', tee: 'T', you: 'U', court: 'With a yard inside'};
p3forms(FORMS);  // the shapes as blocks in 3D (builder_pics.js)
// the answers' sets and their scenes in 3D (builder_pics.js P3_SCENES)
const P3_OF = new Map([[ALARMS, 'alarm'], [PAST, 'past'], [AGES, 'age'], [BUILDERS, 'built'], [UPPERS, 'upper'], [OTHERS, 'others'], [SIDES, 'side']]);
const ON_SIDE = Object.keys(NEAR_TONE);
// the order of the questions; a second entry says when one is asked
// D239: from the large picture to the small one, outside to inside: the place, the ground, the building as seen from the
// street, what carries it, the signs on it, then the floor, the room and the crack. The camera follows (builder_stage.js SHOTS)
// D255: the homes in four pictures; the third value is the number the rules read (upper end: "more than 20" stays exact)
const FLATS = (() => {
  const L = rc(0, 0, 160, 120, K.sky, 'stroke="none"') + ln('M0 104H160', C.ink, 1.2), dr = (x) => rc(x, 90, 8, 14, '#8a7a6a', 'stroke-width="1.2"');
  const blk = (x, y, w, h, cols, rows, f = K.t) => rc(x, y, w, h, f, 'stroke-width="1.6"') + Array.from({length: rows}, (_, r) => win(x + 6, y + 6 + r * 13, 7, 7, cols, (w - 12) / cols)).join('');
  return {
    one: ['One home', L + `<path d="M52 62L80 40L108 62" fill="${K.d}" stroke-width="1.6"/>` + rc(58, 62, 44, 42, K.t, 'stroke-width="1.6"') + dr(76) + win(64, 70, 9, 9, 1, 0) + win(87, 70, 9, 9, 1, 0), 1, '1'],
    few: ['2 to 5 homes', L + blk(48, 52, 64, 52, 4, 2) + dr(76), 5, '2–5'],
    some: ['6 to 20', L + blk(42, 22, 76, 82, 5, 4) + dr(76), 20, '6–20'],
    many: ['More than 20 homes', L + blk(18, 10, 56, 94, 4, 6) + blk(86, 26, 58, 78, 4, 4) + dr(42) + dr(110), 21, '20+'],
  };
})();
P3_OF.set(FLATS, 'flats');  // their scenes in 3D (builder_pics.js); the line drawings stay without WebGL
const FLOW = [['City', [['where'], ['pick']]],
  // D240: 'ground' (the land, question 2) is no longer asked: the elevation model and OpenStreetMap answer it (mcp_osm/terrain.py)
  // D180: 'kind' (which one looks most like it) and 'deep' (the side in steps) are no longer asked; D182: nor 'use'; D183: nor 'blocks'; D184: nor 'front'; D185: nor 'uses', nor 'tall'; D186: nor soil, base, roof, stairs, core, start, made; D187: nor nexts; D188: 'added' and 'has' merged into 'past', soil into 'ground'; D189: nor near, nearside, stairsn, part, since, posts; 'others' first. All deleted, not hidden
  // D213: 'room' and 'nearby' are no longer asked; 'side' (inside or outside) instead. What nearby asked (the element, an opening, a joint, sticking, damp, sagging) is asked after the photo (D169)
  // D216: the red flags first (one question, any one is Category 3)
  ['Building', [['age'], ['built'], ['floors'], ['flats'], ['past']]],
  ['Structure', [['frame'], ['alarm'], ['others']]],  // D284 (Enrique): how the rest is doing, early  // D239: the red flags after what carries it (was first, D216); any one is still Category 3  // 'state' deleted: the red flags ask what it asked  // D219: 'short' and 'shaking' deleted; the earthquake comes from the place and the date (D215)
  // Luis, 15 Dec 2026: how it goes up only for a crack on the ground or the first floor, after the floor is known
  ['Floor', [['level'], ['upper', (S) => S.floors > 1 && (S.level === 0 || S.level === 1)], ['side', (S) => typeof S.level !== 'number'], ['spot', (S) => typeof S.level === 'number']]],  // UX round (14 Dec 2026): with the floor known, inside or outside is asked on the plan itself
  ['Photo', [['end']]]];
const STEPS = FLOW.flatMap(([, st]) => st);
const chapterOf = (step) => FLOW.findIndex(([, st]) => st.some(([k]) => k === step));
// D161: the short path asks only these; "Tell us more" (S.full) asks everything
// D172: the photo from above answers which building and its street; the map gives the floors when it has them
const SHORT = new Set(['where', 'pick', 'alarm', 'floors', 'flats', 'frame', 'stairsn', 'past', 'state', 'level', 'end']);  // D174: what it is made of, off it
const asked = (S, k) => !(k === 'floors' && S.mapFloors) && (S.full || SHORT.has(k));  // D186: the map's floors are not asked again
const UNNUMBERED = new Set(['pick']);  // D172: the photo from above is part of question 1
// D170: the question's number on the path the resident is on, as the numbered boxes of sui.io
function after(S, step) { for (let i = STEPS.findIndex(([k]) => k === step) + 1; i < STEPS.length; i++) if ((!STEPS[i][1] || STEPS[i][1](S)) && asked(S, STEPS[i][0])) return STEPS[i][0]; return 'end'; }
const PLACED = () => ({street: null, near: [], nearSaid: false, nearAt: {}, touch: [], touchSaid: false, nexts: null, stairs: null, level: null, posts: [], postsSaid: false, spot: null});
const fresh = () => ({step: 'where', trail: [], fromMap: null, outline: null, hole: null, around: [], lat: null, lon: null, from: null, mapFloors: null, mapYear: null, formFrom: null, ground: null, soil: null,
  use: null, blocks: null, age: null, floors: 1, floorsSaid: false, under: 0, floorUse: {}, tall: [], tallSaid: false, added: [], addedSaid: null, base: null, upper: null, roof: null, frame: null,
  has: [], hasSaid: false, past: [], pastSaid: false, alarm: [], alarmSaid: false, state: [], stateSaid: false, room: null,
  kind: null, built: null, front: null, deep: null, people: null, core: null, made: null, dunno: [], others: [], othersSaid: false, full: true,
  flats: null, flatsBand: null, stairsn: null, hh: null, floorsFrom: null, part: null, start: null, nearby: [], nearbySaid: false, side: null, since: [], sinceSaid: false, ...PLACED()});  // D169  // D158, D161

function centre(poly) {
  let a = 0, x = 0, y = 0;
  poly.forEach((p, i) => { const q = poly[(i + 1) % poly.length], k = p[0] * q[1] - q[0] * p[1]; a += k; x += (p[0] + q[0]) * k; y += (p[1] + q[1]) * k; });
  if (Math.abs(a) < 1e-6) { poly.forEach((p) => { x += p[0]; y += p[1]; }); return [x / poly.length, y / poly.length]; }
  return [x / (3 * a), y / (3 * a)];
}
const radius = (poly) => Math.max(...poly.map((p) => Math.hypot(p[0], p[1])), 1);
// D156: the stairs' size, as the resident drew it: w across, l along, in the plan's units; a small square until resized
const STAIR = {def: .3, min: .12, max: 1.6};  // full width or length, times the building's radius
const stairHalf = (S) => { const r = radius(S.outline), s = S.stairs || {}, d = STAIR.def * r / 2, ok = (v) => typeof v === 'number' && isFinite(v) && v > 0;
  return [ok(s.w) ? s.w / 2 : d, ok(s.l) ? s.l / 2 : d]; };
const stairBox = (S) => { const [a, b] = stairHalf(S), x = S.stairs.x, y = S.stairs.y; return [[x - a, y - b], [x + a, y - b], [x + a, y + b], [x - a, y + b]]; };
// D159: the stairs are one shaft; a floor holds them when their middle is inside it, or when they were placed outside
const stairsOn = (S, i) => !within(S.stairs.x, S.stairs.y, S.outline) || within(S.stairs.x, S.stairs.y, floorPoly(S, i, S.outline));
function within(x, y, poly) {
  let r = false;
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    const [a, b] = poly[i], [c, d] = poly[j];
    if ((b > y) !== (d > y) && x < (c - a) * (y - b) / (d - b) + a) r = !r;
  }
  return r;
}
function nearEdge(x, y, poly, skip = []) {  // skip: sides not to land on (D214: the sides that touch)
  let best = null;
  poly.forEach((p, i) => {
    if (skip.includes(i) && skip.length < poly.length) return;
    const q = poly[(i + 1) % poly.length], dx = q[0] - p[0], dy = q[1] - p[1], L = dx * dx + dy * dy || 1e-9;
    const t = Math.max(0, Math.min(1, ((x - p[0]) * dx + (y - p[1]) * dy) / L)), X = p[0] + t * dx, Y = p[1] + t * dy, d = Math.hypot(x - X, y - Y);
    if (!best || d < best.d) best = {d, x: X, y: Y, i, t};
  });
  return best;
}
// fewer corners, so that one tap takes a whole side: drop a corner that lies nearly on the line of its neighbours
function simple(poly) {
  let p = poly.slice(); const tol = Math.max(.5, radius(poly) * .07);
  for (;;) {
    if (p.length <= 4) return p;
    let best = -1, d = tol;
    p.forEach((c, i) => {
      const a = p[(i + p.length - 1) % p.length], b = p[(i + 1) % p.length], dx = b[0] - a[0], dy = b[1] - a[1], L = dx * dx + dy * dy || 1e-9;
      const s = Math.max(0, Math.min(1, ((c[0] - a[0]) * dx + (c[1] - a[1]) * dy) / L)), e = Math.hypot(c[0] - a[0] - s * dx, c[1] - a[1] - s * dy);
      if (e < d) { d = e; best = i; }
    });
    if (best < 0) return p;
    p.splice(best, 1);
  }
}
// the angle that turns the plan so that the street side is at the bottom of the picture (north up until it is known)
// D175: the direction of the outline's longest side, in radians: the grid under the building follows it
function axisOf(poly) {
  let best = 0, ang = 0;
  (poly || []).forEach((p, i) => { const q = poly[(i + 1) % poly.length], L = Math.hypot(q[0] - p[0], q[1] - p[1]); if (L > best) { best = L; ang = Math.atan2(q[1] - p[1], q[0] - p[0]); } });
  return ang;
}
function turn(S) {
  if (S.street === null || !S.outline) return 0;
  const p = S.outline[S.street], q = S.outline[(S.street + 1) % S.outline.length];
  const dx = q[0] - p[0], dy = q[1] - p[1], m = [(p[0] + q[0]) / 2, (p[1] + q[1]) / 2], L = Math.hypot(dx, dy) || 1;
  let n = [dy / L, -dx / L];
  if (within(m[0] + n[0] * 0.3, m[1] + n[1] * 0.3, S.outline)) n = [-n[0], -n[1]];
  return -Math.PI / 2 - Math.atan2(n[1], n[0]);
}
const rot = (p, a) => [p[0] * Math.cos(a) - p[1] * Math.sin(a), p[0] * Math.sin(a) + p[1] * Math.cos(a)];

const FONT = '-apple-system, "Segoe UI", "Noto Sans", Helvetica, Arial, sans-serif';
// the canvas in the colours of the page
const pen = (g) => (isDark() ? new Proxy(g, {get: (o, k) => (typeof o[k] === 'function' ? o[k].bind(o) : o[k]), set: (o, k, v) => { o[k] = k === 'fillStyle' || k === 'strokeStyle' ? tint(v) : v; return true; }}) : g);
function ctxOf(cv) {
  const r = window.devicePixelRatio || 1, w = cv.clientWidth || 100, h = cv.clientHeight || 100;
  if (cv.width !== Math.round(w * r) || cv.height !== Math.round(h * r)) { cv.width = Math.round(w * r); cv.height = Math.round(h * r); }
  const g = cv.getContext('2d'); g.setTransform(r, 0, 0, r, 0, 0); g.clearRect(0, 0, w, h); return [pen(g), w, h];
}
const path = (g, pts) => { g.beginPath(); pts.forEach((p, i) => (i ? g.lineTo(p[0], p[1]) : g.moveTo(p[0], p[1]))); g.closePath(); };

// how big a floor is, next to the outline of the ground floor, and how far it is moved (the upper form: a sign, not a size)
function sizeOf(S, i) {
  const n = S.floors || 1;
  if (i < 0 || !S.upper || S.upper === 'same' || S.upper === 'unknown') return [1, 0];
  if (S.upper === 'less') return [n > 1 && i >= Math.ceil(n / 2) ? .72 : 1, 0];
  if (S.upper === 'out') return [1, i >= 1 ? .14 : 0];
  if (S.upper === 'tower') return [i >= Math.min(2, n - 1) && i > 0 ? .5 : 1, 0];
  if (S.upper === 'steps') return [1 - .5 * i / Math.max(n - 1, 1), -.3 * i / Math.max(n - 1, 1)];
  return [1, 0];
}
// the direction of the street (unit), or south on the drawing while it is not known
function streetDir(S) { return rot([0, -1], -turn(S)); }
function floorPoly(S, i, poly) {
  const [s, m] = sizeOf(S, i), R = radius(S.outline), d = streetDir(S);
  return poly.map((p) => [p[0] * s + d[0] * m * R, p[1] * s + d[1] * m * R]);
}

// the height of a floor's bottom on the drawing; a floor told higher than the others is drawn higher
function zOf(S, i) { const f = (j) => FLOOR_M * (S.tall.includes(j) ? 1.6 : 1); let z = 0; for (let j = 0; j < i; j++) z += f(j); for (let j = -1; j >= i; j--) z -= f(j); return z; }
// the way out of a side
function outOf(poly, j) {
  const p = poly[j], q = poly[(j + 1) % poly.length], L = Math.hypot(q[0] - p[0], q[1] - p[1]) || 1, m = [(p[0] + q[0]) / 2, (p[1] + q[1]) / 2];
  let n = [(q[1] - p[1]) / L, -(q[0] - p[0]) / L]; if (within(m[0] + n[0] * .3, m[1] + n[1] * .3, poly)) n = [-n[0], -n[1]];
  return {m, n};
}
const hex = (c) => [1, 3, 5].map((i) => parseInt(c.slice(i, i + 2), 16)).join(',');

function draw3d(cv, S, view) {
  const [g, w, h] = ctxOf(cv);
  if (!S.outline) {
    g.strokeStyle = '#9aa4ad'; g.lineWidth = 2; g.setLineDash([6, 6]); const x = w / 2, y = h / 2 + 18;
    path(g, [[x - 46, y + 10], [x - 46, y - 44], [x, y - 66], [x + 46, y - 44], [x + 46, y + 10], [x, y + 32]]); g.stroke();
    g.beginPath(); g.moveTo(x - 46, y - 44); g.lineTo(x, y - 22); g.lineTo(x + 46, y - 44); g.moveTo(x, y - 22); g.lineTo(x, y + 32); g.stroke(); g.setLineDash([]);
    return [];
  }
  const n = S.floors, u = S.under, ZT = zOf(S, n), H = (S.nexts === 'taller' ? ZT * 1.4 : ZT) + 2.5, B = zOf(S, -u), R = radius(S.outline) * 1.14, a0 = turn(S) + view.yaw, sp = Math.sin(view.pitch), cp = Math.cos(view.pitch);
  const tall = (H - B) * cp + 2 * R * sp, k = Math.min((w - 26) / (2 * R), (h - 46) / Math.max(tall, 1)), mid = (H + B) / 2, d = streetDir(S);
  const P = (x, y, z) => { const [X, Y] = rot([x, y], a0); return [w / 2 + X * k, h / 2 + 8 - (Y * sp + (z - mid) * cp) * k, Y]; };
  const line = (p, q, c, lw) => { g.strokeStyle = c; g.lineWidth = lw; g.beginPath(); g.moveTo(p[0], p[1]); g.lineTo(q[0], q[1]); g.stroke(); };
  const hits = [];
  const label = (t, p) => { g.font = '700 13px ' + FONT; g.textAlign = 'center'; g.lineWidth = 3; g.strokeStyle = '#fffffe'; const x = Math.max(24, Math.min(w - 24, p[0])); g.strokeText(t, x, p[1] + 4); g.fillStyle = '#23282d'; g.fillText(t, x, p[1] + 4); };
  const ground = () => {
    const r = R * 1.5, sl = S.ground === 'slope' || S.ground === 'cut' ? .14 : 0, zg = (x, y) => -sl * (x * d[0] + y * d[1]);
    // D175: the ground and its grid follow the building's longest wall, not north, and reach under the neighbours;
    // 5 m a cell when the outline is the map's (in metres), else a third of the building
    const ax = axisOf(S.outline), U = [Math.cos(ax), Math.sin(ax)], V = [-U[1], U[0]], at = (s, t) => [U[0] * s + V[0] * t, U[1] * s + V[1] * t];
    const G = r * 1.9, cell = S.formFrom === 'map' ? Math.max(5, G / 12) : R / 3, m = Math.min(24, Math.ceil(G / cell));
    const c = [[-r, -r], [r, -r], [r, r], [-r, r]].map(([s0, t0]) => { const q = at(s0, t0); return P(q[0], q[1], zg(q[0], q[1])); });
    path(g, c); g.fillStyle = S.base === 'stilts' ? 'rgba(74,140,190,.16)' : 'rgba(130,150,165,.05)'; g.fill();
    g.save(); g.setLineDash([2, 4]); g.lineWidth = .8; g.strokeStyle = 'rgba(130,150,165,.45)'; g.beginPath();
    for (let i = -m; i <= m; i++) {
      const t = i * cell;
      [[at(t, -m * cell), at(t, m * cell)], [at(-m * cell, t), at(m * cell, t)]].forEach(([a, b]) => { const p = P(a[0], a[1], zg(a[0], a[1])), q = P(b[0], b[1], zg(b[0], b[1])); g.moveTo(p[0], p[1]); g.lineTo(q[0], q[1]); });
    }
    g.stroke(); g.restore();
    const back = (s0, s1, tone) => { const q = [-d[1], d[0]], f = (s, t) => P(-d[0] * R * s + q[0] * R * t, -d[1] * R * s + q[1] * R * t, 0); path(g, [f(s0, -1.4), f(s1, -1.4), f(s1, 1.4), f(s0, 1.4)]); g.fillStyle = tone; g.fill(); };
    if (S.near.includes('river')) back(1.2, 1.5, 'rgba(91,147,184,.8)');
    if (S.street !== null) {  // the street: a grey band in front
      const q = [-d[1], d[0]], f = (s, t) => { const x = d[0] * R * s + q[0] * R * t, y = d[1] * R * s + q[1] * R * t; return P(x, y, zg(x, y)); };
      path(g, [f(1.12, -1.4), f(1.5, -1.4), f(1.5, 1.4), f(1.12, 1.4)]); g.fillStyle = 'rgba(89,99,107,.75)'; g.fill();
      const t = f(1.31, 0); label('street', t);
    }
    const stack = {};
    S.near.forEach((key) => {  // what is around, on the side where it was shown
      const j = S.nearAt[key]; if (typeof j !== 'number' || !S.outline[j]) return;
      const o = outOf(S.outline, j).n, q = [-o[1], o[0]], s0 = (j === S.street ? 1.56 : 1.16) + .4 * (stack[j] || 0); stack[j] = (stack[j] || 0) + 1;
      const f = (s, t) => P(o[0] * R * s + q[0] * R * t, o[1] * R * s + q[1] * R * t, 0);
      path(g, [f(s0, -1), f(s0 + .34, -1), f(s0 + .34, 1), f(s0, 1)]); g.fillStyle = `rgba(${NEAR_TONE[key]},.75)`; g.fill(); label(NEAR_SHORT[key], f(s0 + .17, 0));
    });
    (S.around || []).filter((o) => o.some((p) => Math.hypot(p[0], p[1]) < r * 1.2)).forEach((o) => { path(g, o.map((p) => P(p[0], p[1], 0))); g.fillStyle = 'rgba(255,255,255,.35)'; g.fill(); g.strokeStyle = 'rgba(35,40,45,.18)'; g.lineWidth = 1; g.stroke(); });
  };
  const solid = (poly, z0, z1, tone, aF, aS, opt = {}) => {
    const b = poly.map((p) => P(p[0], p[1], z0)), t = poly.map((p) => P(p[0], p[1], z1));
    const faces = poly.map((_, j) => { const q = (j + 1) % poly.length; return {pts: [b[j], b[q], t[q], t[j]], d: b[j][2] + b[q][2], j}; }).sort((x, y) => y.d - x.d);
    path(g, b); g.fillStyle = `rgba(${tone},${aF})`; g.fill();
    faces.forEach((f) => {
      path(g, f.pts); if (!opt.open) { g.fillStyle = `rgba(${opt.face && opt.face(f.j) || tone},${opt.face && opt.face(f.j) ? .5 : aF})`; g.fill(); }
      g.setLineDash(opt.dash || []); g.strokeStyle = `rgba(${opt.edge || '35,40,45'},${aS})`; g.lineWidth = opt.lw || 1.2; if (!opt.open) g.stroke();
      if (opt.windows && !opt.open) {
        const [p0, p1, p2, p3] = f.pts, L = Math.hypot(poly[f.j][0] - poly[(f.j + 1) % poly.length][0], poly[f.j][1] - poly[(f.j + 1) % poly.length][1]), m = Math.min(5, Math.round(L / (R * .42)));
        const at = (s, v) => [p0[0] + (p1[0] - p0[0]) * s + ((p3[0] - p0[0]) * (1 - s) + (p2[0] - p1[0]) * s) * v, p0[1] + (p1[1] - p0[1]) * s + ((p3[1] - p0[1]) * (1 - s) + (p2[1] - p1[1]) * s) * v];
        g.setLineDash([]); g.strokeStyle = 'rgba(130,150,165,.6)'; g.lineWidth = .8;  // D170: windows as outlines
        for (let i = 0; i < m; i++) { const a = (i + .28) / m, c = (i + .72) / m; path(g, [at(a, .3), at(c, .3), at(c, .75), at(a, .75)]); g.stroke(); }
      }
    });
    g.setLineDash([]);
    if (opt.open) { path(g, t); g.strokeStyle = `rgba(35,40,45,${aS})`; g.lineWidth = 2.4; g.stroke(); poly.forEach((_, j) => line(b[j], t[j], 'rgba(35,40,45,.9)', 4)); }
    return faces.map((f) => f.pts).concat([t]);
  };
  // the stairs on one floor: up one half, a landing, back along the other half; one shaft in the same place on every floor
  // that holds it, drawn before the floor's walls so they show through them, not in front (D159). A box around them when
  // the resident said so (D158).
  const stairsIn = (i, z0, z1) => {
    const [a, b] = stairHalf(S), x = S.stairs.x, y = S.stairs.y, F = (pts) => pts, zm = (z0 + z1) / 2, L = y + b * .5;
    if (S.core === 'box' || S.core === 'brick') solid(F(stairBox(S)), z0, z1, S.core === 'box' ? '89,99,107' : '201,143,107', .2, .5);
    const ink = 'rgba(10,108,255,.9)', run = (x0, x1, ya, yb, za, zb) => {
      path(g, F([[x0, ya], [x1, ya], [x1, yb], [x0, yb]]).map((q, j) => P(q[0], q[1], j < 2 ? za : zb))); g.fillStyle = 'rgba(10,108,255,.26)'; g.fill(); g.strokeStyle = ink; g.lineWidth = 1.4; g.stroke();
      for (let k = 1; k < 7; k++) { const t = k / 7, yy = ya + (yb - ya) * t, zz = za + (zb - za) * t, e = F([[x0, yy], [x1, yy]]); line(P(e[0][0], e[0][1], zz), P(e[1][0], e[1][1], zz), ink, 1); }
    };
    run(x - a, x, y - b, L, z0, zm);
    path(g, F([[x - a, L], [x + a, L], [x + a, y + b], [x - a, y + b]]).map((q) => P(q[0], q[1], zm))); g.fillStyle = 'rgba(10,108,255,.34)'; g.fill(); g.strokeStyle = ink; g.lineWidth = 1.4; g.stroke();
    run(x, x + a, L, y - b, zm, z1);
  };
  const order = []; for (let i = -u; i < n; i++) order.push(i);
  if (u === 0) ground();
  order.forEach((i) => {
    const me = S.level === i, add = S.added.includes(i), z0 = zOf(S, i), z1 = zOf(S, i + 1), open = i === 0 && ['open', 'cars', 'stilts'].includes(S.base);
    if (S.stairs && stairsOn(S, i)) stairsIn(i, z0, z1);
    const poly = floorPoly(S, i, S.outline), tone = me ? '34,211,238' : add ? '240,138,0' : FUSES[S.floorUse[i]] ? hex(FUSES[S.floorUse[i]][1]) : i < 0 ? '142,107,67' : '130,150,165';
    const polys = solid(poly, z0, z1, tone, me ? .32 : FUSES[S.floorUse[i]] ? .34 : i < 0 ? .26 : .17, me ? 1 : .62, {open, dash: add ? [5, 4] : i < 0 ? [3, 3] : [], lw: me ? 1.6 : 1, edge: me ? '34,211,238' : undefined, windows: i >= 0 && !(i === 0 && S.base === 'shop'),
      face: i === 0 && S.base === 'shop' ? (j) => (S.street === null || j === S.street ? '10,108,255' : null) : null});
    if (S.hole) solid(floorPoly(S, i, S.hole), z0, z1, '255,255,255', .35, .45);
    hits.push({i, polys});
    if (i >= 0) (S.touch || []).forEach((j) => {  // the side that touches another building
      const p = poly[j], q = poly[(j + 1) % poly.length]; if (!p || !q) return;
      path(g, [P(p[0], p[1], z0), P(q[0], q[1], z0), P(q[0], q[1], z1), P(p[0], p[1], z1)]); g.fillStyle = 'rgba(142,107,67,.6)'; g.fill();
    });
    if (S.has.includes('balconies') && i >= 1) {
      const e = S.street ?? 0, p = poly[e], q = poly[(e + 1) % poly.length]; if (p && q) {
        const o = .16 * R, a = [p[0] * .7 + q[0] * .3, p[1] * .7 + q[1] * .3], c = [p[0] * .3 + q[0] * .7, p[1] * .3 + q[1] * .7], z = z0 + .1;
        path(g, [P(a[0], a[1], z), P(c[0], c[1], z), P(c[0] + d[0] * o, c[1] + d[1] * o, z), P(a[0] + d[0] * o, a[1] + d[1] * o, z)]); g.fillStyle = 'rgba(89,99,107,.65)'; g.fill();
      }
    }
    if (i === -1) ground();
    if (me) S.posts.forEach((p) => line(P(p.x, p.y, z0), P(p.x, p.y, z1), '#23282d', 5));
  });
  if (S.nexts && S.nexts !== 'unknown') S.touch.forEach((j) => {  // the building next door, as a ghost
    const p = S.outline[j], q = S.outline[(j + 1) % S.outline.length]; if (!p || !q) return; const o = outOf(S.outline, j).n, e = R * .32;
    solid([p, q, [q[0] + o[0] * e, q[1] + o[1] * e], [p[0] + o[0] * e, p[1] + o[1] * e]], 0, ZT * (S.nexts === 'lower' ? .5 : S.nexts === 'taller' ? 1.4 : 1), '142,107,67', .1, .4);
  });
  const top = floorPoly(S, n - 1, S.outline), tc = centre(top), zt = ZT, box = (dx, dy, s, z, tone) => solid([[tc[0] + dx - s, tc[1] + dy - s], [tc[0] + dx + s, tc[1] + dy - s], [tc[0] + dx + s, tc[1] + dy + s], [tc[0] + dx - s, tc[1] + dy + s]], zt, zt + z, tone, .6, .9);
  const rs = R * .13 * sizeOf(S, n - 1)[0];
  if (S.roof === 'pitched' || S.roof === 'dome') top.forEach((p, j) => { const c = top[(j + 1) % top.length]; path(g, [P(p[0], p[1], zt), P(c[0], c[1], zt), P(tc[0], tc[1], zt + 2.6)]); g.fillStyle = 'rgba(130,150,165,.4)'; g.fill(); g.strokeStyle = '#23282d'; g.lineWidth = 1; g.stroke(); });
  if (S.roof === 'bars') top.forEach((p) => line(P(p[0], p[1], zt), P(p[0], p[1], zt + 1.6), K.steel, 3));
  if (S.has.includes('tank')) box(-rs * 1.7, rs, rs, 1.8, '91,147,184');
  if (S.has.includes('shed')) box(rs * 1.7, rs, rs * 1.3, 2, '197,154,99');
  if (S.has.includes('garden')) { path(g, top.map((p) => P(tc[0] + (p[0] - tc[0]) * .8, tc[1] + (p[1] - tc[1]) * .8, zt))); g.fillStyle = 'rgba(127,174,90,.6)'; g.fill(); }
  if (S.has.includes('mast')) { const c = [tc[0], tc[1] - rs * 1.6]; line(P(c[0], c[1], zt), P(c[0], c[1], zt + 3), '#23282d', 2.5); }
  if (typeof S.level === 'number' && S.spot) {
    const z0 = zOf(S, S.level), z1 = zOf(S, S.level + 1);
    const x = S.spot.x, y = S.spot.y, a = P(x, y, z0), b = P(x, y, z1);
    line(a, b, '#fff', 9); line(a, b, C.red, 5);
    const m = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2]; g.fillStyle = '#fff'; g.strokeStyle = C.red; g.lineWidth = 3; g.beginPath(); g.arc(m[0], m[1], 6, 0, 7); g.fill(); g.stroke();
  }
  return hits;
}

function drawPlan(cv, S, opt = {}) {
  const [g, w, h] = ctxOf(cv);
  if (!S.outline) return null;
  const a = turn(S), lv = opt.level !== undefined ? opt.level : typeof S.level === 'number' ? S.level : 0, poly = floorPoly(S, lv, S.outline), R = radius(S.outline) * 1.05, pad = opt.pad || 30, k = (Math.min(w, h) / 2 - pad) / R, big = !!opt.big;
  const P = (p) => { const r = rot(p, a); return [w / 2 + r[0] * k, h / 2 - 6 - r[1] * k]; }, M = (x, y) => rot([(x - w / 2) / k, (h / 2 - 6 - y) / k], -a);
  (S.around || []).forEach((o) => { path(g, o.map(P)); g.fillStyle = '#f0f1f2'; g.fill(); g.strokeStyle = '#b6bec4'; g.lineWidth = 1; g.stroke(); });
  if (S.street !== null) { g.fillStyle = '#7f8a92'; const y = h - (big ? 30 : 20); g.fillRect(0, y, w, h); g.fillStyle = '#fff'; g.font = (big ? '700 17px' : '700 12px') + ' ' + FONT; g.textAlign = 'center'; g.fillText(tr('street'), w / 2, h - (big ? 9 : 6)); }
  path(g, poly.map(P)); g.fillStyle = lv < 0 ? 'rgba(142,107,67,.14)' : 'rgba(130,150,165,.1)'; g.fill(); g.lineJoin = 'round'; g.lineWidth = big ? 3 : 2; g.strokeStyle = '#23282d'; g.stroke();  // D170: a thin plan line
  if (S.hole) { path(g, floorPoly(S, lv, S.hole).map(P)); g.fillStyle = '#dcead0'; g.fill(); g.lineWidth = big ? 6 : 4; g.stroke(); }
  const side = (j, c) => { const p = P(poly[j]), q = P(poly[(j + 1) % poly.length]); g.strokeStyle = c; g.lineWidth = big ? 11 : 7; g.beginPath(); g.moveTo(p[0], p[1]); g.lineTo(q[0], q[1]); g.stroke(); };
  if (opt.plain) {  // D242: only the building worked on is marked; only its shape, filled, in the app's blue: no door,
    // windows or tiles, since the app does not know where they are (Luis, 13 Dec 2026)
    const pts = poly.map(P);
    path(g, pts); g.fillStyle = '#f1e9dc'; g.fill(); g.strokeStyle = C.pick; g.lineWidth = big ? 8 : 5; g.lineJoin = 'round'; g.stroke();
  }
  if (!opt.plain) (S.touch || []).forEach((j) => poly[j] && side(j, '#8e6b43'));
  if (!opt.plain && S.street !== null && poly[S.street]) side(S.street, C.pick);
  if (!opt.plain) S.near.forEach((key) => {
    const j = S.nearAt[key]; if (typeof j !== 'number' || !poly[j]) return; const o = outOf(poly, j), d = (big ? 26 : 13) / k, c = P([o.m[0] + o.n[0] * d, o.m[1] + o.n[1] * d]);
    if (j !== S.street && !S.touch.includes(j)) side(j, `rgb(${NEAR_TONE[key]})`);
    if (big && !opt.quiet) { g.font = '700 15px ' + FONT; g.textAlign = 'center'; g.lineWidth = 4; g.strokeStyle = '#fffffe'; const x = Math.max(46, Math.min(w - 46, c[0])); g.strokeText(tr(NEAR_SHORT[key]), x, c[1] + 5); g.fillStyle = '#23282d'; g.fillText(tr(NEAR_SHORT[key]), x, c[1] + 5); }
  });
  if (typeof S.level === 'number' && lv === S.level) S.posts.forEach((p) => { const c = P([p.x, p.y]), z = big ? 8 : 4; g.fillStyle = '#23282d'; g.fillRect(c[0] - z, c[1] - z, 2 * z, 2 * z); });
  if (S.stairs && (opt.handle || stairsOn(S, lv))) {
    const box = stairBox(S), [a, b] = stairHalf(S), x = S.stairs.x, y = S.stairs.y, F = (q) => q;
    path(g, box.map(P)); g.fillStyle = '#fff'; g.fill(); g.strokeStyle = C.pick; g.lineWidth = big ? 3 : 2; g.stroke();
    for (let i = 1; i < 6; i++) { const t = y - b + i * 2 * b / 6, u = P(F([x - a, t])), v = P(F([x + a, t])); g.beginPath(); g.moveTo(u[0], u[1]); g.lineTo(v[0], v[1]); g.stroke(); }  // the treads
    if (opt.handle) {  // D156: drag it to make the stairs wider or longer
      const h = P(F([x + a, y + b])); cv.__handle = h; g.fillStyle = C.pick; g.strokeStyle = '#fff'; g.lineWidth = 3; g.beginPath(); g.arc(h[0], h[1], 14, 0, 7); g.fill(); g.stroke();
      g.strokeStyle = '#fff'; g.lineWidth = 2.2; g.beginPath(); g.moveTo(h[0] - 6, h[1]); g.lineTo(h[0] + 6, h[1]); g.moveTo(h[0], h[1] - 6); g.lineTo(h[0], h[1] + 6); g.stroke();
    }
  }
  if (opt.north && S.formFrom === 'map') {  // the map's north
    const r = rot([0, 1], a), x = w - 28, y = 34; g.strokeStyle = '#23282d'; g.fillStyle = '#23282d'; g.lineWidth = 2.5; g.beginPath(); g.moveTo(x - r[0] * 13, y + r[1] * 13); g.lineTo(x + r[0] * 13, y - r[1] * 13); g.stroke();
    g.beginPath(); g.arc(x + r[0] * 13, y - r[1] * 13, 4, 0, 7); g.fill(); g.font = '700 13px ' + FONT; g.textAlign = 'center'; g.fillText('N', x + r[0] * 24, y - r[1] * 24 + 4);
  }
  if (S.spot && !opt.noSpot) {
    const c = P([S.spot.x, S.spot.y]), r = big ? 15 : 9; g.fillStyle = C.red; g.beginPath(); g.arc(c[0], c[1], r, 0, 7); g.fill(); g.strokeStyle = '#fff'; g.lineWidth = 3; g.stroke();
    g.lineWidth = big ? 2.4 : 1.6; g.beginPath(); g.moveTo(c[0] - r * .25, c[1] - r * .6); g.lineTo(c[0] + r * .15, c[1] - r * .1); g.lineTo(c[0] - r * .2, c[1] + r * .2); g.lineTo(c[0] + r * .25, c[1] + r * .6); g.stroke();  // D255: a crack in it
  }
  return M;
}
const floorName = (i) => i < 0 ? String(i) : i === 0 ? 'G' : String(i);
// the front of the building as a drawing to tap: floors above, earth and floors below. Each floor is one big button.
function facade(S, mode) {
  // D174: an architect's elevation: walls and slabs in line, openings with sills, the earth in section hatch, a level
  // mark at each slab (3 m a floor: the drawing only, not a measurement). Each floor is still one big button.
  const n = S.floors, u = S.under, plus = mode === 'floors', rowH = n + u > 12 ? 30 : 38, W = 320, X = 92, BW = 168, pad = 10;
  const rows = n + u + (plus ? 2 : 0), gy = pad + (n + (plus ? 1 : 0)) * rowH, Hh = pad + rows * rowH + 12, mono = 'font-family="SF Mono,ui-monospace,Menlo,monospace"';
  let o = `<rect x="0" y="0" width="${W}" height="${Hh}" fill="${K.sky}" stroke="none"/>`;
  // the earth, in section: light ground and a 45 degree hatch, cut around the floors underground
  o += `<rect x="0" y="${gy}" width="${W}" height="${Hh - gy}" fill="${K.soil}" fill-opacity=".18" stroke="none"/>`;
  let h = ''; for (let x = -Hh; x < W; x += 9) h += `M${x} ${Hh}L${x + Hh - gy} ${gy}`;
  o += `<path d="${h}" stroke="${K.soil}" stroke-width=".8" opacity=".55"/>`;
  if (u) o += `<rect x="${X - 6}" y="${gy}" width="${BW + 12}" height="${u * rowH + 4}" fill="${K.sky}" stroke="none"/>`;
  const add = (y, key) => `<g data-f="${key}" style="cursor:pointer"><rect x="${X}" y="${y + 4}" width="${BW}" height="${rowH - 8}" fill="none" stroke="${C.pick}" stroke-width="1.5" stroke-dasharray="5 4"/><text x="${X + BW / 2}" y="${y + rowH / 2 + 6}" text-anchor="middle" font-size="17" ${mono} fill="${C.pick}" stroke="none">+ ${key === '+' ? 'floor' : 'underground'}</text></g>`;
  if (plus) o += add(pad, '+');
  const slab = (y) => `<rect x="${X - 5}" y="${y - 2}" width="${BW + 10}" height="4" fill="${C.ink}" stroke="none"/>`;
  const level = (y, i) => `<path d="M${X - 40} ${y}h10l-5 -6z" fill="none" stroke="${C.mut}" stroke-width="1"/><text x="${X - 44}" y="${y + 1}" text-anchor="end" font-size="9.5" ${mono} fill="${C.mut}" stroke="none">${i === 0 ? '±0.0' : (i > 0 ? '+' : '') + (i * FLOOR_M).toFixed(1)}</text>`;
  for (let i = n - 1; i >= -u; i--) {
    const y = gy - (i + 1) * rowH, cs = mode === 'case', on = mode === 'level' ? S.level === i : mode === 'added' ? S.added.includes(i) : mode === 'tall' && S.tall.includes(i), dead = mode === 'added' && i < 1, fu = FUSES[S.floorUse[i]];
    const fill = on ? (mode === 'level' ? C.red : C.amb) : (mode === 'uses' || cs) && fu ? fu[1] : 'none', op = on ? '.22' : fu && (mode === 'uses' || cs) ? '.55' : '0';
    let in_ = '';
    const op_ = (x, w, hh, yy) => `<rect x="${x}" y="${yy}" width="${w}" height="${hh}" fill="${K.glass}" fill-opacity=".5" stroke="${C.ink}" stroke-width="1"/><path d="M${x - 2} ${yy + hh}h${w + 4}" stroke="${C.ink}" stroke-width="1.6"/>`;
    if (i < 0) in_ = [0, 1, 2, 3].map((j) => `<rect x="${X + 20 + j * 40}" y="${y + 4}" width="7" height="${rowH - 6}" fill="none" stroke="${C.mut}" stroke-width="1" stroke-dasharray="3 3"/>`).join('');
    else if (i === 0) in_ = `<rect x="${X + 74}" y="${y + rowH * .2}" width="20" height="${rowH * .8 - 2}" fill="none" stroke="${C.ink}" stroke-width="1.2"/>` + op_(X + 18, 36, rowH * .42, y + rowH * .24) + op_(X + 114, 36, rowH * .42, y + rowH * .24);
    else in_ = [14, 56, 98, 140].map((x) => op_(X + x, 16, rowH * .44, y + rowH * .22)).join('');
    o += `<g ${dead || mode === 'floors' ? '' : `data-f="${i}" style="cursor:pointer"`} opacity="${dead ? .4 : 1}"><rect x="${X - 44}" y="${y}" width="${BW + 44}" height="${rowH}" fill="transparent" stroke="none"/><rect x="${X}" y="${y}" width="${BW}" height="${rowH}" fill="${fill}" fill-opacity="${op}" stroke="none"/>`
      + `<path d="M${X} ${y}V${y + rowH}M${X + BW} ${y}V${y + rowH}" stroke="${C.ink}" stroke-width="1.6"/>${in_}`
      + `<text x="${X - 10}" y="${y + rowH / 2 + 6}" text-anchor="end" font-size="16" ${mono} font-weight="600" fill="${on ? (mode === 'level' ? C.red : '#b35f00') : C.ink}" stroke="none">${floorName(i)}</text></g>`;
    o += slab(y + rowH) + level(y + rowH, i);
    if (mode === 'floors' && (i < 0 || n > 1)) o += `<g data-f="x${i}" style="cursor:pointer" role="button" aria-label="Take this floor away"><circle cx="${X + BW + 30}" cy="${y + rowH / 2}" r="${Math.min(14, rowH / 2 - 3)}" fill="${K.sky}" stroke="${C.red}" stroke-width="1.8"/><path d="M${X + BW + 23} ${y + rowH / 2}h14" stroke="${C.red}" stroke-width="2.6"/></g>`;
    if (on) o += `<path d="M${X + BW + 12} ${y + rowH / 2}h24m-24 0l8-7m-8 7l8 7" stroke="${mode === 'level' ? C.red : C.amb}" stroke-width="3" fill="none"/>`;
  }
  const top = gy - n * rowH;
  o += slab(top) + `<path d="M${X - 5} ${top - 2}v-7M${X + BW + 5} ${top - 2}v-7" stroke="${C.ink}" stroke-width="1.6"/>` + level(top, n);  // the roof and its parapet
  o += `<path d="M0 ${gy}H${W}" stroke="${C.ink}" stroke-width="2.4"/>`;  // the ground line, the firmest line
  if (plus) o += add(gy + u * rowH + 4, '-');
  if (mode === 'case') for (let i = n - 1; i >= -u; i--) {
    const y = gy - (i + 1) * rowH, t = [S.added.includes(i) ? 'later' : '', S.tall.includes(i) ? 'higher' : ''].filter(Boolean).join(', ');
    if (S.level === i) o += `<rect x="${X}" y="${y}" width="${BW}" height="${rowH}" fill="${C.red}" fill-opacity=".3" stroke="${C.red}" stroke-width="3"/>`;
    if (t || S.level === i) o += `<text x="${X + BW + 8}" y="${y + rowH / 2 + 5}" font-size="13" ${mono} stroke="none" fill="${S.level === i ? C.red : C.amb}">${S.level === i ? 'crack' : t}</text>`;
  }
  if (mode === 'uses') o += man(292, gy, 1) + tree(310, gy);
  return `<svg class="draw" viewBox="0 0 ${W} ${Hh}" style="max-height:560px" fill="none" stroke="${C.ink}" stroke-width="1.4">${o}</svg>`;
}
// D172: the people from the homes and the country's household size, the upper end of the range (household.py)
const peopleWords = (S) => (typeof S.flats === 'number' && S.hh ? trf('about {n} ({s} per home in {c}, UN {y})', {n: Math.ceil(S.flats * S.hh.size), s: S.hh.size, c: S.hh.country, y: S.hh.year}) : '');
const levelWords = (S) => typeof S.level !== 'number' ? tr('Floor not known') : S.level < 0 ? trf('Underground {n}', {n: S.level}) : S.level === 0 ? tr('Ground floor') : trf('Floor {n}', {n: S.level});  // D232
const word = (set, k) => (set[k] ? set[k][0] : 'not known');

const boot = new WeakMap();
const PHONE = matchMedia('(max-width:820px)');  // as the CSS: the phone's layout

// Luis, 15 Dec 2026: what goes wrong on a resident's phone reaches the laptop: the phone's browser and screen once,
// page errors, a lost 3D picture, a refused location, and a page the phone closed (the step it was at). Never the
// place, never the answers. Sent together, at most every 2 s; second_look.py writes them to data/results/app/phone_diag.log
const DIAG = {q: [], send: null, t: 0, seen: new Set()};
function slDiag(kind, info) {
  const k = kind + JSON.stringify(info || {}); if (DIAG.seen.has(k) || DIAG.seen.size > 60) return; DIAG.seen.add(k);
  DIAG.q.push(Object.assign({kind, at: Math.round(performance.now() / 100) / 10}, info || {}));
  if (!DIAG.t) DIAG.t = setTimeout(diagFlush, 2000);
}
function diagFlush() {
  DIAG.t = 0; if (!DIAG.q.length) return;
  if (!DIAG.send) { DIAG.t = setTimeout(diagFlush, 2000); return; }
  const items = DIAG.q.splice(0); try { DIAG.send({items, ticket: Date.now() + Math.random()}); } catch (e) {}
}
(() => {
  let id = ''; try { id = sessionStorage.getItem('sl-diag-id') || ''; if (!id) { id = Math.random().toString(36).slice(2, 8); sessionStorage.setItem('sl-diag-id', id); } } catch (e) {}
  DIAG.id = id;
  slDiag('device', {id, ua: navigator.userAgent.slice(0, 200), dpr: window.devicePixelRatio, w: screen.width, h: screen.height, mem: navigator.deviceMemory || null});
  try {  // the page before ended without closing (no pagehide): the phone's browser closed it, most likely for its memory
    const was = JSON.parse(localStorage.getItem('sl-live') || 'null');
    if (was && Date.now() - was.t < 20 * 60000) slDiag('closed', {id, before: was.id, step: was.step, secs: Math.round((Date.now() - was.t) / 1000)});
  } catch (e) {}
  addEventListener('error', (e) => slDiag('error', {message: String(e.message || '').slice(0, 200), file: String(e.filename || '').split('/').pop().slice(0, 60), line: e.lineno}));
  addEventListener('unhandledrejection', (e) => slDiag('error', {message: String(e.reason && (e.reason.message || e.reason)).slice(0, 200), promise: true}));
  addEventListener('webglcontextlost', () => slDiag('webgl', {lost: true}), true);
  addEventListener('pagehide', () => { try { localStorage.removeItem('sl-live'); } catch (e) {} });
})();
function diagLive(step) { try { localStorage.setItem('sl-live', JSON.stringify({id: DIAG.id, step, t: Date.now()})); } catch (e) {} }

export default function (component) {
  if (component.data && component.data.view) return showCase(component);  // the expert's page (builder_case.js)
  const {parentElement: root, data, setTriggerValue, setStateValue} = component;
  let B = boot.get(root);
  if (!B) { B = make(root); boot.set(root, B); }
  B.send = (n, v) => setTriggerValue(n, v);
  B.keep = (n, v) => setStateValue(n, v);
  DIAG.send = (v) => setTriggerValue('diag', v);
  if (B.lang !== LANG) { B.lang = LANG; B.keep('lang', LANG); }  // D247: the questions after the photos in this language
  B.answer(data || {});
  return () => {};
}

function make(root) {
  const el = document.createElement('div'); el.className = 'bb framed';  // D209: the questions sit inside the logo's bracket
  // D229: one 3D scene (builder_stage.js) and, beside it, the questions one under the other: no new page
  el.innerHTML = `<style>${CSS}</style><style>${INTRO_CSS}</style><style>${QS_CSS}</style><style>${LANG_CSS}</style><style>${LOOK_CSS}</style><style>${typeof SL_LOGO === 'object' ? SL_LOGO.css : ''}</style><div class="col"><div class="qs"></div></div>`;
  root.appendChild(el);
  langWatch(el);  // D232: every text in the chosen language, also what comes later
  const rtl = () => el.classList.toggle('rtl', LANG === 'ar'); rtl();  // D247: Arabic reads from the right
  LANG_HOOKS.push((c) => { rtl(); B.lang = c; B.keep('lang', c); });
  const qs = el.querySelector('.qs');
  let q = qs;  // the open question's box, inside its card
  let S = fresh(), list = [], aerial = null, streetPic = null, chosen = -1, busy = false, msg = '', typing = false, finished = false, GS = null, hotK = null, before = null, beforeK = null, seeking = false;
  const pending = new Set();  // the questions to the map still open: every answer is taken, not only the last one
  let notHere = false;  // "My building is not here": the map's buildings, if they come later, are not shown again
  // Luis, 15 Dec 2026: a link with &new (the QR code) starts a new case each time it is opened; a reload (the phone
  // closing the page for memory, pulling down) keeps the answers. Once per page load: the component may mount twice
  try {
    const nav = (performance.getEntriesByType('navigation')[0] || {}).type, load = String(performance.timeOrigin);
    if (/[?&]new(&|=|$)/.test(location.search) && nav !== 'reload' && nav !== 'back_forward' && sessionStorage.getItem('sl-new-at') !== load) {
      sessionStorage.setItem('sl-new-at', load); sessionStorage.removeItem('sl-builder-4'); sessionStorage.removeItem('sl-intro-1');
    }
  } catch (e) {}
  try { const k = sessionStorage.getItem('sl-builder-4'); if (k) S = Object.assign(fresh(), JSON.parse(k)); } catch (e) {}
  // D255: ?build&photos opens straight at the two photos and their guide, a made-up building already drawn (a trial
  // link for the team: what the drawing said is not the photographer's building)
  if (/[?&]photos(&|=|$)/.test(location.search) && !S.trail.includes('spot')) {
    S = Object.assign(fresh(), {step: 'end', trail: ['where', 'pick', 'age', 'built', 'floors', 'flats', 'past', 'frame', 'alarm', 'others', 'level', 'upper', 'side', 'spot'],
      lat: 41.3874, lon: 2.1686, from: 'typed', outline: [[-7, -5], [7, -5], [7, 5], [-7, 5]], age: 'old', built: 'mason', floors: 3, floorsSaid: true,
      upper: 'same', flats: 5, flatsBand: 'few', past: [], pastSaid: true, frame: 'infill', alarm: [], alarmSaid: true, others: [], othersSaid: true,
      level: 0, side: 'inside', spot: {x: 0, y: 0, kind: 'inside', street: false, touch: false}});
    try { sessionStorage.setItem('sl-intro-1', '1'); } catch (e) {}
  }
  S.full = true;  // D178: every question, straight away (no short path, no choice)
  const calm = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const B = {send() {}, keep() {}, answer};

  // the logo's bar (second_look.py, sticky at the top): the scene sits under it, so the name stays in view
  // Luis, 15 Dec 2026: on the phone the name floats over the scene in a small bar (second_look.py, html.sl-float) and
  // Google's 3D fills the screen up to its top edge: nothing of the scene is taken by the bar
  const bar = () => { const fl = PHONE.matches; document.documentElement.classList.toggle('sl-float', fl);
    if (fl) { el.style.setProperty('--slbar', '0px'); return; }
    const b = document.querySelector('[data-testid="stElementContainer"]:has(.gh-header)') || document.querySelector('.gh-header');
    const hb = b ? Math.round(b.getBoundingClientRect().height) : 0; el.style.setProperty('--slbar', (hb > 20 && hb < 140 ? hb : 52) + 'px'); };
  bar(); setTimeout(bar, 600); addEventListener('resize', bar);
  PHONE.addEventListener('change', () => { if (el.isConnected && !el.classList.contains('globing')) show(); });
  const STAGE = stage3d(el);
  STAGE.onTap((u) => {  // a tap in the scene: the building in the choice, a floor for the crack
    if (S.step === 'pick' && list.length && Number.isInteger(u.pick)) { chosen = u.pick; show(); }
    else if (S.step === 'pick' && Array.isArray(u.at) && !busy && S.lat !== null) {  // a building not in the list: the map's shape under the finger
      const T_ = STAGE.tilesNow(S.lat, S.lon, 400).find((b) => within(u.at[0], u.at[1], b.outline));
      if (T_) {
        const c = centre(T_.outline), srv = srvL.find((x) => within(c[0], c[1], x.outline)), b = srv || T_;
        let i = list.findIndex((x) => within(c[0], c[1], x.outline)); if (i < 0) { list = list.concat([b]); i = list.length - 1; }
        chosen = i; notHere = false; show(); return;
      }
      const lat = S.lat + u.at[1] / 110540, lon = S.lon + u.at[0] / (111320 * Math.cos(S.lat * Math.PI / 180));
      moveTo = [lat, lon]; ask('near', {lat, lon});
    }
    else if (S.step === 'level' && Number.isInteger(u.floor)) { setLevel(u.floor); show(); soon(on_); }
  });
  function stageCtx() {
    const pick = S.step === 'pick' && list.length > 0, lat = S.geo ? S.geo[0] : S.lat;
    const place = !pick && S.geo && S.lat !== null ? [(S.lon - S.geo[1]) * 111320 * Math.cos(lat * Math.PI / 180), (S.lat - S.geo[0]) * 110540] : null;
    return {mode: pick ? 'pick' : 'build', list: pick ? list : null, chosen, aerial, place,
      origin: pick ? [S.lon, S.lat] : S.geo ? [S.geo[1], S.geo[0]] : S.lat !== null ? [S.lon, S.lat] : null};
  }
  function paint() { STAGE.update(S, stageCtx()); }
  new MutationObserver(() => { if (el.isConnected) show(); }).observe(document.documentElement, {attributes: true, attributeFilter: ['data-sl-mode']});
  LANG_HOOKS.push(() => { if (el.isConnected && !el.classList.contains('globing')) show(); });  // D232: a new language: the list again

  function setLevel(i) { if (S.level !== i) { S.spot = null; S.posts = []; S.postsSaid = false; } S.level = i; }
  function save() { try { sessionStorage.setItem('sl-builder-4', JSON.stringify(S)); } catch (e) {} }
  // D229: the steps answered stay in S.trail, in the order of the questions; the next one is the first not answered
  // (an answer changed above can add one, as "How does it go up?" once there are more floors, or drop one)
  const applies = (k) => { const s = STEPS.find(([x]) => x === k); return !!s && (!s[1] || s[1](S)) && asked(S, k); };
  function frontier() { for (const [k] of STEPS) if (applies(k) && !S.trail.includes(k) && !(S.skip || []).includes(k)) return k; return 'end'; }
  const pathSteps = () => STEPS.map(([k]) => k).filter((k) => applies(k) && (S.trail.includes(k) || (S.skip || []).includes(k) || k === S.step));
  function next(step) {  // the answered question closes into its line; the next one opens under it, the page scrolls
    const was = S.step;
    if (was !== 'end' && !S.trail.includes(was)) S.trail.push(was);
    S.skip = (S.skip || []).filter((k) => k !== was);
    S.step = step || frontier(); S.trail = S.trail.filter(applies); msg = ''; save(); told(was); show(true);
  }
  const on_ = () => next(null);
  function undone() { if (finished) { finished = false; B.keep('building', null); } }
  function edit(k) {  // "Change": the question opens again in its place
    if (k === 'where') { again(true); return; }
    if (k === S.step) return;
    undone(); S.step = k; msg = ''; typing = false;
    if (k === 'pick') notHere = false;
    if (k === 'pick' && !list.length && S.lat !== null) { ask('near', {lat: S.lat, lon: S.lon}); STAGE.tiles(S.lat, S.lon, (L) => { tileL = L; if (S.step === 'pick' && L.length) { list = joinTiles(srvL, L); chosen = -1; show(); } }); }  // the buildings again
    save(); show(true);
  }
  const prevOf = () => { const ks = pathSteps().filter((k) => S.trail.includes(k) && k !== 'where'), i = ks.indexOf(S.step); return i > 0 ? ks[i - 1] : i < 0 ? ks[ks.length - 1] || null : null; };
  function back() { const p = prevOf(); if (p) edit(p); }
  function again(ask_) {  // back to the globe, with nothing kept
    if (ask_ && !window.confirm(tr('Start again? Your answers are cleared and the globe comes back.'))) return;
    try { sessionStorage.removeItem('sl-builder-4'); } catch (e) {}
    B.keep('building', null); location.reload();
  }
  // what each answer says, in the list and on its label in the scene
  const TABLE = {others: OTHERS, alarm: ALARMS, past: PAST, state: STATES, age: AGES, built: BUILDERS, upper: UPPERS, frame: FRAMES, side: SIDES};
  const TAG = {where: 'Place', pick: 'Your building', others: 'Other cracks', ground: 'Ground', alarm: 'Red flags', age: 'Age', built: 'Built by', floors: 'Floors',
    flats: 'Homes', upper: 'Form', frame: 'Carried by', past: 'Happened', state: 'Now', level: 'Crack floor', side: 'Inside or outside', spot: 'The crack'};
  const TITLES = {where: 'Where is the building?', pick: 'Is this your building?', end: 'This is your building'};
  const STATE_RED = new Set(['leans', 'sunk', 'half', 'pieces', 'danger']);  // as builder.py STATE_FLAGS: red flags (D219)
  const IDK = "I don't know", esc = (t) => String(t).replace(/[&<>"]/g, (c) => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]));
  const noOf = (k) => { if (UNNUMBERED.has(k)) return 0; let n = 0; for (const [x, ok] of STEPS) { if ((!ok || ok(S)) && asked(S, x) && !UNNUMBERED.has(x)) n++; if (x === k) return n; } return 0; };
  const total = () => STEPS.filter(([k, ok]) => (!ok || ok(S)) && asked(S, k) && !UNNUMBERED.has(k)).length;
  function saidOf(k) {
    const dn = (S.dunno || []).includes(k) || S[k] === 'unknown', w = (o, x) => (o && o[x] ? tr(o[x][0]) : ''), IDK = tr("I don't know");
    const many = (key) => (S[key + 'Said'] ? (S[key].length ? S[key].map((x) => w(TABLE[key], x)).filter(Boolean).join(' · ') : tr('None of these')) : '');
    if (k === 'where') return S.from === 'phone' ? tr("The phone's place") + (S.acc ? ` (± ${S.acc} m)` : '') : tr(S.from === 'address' ? 'The address you wrote' : 'Not given');
    if (k === 'pick') return S.formFrom === 'map' ? tr('From the map') + (S.mapFloors ? ' · ' + trf(S.mapFloors === 1 ? '{n} floor' : '{n} floors', {n: S.mapFloors}) : '') : S.formFrom === 'unknown' || !S.outline ? IDK : tr('A shape') + (FORM_WORDS[S.formKey] ? ': ' + tr(FORM_WORDS[S.formKey]) : '');
    if (k === 'ground') return [w(GROUNDS, S.ground), w(SOILS, S.soil)].filter(Boolean).join(' · ') || (dn ? IDK : tr('None of these'));
    if (k === 'floors') return trf('{n} above', {n: S.floors}) + (S.under ? ' · ' + trf('{n} underground', {n: S.under}) : '');
    if (k === 'flats' && FLATS[S.flatsBand]) return tr(FLATS[S.flatsBand][0]);
    if (k === 'flats') return typeof S.flats === 'number' ? trf(S.flats === 1 ? '{n} home' : '{n} homes', {n: S.flats}) + (S.hh ? ' · ' + trf('about {n} people', {n: Math.ceil(S.flats * S.hh.size)}) : '') : IDK;
    if (k === 'level') return typeof S.level === 'number' ? levelWords(S) : IDK;
    if (k === 'spot') return S.spot ? (S.spot.kind === 'inside' ? tr('Inside the building') : tr(S.spot.kind[0].toUpperCase() + S.spot.kind.slice(1)) + (S.spot.street ? ', ' + tr('street side') : '') + (S.spot.touch ? ', ' + tr('next to another building') : '')) : IDK;
    if (k === 'end') return '';
    if (['others', 'alarm', 'past', 'state'].includes(k)) return many(k) || (dn ? IDK : '');
    return dn ? IDK : w(TABLE[k], S[k]);
  }
  const toneOf = (k) => (['level', 'side', 'spot', 'others'].includes(k) || (k === 'alarm' && S.alarm.length) || (k === 'state' && S.state.some((x) => STATE_RED.has(x))) ? ST.red
    : (k === 'past' && S.past.length) || (k === 'state' && S.state.length) ? ST.amb : ST.cy);
  function diffOf(k) {  // FRAME FIT's "Roundness 3.0 → 2.4": what the answer changed
    const b = before && before.step === k ? before : null, now = saidOf(k);
    if (k === 'floors') { const f = (x) => x.floors + (x.under ? ' + ' + trf('{n} under', {n: x.under}) : ''); return b && f(b) !== f(S) ? trf('Floors {a} → {b}', {a: f(b), b: f(S)}) : S.mapFloors === S.floors ? tr('As the map says') : ''; }
    if (k === 'pick' && S.formFrom === 'map') return S.mapFloors ? trf(S.mapFloors === 1 ? '{n} floor from the map' : '{n} floors from the map', {n: S.mapFloors}) : tr('The map has no floors: asked next');
    if (k === 'flats' && typeof S.flats === 'number' && S.hh) return trf('{s} people a home in {c} (UN {y})', {s: S.hh.size, c: S.hh.country, y: S.hh.year});
    if (k === 'level' && typeof S.level === 'number') { const a = Math.max(0, S.floors - 1 - S.level); return trf(a === 1 ? '{n} floor above it' : '{n} floors above it', {n: a}); }
    if (b && b.trail.includes(k)) { const keep = S; S = Object.assign(fresh(), b); const old = saidOf(k); S = keep; if (old && old !== now) return `${old} → ${now}`; }
    return '';
  }
  function told(k) {  // the scene says what the answer was, under the building
    if (!k || k === 'end' || !applies(k)) return;
    hotK = k; STAGE.say({k, n: noOf(k), title: tr(TAG[k] || k), value: esc(saidOf(k)), diff: esc(diffOf(k)), tone: toneOf(k)});
  }
  const labelItems = () => pathSteps().filter((k) => S.trail.includes(k) && TAG[k]).map((k) => ({k, n: noOf(k), title: tr(TAG[k]), value: esc(saidOf(k)), tone: toneOf(k), anchor: k}))
    .filter((t) => t.value && ![IDK, 'None of these', 'Not given'].map(tr).includes(t.value));
  const line = (k) => { const sk = (S.skip || []).includes(k) && !S.trail.includes(k);
    return `<button class="qc done${sk ? ' skipped' : ''}" type="button" data-s="${k}"><span class="no">${stIcon(k) || '·'}</span><span class="tx"><span>${esc((S.titles || {})[k] || TITLES[k] || TAG[k] || k)}</span><b>${esc(sk ? 'Skipped' : saidOf(k) || '—')}</b></span><span class="ed">${k === 'where' ? 'Start again' : 'Change'}</span></button>`; };
  function say(t) { try { speechSynthesis.cancel(); const u = new SpeechSynthesisUtterance(t); u.lang = LANG; u.rate = .9; speechSynthesis.speak(u); } catch (e) {} }

  const pic = (key, art, words, on) => `<button class="pic${on ? ' on' : ''}" data-k="${key}" ${on !== undefined ? `aria-pressed="${!!on}"` : ''}>${art}<span>${words}</span></button>`;
  // the answers as pictures: a photo where there is one (credited under them), else the answer's scene in 3D
  // (builder_pics.js), else its line drawing; at most six to a question
  const set = (o, cur, name = P3_OF.get(o)) => {
    const ks = Object.keys(o), cr_ = ks.filter((k) => o[k].credit).map((k) => o[k].credit);
    const art = (k) => (!o[k].credit && name && p3img(name, k)) || pic0(o[k][1]);
    return `<div class="grid n${ks.length}">${ks.map((k) => pic(k, art(k), o[k][0], cur === undefined ? undefined : Array.isArray(cur) ? cur.includes(k) : cur === k)).join('')}</div>${cr_.length ? `<details class="cred"><summary aria-label="${tr('Photos:')}">i</summary><p class="small">${tr('Photos:')} ${[...new Set(cr_)].join('; ')}</p></details>` : ''}`;  // D255: the credits one tap away
  };
  const SV_STEPS = ['near', 'ground', 'nearside'];  // D179: where the street picture helps
  const unknown = (w = "I don't know") => `<button class="plain" data-k="unknown">${w}</button>`;
  // UX round (14 Dec 2026): where the resident is; no time left shown (Luis, 14 Dec 2026)
  function etaOf() {
    const n = noOf(S.step), of = total(); if (!n || !of || S.step === 'end') return '';
    // Luis, 15 Dec 2026: the progress bar under "Question 5 of 13", so it is read as belonging to it (was at the top of the
    // scene); it grows from where the last question left it
    const w = Math.min(100, 100 * n / (of + 1));
    return `<p class="eta">${trf('Question {a} of {b}', {a: n, b: of})}</p><div class="qbar" role="progressbar" aria-label="Progress" aria-valuemin="0" aria-valuemax="${of}" aria-valuenow="${n}"><i style="width:${barW}%" data-w="${w}"></i></div>`;
  }
  let barW = 0;
  // Luis, 15 Dec 2026: in the choice of the building (phone) the open question sits at the bottom of the screen: the
  // building's part of the screen (--slsee, the stage frames inside it) grows to what the question leaves free
  function low() {
    const fit = () => {
      if (!PHONE.matches || S.step !== 'pick') return;
      const c = q.closest('.qc') || q, bar = parseFloat(el.style.getPropertyValue('--slbar')) || 52, h = c.getBoundingClientRect().height;
      if (h > 40) el.style.setProperty('--slsee', Math.max(innerHeight * .4, innerHeight - bar - h - 10) + 'px');
    };
    requestAnimationFrame(() => requestAnimationFrame(fit)); setTimeout(fit, 700);
  }
  function page(title, body) {
    if (S.step !== 'pick') el.style.removeProperty('--slsee');
    el.classList.toggle('pickfix', S.step === 'pick');  // the choice held still on the screen (CSS, phone only)
    const MAPPED = {street: (S) => S.fromMap && S.fromMap.street !== null && S.street === S.fromMap.street, touch: (S) => S.fromMap && S.fromMap.touch.length, near: (S) => S.fromMap && S.fromMap.near.length};
    if (MAPPED[S.step] && MAPPED[S.step](S)) body = `<p class="frommap">Already marked from the map (OpenStreetMap). Check it, and change it if it is wrong.</p>` + body;  // D181
    if (streetPic && SV_STEPS.includes(S.step)) body = `<figure class="sv"><img src="${streetPic.src}" alt="The street near your building, from Google Street View"><figcaption>${tr('Your street, seen from the road')}${streetPic.date ? ' (' + streetPic.date + ')' : ''}. Google Street View, ${streetPic.credit}</figcaption></figure>` + body;  // D179
    S.titles = Object.assign({}, S.titles, {[S.step]: title});  // D229: the line it closes into keeps its question
    q.innerHTML = tint(`<div class="head">${prevOf() ? '<button class="back" aria-label="Back"><svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round"><path d="M15 4l-8 8 8 8"/></svg></button>' : ''}<h2>${title}</h2>${etaOf()}<button class="say" aria-label="Read aloud"><svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="M4 9v6h4l6 5V4L8 9z"/><path d="M18 8c2 2 2 6 0 8"/></svg></button></div>${body}<div class="msg" role="status">${msg}</div>`);  // D255: no "Skip to": "I don't know" is the way past a question
    trTree(q);  // D232: in the chosen language before the title settles
    const qb = q.querySelector('.qbar i'); if (qb) { barW = +qb.dataset.w; requestAnimationFrame(() => requestAnimationFrame(() => { qb.style.width = barW + '%'; })); }
    scramble(q.querySelector('h2'), 450);  // D211: the question settles in, letter by letter
    const b = q.querySelector('.back'); if (b) b.onclick = back;
    q.querySelector('.say').onclick = () => say([tr(title)].concat([...q.querySelectorAll('.pic span')].map((s) => s.textContent)).join('. '));
  }
  // Luis, 14 Dec 2026: a tap that answers goes on by itself, a moment later, so the answer is seen drawn first
  let soonT = 0;
  const soon = (f) => { clearTimeout(soonT); const at = S.step; soonT = setTimeout(() => { if (S.step === at) f(); }, 750); };
  const on = (f) => q.querySelectorAll('[data-k]').forEach((b) => { b.onclick = () => f(b.dataset.k); });
  const go = (f) => { const b = q.querySelector('.go'); if (b) b.onclick = f; };
  const taps = (f) => q.querySelectorAll('[data-f]').forEach((n) => { n.onclick = () => f(n.dataset.f); });
  // one question answered by one picture
  // D219: "I don't know" is kept by name (S.dunno), so the score can read it at its best and its worst case
  const dk = (k, yes) => { S.dunno = (S.dunno || []).filter((x) => x !== k).concat(yes ? [k] : []); };
  const choose = (title, o, key, hint) => { page(title, set(o, S[key]) + unknown() + (hint ? `<p class="small">${hint}</p>` : '')); on((k) => { S[key] = k; dk(key, k === 'unknown'); on_(); }); };
  const several = (title, o, key, then) => {
    page(title, `${set(o, S[key])}<button class="go"${S[key].length ? ` data-n="${S[key].length}"` : ''}>${S[key].length ? 'Done' : 'None of these'}</button>${unknown()}`);
    on((k) => {
      if (k === 'unknown') { S[key] = []; S[key + 'Said'] = false; dk(key, true); if (then) then(); on_(); return; }
      S[key] = S[key].includes(k) ? S[key].filter((a) => a !== k) : S[key].concat(k);
      const b = q.querySelector(`[data-k="${k}"]`); b.classList.toggle('on'); b.setAttribute('aria-pressed', S[key].includes(k)); const g_ = q.querySelector('.go'); g_.textContent = tr(S[key].length ? 'Done' : 'None of these'); if (S[key].length) g_.dataset.n = S[key].length; else delete g_.dataset.n; paint();
    });
    go(() => { S[key + 'Said'] = true; dk(key, false); if (then) then(); on_(); });
  };
  const planTap = (f, opt) => { const cv = q.querySelector('.plan'), M = drawPlan(cv, S, Object.assign({big: true, pad: 48}, opt)); cv.onclick = (e) => { const r = cv.getBoundingClientRect(), [x, y] = M(e.clientX - r.left, e.clientY - r.top); f(x, y); show(); if (S.step === 'spot' && S.spot && !msg) soon(on_); }; };
  const planPage = '<canvas class="draw plan" aria-label="The floor from above"></canvas>';

  function ask(kind, extra) {
    busy = true; if (kind === 'place' || kind === 'find') msg = 'Looking for the place…';
    B.ticket = Date.now() + Math.random(); pending.add(B.ticket); B.send('ask', Object.assign({kind, ticket: B.ticket}, extra)); show();
  }
  // D181: the map's reading of what is around the chosen building, ticked for the resident to confirm; never over
  // what the resident already said. S.fromMap keeps what the map said, so the expert sees who said what.
  // D240: question 2 pre-filled from the elevation model and OpenStreetMap (mcp_osm/terrain.py); the resident confirms
  // or changes it; an answer already given is never replaced
  function landFrom(L) {
    if (!L || !S.outline) return;
    S.landMap = {ground: GROUNDS[L.ground] ? L.ground : null, soil: L.soil === 'fill' ? 'fill' : null, grade: typeof L.grade === 'number' ? L.grade : null, elevation_m: typeof L.elevation_m === 'number' ? L.elevation_m : null, from: Array.isArray(L.from) ? L.from : []};
    if (!S.landTouched) { S.ground = S.landMap.ground; if (S.landMap.soil) S.soil = 'fill'; }  // not asked: the data answer it
    save(); if (S.step === 'ground') show(); else paint();
  }
  function fromMap(m) {
    if (!m || !S.outline) return;
    const n = S.outline.length, side = (j) => Number.isInteger(j) && j >= 0 && j < n;
    const keys = (m.near || []).filter((k) => NEARS[k]);
    const m_ = (v) => (typeof v === 'number' && isFinite(v) ? Math.round(v * 10) / 10 : null);
    S.fromMap = {street: side(m.street) ? m.street : null, touch: (m.touch || []).filter(side), near: keys, street_m: m_(m.street_m), close_m: m_(m.close_m)};
    // D212, D217: the map is the only source of the street side and the sides that touch; the resident is not asked
    S.street = S.fromMap.street;
    S.touch = S.fromMap.touch.filter((j) => j !== S.street); S.touchSaid = true;
    if (!S.nearSaid && !S.trail.includes('near')) {
      S.near = keys.slice(); S.nearAt = {};
      keys.forEach((k) => { if (ON_SIDE.includes(k) && side((m.near_at || {})[k])) S.nearAt[k] = m.near_at[k]; });
    }
    paint();
  }
  function answer(d) {
    const c = d.crack || null;  // what the photo showed, after it was read (builder.crack_card)
    if (JSON.stringify(c) !== JSON.stringify(B.crack || null)) { B.crack = c; if (S.step === 'end') show(); }
    if (d.gkey) STAGE.gkey(d.gkey);  // Luis, 14 Dec 2026: Google's photorealistic 3D tiles on the stage, shown only
    B.demoCam = !!(d.cam && d.cam.demo);
    // Luis, 15 Dec 2026: "Report another crack" on the closed case's page: the same building, a new crack (once per tap)
    if (d.another && String(d.another) !== sessionStorage.getItem('sl-another')) { sessionStorage.setItem('sl-another', String(d.another)); if (S.step === 'end') anotherCrack(); }  // D245: the team's trial link: prepared photos, no camera
    if (d.cam && d.cam.done && photoState !== 'done' && photoState !== 'none') { photoState = 'done'; STAGE.pause(false); if (S.step === 'end') show(); toAnswer(); }
    const r = d.reply;
    if (!r || r.ticket === undefined || !pending.has(r.ticket)) return;
    pending.delete(r.ticket); busy = pending.size > 0; if (r.kind !== 'street') msg = '';
    if (r.kind === 'find' || r.kind === 'place') {  // D219: a typed address: the globe flies there, then the buildings
      if (!r.found || r.lat === null || r.lat === undefined) {
        const t = r.reason === 'no_such_place' ? 'We did not find this place. Check the address, or skip.' : 'The map does not answer now. Try again, or skip.';
        if (GS) GS.say(t); else { msg = t; show(); }
        return;
      }
      if (GS) GS.land(r.lat, r.lon, () => landed(r.lat, r.lon, 'address', null)); else landed(r.lat, r.lon, 'address', null);
      return;
    }
    placed(r);
  }
  // D172: the building the point is in, else the nearest within 15 m (an address often lands in the street), to confirm
  const firstOf = (L) => { const i = L.findIndex((b) => b.contains); return i >= 0 ? i : L.length && L[0].distance_m <= 15 ? 0 : -1; };
  const hit = (L, c) => { const i = L.findIndex((b) => within(c[0], c[1], b.outline)); if (i >= 0) return i;
    let best = -1, d = 8; L.forEach((b, j) => { const q = centre(b.outline), e = Math.hypot(q[0] - c[0], q[1] - c[1]); if (e < d) { d = e; best = j; } }); return best; };
  // landed at the place (the phone's or a typed address): the questions start at once with the map's own blocks in the
  // scene, to tap; OpenStreetMap's buildings, with their floors, follow when our map server answers
  // the answers' pictures (builder_pics.js) made ahead, one at a time, while the resident looks at the building, so a
  // question never waits for its pictures
  let warmed = false;
  function warm() {
    if (warmed || S.lat === null && S.step === 'where') return;
    // Luis, 15 Dec 2026: on a phone the pictures wait until the building is chosen, and come slower: the landing in
    // Google's 3D needs the phone's memory and its graphics chip, and the tap on the building came while they were made
    if (GL_PHONE && (S.step === 'where' || S.step === 'pick')) return;
    warmed = true;
    const todo = [...P3_OF.entries()].flatMap(([o, n]) => Object.keys(o).map((k) => [n, k]));
    ['flat', 'slope', 'cut', 'top', 'low', 'fill'].forEach((k) => todo.splice(4, 0, ['ground', k]));
    const one = () => { const t = todo.shift(); if (!t || !el.isConnected) return; try { p3img(t[0], t[1]); } catch (e) {} setTimeout(one, GL_PHONE ? 350 : 70); };
    setTimeout(one, 2500);
  }
  function landed(lat, lon, from, acc) {
    S.lat = lat; S.lon = lon; S.from = from; if (acc !== null && acc !== undefined) S.acc = acc;
    warm();
    list = []; chosen = -1; seeking = true; aerial = null; notHere = false;
    next('pick');  // first the scene learns the place (it still waits), then it takes the globe's map and shows it
    const g = GS; GS = null; if (g) g.stop(); STAGE.hold(false); show(true);
    el.classList.add('arrive'); setTimeout(() => el.classList.remove('arrive'), 1000);  // the questions glide in beside the building
    setTimeout(() => { if (PHONE.matches && el.isConnected && S.step === 'pick') el.scrollIntoView({block: 'start', inline: 'nearest', behavior: calm ? 'auto' : 'smooth'}); }, 1800);  // once the globe's box has its place
    ask('near', {lat, lon});
    STAGE.tiles(lat, lon, (L) => {
      if (S.step !== 'pick' || list.length || notHere) return;
      tileL = L; if (L.length) { list = joinTiles(srvL, L); chosen = -1; } else if (!pending.size) seeking = false;  // nothing chosen before a tap (Luis, 14 Dec 2026)
      show();
    });
  }
  // Luis, 14 Dec 2026: the choice keeps the shapes the map showed at the end of the flight (its own tiles, OpenStreetMap
  // data, up to 90 m): the server's whole outlines (OpenStreetMap, Overture, with floors) first, then each tile shape whose
  // middle lies in none of them. A tile cuts a building at its edge: those pieces are taken only where the server has none.
  let moveTo = null, srvL = [], tileL = [];
  function joinTiles(srv, tl) {
    const out = srv.slice();
    (tl || []).forEach((b) => { const c = centre(b.outline); if (!srv.some((x) => within(c[0], c[1], x.outline))) out.push(b); });
    return out.sort((x, y) => x.distance_m - y.distance_m);
  }
  function placed(r) {
    if (r.kind === 'street') { streetPic = r.street || null; fromMap(r.map); landFrom(r.land); if (SV_STEPS.includes(S.step)) show(); return; }  // D179, D181
    aerial = r.aerial || aerial; S.hh = r.hh || S.hh;
    const L = r.found ? (r.buildings || []).filter((b) => Array.isArray(b.outline) && b.outline.length > 2) : [];
    if (S.step === 'pick' && moveTo) {  // the buildings where the resident tapped: the place moves there, the one tapped chosen
      const to = moveTo; moveTo = null;
      if (L.length && L.some((b) => b.contains)) { S.lat = to[0]; S.lon = to[1]; srvL = L; tileL = STAGE.tilesNow(to[0], to[1]); list = joinTiles(L, tileL); chosen = firstOf(list); notHere = false; }
      seeking = false; show(); return;
    }
    if (S.step === 'pick' || S.step === 'where') {
      if (L.length && !notHere) { srvL = L; const was = chosen >= 0 && list[chosen] ? centre(list[chosen].outline) : null; list = joinTiles(L, tileL); chosen = was ? hit(list, was) : -1; }
      seeking = false;
      if (!list.length && r.reason === 'unavailable') msg = 'The map does not answer now. Choose a shape.';
      if (S.step === 'where') next('pick'); else show();
      return;
    }
    // the building was chosen from the map's blocks before our map server answered: its floors and year, if it knows them
    if (L.length && S.geo && S.lat !== null && S.formFrom === 'map') {
      const c = [(S.geo[1] - S.lon) * 111320 * Math.cos(S.lat * Math.PI / 180), (S.geo[0] - S.lat) * 110540], i = hit(L, c), b = L[i];
      if (b) {
        if (!S.mapYear && b.year_built) S.mapYear = b.year_built;
        if (!S.mapFloors && b.floors && S.step !== 'floors' && !S.trail.includes('floors')) {
          Object.assign(S, {mapFloors: b.floors, floorsFrom: b.floors_from || null, floors: Math.max(1, Math.min(MAX_FLOORS, b.floors)), floorsSaid: true});
          if (b.underground) S.under = Math.max(0, Math.min(MAX_UNDER, b.underground));
        }
        save(); show();
      }
    }
  }
  // a new outline: what was placed on the old one no longer means anything
  function outline(o) { Object.assign(S, {geo: null, hole: null, around: [], aroundH: [], formKey: null, mapFloors: null, floorsFrom: null, mapYear: null, floors: 1, floorsSaid: false, under: 0, floorUse: {}, tall: [], tallSaid: false, added: [], addedSaid: null}, PLACED(), o); on_(); }

  // D231: the floors above and under the ground, each with a large − and +
  function setFloors(up, down) {
    S.floors = Math.max(1, Math.min(MAX_FLOORS, up)); S.under = Math.max(0, Math.min(MAX_UNDER, down));
    S.added = S.added.filter((a) => a < S.floors); S.tall = S.tall.filter((a) => a < S.floors && a >= -S.under);
    Object.keys(S.floorUse).forEach((a) => { if (+a >= S.floors || +a < -S.under) delete S.floorUse[a]; });
    if (typeof S.level === 'number' && (S.level >= S.floors || S.level < -S.under)) { S.level = null; S.spot = null; }
    undone(); show();
  }
  const pages = {
    where() {
      page('Where is the building?', (typing
        ? `<form class="addrf"><input class="addr" type="text" enterkeyhint="search" autocomplete="street-address" aria-label="Street and city" placeholder="Street and city" maxlength="200" value="${esc(S.typed || '')}"><button type="submit" class="go" ${busy ? 'disabled' : ''}>Find</button></form>`
        : `<div class="grid">${pic('gps', I.here, 'I am there now')}${pic('type', I.type, 'Write the address')}</div>`)
        + `<button class="plain" data-k="skip">Skip</button><p class="small">Your place is sent to OpenStreetMap, a public map, and to an aerial and a street photo service, to find your building, and to the USGS earthquake catalogue. Experts see it only if you share it.</p>`);
      on((k) => {
        if (busy && k !== 'skip') return;
        if (k === 'skip') { busy = false; pending.clear(); list = []; seeking = false; next('pick'); }
        else if (k === 'type') { typing = true; show(); }
        else {
          if (!navigator.geolocation) { msg = 'This phone does not give its place here.'; show(); return; }
          if (!window.isSecureContext) { msg = 'This link cannot ask for your place (it is not a secure link). Write the address, or skip.'; show(); return; }
          busy = true; msg = 'Asking the phone…'; show();
          // the precise place first; indoors that often fails or is slow: then the network's place (as on the globe)
          const locate = (high) => navigator.geolocation.getCurrentPosition((p) => { busy = false; msg = ''; landed(p.coords.latitude, p.coords.longitude, 'phone', Math.round(p.coords.accuracy)); },
            (e) => { if (e.code !== 1 && high) { locate(false); return; } busy = false; msg = e.code === 1 ? 'The phone did not allow it. Write the address, or skip.' : 'The phone did not find its place. Write the address, or skip.'; show(); },
            high ? {enableHighAccuracy: true, timeout: 12000, maximumAge: 60000} : {enableHighAccuracy: false, timeout: 20000, maximumAge: 600000});
          locate(true);
        }
      });
      // D244: the phone keyboard's "Go" or "Search" key finds the address too (a form), not only the button
      const f_ = q.querySelector('.addrf');
      if (f_) {
        const inp = f_.querySelector('.addr'); if (!busy && !S.typed) setTimeout(() => inp.focus(), 60);
        f_.onsubmit = (e) => { e.preventDefault(); const t = inp.value.trim(); if (t.length < 3 || busy) return; S.typed = t; inp.blur(); ask('find', {text: t}); };
      }
    },
    pick() {
      if (list.length) {  // D229: the buildings stand in the scene; a tap there chooses one
        // Luis, 15 Dec 2026: the question says it all (no second line); the three boxes at the bottom of the screen, so
        // the picture keeps the most room; "not here" in red. The sources stay in the scene's (i)
        page(chosen < 0 ? 'Tap your building in the picture' : 'Is this your building?', `<button class="go" ${chosen < 0 ? 'disabled' : ''}>Yes, this one</button><button class="plain nothere" data-k="none">My building is not here</button>`);
        low();
        on(() => { list = []; seeking = false; notHere = true; show(); });
        go(() => {
          const b = list[chosen], c = centre(b.outline), move = (o) => o.map((p) => [p[0] - c[0], p[1] - c[1]]), others = list.filter((_, j) => j !== chosen);
          outline({geo: S.lat !== null ? [S.lat + c[1] / 110540, S.lon + c[0] / (111320 * Math.cos(S.lat * Math.PI / 180))] : null, outline: simple(move(b.outline)), around: others.map((o) => move(o.outline)), aroundH: others.map(stHeight), mapFloors: b.floors || null, floorsFrom: b.floors_from || null, mapYear: b.year_built, formFrom: 'map', floors: Math.max(1, Math.min(MAX_FLOORS, b.floors || 1)), under: Math.max(0, Math.min(MAX_UNDER, b.underground || 0)), floorsSaid: !!b.floors});
          // D179: Google's street picture of the chosen building, to show on the street and around questions
          streetPic = null; S.fromMap = null; S.street = null; S.touch = []; S.touchSaid = false;  /* D217: the new building's map answers replace these */ if (S.lat !== null) { const la = S.lat + c[1] / 110540, lo = S.lon + c[0] / (111320 * Math.cos(S.lat * Math.PI / 180)); B.ticket = Date.now() + Math.random(); pending.add(B.ticket); B.send('ask', {kind: 'street', lat: la, lon: lo, outline: S.outline, around: S.around, ticket: B.ticket}); }  // D181: and what is around it, from the map
        });
      } else if (seeking) {  // landed: the map's blocks come in a moment
        page('Tap your building', `<p class="lead3">${tr('Finding the buildings around you…')}</p><button class="plain" data-k="none">My building is not here</button>`);
        on(() => { seeking = false; notHere = true; show(); });
      } else {
        const art = (k) => pic0(rc(0, 0, 160, 120, '#eaf1f6', 'stroke="none"') + `<path fill-rule="evenodd" d="${FORMS[k].map((o) => 'M' + o.map((a) => (80 + a[0] * 5.4).toFixed(1) + ' ' + (60 - a[1] * 5.4).toFixed(1)).join('L') + 'z').join('')}" fill="${K.hi}" stroke-width="4"/>`);
        page('Which shape, seen by a bird?', `<div class="grid n${Object.keys(FORMS).length}">${Object.keys(FORMS).map((k) => pic(k, p3img('form', k) || art(k), FORM_WORDS[k])).join('')}</div>${unknown()}`);
        on((k) => { const f = FORMS[k] || FORMS.block; outline({outline: f[0], hole: f[1] || null, formFrom: k === 'unknown' ? 'unknown' : 'you', formKey: FORMS[k] ? k : null}); });
      }
    },
    ground() {  // D188: the slope and the ground in one question
      const L = Object.assign({}, GROUNDS, {fill: SOILS.fill});  // at most six: soft ground (wet or filled) is one answer
      S.land = [S.ground, S.soil].filter((k) => L[k]);
      const M = S.landMap, fromM = M && !S.landTouched && (M.ground || M.soil);
      const note = fromM ? `<p class="frommap">${tr(M.from.includes('elevation') ? 'Already marked from the map: elevation data and OpenStreetMap.' : 'Already marked from the map (OpenStreetMap).')}${M.grade !== null ? ' ' + trf('About {g} % slope around it.', {g: Math.round(M.grade * 100)}) : ''} ${tr('Check it, and change it if it is wrong.')}</p>` : '';
      page('Is the building on a slope or a hill? What is the ground like? Tap all', `${note}${set(L, S.land, 'ground')}<button class="go">${S.land.length ? (fromM ? 'It looks right' : 'Done') : 'None of these'}</button>${unknown()}`);
      on((k) => {
        S.landTouched = true;
        if (k === 'unknown') { S.ground = null; S.soil = null; dk('ground', true); on_(); return; }
        if (GROUNDS[k]) S.ground = S.ground === k ? null : k; else S.soil = S.soil === k ? null : k;
        show();
      });
      go(() => { dk('ground', false); on_(); });
    },
    age() { choose('How old is it?', AGES, 'age'); },  // two answers: built after or before 1980
    floors() {  // the drawing alone: + adds a floor, the − on a floor takes it away (a floor added by mistake too)
      page('How many floors does the building have?', `${facade(S, 'floors')}<button class="go">It looks right</button><p class="small">${S.mapFloors ? trf(S.floorsFrom === 'height' ? 'The map says {n} (from its height).' : 'The map says {n}.', {n: S.mapFloors}) + ' ' + tr('Change it if it is wrong.') + ' ' : ''}</p>`);
      taps((f) => {  // the drawing only: + over the roof or under the ground adds one, the − on a floor takes one away
        if (f === '+') setFloors(S.floors + 1, S.under); else if (f === '-') setFloors(S.floors, S.under + 1);
        else if (f[0] === 'x') { if (+f.slice(1) >= 0) setFloors(S.floors - 1, S.under); else setFloors(S.floors, S.under - 1); }
      });
      go(() => { S.floorsSaid = true; on_(); });
    },
    upper() { choose('How does it go up?', UPPERS, 'upper'); },
    frame() { choose('Which material carries the building?', FRAMES, 'frame'); },
    alarm() { several('Do you see one of these severe dangers? Tap all', ALARMS, 'alarm'); },  // D216: Enrique's red flags D1 to D8, in six pictures (red_flags.py)
    // D158: the expert's context (Enrique Corres Sojo, 30 Nov 2026), in drawings; none of it moves a level
    built() { choose('Who built it?', BUILDERS, 'built'); },
    people() { choose('How many people sleep or work here?', PEOPLE, 'people'); },
    flats() {  // D255: four pictures, not a number (D174); each keeps a number for the rule "more than 20 homes" (score.py MANY_HOMES)
      page('How many flats or homes are in the building?', set(FLATS, S.flatsBand) + unknown());
      on((k) => { const f = FLATS[k]; S.flats = f ? f[2] : null; S.flatsBand = f ? k : null; dk('flats', !f); on_(); });
    },
    others() { several('Are there more cracks? Where? Tap all', OTHERS, 'others'); },  // D189: asked first, after the building
    past() { several('What happened to the building? Tap all', PAST, 'past', () => { S.added = []; S.addedSaid = S.past.includes('added') ? 'yes' : null; }); },  // D188: with floors built on top and the ground floor opened up
    state() { several('How is it now? Tap all', STATES, 'state'); },
    level() {
      page('Where is the crack? Tap its floor', `${facade(S, 'level')}${unknown()}`);
      taps((f) => { setLevel(+f); show(); soon(on_); });  // only the floors drawn; they are changed in their own question
      on(() => { setLevel(null); on_(); });
    },
    side() { choose('Is the crack inside or outside?', SIDES, 'side'); },  // D213
    spot() {
      // D214: inside or outside decides where a tap may land: outside only on the outer walls, inside only in the building
      const only = S.side === 'inside' || S.side === 'outside' ? S.side : null;
      if (S.spot && only && (S.spot.kind === 'inside') !== (only === 'inside')) S.spot = null;
      const where_ = only === 'outside' ? 'Tap the outside wall where the crack is' : only === 'inside' ? 'Tap inside the building, where the crack is' : 'Tap where the crack is';
      const seg = `<div class="seg" role="group" aria-label="${tr('Is the crack inside or outside?')}">${Object.keys(SIDES).map((k) => `<button type="button" class="segb${S.side === k ? ' on' : ''}" data-side="${k}" aria-pressed="${S.side === k}">${tr(SIDES[k][0])}</button>`).join('')}</div>`;
      page(where_, `${seg}${planPage}${unknown()}`);
      q.querySelectorAll('[data-side]').forEach((b) => { b.onclick = () => { S.side = b.dataset.side; dk('side', false); show(); }; });  // D255: the drawing says it; a wrong tap gets its message
      planTap((x, y) => {
        const poly = floorPoly(S, S.level, S.outline), R = radius(poly), inBuilding = within(x, y, poly);
        if (only === 'inside' && !inBuilding) { msg = 'Inside, you said: tap inside the building.'; return; }
        const n = nearEdge(x, y, poly, only === 'outside' ? S.touch : []);
        if (only === 'inside') { msg = ''; S.spot = {x, y, kind: 'inside', street: false, touch: false}; return; }
        msg = '';
        if (only === 'outside' || !inBuilding || n.d < R * .16) {
          const p = poly[n.i], z = poly[(n.i + 1) % poly.length], L = Math.hypot(z[0] - p[0], z[1] - p[1]), c = Math.min(n.t, 1 - n.t) * L < R * .16, v = n.t < .5 ? p : z;
          S.spot = {x: c ? v[0] : n.x, y: c ? v[1] : n.y, kind: c ? 'corner' : 'outer wall', street: n.i === S.street, touch: S.touch.includes(n.i)};
        } else S.spot = {x, y, kind: 'inside', street: false, touch: false};
      }, {plain: true});
      on(() => { S.spot = null; on_(); });
    },
    end() {
      const who = (a) => `<em>${tr(a === 'map' ? 'from the map' : a === 'both' ? 'the map and you agree' : a === 'phone' ? "from the phone's place" : a === 'address' ? 'from the address' : a ? 'you said' : 'not known')}</em>`;
      const low = (t) => tr(t).toLowerCase(), list_ = (o, ks) => ks.filter((k) => o[k]).map((k) => low(o[k][0])).join('; '), c = B.crack, row = (t, v) => (v ? `<div class="pp-r"><dt>${tr(t)}</dt><dd>${v}</dd></div>` : ''), w1 = (o, k) => (o[k] ? low(o[k][0]) : '');
      const near = S.near.map((k) => low(NEARS[k][0]) + (typeof S.nearAt[k] === 'number' ? (S.nearAt[k] === S.street ? ' ' + tr('(street side)') : ' ' + trf('(side {n})', {n: S.nearAt[k] + 1})) : '')).join('; ');
      const spot = S.spot ? (S.spot.kind === 'inside' ? tr('inside the building') : tr(S.spot.kind) + (S.spot.street ? ', ' + tr('street side') : '') + (S.spot.touch ? ', ' + tr('side that touches another building') : '')) : '';
      const uses = Object.keys(FUSES).map((k) => { const f = Object.keys(S.floorUse).filter((i) => S.floorUse[i] === k).map(Number).sort((a, b) => a - b); return f.length ? low(FUSES[k][0]) + ': ' + f.map(floorName).join(', ') : ''; }).filter(Boolean).join('; ');
      const above = typeof S.level === 'number' && S.floorsSaid ? S.floors - 1 - S.level : null;
      // D176: one model with every answer in it, and one list of the answers under it, instead of five small cards
      const crack = c ? c.words : '';
      // Luis, 15 Dec 2026: the answers are not listed again here (the questions above show them, each with Change): only
      // what the map adds unasked is shown; the rest goes with the case (exportS), unseen.
      // D241: what was read from the map and open data when the building was chosen, not asked: shown as such, with
      // whether the resident kept it (the street side and the sides that touch are never asked, D212, D217)
      const FM = S.fromMap, LM = S.landMap, sideNo = (j) => trf('side {n}', {n: j + 1}), mapEm = (t) => `<em>${tr(t)}</em>`;
      const mapRows = (S.formFrom === 'map' ? row('Outline', tr('the building as OpenStreetMap draws it')) : '')
        + (FM ? row('Street side', FM.street !== null ? sideNo(FM.street) + (FM.street_m !== null ? ', ' + trf('street {n} m away', {n: FM.street_m}) : '') + ' ' + mapEm('OpenStreetMap') : tr('no street found within 40 m')) : '')
        + (FM ? row('Touches', (FM.touch.length ? trf(FM.touch.length > 1 ? '{n} sides' : '{n} side', {n: FM.touch.length}) + ': ' + FM.touch.map(sideNo).join(', ') : tr('stands alone')) + ' ' + mapEm('OpenStreetMap')) : '')
        + (FM && FM.close_m !== null ? row('Next building', trf('{n} m away, not touching', {n: FM.close_m}) + ' ' + mapEm('OpenStreetMap')) : '')
        + (FM ? row('Around', (FM.near.length ? FM.near.filter((k) => NEARS[k]).map((k) => low(NEARS[k][0])).join('; ') : tr('nothing found within 120 m')) + ' ' + mapEm('OpenStreetMap')) : '')
        + (LM && (LM.ground || LM.soil) ? row('Land', [w1(GROUNDS, LM.ground), LM.soil ? w1(SOILS, LM.soil) : ''].filter(Boolean).join('; ') + (LM.grade !== null ? ', ' + trf('about {g} % slope', {g: Math.round(LM.grade * 100)}) : '') + (LM.elevation_m !== null && LM.elevation_m !== undefined ? ', ' + trf('{n} m above the sea', {n: Math.round(LM.elevation_m)}) : '')
          + ' ' + mapEm(LM.from.includes('elevation') ? 'elevation data' : 'OpenStreetMap') + (S.landTouched ? ' ' + mapEm('changed by you') : '')) : '')
        + (S.mapFloors ? row('Floors', String(S.mapFloors) + ' ' + mapEm(S.floorsFrom === 'height' ? 'from its height on the map' : 'OpenStreetMap') + (S.floorsSaid && S.floors !== S.mapFloors ? ` <em>${trf('you said {n}', {n: S.floors})}</em>` : '')) : '')
        + (S.mapYear ? row('Built', String(S.mapYear) + ' ' + mapEm('OpenStreetMap')) : '')
        + (S.hh ? row('People a home', trf('{s} in {c} (UN {y})', {s: S.hh.size, c: S.hh.country, y: S.hh.year}) + (typeof S.flats === 'number' ? ', ' + trf('about {n} people', {n: Math.ceil(S.flats * S.hh.size)}) : '')) : '');
      // the building's passport: six facts in tiles, then each part as a list; then the camera, glowing
      const red = (S.alarm || []).length, fact = (t, v, sub, tone) => `<div class="pp-f${tone ? ' ' + tone : ''}"><span>${tr(t)}</span><b>${v}</b>${sub ? `<i>${sub}</i>` : ''}</div>`;
      const facts = [
        fact('Floors', S.floorsSaid ? String(S.floors) : '—', S.under ? trf('and {n} underground', {n: S.under}) : S.floorsSaid ? tr('above the ground') : tr('Not known')),
        fact('Homes', FLATS[S.flatsBand] ? FLATS[S.flatsBand][3] : typeof S.flats === 'number' ? String(S.flats) : '—', ''),
        fact('Built', S.age === 'fresh' ? tr('after 1980') : S.age === 'old' ? tr('before 1980') : '—', S.mapYear ? trf('(the map says {n})', {n: S.mapYear}) : ''),
        fact('Carried by', FRAMES[S.frame] ? esc(tr(FRAMES[S.frame][0])) : '—', ''),
        fact('Red flags', red ? String(red) : tr('None'), red ? tr('an expert looks first') : S.alarmSaid ? tr('none seen') : '', red ? 'bad' : ''),
        fact('The crack', typeof S.level === 'number' ? esc(levelWords(S)) : '—', S.side ? esc(w1(SIDES, S.side)) : ''),
      ].join('');
      const sent = photoState !== 'none';
      const cam = sent
        ? (photoState === 'sending'
          ? `<div class="shot-st" role="status"><span class="spin"></span><b>${tr('Sending the photos…')}</b><i>${tr('About a minute. The answer appears under this card.')}</i></div>`
          // Luis, 15 Dec 2026: sent is green, with a tick that draws itself (once; later pictures of the card keep it still)
          : `<div class="shot-st ok${okDrawn ? '' : ' draw'}" role="status"><span class="okmark" aria-hidden="true"><svg viewBox="0 0 52 52"><path d="M15 27.5l7.5 7.5L38 19"/></svg></span><b>${tr(photoState === 'done' ? 'Your answer is below' : 'Both photos sent')}</b>${photoState === 'done' ? '<button class="plain" data-k="toanswer">See the answer ↓</button><button class="go another" type="button" data-k="another">' + tr('Report another crack in this building') + '</button>' : `<span class="okbar"><i></i></span><i>${tr('Reading them…')} ${tr('About a minute. The answer appears under this card.')}</i>`}</div>`)
        : `<button class="shoot" type="button" data-k="shoot"><span class="lens"><svg width="38" height="38" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M4 8h3l2-3h6l2 3h3v11H4z"/><circle cx="12" cy="13" r="3.6"/></svg></span><b>${tr('Photograph the crack')}</b><i>${tr('Two photos: close with a card, then from 5 m')}</i></button>
          <label class="opt"><input type="checkbox" data-o="share" ${shareOn ? 'checked' : ''}> ${tr("Share with the experts' wall")}</label>
          <label class="opt"><input type="checkbox" data-o="where" ${whereOn ? 'checked' : ''} ${shareOn ? '' : 'disabled'}> ${tr('Share where it is (only experts see it, on their map)')}</label>
          <p class="small">${tr('By taking the photos you agree: you took them, they show no faces, house numbers or addresses, and they are analysed in memory, not saved.')}</p>`;
      if (photoState !== 'sending' && sent && !okDrawn) { okDrawn = true; }
      page('This is your building', `<div class="pp"><div class="pp-facts">${facts}</div>${mapRows ? `<details class="pp-sec" open><summary>${tr('From the map, not asked')}</summary><dl>${mapRows}</dl></details>` : ''}</div>
        <button class="plain" data-k="again">Start again</button>${cam}`);  // Start again before the photos (Luis, 12 Dec 2026)
      q.querySelectorAll('[data-o]').forEach((x) => { x.onchange = () => { if (x.dataset.o === 'share') { shareOn = x.checked; if (!shareOn) whereOn = false; } else whereOn = x.checked; show(); }; });
      on((k) => {
        if (k === 'shoot') { shoot(); return; }
        if (k === 'toanswer') { toAnswer(); return; }
        if (k === 'another') { anotherCrack(); return; }
        again(false);
      });
    },
  };
  // the two photos (builder_cam.js): sent one by one as they are taken (second_look.py reads them), the answer after both
  let photoState = 'none', shareOn = false, whereOn = false, okDrawn = false;
  // UX round (14 Dec 2026): one more crack in the same building: the building's answers stay, the crack's are asked
  // again (its floor, inside or outside, its place), then the two photos. The last answer goes from the page.
  const CRACK_KEYS = ['level', 'side', 'spot', 'part', 'start'], CRACK_SAID = ['nearby', 'since'];
  function anotherCrack() {
    CRACK_KEYS.forEach((k) => { S[k] = null; });
    CRACK_SAID.forEach((k) => { S[k] = []; S[k + 'Said'] = false; });
    S.dunno = (S.dunno || []).filter((k) => !CRACK_KEYS.includes(k));
    S.trail = S.trail.filter((k) => !['level', 'side', 'spot', 'end'].includes(k)); S.skip = (S.skip || []).filter((k) => !['level', 'side', 'spot'].includes(k));
    S.step = 'level'; photoState = 'none'; okDrawn = false; finished = false; B.keep('building', null); B.crack = null;
    B.send('photo', {reset: true, ticket: Date.now() + Math.random()});
    save(); show(true);
  }
  // Luis, 15 Dec 2026: the photos sent, the page goes straight to the scan of the photo (loading.py), which fills the
  // screen; the answer then comes in at that same place (toAnswer)
  function toWait() { let tries = 0; const go_ = () => { const w = document.querySelector('.sl-wait'); if (w) w.scrollIntoView({block: 'center', behavior: calm ? 'auto' : 'smooth'}); else if (tries++ < 80) setTimeout(go_, 250); }; go_(); }
  function toAnswer() { let tries = 0; const go_ = () => { const t = document.getElementById('ph-results'); if (t) t.scrollIntoView({block: 'start', behavior: calm ? 'auto' : 'smooth'}); else if (tries++ < 40) setTimeout(go_, 300); }; go_(); }
  // UX round (14 Dec 2026): without a connection the photos wait on the phone and go when it is back; a line says so
  const waiting = [];
  // 15 Dec 2026: two photos sent in the same moment (both chosen at once in the gallery) reached the server as one,
  // the second, and the page waited for photo 1 forever: each photo now goes 900 ms after the one before, as the demo's
  let photoQ = Promise.resolve();
  const sendPhoto = (p) => { photoQ = photoQ.then(() => { B.send('photo', p); return new Promise((ok) => setTimeout(ok, 900)); }); };
  function sendWhenOnline(p) { if (navigator.onLine === false) { waiting.push(p); offline(); return; } sendPhoto(p); }
  function offline() { msg = navigator.onLine === false ? tr('No connection. Your answers stay on this phone; the photos are sent when the connection is back.') : ''; if (S.step === 'end' || msg) show(); }
  addEventListener('offline', offline);
  addEventListener('online', () => { while (waiting.length) sendPhoto(waiting.shift()); offline(); });
  function shoot() {
    if (!finished) { finished = true; B.keep('building', exportS()); }
    const id = 'c' + Date.now().toString(36);
    if (B.demoCam) {  // D245: the two prepared photos, read on the server; the answer comes as after the camera
      photoState = 'sending'; show();
      [1, 2].forEach((n, i) => setTimeout(() => B.send('photo', {n, data: '', demo: true, id, share: shareOn, where: shareOn && whereOn, ticket: Date.now() + Math.random()}), 300 + i * 900));
      setTimeout(() => { photoState = 'reading'; show(); }, 1500);
      return;
    }
    STAGE.pause(true);  // Luis, 15 Dec 2026: the 3D scene rests while the camera is open
    // Luis, 15 Dec 2026: card: the card's width over the photo's short side where it fits, from the team's Barcelona photos
    // (photo 1: 6.9 to 15.5 % on 24 photos; photo 2: 5.5 to 28 % on the 6 where the card is found); illustrative until calibrated
    camShoot([{title: 'The crack, close', how: 'Put a bank card flat beside the crack, its number covered. Come close: about 70 cm away, the length of an arm. The brackets find the card and turn blue when it fits.', card: [.07, .11, .16]},
      {title: 'The whole element', how: 'Step back until the whole column, beam or wall is in the picture, the card still on it. The brackets find the card and turn blue when it fits.', card: [.05, .10, .30], loupe: true}],
    (n, data) => { photoState = 'sending'; sendWhenOnline({n, data, id, share: shareOn, where: shareOn && whereOn, ticket: Date.now() + Math.random()}); },
    () => { photoState = 'reading';  // the scene rests on while the photos are read (Luis, 15 Dec 2026)
      show(); toWait(); },
    (n) => { if (n > 0) { photoState = 'reading'; show(); } else STAGE.pause(false); });
  }
  function exportS() {
    const keys = 'lat lon from outline hole street ground soil use blocks age under base upper roof frame stairs level room side spot nexts kind built front deep people core made part start flats flatsBand stairsn hh dunno touch'.split(' '), o = {version: 4};
    keys.forEach((k) => { o[k] = S[k] ?? null; });
    ['has', 'past', 'state', 'alarm', 'near', 'touch', 'tall', 'posts', 'others', 'nearby', 'since'].forEach((k) => { o[k] = S[k + 'Said'] ? S[k] : null; });
    return Object.assign(o, {accuracy_m: S.acc ?? null, outline_from: S.formFrom, floors: S.floorsSaid ? S.floors : null, floors_map: S.mapFloors, floors_from: S.floorsFrom ?? null, year_map: S.mapYear ?? null, around: S.around, floor_use: S.floorUse, near_at: S.nearAt, added: S.added, added_said: S.addedSaid, to_scale: false, said_by: 'resident', from_map: S.fromMap || null, land_map: S.landMap ? Object.assign({}, S.landMap, {said: S.landTouched ? 'changed' : 'map'}) : null, land_said: S.landMap ? (S.landTouched ? 'changed' : 'map') : null}, S.past.includes('openfloor') && !S.base ? {base: 'open'} : {}, S.past.includes('added') ? {added_said: 'yes'} : {});  // D188: from 'what happened'
  }
  let allOpen = false;
  function show(moved) {  // D229: the list of the questions answered, the open one, and the scene beside them
    el.classList.toggle('lite', !isDark()); el.lang = LANG;  // the language, for hyphens
    diagLive(S.step); warm();
    if (beforeK !== S.step) { before = JSON.parse(JSON.stringify(S)); beforeK = S.step; }
    let h = '', ch = -1;
    const phone = PHONE.matches, open = `<section class="qc now${moved ? ' fresh' : ''}" data-s="${S.step}"><div class="q"></div></section>`;
    if (phone) {  // the phone: the open question first, under the building; the answers under it
      let n = 0;
      pathSteps().forEach((k) => {
        if (k === S.step) return;
        const c = chapterOf(k); if (c !== ch) { ch = c; h += `<p class="qch"><span>${FLOW[c][0]}</span></p>`; }
        h += line(k); n += 1;
      });
      // Luis, 15 Dec 2026: the answers folded under one bar, opened with a tap (the screen stays for the question)
      h = open + (n ? `<details class="qall"${allOpen ? ' open' : ''}><summary><span class="qa-i" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="M9 6h11M9 12h11M9 18h11M4 6h.01M4 12h.01M4 18h.01"/></svg></span><span class="qa-t"><b>${tr('Your answers')}</b><em>${trf('{n} answers · tap to check or change', {n})}</em></span></summary><div class="qall-in">${h}</div></details>` : '');
    } else pathSteps().forEach((k) => {
      const c = chapterOf(k);
      if (c !== ch) { ch = c; h += `<p class="qch"><span>${FLOW[c][0]}</span></p>`; }
      h += k === S.step ? open : line(k);
    });
    // D239: on the phone the answered card scrolls up and away while the next one rises from below: one scroll, no new page
    const old = moved && phone && !calm && el.classList.contains('staged') ? qs.querySelector('.qc.now') : null, or = old && old.getBoundingClientRect();
    qs.innerHTML = tint(h);
    if (old && or.height > 20 && or.bottom > 0) {
      const gh = old.cloneNode(true); gh.classList.remove('fresh');
      Object.assign(gh.style, {position: 'fixed', left: or.left + 'px', top: or.top + 'px', width: or.width + 'px', margin: 0, zIndex: 6, pointerEvents: 'none', transition: 'transform .75s cubic-bezier(.4,0,.2,1),opacity .6s'});
      el.appendChild(gh); requestAnimationFrame(() => requestAnimationFrame(() => { gh.style.transform = 'translateY(-48vh) scale(.96)'; gh.style.opacity = '0'; }));
      setTimeout(() => gh.remove(), 900);
    }
    q = qs.querySelector('.qc.now .q') || qs;
    const qa = qs.querySelector('.qall'); if (qa) qa.addEventListener('toggle', () => { allOpen = qa.open; });
    el.classList.toggle('at-end', S.step === 'end');  // no room kept under the last card: the photo's scan follows at once
    qs.querySelectorAll('.qc.done').forEach((b) => {
      b.onclick = () => edit(b.dataset.s);
      b.onmouseenter = b.onfocus = () => STAGE.hot(b.dataset.s); b.onmouseleave = b.onblur = () => STAGE.hot(hotK);
    });
    (pages[S.step] || pages.where)(); paint(); save();
    STAGE.step(S.step === 'end' ? 0 : noOf(S.step), total());
    STAGE.labels(labelItems(), hotK);
    STAGE.focus(S.step === 'where' ? 'pick' : S.step);  // D239: each question its own shot (builder_stage.js SHOTS)
    const was = el.classList.contains('staged'); el.classList.toggle('staged', !STAGE.held);
    const now = qs.querySelector('.qc.now'), to = () => now.isConnected && (phone ? el : now).scrollIntoView({block: 'start', inline: 'nearest', behavior: calm ? 'auto' : 'smooth'});
    if (moved && now && !STAGE.held) { requestAnimationFrame(to); if (!was) setTimeout(to, 950); }  // again once the scene has its size
  }
  if (!pages[S.step] || (S.step === 'pick' && !S.outline)) { S.step = 'where'; S.trail = []; }
  // D219: the way in is the wall's globe (builder_globe.js): share the location, the globe flies down to it. The
  // drone film of D207 to D211 (builder_intro.js) is no longer the start.
  // D220: first the Second Look film (once a session, started by a scroll or a double tap), then the globe
  // D229: landed, the globe's map stays and becomes the scene (STAGE.adopt); until then the scene waits
  const start = S.step === 'where' && !S.trail.length;
  if (start) STAGE.hold(true);
  show();
  const free = () => { GS = null; STAGE.hold(false); };
  const globe = (hidden) => { if (S.step === 'where' && !S.trail.length && !GS) GS = globeStart(el, {
    place: (lat, lon, acc) => landed(lat, lon, 'phone', acc),  // down at the phone's place: tap the building at once
    find: (text) => ask('find', {text}),  // D219: typed on the globe: where it is, then it flies there too
    skip: () => { free(); busy = false; pending.clear(); list = []; seeking = false; next('pick'); },
    adopt: (box, map) => STAGE.adopt(box, map), prime: (map, lat, lon) => STAGE.prime(map, lat, lon), diag: slDiag}, {hidden}); };
  // the globe is made at once, under the crack's film, so it is there when the film's light fades and grows out of it
  if (start) { globe(true); if (!intro(el, () => GS && GS.reveal())) GS && GS.reveal(); }
  if (!start) warm();  // back on the page in the middle of the questions
  return B;
}
