"""Class demo web page: phone page at /, live wall at /?wall=<key>, a result's own page at /?wall=<key>&item=<n>,
QR at /?qr. With a bank card in the photo the crack is measured in mm (Luis's measurement, D41 to D46).
Specs: spec/features/class_demo.md, spec/features/app_measure.md.

Start it with src/app/launch.py (the team's fixed ngrok link and QR); on its own, for a local check:
    py -m streamlit run src/app/second_look.py
"""

import base64
import html
import io
import json
import os
import re
import sys
import threading
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components
import torch

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))
from app.theme import FONT, ICONS, MODE_JS, MONO, REVEAL_CSS, THEME_CSS, label, phone_css, said, scan_frame, state, wall_css  # dark concrete look (D82)
from app.logo import LOGO_CSS, logo_title
from app import crack_view  # the crack to explore: zoom, drag, loupe (D83)
from app import result_blocks as blocks  # the result in reading order (D115 to D122)
from app.inbox import INBOX, start as start_inbox
from segmentation.learn import current_model, recall
from app.core import (NOT_A_SAFETY_CHECK, RISK_TABS, WAITING, WAITING_SHORT, risk_group, ConsentMissing, PhotoRejected, Wall,
                      analyse, analyse_element, make_qr, wall_key_ok)
from element.predict import load as load_element_model
from quality.scene import load as load_scene_model
from element.spalling import load as load_spalling_model
from measure.card import TILT_OK_DEG, TILT_RETAKE_DEG
from segmentation.decide import CRACK, UNSURE
from segmentation.train import load_checkpoint
from triage.element_rule import UNSURE as UNSURE_ELEMENT
from triage.matrix import ELEMENTS, PATTERN_NAMES

MODEL = ROOT / "models" / "unet_crack.pt"
PUBLIC_URL = os.environ.get("SECOND_LOOK_URL", "")
WALL_KEY = os.environ.get("SECOND_LOOK_WALL_KEY", "")
ELEMENT_KEYS = {"unknown": None, **{name: key for key, name in ELEMENTS.items()}}
NOT_SURE_HELP = "The app is not sure, so an expert must check it."  # D287
ELEMENT_WORDS = {"column": "Column", "beam": "Beam", "wall": "Wall", "others": "Not an element", "unsure": "Unsure"}
WALL_GALLERY_COLUMNS = 6  # photos per row in an opened collection
MODEL_LINE = ("Model: U-Net crack segmentation, ResNet-34 encoder (crack model v5), trained on 19,357 photos: public crack "
              "close-ups, building concrete with crack masks, brick walls without cracks, and the EPFL photos of "
              "buildings cracked by earthquakes, plus written rules for the statement, plus bank-card measurement in mm"
              )  # update with models/unet_crack.pt (D48, D100: v4's 12,477 + 6,511 EPFL building + 369 EPFL lab tiles)

STYLE = "<style>" + THEME_CSS + LOGO_CSS + """
/* no "Made with Streamlit" line */
footer, .stApp footer, [data-testid="stFooter"], [class*="viewerBadge"], a[href*="streamlit.io"] { display: none !important; }
[data-testid="stMainMenuPopover"] div:has(> button[title="Copy version to clipboard"]) { display: none !important; }
/* the QR page: the code alone, centred, as large as the screen allows */
.qr-alone { position: fixed; inset: 0; display: flex; align-items: center; justify-content: center; z-index: 50;
            background: #07080a; }
.qr-alone img { height: 80vh; max-width: 90vw; object-fit: contain; background: #ffffff; padding: 2vh;
                border-radius: 24px; box-shadow: 0 0 80px rgba(34, 211, 238, 0.25); }  /* a QR scans on white */
/* wall: one tab per risk level with its counter, a glowing cyan line under the opened one */
.stApp .st-key-gh-tabs { gap: 8px; border-bottom: 1px solid var(--gh-border); margin-bottom: 16px; }
.stApp .st-key-sl-views { justify-content: center; }  /* D227: To review, Confirmed; their look in theme.py */
.stApp .sl-confirmed { border: 1px solid var(--gh-border); border-left: 4px solid var(--c, #8b949e); border-radius: 8px;
  padding: 10px 14px; margin: 6px 0 10px; display: flex; flex-direction: column; gap: 4px; }
.stApp .sl-conf-level { font-weight: 700; font-size: 16px; }
.stApp .st-key-gh-tabs .stButton button, .stApp .st-key-gh-tabs .stButton button[kind="primary"],
.stApp .st-key-gh-tabs [data-testid="stBaseButton-primary"] {
    background: transparent !important; border: none !important; border-bottom: 2px solid transparent !important;
    border-radius: 0 !important; box-shadow: none !important; min-height: 52px; padding: 0 12px; margin-bottom: -1px;
    color: var(--gh-muted) !important; backdrop-filter: none !important; }
.stApp .st-key-gh-tabs .stButton button p { font-size: 15px; font-weight: 700 !important; color: var(--gh-muted) !important; transition: color .18s ease; }
.stApp .st-key-gh-tabs .stButton button:hover p, .stApp .st-key-gh-tabs .stButton button:hover p * { color: #2f81f7 !important; }  /* as the view buttons */
.stApp .st-key-gh-tabs .stButton button:hover { border-bottom-color: var(--gh-border) !important;
    background: transparent !important; box-shadow: none !important; transform: none !important; }
.stApp .st-key-gh-tabs .stButton button[kind="primary"],
.stApp .st-key-gh-tabs [data-testid="stBaseButton-primary"] { border-bottom-color: var(--gh-tab) !important;
    box-shadow: 0 10px 18px -12px rgba(34, 211, 238, 0.9) !important; }
.stApp .st-key-gh-tabs .stButton button[kind="primary"] p,
.stApp .st-key-gh-tabs [data-testid="stBaseButton-primary"] p { font-weight: 700; color: var(--gh-fg) !important; }
.stApp .st-key-gh-tabs button code { display: inline-block; min-width: 20px; margin-left: 6px; padding: 0 6px;
    font-family: """ + MONO + """ !important; font-size: 12px; font-weight: 600; line-height: 20px; text-align: center; color: var(--gh-fg) !important;
    background: rgba(255, 255, 255, 0.08) !important; border-radius: 2em; }
.stApp .st-key-gh-tab-Category-3 .stButton button p::before { content: ""; display: inline-block; width: 10px; height: 10px; border-radius: 50%; margin-right: 8px; background: #f85149; box-shadow: 0 0 8px #f85149; vertical-align: 1px; }
.stApp .st-key-gh-tab-Not-sure-yet .stButton button p::before { content: ""; display: inline-block; width: 10px; height: 10px; border-radius: 50%; margin-right: 8px; background: #b180d7; box-shadow: 0 0 8px #b180d7; vertical-align: 1px; }
.stApp .st-key-gh-tab-Category-2 .stButton button p::before { content: ""; display: inline-block; width: 10px; height: 10px; border-radius: 50%; margin-right: 8px; background: #e5a50a; box-shadow: 0 0 8px #e5a50a; vertical-align: 1px; }
.stApp .st-key-gh-tab-Category-1 .stButton button p::before { content: ""; display: inline-block; width: 10px; height: 10px; border-radius: 50%; margin-right: 8px; background: #86c5ff; box-shadow: 0 0 8px #86c5ff; vertical-align: 1px; }
/* D155, D230: the cases at a glance, one quiet line under the map; no boxes, so nothing looks like a button */
.stApp .kpi { display: flex; flex-wrap: wrap; justify-content: flex-start; gap: 4px 22px; margin: 2px 0 18px; font-size: 12.5px; }
.stApp .kpi-cell { position: relative; display: inline-flex; align-items: baseline; gap: 6px; color: var(--gh-muted);
    cursor: default; transition: opacity .18s ease; }
.stApp .kpi-cell b { font-family: -apple-system, BlinkMacSystemFont, "SF Pro Display", "Segoe UI", "Noto Sans", Helvetica, Arial, sans-serif; font-size: 14px; font-weight: 700;
    font-variant-numeric: tabular-nums; color: var(--k, var(--gh-fg)); }
.stApp .kpi-cell span { color: var(--gh-fg); }
.stApp .kpi-cell small { display: none; }
/* on hover: the cases in it */
.stApp .kpi-pop { display: none; position: absolute; top: calc(100% + 6px); left: 0;
    z-index: 30; min-width: 220px; max-width: 360px; max-height: 260px; overflow: auto; padding: 8px 10px;
    border-radius: 10px; background: var(--gh-canvas); border: 1px solid var(--gh-border);
    box-shadow: 0 8px 24px rgba(0,0,0,.18); font-size: 12px; color: var(--gh-fg); white-space: normal; }
.stApp .kpi-pop i { display: block; font-style: normal; color: var(--gh-muted); margin-bottom: 4px; }
.stApp .kpi-pop em { display: block; font-style: normal; padding: 2px 0; }
.stApp .kpi-pop em::before { content: ""; display: inline-block; width: 8px; height: 8px; border-radius: 50%;
    margin-right: 6px; background: var(--c, var(--gh-muted)); }
.stApp .kpi-cell:hover .kpi-pop { display: block; }
/* D231: the risk matrix while the pointer rests on a case; under the card or the row, over what follows */
.stApp [class*="st-key-card-"] [data-testid="stElementContainer"]:has(.mx-pop) { position: absolute !important; left: 0;
    top: calc(100% - 6px); height: 0; z-index: 60; pointer-events: none; margin: 0; }
/* on a row: at the row's right end, rising up from it, so the rows below stay readable */
.stApp [class*="st-key-card-"]:has(.wo-row) [data-testid="stElementContainer"]:has(.mx-pop) { left: auto !important;
    right: 8px; top: auto !important; bottom: 8px; width: max-content !important; max-width: none !important;
    height: auto !important; overflow: visible !important; }
.stApp [class*="st-key-card-"]:has(.wo-row) [data-testid="stElementContainer"]:has(.mx-pop) * { overflow: visible; }
.stApp .mx-pop { display: none; filter: drop-shadow(0 12px 28px rgba(0,0,0,.22)); }
.stApp [class*="st-key-card-"]:hover .mx-pop { display: block; animation: mx-in .18s ease .25s both; }
@keyframes mx-in { from { opacity: 0; transform: translateY(-4px); } to { opacity: 1; transform: none; } }
.stApp .app-said { font-size: 11.5px; font-weight: 400; color: var(--gh-muted); margin-left: 8px; }
.stApp .app-said.big { display: block; margin: -4px 0 8px; font-size: 13px; }
.stApp .wo-tech { display: flex; flex-wrap: wrap; gap: 4px 6px; margin: 0 0 8px; font-family: -apple-system, BlinkMacSystemFont, "SF Pro Display", "Segoe UI", "Noto Sans", Helvetica, Arial, sans-serif;
    font-size: 12.5px; font-variant-numeric: tabular-nums; }
.stApp .wo-tech span { padding: 2px 8px; border-radius: 6px; background: var(--gh-subtle); border: 1px solid var(--gh-border); color: var(--gh-fg); }
.stApp .wo-tech sub { font-size: 0.75em; }
.stApp .st-key-gh-tabs .stButton button p { font-size: 17px !important; }
.stApp .st-key-gh-tabs button code { font-size: 14px !important; min-width: 28px !important; line-height: 24px !important; }
.stApp [class*="st-key-gh-tab-"] .stButton button p::before { width: auto !important; height: auto !important; border-radius: 0 !important;
    background: none !important; box-shadow: none !important; font-size: 15px; vertical-align: 0 !important; }
.stApp .st-key-gh-tab-Category-3 .stButton button p::before { content: "▲" !important; color: #f85149; }
.stApp .st-key-gh-tab-Not-sure-yet .stButton button p::before { content: "?" !important; color: #b180d7; font-weight: 800; }
.stApp .st-key-gh-tab-Category-2 .stButton button p::before { content: "◆" !important; color: #e5a50a; }
.stApp .st-key-gh-tab-Category-1 .stButton button p::before { content: "●" !important; color: #86c5ff; }
/* Category 3 by waiting time (review 28 Nov), a work-order list for a wide screen */
.stApp .wo-stats { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 12px; margin: 4px 0 18px; }
.stApp .wo-stat { position: relative; padding: 16px 18px; border-radius: 14px; background: var(--gh-canvas);
    border: 1px solid var(--gh-border); overflow: hidden; }
.stApp .wo-stat::before { content: ""; position: absolute; left: 0; top: 0; bottom: 0; width: 4px; background: var(--band, var(--gh-accent)); }
.stApp .wo-stat b { display: block; font-size: 34px; font-weight: 700; line-height: 1.05; color: var(--band, var(--gh-fg)); }
.stApp .wo-stat span { display: block; font-size: 14px; font-weight: 600; color: var(--gh-fg); margin-top: 4px; }
.stApp .wo-stat small { display: block; font-size: 12px; color: var(--gh-muted); margin-top: 2px; }
.stApp .wo-head { display: flex; align-items: center; gap: 8px; margin: 18px 0 8px; font-size: 13px; font-weight: 700;
    letter-spacing: .1em; text-transform: uppercase; color: var(--band); }
.stApp .wo-head::before { content: ""; width: 8px; height: 8px; border-radius: 50%; background: var(--band); box-shadow: 0 0 10px var(--band); }
.stApp .wo-head span { font-weight: 500; letter-spacing: 0; text-transform: none; color: var(--gh-muted); }
.stApp .wo-row { display: grid; grid-template-columns: 120px minmax(0, 1fr) 240px; gap: 18px; align-items: center;
    padding: 12px 16px 12px 12px; border-radius: 14px; background: var(--gh-canvas); border: 1px solid var(--gh-border);
    border-left: 4px solid var(--band); margin: 0 0 10px; transition: transform .2s ease, border-color .2s ease, box-shadow .2s ease; }
.stApp [class*="st-key-card-"]:hover .wo-row { transform: translateY(-2px); border-color: var(--band); box-shadow: 0 12px 28px rgba(0,0,0,.3); }
.stApp .wo-row img { width: 120px; height: 84px; object-fit: cover; border-radius: 10px; display: block; }
.stApp .wo-id { font-family: -apple-system, BlinkMacSystemFont, "SF Pro Display", "Segoe UI", "Noto Sans", Helvetica, Arial, sans-serif; font-size: 12px; color: var(--gh-muted); display: flex; gap: 6px; align-items: center; }
.stApp .wo-title { font-size: 17px; font-weight: 700; color: var(--gh-fg); margin: 2px 0 6px; }
.stApp .wo-pills { display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 6px; }
.stApp .wo-pills .pill { font-size: 12px; padding: 2px 10px; border-radius: 999px; border: 1px solid var(--gh-border-strong); color: var(--gh-fg);
    max-width: 420px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.stApp .wo-pills .pill.prio { border-color: var(--band); color: var(--band); font-weight: 600; }
.stApp .st-key-wo-picks { display: grid !important; grid-template-columns: repeat(auto-fit, minmax(190px, 1fr)); gap: 12px !important; margin: 4px 0 18px; }
.stApp .st-key-wo-picks .wo-stat { height: 100%; cursor: pointer; transition: transform .2s ease, border-color .2s ease; }
.stApp .st-key-wo-picks [class*="st-key-card-pick-"]:hover .wo-stat { transform: translateY(-2px); border-color: var(--band); }
.stApp .wo-stat.on { border-color: var(--band, var(--gh-accent)); box-shadow: 0 0 0 1px var(--band, var(--gh-accent)) inset; }
.stApp .wo-pills .pill.red { border-color: #f85149; color: #f85149; font-weight: 600; }
.stApp .wo-meta { display: flex; flex-wrap: wrap; gap: 4px 16px; font-size: 12.5px; color: var(--gh-muted); }
.stApp .wo-age { text-align: right; }
.stApp .wo-age-t { display: block; font-size: 15px; font-weight: 700; color: var(--band); }
.stApp .wo-bar { height: 4px; border-radius: 2px; background: var(--gh-border); margin: 8px 0 6px; overflow: hidden; }
.stApp .wo-bar i { display: block; height: 100%; background: var(--band); border-radius: 2px; }
.stApp .wo-age-s { font-size: 11.5px; color: var(--gh-muted); }
@media (max-width: 900px) { .stApp .wo-stats { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .stApp .wo-row { grid-template-columns: 90px minmax(0, 1fr); } .stApp .wo-age { grid-column: span 2; text-align: left; }
  .stApp .wo-row img { width: 90px; height: 70px; } }
.stApp [class*="st-key-gh-tab-"] { gap: 0 !important; min-width: 250px; flex: 0 1 auto !important; }
/* wall: each shared result is a card; a see-through button over it opens the result over the wall (D77) */
.stApp .st-key-gh-cards { display: grid !important; grid-template-columns: repeat(auto-fill, minmax(190px, 1fr));
                          gap: 16px !important; }
.stApp [class*="st-key-card-"] { position: relative; gap: 0 !important; }
/* D263: the button is as wide as its card or row, whatever width Streamlit gives it: a click anywhere opens the case */
.stApp [class*="st-key-open-item-"] { position: absolute !important; inset: 0; z-index: 61; margin: 0 !important;
    width: 100% !important; max-width: none !important; height: 100% !important; }
.stApp [class*="st-key-open-item-"] *:has(button), .stApp [class*="st-key-open-item-"] button {
    display: block; width: 100% !important; max-width: none !important; height: 100% !important; cursor: pointer; }
.stApp [class*="st-key-open-item-"] button { opacity: 0; }
.stApp .wall-photo { position: relative; display: block; border: 1px solid var(--gh-border); border-radius: 16px;
                     overflow: hidden; background: var(--gh-canvas); color: var(--gh-fg);
                     transition: transform .25s cubic-bezier(.2, .8, .2, 1), border-color .25s ease, box-shadow .25s ease; }
/* on hover the card lifts and the logo's scan frame locks onto the photo */
.stApp .wall-photo .pic::after { content: ""; position: absolute; inset: 10px; pointer-events: none; opacity: 0;
    transform: scale(1.08); transition: opacity .25s ease, transform .25s cubic-bezier(.2, .8, .2, 1);
    background: """ + scan_frame(size="18px") + """; background-repeat: no-repeat; }
.stApp [class*="st-key-card-"]:hover .wall-photo { transform: translateY(-4px); border-color: rgba(34, 211, 238, 0.55);
    box-shadow: 0 18px 40px rgba(0, 0, 0, 0.5), 0 0 30px rgba(34, 211, 238, 0.15); }
.stApp [class*="st-key-card-"]:hover .wall-photo .pic::after { opacity: 1; transform: scale(1); }
/* a result opened over the wall: the wall blurred and light, the crack sharp, a window beside it (D77) */
.stApp .st-key-sl-overlay { position: fixed !important; inset: var(--sl-head, 0px) 0 0 0; z-index: 999990; display: flex !important;
    align-items: center; justify-content: center; padding: 4vh 3vw; background: rgba(5, 7, 10, 0.6);
    backdrop-filter: blur(14px) brightness(0.8); -webkit-backdrop-filter: blur(14px) brightness(0.8);
    animation: sl-fade .35s ease both; }
@keyframes sl-fade { from { opacity: 0; } to { opacity: 1; } }
/* D195: the case slides in under the name, which stays: the crack rises in, the analysis comes from the right */
.stApp .st-key-sl-stage > [data-testid="stElementContainer"] { animation: sl-rise .55s cubic-bezier(.2, .8, .2, 1) both; }
.stApp .st-key-sl-window { animation: sl-side .6s cubic-bezier(.2, .8, .2, 1) .08s both; }
@keyframes sl-rise { from { opacity: 0; transform: translateY(28px) scale(.985); } to { opacity: 1; transform: none; } }
@keyframes sl-side { from { opacity: 0; transform: translateX(48px); } to { opacity: 1; transform: none; } }
@media (prefers-reduced-motion: reduce) { .stApp .st-key-sl-overlay, .stApp .st-key-sl-window,
  .stApp .st-key-sl-stage > [data-testid="stElementContainer"] { animation: none; } }
.stApp .st-key-sl-backdrop { position: absolute !important; inset: 0; margin: 0 !important; }
.stApp .st-key-sl-backdrop .stButton, .stApp .st-key-sl-backdrop button { width: 100% !important;
    height: 100% !important; opacity: 0; cursor: zoom-out; }
.stApp .st-key-sl-stage { position: relative; z-index: 1; width: min(1600px, 100%); flex-wrap: nowrap !important;
    align-items: center !important; gap: 24px !important; }
.stApp .st-key-sl-stage > [data-testid="stElementContainer"] { flex: 0 1 58%; min-width: 0; }
.stApp iframe { border: none; color-scheme: dark; border-radius: 18px; background: #050607; }
.stApp .sl-crack { background: var(--gh-solid); border: 1px solid rgba(34, 211, 238, 0.35); border-radius: 18px;
    overflow: hidden; box-shadow: 0 30px 80px rgba(0, 0, 0, 0.6), 0 0 40px rgba(34, 211, 238, 0.12); }
.stApp .sl-crack img { width: 100%; max-height: 70vh; object-fit: contain; display: block; }
.stApp .sl-crack .meta { display: flex; flex-wrap: wrap; gap: 4px; align-items: center; padding: 8px 12px;
    border-top: 1px solid var(--gh-border); font-size: 12px; color: var(--gh-muted); }
.stApp .sl-crack .num { font-size: 14px; font-weight: 600; color: var(--gh-fg); margin-right: 4px; }
.stApp .st-key-sl-window { flex: 1 1 42%; min-width: 0; max-height: 80vh; overflow-y: auto; overscroll-behavior: contain;
    background: rgba(16, 19, 24, 0.96); border: 1px solid var(--gh-border-strong); border-radius: 22px; padding: 8px 28px 28px;
    box-shadow: 0 30px 80px rgba(0, 0, 0, 0.6); }
.stApp .st-key-sl-close { position: sticky; top: 0; z-index: 6; align-self: flex-end; margin-bottom: -40px; }
.stApp .st-key-sl-close button { min-height: 32px; padding: 0 10px; }
.stApp .st-key-sl-window .d-title { margin-top: 0; padding-right: 48px; }
/* D171: the case fills the laptop's screen, on black: the crack large on the left (zoom and drag it there), the
   analysis on the right, each scrolling on its own */
@media (min-width: 801px) {
  .stApp .st-key-sl-overlay { padding: 0; background: #fff; backdrop-filter: none; -webkit-backdrop-filter: none;
      align-items: stretch; justify-content: stretch; }
  .stApp .st-key-sl-stage { width: 100%; height: calc(100vh - var(--sl-head, 0px)); gap: 0 !important; align-items: stretch !important; }
  .stApp .st-key-sl-stage > [data-testid="stElementContainer"] { flex: 0 0 62%; height: calc(100vh - var(--sl-head, 0px)); overflow: hidden; }
  .stApp .st-key-sl-stage > [data-testid="stElementContainer"] > div,
  .stApp .st-key-sl-stage > [data-testid="stElementContainer"] iframe { height: calc(100vh - var(--sl-head, 0px)) !important; border-radius: 0 !important; }
  .stApp .st-key-sl-stage .sl-crack { height: calc(100vh - var(--sl-head, 0px)); border-radius: 0; border: 0; box-shadow: none; display: flex; flex-direction: column; background: #fff; }  /* D196: the crack on white */
  .stApp .st-key-sl-stage .sl-crack img { flex: 1; max-height: none; min-height: 0; }
  .stApp .st-key-sl-window { flex: 1 1 38%; height: calc(100vh - var(--sl-head, 0px)); max-height: calc(100vh - var(--sl-head, 0px)); border-radius: 0; border: 0;
      border-left: 1px solid rgba(255, 255, 255, 0.12); background: #000; padding: 18px 34px 48px; box-shadow: none; }
}
@media (max-width: 800px) {
  .stApp .st-key-sl-overlay { align-items: flex-start; overflow-y: auto; padding: 16px; }
  .stApp .st-key-sl-stage { flex-direction: column !important; }
  .stApp .st-key-sl-window { max-height: none; } }
.stApp .wall-photo .pic { position: relative; background: #000000; }
.stApp .wall-photo .pic img { width: 100%; display: block; }
.stApp .wall-photo .pic img.inset { position: absolute; right: 8px; bottom: 8px; width: 36%; border: 1px solid rgba(255, 255, 255, 0.6);
                                    border-radius: 8px; box-shadow: 0 6px 16px rgba(0, 0, 0, 0.6); }
.stApp .wall-photo .meta { display: flex; flex-wrap: wrap; gap: 4px; align-items: center; padding: 8px 12px;
                           border-top: 1px solid var(--gh-border); font-size: 12px; color: var(--gh-muted); }
.stApp .wall-photo .num { font-family: """ + MONO + """; font-size: 13px; font-weight: 600; color: var(--gh-fg); margin-right: 4px; }
.stApp .map-countries { display: flex; flex-wrap: wrap; gap: 8px 10px; align-items: center; margin: 10px 0 4px; font-size: 15px; }
.stApp .map-countries b { color: var(--gh-fg); margin-right: 4px; }
.stApp .map-countries span { border: 1px solid var(--gh-border-strong); border-radius: 999px; padding: 5px 12px; color: var(--gh-fg); }
.stApp .map-countries small { color: var(--gh-muted); margin-left: 4px; }
.stApp .map-countries span.here { border: 2px solid var(--c); color: var(--c); font-weight: 700; transition: all .4s; }
.stApp .map-countries span.here small { color: var(--c); font-weight: 700; }
.stApp .gh-blank { padding: 56px 32px; text-align: center; color: var(--gh-muted); font-size: 15px;
                   border: 1px dashed var(--gh-border-strong); border-radius: 18px; background: var(--gh-subtle); }
.stApp .gh-footer { margin-top: 48px; padding-top: 16px; border-top: 1px solid var(--gh-border); font-family: """ + MONO + """;
                    font-size: 11.5px; line-height: 1.6; color: var(--gh-muted); }
/* phone page: one line, three tips, then the photo (D83: less text) */
.stApp .lead { font-size: 22px; font-weight: 600; letter-spacing: -0.015em; margin: 0 0 14px; }
.stApp .lead-s { font-size: 15px; color: var(--gh-muted); margin: 0 0 8px; }
.stApp .tips { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 8px; margin: 0 0 18px; }
.stApp .tips > span { padding: 12px; border-radius: 14px; background: var(--gh-subtle); border: 1px solid var(--gh-border);
                      font-size: 12.5px; line-height: 1.35; color: var(--gh-muted); }
.stApp .tips svg { display: block; width: 100%; height: 64px; margin: 0 0 8px; color: var(--gh-accent); }
.stApp .tips b { display: block; font-size: 15px; color: var(--gh-accent); margin-bottom: 2px; }
@media (max-width: 480px) { .stApp .tips { grid-template-columns: 1fr; } .stApp .tips > span { display: flex; gap: 12px;
                            align-items: center; } .stApp .tips svg { flex: 0 0 76px; width: 76px; height: 46px; margin: 0; }
                            .stApp .tips b { display: inline; } }
/* D115: exposed steel first; D121: what to do now */
.stApp .sl-alert { margin: 0 0 14px; padding: 14px 16px; border-radius: 16px; background: rgba(127, 29, 29, 0.55);
                   border: 1px solid #f87171; font-size: 15px; line-height: 1.4; }
.stApp .sl-alert b { color: #fecaca; }
.stApp .sl-alert.cause { background: rgba(67, 20, 7, 0.55); border-color: #fb923c; }
.stApp .sl-alert.cause b { color: #fed7aa; }
.stApp ul.todo { margin: 4px 0 6px; padding-left: 20px; font-size: 15px; line-height: 1.45; }
.stApp ul.todo li { margin: 0 0 6px; }
.stApp ul.todo.told, .stApp ul.todo.told li { color: var(--gh-danger) !important; }
/* everything that is not the answer, folded away */
.stApp details.more { margin: 8px 0 0; border: 1px solid var(--gh-border); border-radius: 16px; background: var(--gh-subtle); }
.stApp details.more > summary { cursor: pointer; padding: 12px 16px; font-size: 14px; font-weight: 600; color: var(--gh-fg);
                                list-style: none; }
.stApp details.more > summary::-webkit-details-marker { display: none; }
.stApp details.more > summary::before { content: "＋"; color: var(--gh-accent); margin-right: 8px; }
.stApp details.more[open] > summary::before { content: "－"; }
.stApp details.more > :not(summary) { margin: 0 16px 16px; }
/* phone page: the measurement and the element, in one bordered grid */
.stApp .m-head { font-family: """ + MONO + """; font-size: 12px; font-weight: 600; letter-spacing: 0.14em;
                 text-transform: uppercase; color: var(--gh-accent); margin: 32px 0 10px; padding-bottom: 8px;
                 border-bottom: 1px solid var(--gh-border); }
.stApp .m-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 1px; margin: 8px 0 12px;
                 background: var(--gh-border); border: 1px solid var(--gh-border); border-radius: 16px; overflow: hidden; }
.stApp .m-grid > div { background: var(--gh-solid); padding: 14px 16px; }
.stApp .m-grid > div:last-child:nth-child(odd) { grid-column: span 2; }
.stApp .m-lab { font-family: """ + MONO + """; font-size: 11px; letter-spacing: 0.08em; text-transform: uppercase;
                color: var(--gh-muted); }
.stApp .m-val { font-size: 22px; font-weight: 600; color: var(--gh-fg); line-height: 1.3; font-variant-numeric: tabular-nums; }
.stApp .m-sub { font-size: 12px; color: var(--gh-muted); }
.stApp .m-red { color: var(--gh-danger); }
.stApp .m-line { font-size: 14px; color: var(--gh-fg); margin: 4px 0; }
</style>"""

DETAIL_STYLE = """<style>
/* a result's own page: title with its number, a state pill, glass boxes */
.block-container { max-width: 100% !important; padding: 2rem clamp(16px, 3vw, 48px) 2rem !important; }
.stApp a.d-back { font-size: 14px; }
.stApp .d-title { font-size: 34px; font-weight: 600; letter-spacing: -0.02em; line-height: 1.2; color: var(--gh-fg); margin: 8px 0; }
.stApp .d-num { color: var(--gh-muted); font-weight: 400; margin-left: 10px; font-family: -apple-system, BlinkMacSystemFont, "SF Pro Display", "Segoe UI", "Noto Sans", Helvetica, Arial, sans-serif; font-size: 0.7em; }
.stApp .d-meta { display: flex; gap: 8px; align-items: center; flex-wrap: wrap; padding-bottom: 16px; margin-bottom: 24px;
                 border-bottom: 1px solid var(--gh-border); }
.stApp .d-meta p { margin: 0; color: var(--gh-muted); }
.stApp .d-hero { border-bottom: 1px solid var(--gh-border); padding-bottom: 16px; margin-bottom: 16px; }
.stApp .d-hero .d-val { font-size: 48px; letter-spacing: -0.03em; color: #ffffff; }
.stApp .d-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 16px 24px; margin-bottom: 16px; }
.stApp .d-lab { font-family: -apple-system, BlinkMacSystemFont, "SF Pro Display", "Segoe UI", "Noto Sans", Helvetica, Arial, sans-serif; font-size: 11px; letter-spacing: 0.08em; text-transform: uppercase; color: var(--gh-muted); }
.stApp .d-val { font-size: 26px; font-weight: 600; color: var(--gh-fg); line-height: 1.25; font-variant-numeric: tabular-nums; }
.stApp .d-unit { font-size: 0.6em; font-weight: 400; color: var(--gh-muted); margin-left: 2px; }
.stApp .d-sub { font-size: 12px; color: var(--gh-muted); }
.stApp .d-red { color: var(--gh-danger); }
.stApp .d-none { font-size: 16px; font-weight: 600; color: var(--gh-danger); margin: 0 0 4px; }
.stApp .d-line { font-size: 14px; color: var(--gh-fg); }
.stApp .d-words .d-val { font-size: 16px; }  /* words (element, type, level), not numbers */
.stApp .d-note { font-size: 12px; color: var(--gh-muted); margin: 6px 0; }
.stApp .d-views { display: grid; grid-template-columns: repeat(auto-fit, minmax(160px, 1fr)); gap: 12px; }
/* D195: in the Heatmaps tab each picture the panel's full width, one under the other, whole (never cropped) */
.stApp .sl-heat .d-views { grid-template-columns: 1fr; gap: 18px; }
.stApp .st-key-sl-window [role="tablist"] { flex-wrap: wrap; row-gap: 4px; }  /* every tab name in view */
/* D195: the case's title, level and tab names stay at the top of the panel while its content scrolls under them */
.stApp .st-key-sl-window [data-testid="stLayoutWrapper"]:has(> .st-key-sl-casehead) { position: sticky; top: calc(-1 * var(--sl-pad, 0px));
    padding-top: var(--sl-pad, 0px);
    z-index: 4; background: var(--sl-win-bg, #000); }
.stApp .st-key-sl-window [role="tablist"] { position: sticky; top: calc(var(--sl-ch, 0px) - var(--sl-pad, 0px)); z-index: 4;
    background: var(--sl-win-bg, #000); }
.stApp .st-key-sl-window .stTabs, .stApp .st-key-sl-window [data-baseweb="tabs"] { overflow: visible !important; }
.stApp .sl-heat .d-views img { width: 100%; height: auto; max-height: none; object-fit: contain; display: block; }
.stApp .gh-h { font-family: -apple-system, BlinkMacSystemFont, "SF Pro Display", "Segoe UI", "Noto Sans", Helvetica, Arial, sans-serif; font-size: 12px; font-weight: 600; letter-spacing: 0.14em;
               text-transform: uppercase; color: var(--gh-accent); margin: 32px 0 10px; padding-bottom: 8px;
               border-bottom: 1px solid var(--gh-border); }
@media (max-width: 800px) { .stApp .d-title { font-size: 24px; } .stApp .d-hero .d-val { font-size: 32px; } }
</style>"""


def _box(title: str, body: str) -> str:
    """GitHub's bordered panel with a grey header row."""
    return f'<div class="Box"><div class="Box-header">{title}</div><div class="Box-body">{body}</div></div>'


@st.cache_resource
def shared():
    """The crack model, one GPU lock, one wall, the element model (D53) and the scene model (D54) for every visitor
    of this run; the last two are None when their file is missing."""
    device = "cuda" if torch.cuda.is_available() else "cpu"
    out = (load_checkpoint(current_model(), device), device, threading.Lock(), Wall(),
           load_element_model(device=device), load_scene_model(device=device), load_spalling_model(device=device))
    model, _, gpu, wall, element_model, scene_model, spalling_model = out
    start_inbox(wall, model, device, gpu, element_model, scene_model, spalling_model,
                inbox=Path(os.environ.get("SECOND_LOOK_INBOX") or INBOX),  # when the inbox folder exists
                parts_loader=parts_model)  # SAM 3.1, the same copy as the phone page, loaded on first use
    return out


@st.cache_resource(show_spinner="Loading SAM 3.1 (about 10 s, once)...")
def parts_model():
    """SAM 3.1 for the part the crack lies on (D70); None when its weights are not on this laptop."""
    from element.parts import load_parts_model
    return load_parts_model()


# Line sketches for the three tips on the phone page (D84): drawn here in SVG, no image files, in the scan colour.
_SVG = ('<svg viewBox="0 0 120 72" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" '
        'stroke-linejoin="round" aria-hidden="true">')
_CRACK = '<path d="M{x} 8 l-4 12 l6 8 l-5 12 l4 10 l-3 14"/>'
TIP_SKETCHES = {
    # the phone held close to the wall, a short distance between them
    "close": _SVG + '<path d="M84 4 V68 M84 14 l8 -8 M84 30 l8 -8 M84 46 l8 -8 M84 62 l8 -8"/>'
             + '<rect x="22" y="18" width="20" height="36" rx="4"/><path d="M29 49 h6"/>'
             + '<path d="M32 64 H82 M32 60 v8 M82 60 v8" stroke-width="1.5"/>'
             + '<path d="M44 36 h4 m4 0 h4 m4 0 h4 m4 0 h4 m4 0 h4" stroke-width="1.5" opacity="0.6"/></svg>',
    # a card flat beside the crack, its number covered
    "card": _SVG + _CRACK.format(x=40) + '<rect x="56" y="22" width="44" height="28" rx="4"/>'
            + '<rect x="62" y="38" width="26" height="6" rx="1" fill="currentColor" stroke="none" opacity="0.6"/>'
            + '<rect x="62" y="28" width="9" height="7" rx="1.5" stroke-width="1.5"/></svg>',
    # the frame filled with wall and crack; a window outside it, crossed out
    "wall": _SVG + '<path d="M14 16 V6 H24 M70 6 H80 V16 M80 56 V66 H70 M24 66 H14 V56"/>'
            + _CRACK.format(x=50) + '<g opacity="0.6"><rect x="90" y="20" width="22" height="26" rx="2"/>'
            + '<path d="M101 20 V46 M90 33 H112"/></g><path d="M88 52 L114 14" stroke-width="2.5"/></svg>',
}


@st.cache_resource
def _reveal():
    """D160: the wall's pictures rise and fade in as they scroll into view (theme.REVEAL_JS)."""
    import streamlit.components.v2 as components_v2
    from app.theme import REVEAL_JS
    return components_v2.component("sl_reveal", js=REVEAL_JS, isolate_styles=False)


def _mode_watcher():
    import streamlit.components.v2 as components_v2
    return components_v2.component("sl_mode_watch", js=MODE_JS, isolate_styles=False)


@st.cache_resource
def _builder(stamp: tuple):
    """The drawing's component; `stamp` (its files' times) makes a change of the drawing show without a restart."""
    from app import builder
    return builder.component()


@st.cache_resource
def _case(stamp: tuple):
    from app import building_view
    return building_view.component()


def building_case(entry) -> None:
    """The building the resident drew, first in a case's window (D151); nothing when none was drawn."""
    b = getattr(entry, "building", None)
    if not b:
        return
    from app import building_view
    _case(building_view.stamp())(key=f"sl_case_{entry.number}",
                                 data={"view": True, "b": b, "crack": building_view.crack_words(entry.stats),
                                       "demo": _demo_words(entry) or None, "worse": building_view.worse_side(b),
                                       "code": building_view.code_note(b),
                                       "quake": building_view.quake_lines(entry.stats)})


@st.fragment
def case_tabs(entry, number: int) -> None:
    """D273, D275: under the category, four buttons with a symbol: the risk matrix (open), the element, the heatmaps and
    the building. One is open at a time, and only that one is drawn; every number is behind one small line at the end."""
    from app import case_panel
    heat = _views_html(entry) + _steps_html(entry)  # D195: shown large

    def more() -> None:
        from app.engineer_reading import app_side_html
        from triage.crack_types import gallery_html
        st.markdown(tech_line(_edited(entry, live=True)), unsafe_allow_html=True)  # D155: every number in one line
        with st.expander("How the app read it", icon=":material/psychology:"):
            st.markdown(app_side_html(entry), unsafe_allow_html=True)  # D164, D165, D167: the element first
        with st.expander("Every number, the place and the answers", icon=":material/list_alt:"):
            st.markdown(_window_html(entry), unsafe_allow_html=True)
        with st.expander("Crack types and how they fail", icon=":material/timeline:"):  # D167, this case's type first
            st.markdown(gallery_html((entry.stats.get("triage") or {}).get("pattern")), unsafe_allow_html=True)
        with st.expander("Your own reading" + (" ✓" if _rated(entry) else ""), icon=":material/edit_note:"):
            reading_form(entry)

    def element() -> None:
        crack_on = ((entry.stats.get("photo2") or {}).get("crack_on_element") or {}).get("found")
        clean = getattr(entry, "photo2_clean", None)
        st.markdown(case_panel.element(entry.stats, entry.photo2 if crack_on or not clean else clean, entry.parts_img,
                                       bool(crack_on)), unsafe_allow_html=True)
        knock_sound(entry)

    draw = {"matrix": lambda: matrix_tab(entry), "element": element, "more": more}
    if getattr(entry, "building", None):
        draw["building"] = lambda: building_case(entry)
    if heat:
        draw["heat"] = lambda: st.markdown(f'<div class="sl-heat">{heat}</div>', unsafe_allow_html=True)
    key = f"cc_tab_{number}"
    opened = st.session_state.get(key) if st.session_state.get(key) in draw else "matrix"
    with st.container(key=f"cc-tabs-{number}"):
        for k, name, icon in case_panel.TABS:
            if k in draw:
                with st.container(key=f"cc-tab-{k}{'-on' if k == opened else ''}-{number}"):
                    st.button(name, key=f"cct_{k}_{number}", icon=icon, width="stretch",
                              on_click=st.session_state.__setitem__, args=(key, k))
    draw[opened]()
    if opened != "more":  # D275: no long text in the four; the numbers stay one tap away
        st.button("All the numbers", key=f"cct_more_{number}", icon=":material/list_alt:",
                  on_click=st.session_state.__setitem__, args=(key, "more"))


def matrix_tab(entry) -> None:
    """D231: the matrix the app used, as a picture, and the expert's own points. Changing one point makes his
    level, by the written rule (triage.score.level_of), the case's main level; the app's stays beside it."""
    from app import case_panel, matrix_edit, matrix_view
    t = entry.stats.get("triage") or {}
    sc, case, n = t.get("score") or {}, _case_of(entry), entry.number
    row = _matrix_edits().get(case)
    keys = {k: f"mx_{k}_{n}" for k in matrix_edit.KEYS}

    def app_value(k):
        r = sc.get(k)
        return r[1] if r else None  # a range starts at its worst

    def changed():
        pts = {k: st.session_state.get(keys[k]) for k in matrix_edit.KEYS}
        if any(v is None for v in pts.values()):
            return
        now = _matrix_edits().get(case)
        if pts == (now["points"] if now else {k: app_value(k) for k in matrix_edit.KEYS}):
            return  # D282: leaving the tab calls this too; nothing was tapped, so nothing is the expert's
        same = all(sc.get(k) and sc[k][0] == sc[k][1] == pts[k] for k in matrix_edit.KEYS)
        if same:
            matrix_edit.undo(case, n)
        else:
            matrix_edit.save(case, n, pts, t.get("level"))
        st.session_state.pop("_matrix_now", None)
        st.session_state.pop(f"cc_pick_{n}", None)  # D273: the category follows the points again
        st.session_state["_mx_changed"] = True  # D252: the row redraws alone; the title above must follow

    def back():
        matrix_edit.undo(case, n)
        st.session_state.pop("_matrix_now", None)
        st.session_state.pop(f"cc_pick_{n}", None)
        for k in keys.values():
            st.session_state.pop(k, None)
        st.session_state["_mx_changed"] = True

    if st.session_state.pop("_mx_changed", False):
        st.rerun(scope="app")

    pts = row["points"] if row else None
    d = _edited(entry, live=True)
    st.markdown('<p class="cc-hint">Click a number to change the points.</p>', unsafe_allow_html=True)  # D285
    with st.container(key="cc-matrix"):  # D273: one row per part: what the app read, and its points to tap
        for k, name in matrix_view.PARTS:
            if keys[k] not in st.session_state:
                st.session_state[keys[k]] = pts[k] if pts else app_value(k)
            with st.container(key=f"cc-row-{k}-{n}", horizontal=True):
                st.markdown(case_panel.part(k, d, pts[k] if pts else None), unsafe_allow_html=True)
                st.segmented_control(f"{k} · {name}", list(matrix_edit.SCALE[k]), key=keys[k], on_change=changed,
                                     label_visibility="collapsed", width="content",
                                     format_func=lambda v, k=k: f"+{v}" if k == "C" and v > 0 else str(v))
        row = _matrix_edits().get(case)
        st.markdown(case_panel.total(entry.stats, row["points"] if row else None), unsafe_allow_html=True)
    if row:
        st.button("Back to the app's points", key=f"mx_back_{n}", icon=":material/undo:", on_click=back)


def reading_form(entry) -> None:
    """The expert's own reading in Enrique's order, beside the app's level (D158)."""
    from app import engineer_reading
    engineer_reading.form(entry, (entry.stats.get("triage") or {}).get("level") or entry.statement)


def knock_sound(entry) -> None:
    """D152: a demo case's knock, to hear, with the written guess; a resident's own recording is never kept."""
    wav = getattr(entry, "knock_wav", None)
    if not wav:
        return
    from app.questions import knock_guess
    g = knock_guess(entry.stats.get("tap"))
    from app import case_panel
    with st.container(key=f"cc-knock-{entry.number}"):  # D275: with the element, one drawing and one word
        st.markdown(case_panel.sound(g), unsafe_allow_html=True)
        st.audio(wav, format="audio/wav")


def _building_line(entry) -> str:
    from app import building_view
    return building_view.line(getattr(entry, "building", None))


def wall_entries() -> list:
    """The cases of the wall's view (D227): To review the ones the expert has not confirmed, Confirmed the others."""
    from app import confirm
    return confirm.split(_set_entries(), _case_of, _confirmed(), wall_view())


def wall_view() -> str:
    """D227: "review" (To review) or "confirmed" (Confirmed), kept in the link as &view=confirmed."""
    from app.confirm import CONFIRMED, REVIEW
    return CONFIRMED if st.query_params.get("view") == CONFIRMED else REVIEW


def _confirmed() -> dict:
    """D227: the expert's confirmations, read again only when the file changed."""
    from app import confirm
    c = st.session_state.get("_confirmed_now")
    if c is None or c[0] != confirm.stamp():
        c = (confirm.stamp(), confirm.active())
        st.session_state["_confirmed_now"] = c
    return c[1]


def _matrix_edits() -> dict:
    """D231: the expert's own matrix points, read again only when the file changed."""
    from app import matrix_edit
    c = st.session_state.get("_matrix_now")
    if c is None or c[0] != matrix_edit.stamp():
        c = (matrix_edit.stamp(), matrix_edit.active())
        st.session_state["_matrix_now"] = c
    return c[1]


def engineer_level(e) -> str | None:
    """D231: the level from the expert's matrix points, or None when he has not changed them."""
    return (_matrix_edits().get(_case_of(e)) or {}).get("level")


def _case_of(e) -> str:
    from app.engineer_reading import case_id
    return case_id(e.thumb)


def group_of(e) -> str | None:
    """The tab a case is on: the app's level (D78), or in Confirmed the expert's level (D227)."""
    if wall_view() == "confirmed":
        return (_confirmed().get(_case_of(e)) or {}).get("level")
    return engineer_level(e) or risk_group(e.stats)  # D231: his matrix points move it to his level


def _set_entries() -> list:
    """The wall's results; with &set=real in the link only the real ones: residents' own photos and the team's demo
    cases, no simulated residents (D152)."""
    es = shared()[3].entries()
    if st.query_params.get("set") == "real":
        es = [e for e in es if not e.stats.get("test")]  # a simulated resident at a demo place is still a test (D254)
    elif st.query_params.get("set") == "demo":  # population C alone: the six labelled cases
        es = [e for e in es if getattr(e, "demo", None) and not e.stats.get("test")]
    return es


def _demo_words(entry) -> str:
    d = getattr(entry, "demo", None) or {}
    return ", ".join(x for x in (d.get("city"), d.get("country")) if x)


# The drawing's page (10 Dec 2026): the name's bar is the top of the page, nothing above it and nothing to pull down
# past it; white, from edge to edge. Behind the questions the 3D scene is the background; under it the page is white
# (in dark mode its own dark colour, plain). The style blocks before the bar take no room.
_BAR = 'html:root .stApp.stApp [data-testid="stElementContainer"]:has(.gh-header)'
BUILD_PAGE_CSS = (
    "<style>"
    "html, body, .stApp [data-testid='stMain'], .stApp [data-testid='stAppViewContainer'] { overscroll-behavior-y: none; }"
    ".stApp .block-container.block-container.block-container { max-width: 1440px; padding-top: 0 !important; }"
    ".stApp [data-testid='stVerticalBlock'] > [data-testid='stElementContainer']"
    ":has(~ [data-testid='stElementContainer'] .gh-header) { position: absolute; }"
    f"{_BAR} {{ width: 100vw !important; max-width: none !important; margin: 0 0 0 calc(50% - 50vw) !important;"
    " padding: 0 max(16px, env(safe-area-inset-right)) 0 max(16px, env(safe-area-inset-left)) !important;"
    " box-sizing: border-box; }"
    "html:not([data-sl-mode='dark']), html:not([data-sl-mode='dark']) body { background: #ffffff !important; }"
    "html:not([data-sl-mode='dark']) .stApp.stApp { background: #ffffff !important; background-image: none !important; }"
    f"html:not([data-sl-mode='dark']) {_BAR.replace('html:root ', '')} {{ background: #ffffff !important;"
    " backdrop-filter: none !important; -webkit-backdrop-filter: none !important; }"
    "html[data-sl-mode='dark'] .stApp.stApp { background-image: none !important; }"
    f"html[data-sl-mode='dark'] {_BAR.replace('html:root ', '')} {{ backdrop-filter: none !important;"
    " -webkit-backdrop-filter: none !important; background: var(--gh-page) !important; }"
    ".stApp [class*='st-key-ph-'] { max-width: 640px; margin-left: auto; margin-right: auto }"
    "</style>")
# D253: the engineers' wall's look (wall_look.py, D252) on the resident's page, so the two read as one site: its fonts,
# the word mark in a floating white bar at the top left, the page's light teal
_FLOAT = _BAR.replace('html:root', 'html.sl-float:root')
_SANS = '"Inter Wall", -apple-system, "Segoe UI", Helvetica, Arial, sans-serif'
BUILD_LOOK_CSS = (
    "<style>"
    f".stApp, .stApp p, .stApp li, .stApp span:not([data-testid='stIconMaterial']), .stApp label, .stApp button p {{ font-family: {_SANS}; }}"
    f"{_BAR} {{ background: none !important; padding: 12px 12px 6px !important; }}"
    f"{_BAR} .gh-header {{ height: 56px; padding: 0 20px !important; box-sizing: border-box; background: var(--gh-solid, #fff);"
    " border: 1px solid var(--gh-border, #e1e3e6); border-radius: 10px; box-shadow: 0 1px 2px rgba(17,18,19,.10), 0 8px 24px rgba(17,18,19,.12); }"
    f"{_BAR} .gh-header .logo {{ font-family: {_SANS}; font-size: 24px; font-weight: 700; letter-spacing: -.02em; }}"
    "html:not([data-sl-mode='dark']), html:not([data-sl-mode='dark']) body, html:not([data-sl-mode='dark']) .stApp.stApp {"
    " background: #eaf1f1 !important; }"
    "html:not([data-sl-mode='dark']) .stApp.stApp { background-image: radial-gradient(60vw 46vw at 104% 4%, rgba(12,154,171,.10), transparent 70%),"
    " radial-gradient(46vw 40vw at -8% 62%, rgba(12,154,171,.07), transparent 70%) !important; background-attachment: fixed !important; }"
    "html .stApp [data-testid='stHeader'] { display: none; }"  # D255: no menu for the resident
    # Luis, 15 Dec 2026: the scan of the sent photo fills the screen, in the middle; the answer comes in at its place
    ".stApp .sl-wait { min-height: calc(100dvh - 24px); display: flex; flex-direction: column; justify-content: center; }"
    ".stApp .sl-wait .ph { height: 52dvh; }"
    # Luis, 15 Dec 2026: the knock is a card with a button look, not a bare drop-down line
    "html:root .stApp .st-key-sl-knock [data-testid='stExpander'] details { background: var(--solid, #fff); border: 1px solid #cfd8de;"
    " border-radius: 14px; box-shadow: 0 1px 2px rgba(17,18,19,.08), 0 6px 18px rgba(17,18,19,.08); overflow: hidden; }"
    "html:root .stApp .st-key-sl-knock [data-testid='stExpander'] summary { min-height: 56px; padding: 10px 16px; font-weight: 600;"
    " font-size: 16px; }"
    "html:root .stApp .st-key-sl-knock [data-testid='stExpander'] summary [data-testid='stIconMaterial'] { color: #0c9aab; }"
    "html:root .stApp .st-key-sl-knock [data-testid='stExpander'] summary:active { background: rgba(12,154,171,.08); }"
    ".stApp .st-key-sl-after-lang { display: none; }"
    "html[data-sl-rtl] .stApp [class*='st-key-ph-'], html[data-sl-rtl] .stApp [class*='st-key-ask_'], html[data-sl-rtl] .sl-closed { direction: rtl; }"
    # the tap answers wrap, never cut with "..." (15 Dec 2026)
    ".stApp [data-testid='stButtonGroup'] button { white-space: normal !important; height: auto !important; min-height: 40px; max-width: 100%; text-align: left; }"
    ".stApp [data-testid='stButtonGroup'] button * { white-space: normal !important; overflow: visible !important; text-overflow: clip !important; }"
    "@media (max-width: 560px) { "
    f"{_BAR} {{ padding: 8px 8px 4px !important; }} {_BAR} .gh-header {{ height: 52px; padding: 0 14px !important; }}"
    f" {_BAR} .gh-header .logo {{ font-size: 21px; }} }}"
    # Luis, 15 Dec 2026: on the phone the name's bar floats over Google's 3D, small, top left (the name keeps its size);
    # the scene goes up to the screen's top edge (builder.js sets html.sl-float)
    "@media (max-width: 820px) { "
    f"{_FLOAT} {{ position: fixed !important; top: 0; left: 0; right: 0; width: auto !important; margin: 0 !important; z-index: 60;"
    " padding: max(8px, env(safe-area-inset-top)) max(8px, env(safe-area-inset-right)) 0 max(8px, env(safe-area-inset-left)) !important;"
    " background: none !important; pointer-events: none; }"
    # Luis, 15 Dec 2026: slim, but from the left edge to the right one
    f" {_FLOAT} .gh-header {{ height: 44px; width: 100%; padding: 0 14px !important; pointer-events: auto; }} }}"
    "</style>")


PHONE_DIAG = ROOT / "data" / "results" / "app" / "phone_diag.log"


def phone_diag(d) -> None:
    """Luis, 15 Dec 2026: what went wrong on a resident's phone (builder.js slDiag), one line each, so it can be read on
    the laptop: the browser and screen, page errors, a lost 3D picture, a refused location, a page the phone closed.
    Never the place, the answers or the photos."""
    if not isinstance(d, dict) or not isinstance(d.get("items"), list) or d.get("ticket") == st.session_state.get("_diag_t"):
        return
    st.session_state["_diag_t"] = d.get("ticket")
    from datetime import datetime
    now = datetime.now().isoformat(timespec="seconds")
    lines = [json.dumps({"time": now, **{k: v for k, v in i.items() if k not in ("lat", "lon")}}, ensure_ascii=False)[:600]
             for i in d["items"][:30] if isinstance(i, dict)]
    try:
        PHONE_DIAG.parent.mkdir(parents=True, exist_ok=True)
        with PHONE_DIAG.open("a", encoding="utf-8") as f:
            f.write("".join(line + "\n" for line in lines))
    except OSError:
        pass
    for line in lines:
        print("phone:", line, flush=True)


def build_page() -> None:
    """First trial (spec/features/building_builder.md): the resident draws the building tap by tap, then the photo."""
    from app import builder
    st.markdown(phone_css(), unsafe_allow_html=True)
    _mode_watcher()(key="sl_mode")
    from app import wall_look
    st.markdown(f"<style>{wall_look.resident()}</style>", unsafe_allow_html=True)  # D253: the wall's fonts and look
    st.markdown(f'<div class="gh-header">{logo_title()}</div>',  # D255: the logo alone
                unsafe_allow_html=True)
    # D229: the scene and the questions side by side need the width; the photo part keeps the phone's column
    st.markdown(BUILD_PAGE_CSS, unsafe_allow_html=True)
    st.markdown(BUILD_LOOK_CSS, unsafe_allow_html=True)
    after_lang()  # Luis, 15 Dec 2026: what comes after the photos in the drawing's language
    if st.session_state.get("closed"):  # Luis, 15 Dec 2026: the case is closed: only its sent page
        closed_page(st.session_state["closed"])
        return
    box = st.session_state.setdefault("builder_reply", {})
    told_done = bool((st.session_state.get("cam") or {}).get("done"))  # the answer to the camera's photos is there
    out = _builder(tuple((builder.HERE / f).stat().st_mtime for f in (*builder.FILES, "i18n.json") if (builder.HERE / f).exists()))(
        key="sl_builder", data={"reply": box.get("r"), "crack": box.get("crack"), "cam": {"done": told_done, "demo": demo_cam_ok()},
                               "another": st.session_state.get("another"),  # "Report another crack" after a closed case
                               "gkey": os.environ.get("GOOGLE_MAPS_API_KEY") or None},  # Google's 3D tiles, shown only
        on_ask_change=lambda: None, on_building_change=lambda: None, on_photo_change=lambda: None,
        on_lang_change=lambda: None, on_diag_change=lambda: None)
    phone_diag(getattr(out, "diag", None))
    lang = getattr(out, "lang", None)  # D247: the drawing's language, for the questions after the photos
    if isinstance(lang, str) and len(lang) == 2:
        st.session_state["lang"] = lang
    camera_photo(getattr(out, "photo", None))  # builder_cam.js: each photo as soon as it is taken
    ask = getattr(out, "ask", None)
    if isinstance(ask, dict) and ask.get("ticket") != (box.get("r") or {}).get("ticket"):
        with st.spinner("Looking at the map..."):
            box["r"] = builder.reply(ask)
        st.rerun()
    b = getattr(out, "building", None)
    st.session_state["building"] = b if isinstance(b, dict) else None
    st.session_state["building_crack"] = None
    if st.session_state["building"]:
        phone_page(header=False)
    if st.session_state["building_crack"] != box.get("crack"):  # the photo completes the drawing's last card
        box["crack"] = st.session_state["building_crack"]
        st.rerun()
    if bool((st.session_state.get("cam") or {}).get("done")) != told_done:  # the drawing learns that the answer is there
        st.rerun()


class _Photo:
    """A photo from the drawing's camera, read like an upload (getvalue, file_id, name)."""

    def __init__(self, data: bytes, file_id: str):
        self._data, self.file_id, self.name = data, file_id, "crack.jpg"

    def getvalue(self) -> bytes:
        return self._data


CAM_MAX_BYTES = 15_000_000


def demo_cam_ok() -> bool:
    """D245: a link for the team's own trial (local only, data/ is never committed): with ?try=<the key in
    data/demo_token.txt>, "Photograph the crack" sends two prepared photos instead of opening the camera: the synthetic
    sample with a card (src/measure/sample_photo.py) and a concrete wall from Commons (photos/credits.json, frame). A
    test of the page, not a case: the photos are no one's home."""
    from pathlib import Path
    f = Path(__file__).resolve().parents[2] / "data" / "demo_token.txt"
    try:
        key = f.read_text(encoding="utf-8").strip()
    except OSError:
        return False
    import hmac
    got = str(st.query_params.get("try") or "")
    return len(key) >= 12 and hmac.compare_digest(got, key)


def demo_photo(n: int) -> bytes | None:
    from pathlib import Path
    f = Path(__file__).resolve().parents[2] / "data" / "samples" / f"demo_p{n}.jpg"
    try:
        return f.read_bytes()
    except OSError:
        return None


def camera_photo(photo) -> bool:
    """Keep one photo of the drawing's camera (builder_cam.js) in the session: {"n": 1 or 2, "data": a JPEG data URL,
    "id": the pair's id, "share", "where", "ticket"}. Photo 1 starts a new pair. Only a JPEG within the size limit is
    kept; nothing is written to disk (rule 9). Returns whether a photo was kept."""
    if isinstance(photo, dict) and photo.get("reset") is True:  # UX round: another crack in the same building
        cam = st.session_state.get("cam") or {}
        if photo.get("ticket") is None or photo.get("ticket") not in cam.get("tickets", ()):
            st.session_state["cam"] = {"id": None, "p1": None, "p2": None, "done": False,
                                       "tickets": [photo.get("ticket")], "share": False, "where": False}
            (st.session_state.get("builder_reply") or {}).pop("crack", None)  # the map's answer stays
        return False
    if isinstance(photo, dict) and photo.get("demo") and photo.get("n") in (1, 2) and demo_cam_ok():  # D245: the team's trial
        data = demo_photo(photo["n"])
        if data:
            import base64 as _b
            photo = dict(photo, data="data:image/jpeg;base64," + _b.b64encode(data).decode(), test=True)
    if not isinstance(photo, dict) or photo.get("n") not in (1, 2) or not isinstance(photo.get("data"), str):
        return False
    cam = st.session_state.get("cam") or {}
    if photo.get("ticket") is not None and photo.get("ticket") in cam.get("tickets", ()):
        return False
    head, _, b64 = photo["data"].partition(",")
    pid = str(photo.get("id") or "")[:40]
    if head != "data:image/jpeg;base64" or not pid.isalnum() or len(b64) > CAM_MAX_BYTES * 4 // 3 + 8:
        return False
    try:
        data = base64.b64decode(b64, validate=True)
    except ValueError:
        return False
    if not data.startswith(b"\xff\xd8"):
        return False
    if photo["n"] == 1 or cam.get("id") != pid:
        cam = {"id": pid, "p1": None, "p2": None, "done": False, "tickets": [],
               "share": bool(photo.get("share")), "where": bool(photo.get("share")) and bool(photo.get("where"))}
    cam[f'p{photo["n"]}'] = data
    cam["tickets"] = (cam.get("tickets") or [])[-8:] + [photo.get("ticket")]
    st.session_state["cam"] = cam
    return True


def phone_page(header: bool = True) -> None:
    """The photo taker (review 26 Nov 2026): instructions, then the photo button, then the options, on a light
    concrete wall (theme.phone_css)."""
    if header:
        st.markdown(phone_css(), unsafe_allow_html=True)
        _mode_watcher()(key="sl_mode")  # light or dark, as chosen in the menu (top right) or by the phone
        st.markdown(f"<style>{REVEAL_CSS}</style>", unsafe_allow_html=True)  # D170: the scroll rail on the phone too
        from app import wall_look
        st.markdown(f"<style>{wall_look.resident()}</style>", unsafe_allow_html=True)  # the wall's look here too
        _reveal()(key="sl_reveal")
        st.markdown(f'<div class="gh-header">{logo_title()}</div>', unsafe_allow_html=True)
    cam = None if header else st.session_state.get("cam")
    if cam and cam.get("p1"):  # the drawing's camera (builder_cam.js): its consent, its card, its two photos
        upload = _Photo(cam["p1"], f'{cam["id"]}-1')
        card_placed, share, share_location, previous, consent = True, cam["share"], cam["where"], None, True
        st.markdown('<div id="ph-results"></div>', unsafe_allow_html=True)
    elif not header:  # after the drawing the photos come only from its camera (it opens the phone's camera if need be)
        return
    else:
        with st.container(key="ph-intro"):
            st.markdown('<p class="lead">Photograph a crack.<br>See it measured.</p>'
                        '<p class="lead-sub">Free, about a minute. An expert looks at anything serious.</p>'
                        + ('<div class="ph-doors"><a class="door door-main" href="?build" target="_self"><b>Show your building '
                           'first</b><span>About 3 minutes of tapping drawings. The expert understands much more.</span></a>'
                           '<a class="door" href="#ph-photo-start"><b>Just the photo</b><span>Straight to the crack.</span>'
                           '</a></div>' if header else '')
                        + '<div class="tips" id="ph-photo-start">'
                        f'<span>{TIP_SKETCHES["close"]}<span><b><span class="step-n">1</span>Close</b>within 1 m, the wall '
                        'fills the photo</span></span>'
                        f'<span>{TIP_SKETCHES["card"]}<span><b><span class="step-n">2</span>Card</b>a bank or credit card '
                        'flat beside the crack gives mm; cover its number</span></span>'
                        f'<span>{TIP_SKETCHES["wall"]}<span><b><span class="step-n">3</span>Wall only</b>no windows, sky '
                        'or people</span></span>'
                        '</div>'
                        # D99: the photo advice of a crack expert's method ([46] ch. 5.2)
                        '<p class="note">Tip: hold the phone flat to the wall, wipe the dust off the crack, and on a shiny '
                        'wall try without flash.</p>', unsafe_allow_html=True)
        with st.container(key="ph-options"):
            st.markdown('<p class="m-head">Before the photo</p>', unsafe_allow_html=True)
            card_placed = st.checkbox("I put a bank or credit card next to the crack")  # no tick: no card search (D56)
            share = st.checkbox("Share with the experts' wall")
            share_location = st.checkbox("Share where the photo was taken (only experts see it, on their map)",
                                         disabled=not share) and share
            # D99: a second visit of the same crack, compared only beyond the measurement's error ([46])
            before = st.text_input("Photographed this crack before? Its result number", placeholder="optional, e.g. 12",
                                   max_chars=6)
            # one confirmation (D34): it is the consent, so its terms stand right above the button
            st.markdown('<p class="note">By confirming you agree: you took the photo, it shows no faces, house numbers '
                        'or addresses, and it is analysed. It is analysed in memory, not saved. Its location is read only '
                        'if you tick "Share where the photo was taken", and then only the experts see it.</p>',
                        unsafe_allow_html=True)
            if not st.session_state.get("ph_ready"):
                if st.button("Confirm", key="ph-confirm", type="primary", width="stretch"):
                    st.session_state["ph_ready"] = True
                    st.rerun()
        if not st.session_state.get("ph_ready"):
            return
        with st.container(key="ph-photo"):
            upload = st.file_uploader("📷  Take or choose a photo", type=["jpg", "jpeg", "png", "heic", "heif"],
                                      max_upload_size=10)
        previous = int(before.strip().lstrip("#")) if before.strip().lstrip("#").isdigit() else None
        consent = True
        if upload is None:
            return
    done = st.session_state.setdefault("done", {})
    key = f"{upload.file_id}-{int(card_placed)}-{int(share)}-{previous}-{int(share_location)}"  # an option changed: read again
    if key not in done:  # analyse each upload once, even when the page reruns
        model, device, gpu, wall, _, scene_model, _ = shared()
        try:
            from app import loading
            wait = st.empty()  # D161: the resident's photo and the app's steps, not a bare spinner
            wait.markdown(loading.panel(loading.photo_steps(card_placed), loading.thumb(upload.getvalue())),
                          unsafe_allow_html=True)
            read = st.session_state.setdefault("read_of", {})  # D302: the same photo read again keeps its number
            try:
                done[key] = analyse(upload.getvalue(), consent, share, wall, model, device, gpu,
                                    scene_model, card_placed, previous=previous, share_location=share_location,
                                    replaces=read.get(upload.file_id))
                read[upload.file_id] = done[key].wall_number
            finally:
                wait.empty()
        except (ConsentMissing, PhotoRejected) as e:
            st.error(str(e))
            if cam and cam.get("p1"):
                cam["done"] = True  # the drawing stops waiting: the reason is here
            return
    upload_key = key
    result = done[upload_key]
    wall = shared()[3]
    drawn = st.session_state.get("building")
    if drawn:
        from app import builder, building_view
        st.session_state["building_crack"] = builder.crack_card(result)
        entry = wall.get(result.wall_number) if result.wall_number is not None else None
        if entry is not None:  # D151: beside the result's numbers on the wall, in memory only, as the photos
            entry.building = building_view.for_engineers(drawn, share_location)
    if drawn and not getattr(result, "from_drawing", False):  # what the drawing says is not asked again
        from app.place import valid
        result.from_drawing = True
        from_drawing = builder.answers(drawn)
        result.drawn_keys = sorted(k for k in from_drawing if k != "building")  # D169: not asked again
        result.answers.update(from_drawing)
        if share_location and not result.place and valid(drawn.get("lat"), drawn.get("lon")):
            result.place = {"lat": round(float(drawn["lat"]), 6), "lon": round(float(drawn["lon"]), 6),
                            "source": drawn.get("from") or "phone", "accuracy_m": drawn.get("accuracy_m")}
        if result.wall_number is not None:
            wall.update(result.wall_number, result.to_dict())
        if (result.seismic is None and not os.environ.get("SECOND_LOOK_NO_SEISMIC")
                and valid(drawn.get("lat"), drawn.get("lon"))):
            # Luis, 14 Dec 2026: the earthquakes near the drawn building (USGS, GEM) also when the place is not shared:
            # the resident gave it to find the building; only the context is kept, not the place (rule 8: it may raise
            # the earthquake risk, never the level)
            from app.core import seismic_of
            result.place = result.place or {"lat": float(drawn["lat"]), "lon": float(drawn["lon"]), "_tmp": True}
            seismic_of(result)
            if result.place.get("_tmp"):
                result.place = None
        from app.core import red_flag_first
        red_flag_first(result, wall)  # D216: a red flag tapped in the drawing is Category 3 at once
    if cam and cam.get("p1") and not cam.get("p2"):  # both photos first, then the answer: photo 2 is on its way
        st.markdown('<p class="note">Photo 1 is read. Photo 2 is on its way…</p>', unsafe_allow_html=True)
        return
    if cam and cam.get("p1") and result.statement not in (CRACK, UNSURE):
        cam["done"] = True  # no crack to place on an element: the answer is complete without photo 2
    if share_location:
        blocks.where(result, upload_key, wall)  # the photo's place, or the phone's, for the expert's map
    blocks.steel_alert(result)  # D115: exposed steel first
    if result.statement in (CRACK, UNSURE):  # D157: the measuring moment, over the resident's own photo
        from app import measure_reveal
        shown = st.session_state.setdefault("reveal", {})
        if upload_key not in shown:
            data = measure_reveal.from_result(result)
            if data is not None:  # the drawing's language (15 Dec 2026)
                data = dict(data, done=tx(data.get("done") or ""), words=tx(data.get("words") or ""), again=tx("Replay"))
            shown[upload_key] = None if data is None else measure_reveal.page_html(data)
        if shown[upload_key]:
            components.html(shown[upload_key], height=measure_reveal.HEIGHT)
    st.markdown(step_strip(result), unsafe_allow_html=True)  # D161: where the resident is, in three steps
    early = not verdict_waits(result)  # D218: the category comes after photo 2, unless it cannot wait
    if early:
        verdict_block(result)
    if result.photo is None or result.statement not in (CRACK, UNSURE):
        st.image(result.overlay, width="stretch")
    else:
        blocks.explore(result, upload.file_id, wall=wall)  # D118, D119
    blocks.before_after(result, wall)  # D122
    if result.statement in (CRACK, UNSURE):
        classification_block(result, upload.file_id)  # D218: photo 2 first, then the category, then the questions
        if not early and not verdict_waits(result):
            verdict_block(result)
        if not verdict_waits(result):
            blocks.knock(result, upload.file_id, wall)  # D120; D246: the knock first, above the questions
            blocks.ask(result, upload.file_id, wall)  # D120
    # Luis, 14 Dec 2026: the measurement's details and "how sure is the app" are kept with the result and shown on the
    # experts' wall, not on the resident's page (fewer words)
    if result.statement in (CRACK, UNSURE) and not verdict_waits(result):
        end_block(result, upload_key)  # the summary, the expert's answer as it comes, save, share, done
    st.markdown(f'<p class="note">{NOT_A_SAFETY_CHECK}</p>', unsafe_allow_html=True)


def _case_link(case: str | None) -> str | None:
    """The resident's own link to the case's status: the page they opened, with the case's code only."""
    if not case:
        return None
    h = {k.lower(): v for k, v in st.context.headers.items()}
    host = h.get("x-forwarded-host") or h.get("host")
    if not host:
        return None
    proto = h.get("x-forwarded-proto") or ("http" if host.split(":")[0] in ("localhost", "127.0.0.1") else "https")
    return f"{proto}://{host}/?case={case}"


def _asks() -> dict:
    """The expert's asks to residents (feedback.py), read again only when the file changed."""
    from app import feedback
    a = st.session_state.get("_asks_now")
    if a is None or a[0] != feedback.stamp():
        a = (feedback.stamp(), feedback.active())
        st.session_state["_asks_now"] = a
    return a[1]


def _status_of(stats: dict, case: str | None, shared_: bool) -> dict:
    from app import feedback
    return feedback.status(stats, case, _confirmed(), _asks(), shared=shared_)


def end_block(result, key: str) -> None:
    """Luis, 14 Dec 2026 (resident_end.py): one clear end. The expert's answer appears by itself (read every few
    seconds), what to do now, the summary to keep as a picture or a PDF, to share, and "Done"."""
    wall = shared()[3]
    entry = wall.get(result.wall_number) if result.wall_number is not None else None
    case = _case_of(entry) if entry is not None else None
    with st.container(key="ph-end"):
        _end_live(result, key, case, entry is not None)


@st.fragment(run_every=8)
def _end_live(result, key: str, case: str | None, shared_: bool) -> None:
    from app import resident_end
    entry = shared()[3].get(result.wall_number) if shared_ and result.wall_number is not None else None
    status = _status_of(entry.stats if entry is not None else result.to_dict(), case, shared_)
    link = _case_link(case)
    s = resident_end.summary(result, status, link)
    ended = st.session_state.setdefault("ended", {})
    num = f" · #{result.wall_number:03d}" if result.wall_number is not None else ""
    st.markdown(f'<p class="m-head">Your case{num}</p>'
                + (f'<p class="end-done">✓ Done. You can close this page.</p>' if ended.get(key) else "")
                + resident_end.status_html(status), unsafe_allow_html=True)  # the advice is in the answer card above; the picture and the PDF keep the list (Luis, 15 Dec 2026)
    pics = st.session_state.setdefault("end_pics", {})
    sig = (key, status.get("stage"), tuple(a[0] for a in status.get("asks") or []), status.get("level"), link)
    if pics.get(key, (None,))[0] != sig:
        jpg = resident_end.picture(s, result.overlay)
        pics[key] = (sig, jpg, resident_end.pdf(jpg))
    _, jpg, pdf_ = pics[key]
    name = f"second-look-case-{result.wall_number or 'private'}"
    a, b = st.columns(2)
    a.download_button("Save as picture", jpg, file_name=name + ".jpg", mime="image/jpeg", icon=":material/image:",
                      key=f"end_jpg_{key}", width="stretch")
    b.download_button("Save as PDF", pdf_, file_name=name + ".pdf", mime="application/pdf", icon=":material/picture_as_pdf:",
                      key=f"end_pdf_{key}", width="stretch")
    _share()(key=f"end_share_{key}", data={"jpg": base64.b64encode(jpg).decode(), "name": name + ".jpg", "label": "Share",
                                           "title": "Second Look: " + s["level"], "text": s["head"] + ". " + s["line"],
                                           "url": link})
    if not ended.get(key):
        # Luis, 15 Dec 2026: "Done" closes the case: the page gives way to one that says it was sent (closed_page)
        st.markdown(DONE_CSS, unsafe_allow_html=True)
        with st.container(key="sl-done"):
            pressed = st.button("Done", key=f"end_done_{key}", type="primary", width="stretch", icon=":material/check:")
        if pressed:
            ended[key] = True
            st.session_state["closed"] = {"level": s["level"], "stage": (status or {}).get("stage"), "number": result.wall_number}
            st.rerun()


# the resident's look (wall_look.py) colours primary buttons with html:root .stApp.stApp .stButton button[kind]: these
# two win by one more class
_DONE = "html:root .stApp.stApp.stApp.stApp.stApp :is(.st-key-sl-done, .st-key-sl-another)"
DONE_CSS = (f"<style>{_DONE} {{ width: 100%; max-width: 560px; margin: 4px auto 0; }}"
            f" {_DONE} .stButton {{ width: 100%; }}"
            f" {_DONE} button {{ width: 100%; background: #22d3ee !important; border-color: #22d3ee !important; min-height: 52px; }}"
            f" {_DONE} button * {{ color: #04222a !important; font-weight: 600 !important; }}</style>")
CLOSED_CSS = ("<style>.sl-closed { display: flex; flex-direction: column; align-items: center; text-align: center; gap: 14px;"
              " margin: 14vh auto 22px; max-width: 420px; padding: 0 12px; }"
              " .sl-closed .tick { width: 96px; height: 96px; border-radius: 50%; background: #22c55e; display: grid; place-items: center;"
              " box-shadow: 0 12px 36px rgba(34,197,94,.35); animation: sl-pop .5s cubic-bezier(.2,.8,.2,1.2) both; }"
              " .sl-closed .tick svg { width: 58px; height: 58px; fill: none; stroke: #fff; stroke-width: 5; stroke-linecap: round;"
              " stroke-linejoin: round; stroke-dasharray: 40; stroke-dashoffset: 40; animation: sl-draw .55s .35s ease-out forwards; }"
              " .sl-closed h2 { margin: 6px 0 0 !important; font-size: 26px !important; font-weight: 700 !important; letter-spacing: -.01em; }"
              " .sl-closed p { margin: 0 !important; font-size: 16px !important; line-height: 1.45 !important; color: var(--gh-muted, #5b6573) !important; }"
              " .sl-closed .num { font-family: ui-monospace, 'SF Mono', Menlo, monospace; font-size: 13px !important; letter-spacing: .08em; }"
              " @keyframes sl-pop { from { transform: scale(.4); opacity: 0; } to { transform: none; opacity: 1; } }"
              " @keyframes sl-draw { to { stroke-dashoffset: 0; } }"
              " @media (prefers-reduced-motion: reduce) { .sl-closed .tick, .sl-closed .tick svg { animation: none; stroke-dashoffset: 0; } }"
              " html:root .stApp.stApp .st-key-sl-another { max-width: 420px; margin: 0 auto; }</style>")


def review_line(closed: dict) -> str:
    """Whether an expert looks at the case, in one line (AGENTS.md: every Category 3 and every referral)."""
    level, stage = closed.get("level"), closed.get("stage")
    if stage == "private":
        return "You kept it on your phone, so no expert sees it."
    if stage == "seen":
        return "An expert has already looked at it. Their answer is on your case page."
    if level in ("Category 3", "Expert needed", "Not sure yet"):  # verdict.PLAIN calls Expert needed "Not sure yet"
        return "An expert reviews your case. Their answer comes on your case page."
    if level == "Retake":
        return "The photo could not be read, so no expert reviews it. Report the crack again with a new photo."
    return "This level needs no expert review. Experts can still see it on their wall."


def closed_page(closed: dict) -> None:
    """Luis, 15 Dec 2026: after "Done" the case is closed: a green tick, sent, whether an expert reviews it, and a way to
    report another crack."""
    num = closed.get("number")
    st.markdown(CLOSED_CSS + DONE_CSS + '<div class="sl-closed"><span class="tick" aria-hidden="true"><svg viewBox="0 0 52 52">'
                '<path d="M15 27.5l7.5 7.5L38 19"/></svg></span>'
                f'<h2>{html.escape("Case sent successfully")}</h2>'
                f'<p>{html.escape(review_line(closed))}</p>'
                + (f'<p class="num">#{num:03d}</p>' if isinstance(num, int) else "") + '</div>', unsafe_allow_html=True)
    with st.container(key="sl-another"):
        if st.button("Report another crack", width="stretch", icon=":material/add_a_photo:"):
            st.session_state.pop("closed", None)
            st.session_state.pop("cam", None)
            import time
            st.session_state["another"] = round(time.time() * 1000)
            st.rerun()


# Luis, 15 Dec 2026: everything after the photos in the language chosen in the drawing. The drawing translates itself
# (builder_lang.js); the rest of the page is Streamlit's: its texts are put in the language here, on the phone, from the
# table's "after" part (i18n.json), a number kept as it is ("about 1 mm wide" -> "etwa 1 mm breit"). A text not in the
# table stays English. The drawing's shadow root and the crack's own frame are not touched.
AFTER_JS = """
export default function (component) {
  const A = window.__slAfter = window.__slAfter || {};
  A.table = component.data.table || {}; A.lang = component.data.lang || 'en';
  if (A.run) { A.run(); return; }
  const mine = new WeakMap(), num = /\\d+(?:[.,]\\d+)?/g;
  const tr = (s) => {
    const k = s.trim(), T = A.table; if (!k || A.lang === 'en') return null;
    if (T[k]) return s.replace(k, T[k]);
    if (k.endsWith(' ?') && T[k.slice(0, -2)]) return s.replace(k, T[k.slice(0, -2)] + ' ?');
    const ns = k.match(num); if (!ns) return null;
    let i = 0; const v = T[k.replace(num, () => '{' + (i++) + '}')]; if (!v) return null;
    return s.replace(k, v.replace(/\\{(\\d+)\\}/g, (_, j) => ns[+j]));
  };
  A.run = () => {
    const m = document.querySelector('[data-testid=stMain]'); if (!m) return;
    const w = document.createTreeWalker(m, NodeFilter.SHOW_TEXT); let n;
    while ((n = w.nextNode())) {
      const p = n.parentElement; if (!p || p.closest('style,script,.gh-header,[data-testid=stIconMaterial]')) continue;
      if (mine.get(n) === n.textContent) continue;
      const t = tr(n.textContent); if (t !== null && t !== n.textContent) { n.textContent = t; mine.set(n, t); }
    }
    document.documentElement.toggleAttribute('data-sl-rtl', A.lang === 'ar');
  };
  let q = 0;
  new MutationObserver(() => { if (!q) q = requestAnimationFrame(() => { q = 0; A.run(); }); })
    .observe(document.body, {subtree: true, childList: true, characterData: true});
  A.run();
}
"""


@st.cache_resource
def _after_lang():
    import streamlit.components.v2 as components_v2
    return components_v2.component("sl_after_lang", js=AFTER_JS, isolate_styles=False)


def tx(s: str) -> str:
    """One text in the resident's language from the same table as AFTER_JS (the frames AFTER_JS cannot reach: the
    measuring moment, Read aloud); a number kept as it is; not in the table, English."""
    import re as re_
    from app import result_blocks
    result_blocks.tr("Done")  # loads the table
    code = st.session_state.get("lang") or "en"
    T = ((result_blocks._TABLE or {}).get("after") or {}).get(code) or {}
    if code == "en" or not s:
        return s
    pre = "≈ " if s.startswith("≈ ") else ""
    k = s[len(pre):]
    if k in T:
        return pre + T[k]
    nums = re_.findall(r"\d+(?:[.,]\d+)?", k)
    it = iter(range(len(nums)))
    v = T.get(re_.sub(r"\d+(?:[.,]\d+)?", lambda _: "{%d}" % next(it), k))
    return pre + re_.sub(r"\{(\d+)\}", lambda m: nums[int(m.group(1))], v) if v else s


def after_lang() -> None:
    """The page after the photos in the resident's language (AFTER_JS); nothing to do in English."""
    from app.result_blocks import tr  # loads the table
    from app import result_blocks
    tr("Done")
    code = st.session_state.get("lang") or "en"
    table = ((result_blocks._TABLE or {}).get("after") or {}).get(code) or {}
    with st.container(key="sl-after-lang"):
        _after_lang()(key="sl_after_lang", data={"lang": code, "table": table})


@st.cache_resource
def _share():
    import streamlit.components.v2 as components_v2
    from app.resident_end import SHARE_JS
    return components_v2.component("sl_share", js=SHARE_JS, isolate_styles=False)


def case_page(case: str) -> None:
    """The resident's case link (?case=...): the status alone, read again every few seconds. Only the code is in the
    link: no photo and no place are shown here."""
    st.markdown(phone_css(), unsafe_allow_html=True)
    _mode_watcher()(key="sl_mode")
    from app import wall_look
    st.markdown(f"<style>{wall_look.resident()}</style>", unsafe_allow_html=True)
    st.markdown(f'<div class="gh-header">{logo_title()}</div>', unsafe_allow_html=True)
    from app.engineer_reading import case_id
    entry = next((e for e in shared()[3].entries() if case_id(e.thumb) == case), None)
    with st.container(key="ph-end"):
        _case_live(case, entry.number if entry is not None else None)
    st.markdown(f'<p class="note">{NOT_A_SAFETY_CHECK}</p>', unsafe_allow_html=True)


@st.fragment(run_every=8)
def _case_live(case: str, number: int | None) -> None:
    from app import resident_end
    entry = shared()[3].get(number) if number is not None else None
    status = _status_of(entry.stats if entry is not None else {}, case, True)
    num = f" · #{number:03d}" if number is not None else ""
    st.markdown(f'<p class="m-head">Your case{num}</p>' + resident_end.status_html(status), unsafe_allow_html=True)


def verdict_waits(result) -> bool:
    """D218: the category, its reason and who must act wait for photo 2 (the whole element). What cannot wait is shown
    at once: an unusable photo (Retake), no crack, a red flag (D216) or exposed steel (D112)."""
    if result.statement not in (CRACK, UNSURE):
        return False
    t = result.triage or {}
    if t.get("red_flag_first") or t.get("steel_first"):
        return False
    return result.element is None


def verdict_block(result) -> None:
    """D155: one verdict in plain words; the numbers fold away below."""
    with st.container(key="ph-result"):  # D155: one verdict in plain words; the numbers fold away below
        st.markdown(verdict_card(result), unsafe_allow_html=True)
        _verdict_extras(result)  # UX round (14 Dec 2026): read aloud, the own photo to come closer, a reminder
        if result.statement == "Retake":  # D161: what a good photo looks like, in pictures
            st.markdown('<div class="tips tips-retake">' + "".join(
                f'<span>{TIP_SKETCHES[k]}<span><b>{t}</b>{w}</span></span>' for k, t, w in RETAKE_TIPS) + '</div>',
                unsafe_allow_html=True)
        if result.growth:  # D99: since the last visit, beyond the error only
            st.markdown(f'<p class="reason"><b>Since the last visit:</b> {result.growth["reason"]}</p>',
                        unsafe_allow_html=True)


def _verdict_extras(result) -> None:
    """UX round (14 Dec 2026): the answer read aloud; on a Retake for distance, the own photo with the part to come
    closer to; on Category 1 or 2, a calendar reminder to photograph it again."""
    from app import ux
    from app.core import told
    from app.verdict import PLAIN, answer
    level = (result.triage or {}).get("level")
    key = answer(result.statement, level)
    head, line = PLAIN[key]
    todo = [t for t in (told(result) or []) if t]
    components.html(ux.speak_html(". ".join(tx(x) for x in [head, line] + todo[:1]), st.session_state.get("lang") or "en",
                                  label=tx("Read aloud")), height=52)
    if result.statement == "Retake" and ux.wants_closer(result.reason) and result.overlay is not None:
        st.image(ux.closer_hint(result.overlay), width="stretch",
                 caption="Come this close: the blue frame is about what a photo from within 1 m shows. "
                         "Only the column or wall, the card beside the crack.")
    ics = ux.recheck_ics(level, result.wall_number)
    if ics:
        st.download_button(f"Remind me to photograph it again in {ux.RECHECK_DAYS[level]} days", ics,
                           file_name="second-look-recheck.ics", mime="text/calendar",
                           key=f"ics_{result.wall_number}_{id(result)}", width="stretch")


RETAKE_TIPS = (("close", "Closer", "within 1 m, the crack in the middle"),
               ("card", "A card beside it", "flat, its number covered"),
               ("wall", "Only the wall", "no sky, window or people; no blur"))


def step_strip(result) -> str:
    """D161: the three steps of the photo page, done, now or still to come."""
    crack = result.statement in (CRACK, UNSURE)
    answered = bool(getattr(result, "answers", None))
    element = getattr(result, "element", None) is not None or bool(result.triage)
    steps = [("Photo 1", True), ("Photo 2", element), ("Questions", element and answered)]  # D218; short, never cut (15 Dec 2026)
    if not crack:
        steps = steps[:1]
    now = next((i for i, (_, ok) in enumerate(steps) if not ok), None)
    cells = "".join(f'<li class="{"ok" if ok else "now" if i == now else ""}"><b>{"✓" if ok else i + 1}</b>{t}</li>'
                    for i, (t, ok) in enumerate(steps))
    return f'<ol class="ph-steps" aria-label="Steps">{cells}</ol>'


def verdict_card(result) -> str:
    """D155: the resident's answer as one card (src/app/verdict.py): the level once given, else the statement."""
    from app.core import told
    from app.verdict import card_html
    t = result.triage or {}
    c = result.crack
    width, estimated = None, False
    if result.measured and c is not None and c.found:
        width = c.width_max_mm
    elif ((result.scale_estimate or {}).get("crack") or {}).get("width_max_mm") is not None:  # D116: from a door
        width, estimated = result.scale_estimate["crack"]["width_max_mm"], True
    estimated = estimated or bool(t.get("estimated"))  # D220: S estimated without a card, marked on the card
    reason = t.get("reason") or result.reason
    from mcp_osm.seismic import last_quake
    return card_html(result.statement, t.get("level"), reason, told(result), width, estimated,
                     element_name=t.get("element_name"), role=t.get("role"), pattern=t.get("pattern"),
                     risks=t.get("risks"), quake=last_quake(result.seismic))  # D164, D165, D167; the last earthquake


def classification_block(result, key: str) -> None:
    """Where the crack is and what type it is (spec/features/app_classification.md, D53). The resident only sends a
    second photo; the element model and the written rules read element and type; the written risk matrix gives the
    level by itself (D55). Any doubt gives Not sure yet."""
    _, device, gpu, wall, element_model, scene_model, _ = shared()
    cam = st.session_state.get("cam") or {}
    camera = bool(cam.get("p2")) and key == f'{cam.get("id")}-1'  # photo 2 from the drawing's camera
    with st.container(key=f"ph-step2-{key}"):  # its own card on the phone page
        st.markdown('<p class="m-head">' + ("Photo 2 · the whole element" if camera else "Step 2 · the whole element") + '</p>',
                    unsafe_allow_html=True)
        if camera:
            second = _Photo(cam["p2"], f'{cam["id"]}-2')
        else:
            st.markdown('<p class="lead-s">Step back: photograph the whole column, beam or wall, phone upright.</p>',
                        unsafe_allow_html=True)
            second = st.file_uploader("Photo of the whole element", type=["jpg", "jpeg", "png", "heic", "heif"], max_upload_size=10,
                                      key=f"element_{key}")
        seen = st.session_state.setdefault("element_seen", {})
        if second is not None and seen.get(key) != second.file_id:
            try:
                sam = parts_model()
                from app import loading
                wait = st.empty()  # D161
                wait.markdown(loading.panel(loading.ELEMENT_STEPS, loading.thumb(second.getvalue()),
                                            "About half a minute" + (", SAM 3.1 adds about 10 s." if sam else ".")),
                              unsafe_allow_html=True)
                try:
                    analyse_element(second.getvalue(), result, wall, element_model, device, gpu, scene_model,
                                    crack_model=shared()[0], spalling_model=shared()[6], parts_model=sam)
                finally:
                    wait.empty()
                seen[key] = second.file_id
                if camera:
                    cam["done"] = True
                st.rerun()  # the level, the advice and the viewer at the top follow photo 2
            except PhotoRejected as e:
                st.error(str(e))
                if camera:
                    seen[key] = second.file_id
                    cam["done"] = True
        a, s = result.element, result.suggested_pattern()
        if result.on_element is not None and result.on_element.overlay is not None:
            st.image(result.on_element.overlay, caption="The element in light blue, the crack in magenta", width="stretch")
        if a is not None:  # Luis, 14 Dec 2026: the element, the type and the place as pictures; the notes stay on the wall
            st.markdown(phone_tiles(result, a, s), unsafe_allow_html=True)
        if result.triage is None:
            level_block(result)  # the level itself stands at the top of the page once given (D121)


ELEMENT_ICONS = {  # small drawings of what the crack lies on (Luis, 14 Dec 2026)
    "column": '<svg viewBox="0 0 52 52" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"><path d="M10 6h32M10 46h32"/><rect x="19" y="6" width="14" height="40" fill="currentColor" fill-opacity=".08"/></svg>',
    "beam": '<svg viewBox="0 0 52 52" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"><path d="M10 10v34M42 10v34"/><rect x="6" y="16" width="40" height="10" fill="currentColor" fill-opacity=".08"/></svg>',
    "wall": '<svg viewBox="0 0 52 52" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round"><rect x="7" y="9" width="38" height="34" fill="currentColor" fill-opacity=".08"/><path d="M7 20h38M7 31h38M19 9v11M33 9v11M13 20v11M27 20v11M41 20v11M19 31v12M33 31v12"/></svg>',
}
_SVG = '<svg viewBox="0 0 52 52" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">'
_ASK = ('<circle cx="26" cy="30" r="8.5" style="fill:var(--gh-accent,#0c9aab)" stroke="none"/>'
        '<path d="M23.2 27.6a2.9 2.9 0 1 1 4.3 2.5c-.9.5-1.5 1.1-1.5 2.1v.4" stroke="#fff"/>'
        '<circle cx="26" cy="35.2" r="1.1" fill="#fff" stroke="none"/>')  # the question badge (Luis, 14 Dec 2026)
# which part: a frame of two columns and a beam, drawn dashed, with the question on it
UNSURE_ICON = (_SVG + '<path d="M5 45h42"/><g stroke-dasharray="3 3" fill="currentColor" fill-opacity=".06">'
               '<rect x="7" y="9" width="38" height="7"/><rect x="9" y="16" width="7" height="29"/>'
               '<rect x="36" y="16" width="7" height="29"/></g>' + _ASK + '</svg>')
_COL = '<path d="M10 5h32M10 47h32"/><rect x="20" y="5" width="12" height="42" fill="currentColor" fill-opacity=".06"/>'
PLACE_ICONS = {  # the column with its two end zones; the crack drawn where it is
    "end": (_SVG + _COL + '<rect x="20" y="5" width="12" height="10" fill="#ef4444" fill-opacity=".28" stroke="none"/>'
            '<rect x="20" y="37" width="12" height="10" fill="#ef4444" fill-opacity=".28" stroke="none"/>'
            '<path d="M20 15h12M20 37h12" stroke-dasharray="2 2"/><path d="M22.5 7.5l3.5 2.4-2 2.2 4.6 1.9" stroke="#d6334f"/></svg>'),
    "mid": (_SVG + _COL + '<rect x="20" y="15" width="12" height="22" fill="#f59e0b" fill-opacity=".22" stroke="none"/>'
            '<path d="M20 15h12M20 37h12" stroke-dasharray="2 2"/><path d="M22.5 21.5l3.5 3-2.2 2.6 4.7 2.6" stroke="#b45309"/></svg>'),
    "unknown": (_SVG + _COL + '<path d="M20 15h12M20 37h12" stroke-dasharray="2 2"/>' + _ASK.replace('cy="30"', 'cy="26"')
                .replace("M23.2 27.6", "M23.2 23.6").replace('cy="35.2"', 'cy="31.2"') + '</svg>'),
}
# Luis, 14 Dec 2026: a tile the app could not read opens on a tap: why, and what helps in the next photo
TILE_WHY = {
    "On": ("Photo 2 did not show enough of it to tell a column, a beam or a wall. An expert decides which it is.",
           "Step back until the whole element fits, floor to ceiling, phone upright, in good light."),
    "Where": ("Photo 2 shows the element, but your close-up could not be found in it, so the app cannot tell if the "
              "crack is near an end or in the middle. It counts as near an end, the more serious case.",
              "Leave the bank card beside the crack for photo 2, and get both ends of the element in the picture."),
    "Type": ("The crack's direction and shape were not clear enough to name its type. An expert decides.",
             "Get the whole crack in the close-up, end to end, the phone flat to the wall."),
}
# Luis, 15 Dec 2026: a type the app did read, but whose cause is open, says why it is open (pattern_rules.py), not
# that the direction was unclear: a crack up a column without rust can follow a steel bar or come from crushing
TYPE_WHY = {
    ("along_bar", "column"): ("The crack runs up the column, along it. Without a rust stain the app cannot tell if it "
                              "follows a steel bar or comes from the column being squeezed by its load. An expert "
                              "decides which.",
                              "If there is a brown rust stain along the crack, or concrete falling off, get it in the "
                              "close-up."),
    ("along_bar", None): ("The crack runs along the element. Without a rust stain the app cannot tell if it follows a "
                          "steel bar. An expert decides.",
                          "If there is a brown rust stain along the crack, get it in the close-up."),
}


def phone_tiles(result, a, s) -> str:
    """The element, the crack's type and where on the element, as three small pictures with one or two words. A tile
    the app could not read opens on a tap with why and what helps in the next photo (TILE_WHY)."""
    from triage.crack_types import PATTERNS, info
    from app.verdict import expert
    el = a.element if a.element in ELEMENT_ICONS else None
    tiles = [("On", ELEMENT_ICONS.get(el, UNSURE_ICON), ELEMENT_WORDS.get(a.element, a.element) if el else "Not sure",
              a.could_be_column, el is None)]
    if s is not None and s.pattern is not None and s.pattern in PATTERNS:
        t = info(s.pattern)
        why = TYPE_WHY.get((s.pattern, el)) or TYPE_WHY.get((s.pattern, None)) if s.pattern == "along_bar" else None
        tiles.append(("Type", t["svg"], PATTERN_NAMES[s.pattern].capitalize() + ("" if s.clear else " ?"), False, not s.clear, why))
    where_, _ = _position_cell(result)
    if where_ and where_ != "—":
        pos = (result.triage or {}).get("position")
        icon = PLACE_ICONS["mid" if pos == "middle" else "end" if pos == "end_zone" else "unknown"]
        # Luis, 15 Dec 2026: the crack found on photo 2 is enough: no "not found"; a place it could not tell is shown
        # as the matrix counts it, near an end (the more serious case, rule 2)
        on = getattr(result, "on_element", None)
        seen2 = bool(on is not None and getattr(on, "found", False))
        found = pos in ("middle", "end_zone") or seen2
        if seen2 and pos not in ("middle", "end_zone"):
            icon, where_ = PLACE_ICONS["end"], "Near an end"
        tiles.append(("Where", icon, expert(where_).capitalize() if found else "Not found in photo 2", False, not found))
    esc = html.escape

    def tile(k, svg, v, red, unsure, own=None):
        face = f'<span>{k}</span>{svg}<b>{esc(str(v))}</b>'
        if not unsure or k not in TILE_WHY:
            return f'<div class="ph-tile{" red" if red else ""}">{face}</div>'
        why, tip = own or TILE_WHY[k]
        return (f'<details class="ph-tile ph-ask{" red" if red else ""}"><summary>{face}</summary><div class="ph-why">'
                f'<p><i>Why</i>{esc(why)}</p><p><i>Next photo</i>{esc(tip)}</p></div></details>')
    return '<div class="ph-tiles">' + "".join(tile(*t) for t in tiles) + "</div>"


def _classification_notes(result, a) -> None:
    if a is not None:
        st.markdown(f'<p class="note">{a.reason}</p>', unsafe_allow_html=True)
    if result.parts is not None:
        pr = result.parts
        st.markdown(f'<p class="note"><b>SAM 3.1:</b> {pr["reason"]}'
                    + (f' Wall: {pr["note"]}.' if pr.get("note") else "")
                    + " Shown only: the level does not use it.</p>", unsafe_allow_html=True)
    if result.location is not None:
        loc = result.location
        if loc.get("direction"):  # against the room's true vertical (D69); no type or level by itself
            st.markdown(f'<p class="m-line"><b>Direction: {loc["direction"]}</b>, '
                        f'{loc["crack_to_vertical_deg"]:.0f}° from vertical, read against the room\'s vertical lines '
                        '(door and window frames, corners, the ceiling) in the second photo.</p>',
                        unsafe_allow_html=True)
        st.markdown(f'<p class="note">{loc["reason"]}</p>', unsafe_allow_html=True)
    if result.location_preview is not None:  # the sender's own element photo; never on the wall (rule 9)
        st.image(result.location_preview, width=360,
                 caption="Red ring: where the crack is. White: your close-up. Cyan: the bank card. Yellow: the "
                         "element's edges. Orange (not linked): where the card's look matched best.")
    if result.parts_preview is not None:  # the sender's own element photo; never on the wall (rule 9)
        from element.parts import COLOURS, PART_NAMES
        legend = " · ".join(f'<span style="color:rgb{COLOURS[p]}">■</span> {PART_NAMES[p]}'
                            for p in (result.parts or {}).get("found", {}))
        st.image(result.parts_preview, width=360, caption="SAM 3.1: the parts it found. Red ring: the crack.")
        if legend:
            st.markdown(f'<p class="note">{legend}</p>', unsafe_allow_html=True)
    if result.location is not None:
        st.markdown('<p class="m-lab">What the app found in the two photos (for testing)</p>'
                    + diagnosis_html(result.location.get("diag") or {}), unsafe_allow_html=True)


def parts_words(parts: dict) -> tuple[str, str]:
    """The 'Lies on' cell: the part SAM 3.1 holds most of the crack (D70), or not clear."""
    if not parts.get("on"):
        return "not clear", "SAM 3.1"
    sub = f'SAM 3.1, {parts["confidence"]:.0%}' if parts.get("confidence") is not None else "SAM 3.1"
    if parts.get("border_name"):
        sub = f'border with {parts["border_name"].lower()} · ' + sub
    return parts["name"], sub


POSITION_WORDS = {"end_zone": "End zone", "middle": "Middle", "unknown": "not known"}


def diagnosis_html(d: dict) -> str:
    """Each step of linking the two photos, in plain words, for field tests (D67). No photo, only numbers."""
    yes = lambda v: "yes" if v else "no"  # noqa: E731
    rows = [("Bank card in the close-up", yes(d.get("card_in_close_up")) + ("" if d.get("card_in_close_up") else
             " (tick \"I put a bank or credit card next to the crack\", or the card was not found there)")),
            ("Crack line in the close-up", yes(d.get("crack_line_in_close_up"))),
            ]
    if "card_plainness" in d:
        rows.append(("Card print (needs 4 or more)", str(d["card_plainness"])))
    if "card_upright_in_photo" in d:
        rows.append(("Card lies upright in the photo", yes(d["card_upright_in_photo"])))
    if "look_scores" in d:
        rows.append(("Best places by the card's look (needs 0.5)", ", ".join(map(str, d["look_scores"])) or "none"))
        rows.append(("Card outline found there", ", ".join(yes(v) for v in d.get("outline_found", [])) or "none"))
        if d.get("outline_look"):
            rows.append(("Outline looks like the card (needs 0.5)", ", ".join(map(str, d["outline_look"]))))
    if "card_link" in d:
        rows.append(("Link through the card", d["card_link"]))
    if "key_points" in d:
        rows.append(("Matching key points (needs 20)", str(d["key_points"])))
    if "true_vertical_found" in d:
        rows.append(("Room lines for the true vertical (needs 2)", f'{d.get("room_lines", 0)}, '
                     + ("found" if d["true_vertical_found"] else "not enough")))
    if "element_edges" in d:
        rows.append(("Two long edges of the element found", yes(d["element_edges"])))
    return "".join(f'<p class="note"><b>{k}:</b> {v}</p>' for k, v in rows)


def _position_cell(result) -> tuple[str, str]:
    """Position on the element (core.where_on_element): from the two photos linked (D66), else from the crack on
    photo 2 (D62), else not known, counted as an end zone. Said in plain words for the resident."""
    t = result.triage or {}
    pos = t.get("position", "unknown")
    if result.element is None:
        return "—", "where on the column, beam or wall the crack sits: send photo 2"
    if pos == "end_zone":
        return "Near an end", ("close to where it meets a floor, beam or column. The steel bars are anchored there, "
                               "so a crack there counts more.")
    if pos == "middle":
        return "In the middle", ("away from the ends of the " + (t.get("element_name") or "element")
                                 + ", where a crack counts less.")
    return "Not known", ("the app could not place the crack on the element, so it counts it as near an end, the "
                         "more serious case.")


def position_source(t: dict) -> str:
    return "from photo 2" if "photo of the whole element" in (t.get("position_reason") or "") else "from the two photos"


def _type_sub(result, s) -> str:
    if (result.crack is None or not result.crack.found) and result.pixel_shape is None:
        return "no crack line to read its direction and shape"
    if s is None or s.pattern is None:
        return "not clear from the photo: an expert decides"
    no_card = result.crack is None or not result.crack.found
    return ("suggested by the written rules" + (", read in the photo (no card)" if no_card else "")
            + ("" if s.clear else ", unclear"))


def level_block(result) -> None:
    t = result.triage
    if t is None:
        st.markdown(f'<p class="m-line"><b>{WAITING}</b></p>', unsafe_allow_html=True)
        return
    st.markdown(f'<p class="statement">{state(t["level"])}</p><p class="reason">{t["reason"]}</p>'
                + (f'<p class="m-line">{t["why"]}</p>' if t.get("why") else "")
                + f'<p class="m-line">{t["next_step"]}</p>'
                + ('<p class="m-line m-red"><b>An expert must confirm this result.</b></p>'
                   if t["engineer_review"] else ""), unsafe_allow_html=True)


def _cell(label: str, value: str, sub: str = "", red: bool = False) -> str:
    return (f'<div><div class="m-lab">{label}</div><div class="m-val{" m-red" if red else ""}">{value}</div>'
            f'<div class="m-sub">{sub}</div></div>')


def measurement_block(result, name: str) -> None:
    """Shown only when a bank card is in the photo (spec/features/app_measure.md)."""
    card, c = result.card, result.crack
    tilt_sub = (f"90° = straight on · {card.status} · left-right {abs(card.tilt_left_right_deg):.0f}°, up-down "
                f"{abs(card.tilt_up_down_deg):.0f}° off")
    cells = []
    if result.measured:
        cells += [_cell("Width, widest point", f"{c.width_max_mm:.2f} mm", f"± {c.width_uncertainty_mm:.2f} mm"),
                  _cell("Width, median", f"{c.width_median_mm:.2f} mm"),
                  _cell("Length", f"{c.length_main_mm:.0f} mm", f"all branches {c.length_total_mm:.0f} mm")]
    cells.append(_cell("Camera angle to the wall", f"{90 - card.tilt_deg:.0f}°", tilt_sub, red=card.status == "retake"))
    if result.measure_note:
        st.markdown(f'<p class="m-line"><b>Width not measured.</b> {result.measure_note}</p>', unsafe_allow_html=True)
    for w in result.warnings:
        st.markdown(f'<p class="note">{w}</p>', unsafe_allow_html=True)
    with st.expander("Measurement details"):  # the main numbers are in the picture above (D83)
        st.markdown('<div class="m-grid">' + "".join(cells) + "</div>", unsafe_allow_html=True)
        st.markdown(f'<p class="note">Camera: straight from {90 - TILT_OK_DEG:g}° to the wall, retake below '
                    f'{90 - TILT_RETAKE_DEG:g}° (illustrative).</p>', unsafe_allow_html=True)
        if result.band():
            st.markdown(f'<p class="note">Width band of the risk matrix (upper end of the width): '
                        f'<b>{result.band()}</b>. Not a level: the level also needs the pattern and the element.</p>',
                        unsafe_allow_html=True)
        if c is not None and c.found and c.angle_to_vertical_deg is not None:
            st.markdown(f'<p class="note">Crack shape: {c.angle_to_vertical_deg:.0f}° from vertical · straightness '
                        f'{c.straightness:.2f} · coherence {c.coherence:.2f} · {c.n_loops} closed cells · branches '
                        f'{c.branch_ratio:.1f}x main length</p>', unsafe_allow_html=True)
        _downloads(result, name)


def _downloads(result, name: str) -> None:
    report = {"photo": Path(name).stem, **result.to_dict()}
    buf = io.BytesIO()
    result.overlay.save(buf, "PNG")
    d1, d2 = st.columns(2)
    d1.download_button("Result (JSON)", json.dumps(report, indent=2), f"{Path(name).stem}_measurement.json",
                       "application/json", width="stretch")
    d2.download_button("Overlay (PNG)", buf.getvalue(), f"{Path(name).stem}_overlay.png", "image/png",
                       width="stretch")


def _wall_href(**extra) -> str:
    """A link inside the wall that keeps its key (needed when the wall is opened through the public link)."""
    from urllib.parse import urlencode
    return "?" + urlencode({"wall": st.query_params.get("wall") or "", **extra})




@st.fragment
def view_switch() -> None:
    """D227: under the title, above the globe: the cases to review and the ones the expert confirmed."""
    from app.confirm import CONFIRMED, REVIEW
    view = wall_view()
    st.markdown(f"<style>html:root .stApp.stApp .st-key-view_{view} button {{ box-shadow: 0 2px 0 var(--gh-fg) !important; }} "
                f"html:root .stApp.stApp .st-key-view_{view} button p {{ color: var(--gh-fg) !important; }}</style>",
                unsafe_allow_html=True)  # the open view in the name's colour, the other one grey
    with st.container(key="sl-views", horizontal=True, gap="medium", width="content"):
        for v, name in ((REVIEW, "To review"), (CONFIRMED, "Confirmed")):
            if st.button(name, key=f"view_{v}", type="tertiary", width="content") and view != v:
                if v == CONFIRMED:
                    st.query_params["view"] = CONFIRMED
                else:
                    st.query_params.pop("view", None)
                st.session_state["opened"], st.session_state["item"] = None, None
                st.rerun(scope="app")


@st.fragment(run_every=4)
def wall_grid() -> None:
    """One tab per risk level with its count, highest risk first (D78); no photo is shown until a tab opens that collection. Each card opens
    its result over the wall, without leaving the page (D77)."""
    shown = wall_entries()  # D152: &set=real keeps the real cases only
    groups = {e.number: group_of(e) for e in shown}  # by risk (D78); in Confirmed by the expert's level (D227)
    entries = [e for e in shown if groups[e.number] is not None]
    counts = {s: sum(groups[e.number] == s for e in entries) for s in RISK_TABS}
    st.markdown(status_strip(entries, groups), unsafe_allow_html=True)  # D155
    done = wall_view() == "confirmed"
    st.markdown(f'<div class="b-sec"><p class="b-eye">{"Confirmed" if done else "To review"}</p><p class="b-h2">'
                f'{"What you decided." if done else "Where do you want to start?"}</p></div>', unsafe_allow_html=True)
    if not entries and wall_view() == "confirmed":  # D227
        st.markdown('<div class="wall-empty"><b>You have not confirmed a case yet</b><span>Open a case in To review, check it '
                    'and confirm it: it appears here under your level.</span></div>', unsafe_allow_html=True)
    elif not entries:  # D161: a calm panel, not a bare page
        st.markdown('<div class="wall-empty"><b>No cases yet</b><span>Shared photos appear here by themselves, the most '
                    'urgent first. Open the phone page to send one, or start the simulated residents.</span></div>',
                    unsafe_allow_html=True)
    if "opened" not in st.session_state:  # coming back from a result's page: reopen its collection
        back = st.query_params.get("open")
        st.session_state["opened"] = back if back in RISK_TABS else None
    opened = st.session_state.get("opened")
    with st.container(key="gh-tabs", horizontal=True, gap="small"):  # GitHub's tabs, each with its counter (D76)
        for s in RISK_TABS:
            with st.container(key=f"gh-tab-{s.replace(' ', '-')}", gap=None):
                if st.button(f"{said(s)} `{counts[s]}`", key=f"open_{s}", width="content",
                             type="primary" if opened == s else "secondary"):
                    opened = None if opened == s else s  # a second click closes it
                    st.session_state["opened"] = opened
    if opened is None:
        st.markdown('<div class="gh-blank">Click a category to see its cases.<br>Not sure yet: the app is not sure, '
                    'so an expert must check it.</div>', unsafe_allow_html=True)
        return
    mine = [e for e in entries if groups[e.number] == opened]
    if not mine:
        st.markdown(f'<div class="gh-blank">No result in "{said(opened)}" yet.</div>', unsafe_allow_html=True)
        return
    if opened in ("Expert needed", "Not sure yet"):
        st.markdown(f'<p class="d-note">{NOT_SURE_HELP}</p>', unsafe_allow_html=True)
    with st.container(key="gh-view", horizontal=True, gap="small"):  # D141: the expert picks how the cases are laid out
        view = st.session_state.setdefault("wall_view", "Rows")
        for v, name, icon in (("Rows", "List", ":material/view_list:"), ("Cards", "Cards", ":material/grid_view:")):
            st.button(name, key=f"view_{v}", icon=icon, width="content", type="primary" if view == v else "secondary",
                      on_click=st.session_state.__setitem__, args=("wall_view", v))
        if view == "Cards":
            mine = _page_of(mine, opened)
    if view == "Rows":  # one under the other, by waiting time (D130)
        category_board(mine, opened)
    else:
        cards(mine)


def _rated(e) -> bool:
    """D161: the expert has saved a reading of this photo (engineer_reading, D158)."""
    from app import engineer_reading
    rated = st.session_state.get("_rated_now")
    if rated is None or rated[0] != engineer_reading.stamp():
        rated = (engineer_reading.stamp(), set(engineer_reading.latest()))
        st.session_state["_rated_now"] = rated
    return engineer_reading.case_id(e.thumb) in rated[1]


def status_strip(entries: list, groups: dict) -> str:
    """D155, D230: the wall's numbers at a glance, one quiet line under the map: open cases, waiting for an expert,
    over the time limit, exposed steel, measured in mm. Hovering one lists its cases. Counts only: no level is
    changed."""
    import time
    from html import escape
    now = time.time()
    steel = lambda e: bool((e.stats.get("exposed_steel") or {}).get("seen")  # noqa: E731
                           or (e.stats.get("exposed_steel_on_element_photo") or {}).get("seen"))
    cells = (("Open cases", entries, "on the four tabs", ""),
             ("Need you", [e for e in entries if groups[e.number] in ("Category 3", "Not sure yet")],
              "Category 3 and Not sure yet", "#f85149"),
             ("Over the limit", [e for e in entries if age_band(age_days(e.stats, now), groups[e.number]) == "overdue"],
              "past the waiting or recheck time", "#e5a50a"),
             ("Exposed steel", [e for e in entries if steel(e)], "Category 3 by rule (D112)", "#f85149"),
             ("Measured in mm", [e for e in entries if e.stats.get("measured")], "with a bank card", ""),
             ("Rated by you", [e for e in entries if _rated(e)], "the two risks (D158)", ""))

    def pop(name: str, sub: str, es: list) -> str:
        rows = "".join(f'<em style="--c:{CATEGORY_HEX.get(groups[e.number], "#8b949e")}">#{e.number} · '
                       f'{escape(said(groups[e.number]))}' + (f' · {escape(_demo_words(e))}' if _demo_words(e) else "")
                       + "</em>" for e in es[:40])
        more = f"<i>and {len(es) - 40} more</i>" if len(es) > 40 else ""
        return f'<div class="kpi-pop"><i>{escape(name)}: {escape(sub)}</i>{rows or "<i>No case.</i>"}{more}</div>'

    return '<div class="kpi">' + "".join(
        '<div class="kpi-cell"' + (f' style="--k:{c}"' if c and es else "") + f'><b>{len(es)}</b><span>{name}</span>'
        f'{pop(name, sub, es)}</div>' for name, es, sub, c in cells) + "</div>"


def tech_line(d: dict) -> str:
    """D155: the case's numbers for the expert, in one monospace line; '—' where a value is not known."""
    c, t = d.get("crack") or {}, d.get("triage") or {}
    card, conf = d.get("card") or {}, d.get("confidence")
    sh = (c.get("shape") if c.get("found") else None) or d.get("shape_in_pixels") or {}
    f = lambda v, fmt: "—" if v is None else format(v, fmt)  # noqa: E731
    if d.get("measured") and c.get("width_max_mm") is not None:
        w = f'w<sub>max</sub> {c["width_max_mm"]:.2f} ± {f(c.get("width_uncertainty_mm"), ".2f")} mm'
        rest = [f'w<sub>med</sub> {f(c.get("width_median_mm"), ".2f")} mm', f'L {f(c.get("length_main_mm"), ".0f")} mm']
    elif ((d.get("scale_estimate") or {}).get("crack") or {}).get("width_max_mm") is not None:
        e = d["scale_estimate"]["crack"]
        w, rest = f'w<sub>max</sub> ≈ {e["width_max_mm"]:.2f} ± {f(e.get("uncertainty_mm"), ".2f")} mm (door)', []
    else:
        w, rest = "w — (no card)", []
    items = [w, *rest, f'θ {f(sh.get("angle_to_vertical_deg"), ".0f")}° to vertical',
             f'p {f(conf, ".0%")}', f'cam {f(None if not card else 90 - card["tilt_deg"], ".0f")}°',
             f'{(t.get("element_probability") is not None and format(t["element_probability"], ".0%")) or "—"} element']
    return '<div class="wo-tech">' + "".join(f"<span>{i}</span>" for i in items) + "</div>"


def _case_title(d: dict) -> str:
    """Element and crack type in words, as scored (D232)."""
    t = d.get("triage") or {}
    el = (((t.get("score") or {}).get("element")) or t.get("element_name") or (d.get("element") or {}).get("name")
          or "element not known")
    return f'{el.capitalize()}, {(t.get("pattern_name") or "crack type not clear").lower()}'


def _why(d: dict) -> str:
    """The case's reason without the decision numbers of our own log (D233...): they mean nothing to the reader."""
    import re
    return said(re.sub(r"\s*\(D\d+\)", "", str((d.get("triage") or {}).get("reason") or d.get("reason") or "")))


def _width_words(d: dict) -> str:
    c, e = d.get("crack") or {}, (d.get("scale_estimate") or {}).get("crack") or {}
    if d.get("measured") and c.get("width_max_mm") is not None:
        return f'{c["width_max_mm"]:.2f} mm'
    if e.get("width_max_mm") is not None:
        return f'≈ {e["width_max_mm"]:.2f} mm'
    return "no crack left" if (d.get("edited") or {}).get("left") == 0 else "not measured"


def _edited(entry, live: bool = False) -> dict:
    """D272: the case's facts after the expert's crack edits: the widest point and the length of the cracks left, also
    before "Done" (live: the opened case). The level stays: only the expert changes it (D227)."""
    import re

    from app import edits
    d = entry.stats
    mine = [c for c in d.get("corrections") or [] if c.get("by") == "engineer"]
    edit = ((st.session_state.get("corr_draft") or {}).get(entry.number) if live else None) or (mine[-1] if mine else None)
    if edit is None and live and entry.zoom:
        edit = recall(entry.zoom, (entry.marks or {}).get("cracks") or [])
    now = edits.left_after(entry.marks, (edit or {}).get("removed"))
    if now is None or now["unit"] != "mm":
        return d
    est = not d.get("measured") and ((d.get("scale_estimate") or {}).get("crack") or {}).get("width_max_mm") is not None
    if not d.get("measured") and not est:
        return d
    was = d["scale_estimate"]["crack"]["width_max_mm"] if est else (d.get("crack") or {}).get("width_max_mm")
    n = f'{now["removed"]} crack{"" if now["removed"] == 1 else "s"} taken away'
    new = {"width_max_mm": now["width"]}
    if now["length"] is not None:
        new["length_main_mm"] = now["length"]
    out = {**d, "edited": {**now, "was": was}}
    if est:
        out["scale_estimate"] = {**d["scale_estimate"], "crack": {**d["scale_estimate"]["crack"], **new}}
    else:
        out["crack"] = {**d["crack"], **new}
    said = (f'Widest {now["width"]:.2f} mm' + ("" if now["length"] is None else f', length {now["length"]:.0f} mm')
            if now["width"] is not None else "No measured crack left")
    tail = f'{said} after your edits ({n}). The app\'s level was read with {was:.2f} mm: pick yours.' if was else f"{said} ({n})."
    out["reason"] = re.sub(r"Widest [^.]*\.\d+ ± .*$", "", str(d.get("reason") or ""), flags=re.S).strip() + " " + tail
    return out


def _outline_at(e, p: dict) -> list:
    """D262: the case's real building around its point on the map, in metres; [] when no building was chosen, and then
    none is drawn."""
    import math
    b = getattr(e, "building", None) or {}
    if not b.get("outline") or b.get("lat") is None or b.get("lon") is None:
        return []
    dx = (b["lon"] - p["lon"]) * 111_320 * math.cos(math.radians(p["lat"]))
    dy = (b["lat"] - p["lat"]) * 111_320
    return [[round(x + dx, 2), round(y + dy, 2)] for x, y in b["outline"]] if math.hypot(dx, dy) < 300 else []


def _steel_seen(d: dict) -> bool:
    return bool((d.get("exposed_steel") or {}).get("seen") or (d.get("exposed_steel_on_element_photo") or {}).get("seen"))


def _page_of(mine: list, tab: str) -> list:
    """D252: the cards three at a time, with a round arrow on each side."""
    key, last = f"page_{tab}", max(0, (len(mine) - 1) // 3)
    page = min(st.session_state.get(key, 0), last)
    st.space("stretch")
    st.button("", key="b-prev", icon=":material/arrow_back:", disabled=page == 0, help="Earlier cases",
              on_click=st.session_state.__setitem__, args=(key, page - 1))
    st.markdown(f'<div class="b-dots">{page + 1} / {last + 1}</div>', unsafe_allow_html=True, width="content")
    st.button("", key="b-next", icon=":material/arrow_forward:", disabled=page == last, help="More cases",
              on_click=st.session_state.__setitem__, args=(key, page + 1))
    return mine[3 * page:3 * page + 3]


def cards(mine: list) -> None:
    """The cases side by side: what it is, why, then photo 1 with photo 2 inset (D252)."""
    with st.container(key="gh-cards"):  # each card opens its result over the wall, on the same page (D77)
        for e in mine:
            d = e.stats
            with st.container(key=f"card-{e.number}"):
                st.markdown(
                    f'<div class="wall-photo" title="Open result {e.number}"><div class="top">'
                    f'<span class="name">{_case_title(d)}</span><i class="b-go"></i></div>'
                    f'<p class="say">{_why(d)}</p><div class="pic">'
                    f'<img src="data:image/jpeg;base64,{base64.b64encode(e.thumb).decode()}" alt="Result {e.number}">'
                    + (f'<img class="inset" src="data:image/jpeg;base64,{base64.b64encode(e.photo2).decode()}" '
                       f'alt="Photo 2 of result {e.number}">' if e.photo2 else "")
                    + f'</div><div class="meta"><span class="num">#{e.number}</span>{_photo_badge(d)}'
                    + (label("DEMO PLACE", "demo") + f"<span>{_demo_words(e)}</span>" if _demo_words(e) else "")
                    + (label("✓ RATED", "rated") if _rated(e) else "") + '</div></div>',
                    unsafe_allow_html=True)
                matrix_pop(e)  # D252: the risk matrix under the pointer, as on the rows
                if st.button(f"Open result {e.number}", key=f"open-item-{e.number}"):
                    st.session_state["item"] = e.number
                    st.rerun(scope="app")  # the overlay belongs to the page, not to this refreshing grid


# Category 3 by how long each case has waited since it came in (review 28 Nov): new within 3 days, to look at
# urgently from 3 to 7 days, an urgent case after 7 days. Layout after a work-order list, made for a wide screen.
AGE_BANDS = (("overdue", "Urgent case", "waiting more than 7 days", 7.0, None),
             ("soon", "Look at urgently", "waiting 3 to 7 days", 3.0, 7.0),
             ("new", "New", "came in within the last 3 days", 0.0, 3.0))
# D141: Category 2 and 1 wait for a new photo, not for an expert: in 1 month and 6 months (the risk matrix's next
# steps); the last 7 days before are "soon". Illustrative until calibrated.
RECHECK = {"Category 2": (30.0, "1 month"), "Category 1": (183.0, "6 months")}


def bands_for(level: str) -> tuple:
    """(key, name, line under it, from day, to day) for a tab: the expert's wait, or the recheck date."""
    if level not in RECHECK:
        return AGE_BANDS
    days, words = RECHECK[level]
    return (("overdue", "Recheck due", f"more than {words} since the photo", days, None),
            ("soon", "Recheck soon", "in the next 7 days", days - 7, days),
            ("new", "Waiting", f"a new photo {words} after this one", 0.0, days - 7))


AGE_COLOURS = {"overdue": "#f85149", "soon": "#e5a50a", "new": "#22d3ee"}  # D162: the phone's blue


def age_days(stats: dict, now: float | None = None) -> float:
    """Days since the case came in (received_at); 0 when not known."""
    import time
    t = stats.get("received_at")
    return 0.0 if not t else max(0.0, ((now or time.time()) - float(t)) / 86400.0)


def age_band(days: float, level: str = "Category 3") -> str:
    over, soon = bands_for(level)[0][3], bands_for(level)[1][3]
    return "overdue" if days > over else "soon" if days >= soon else "new"


def _age_words(days: float) -> str:
    if days < 1:
        h = int(days * 24)
        return "just now" if h < 1 else f"{h} h open"
    return f"{int(days)} day{'s' if int(days) != 1 else ''} open"


def _app_said(e, level: str) -> str:
    """D231: when the expert's matrix gives another level, the app's, smaller."""
    app = (e.stats.get("triage") or {}).get("level")
    return f'<small class="app-said">the app decided {said(app)}</small>' if app and engineer_level(e) and app != level else ""


def matrix_pop(e) -> None:
    """D231: the risk matrix the app used, shown while the pointer rests on a case (rows, and cards since D252)."""
    from app import matrix_view
    t = e.stats.get("triage")
    if not t:
        return
    row = _matrix_edits().get(_case_of(e))
    st.markdown('<div class="mx-pop">' + matrix_view.html(e.stats, row["points"] if row else None, with_css=False)
                + "</div>",
                unsafe_allow_html=True)


def _thin_labels(e, d: dict) -> str:
    """Luis, 14 Dec 2026 (feedback.py): serious but much missing; the resident already asked for more."""
    from app import feedback
    if _case_of(e) in _confirmed():
        return ""
    asked = _asks().get(_case_of(e))
    return ((label("SERIOUS · INFO MISSING", "danger") if feedback.thin(d) else "")
            + (label("ASKED: " + ", ".join(feedback.ASKS[k][0].lower() for k in asked), "attention") if asked else ""))


def _wo_row(e, days: float, level: str = "Category 3", why: str = "") -> str:
    """One case as a wide card (D252): photo; number, what it is and why; then the facts an expert looks for first."""
    import time as _t
    from html import escape
    d = _edited(e)
    t, band, limit = d.get("triage") or {}, age_band(days, level), bands_for(level)[0][3]
    position = (t.get("position_name") or "not known").split(" (")[0]
    got = _t.strftime("%d %b %H:%M", _t.localtime(d["received_at"])) if d.get("received_at") else "time not known"
    place = d.get("place") or {}
    where = f'{place["lat"]:.4f}, {place["lon"]:.4f}' if place.get("lat") is not None else "not shared"
    if _demo_words(e):  # D152: a place chosen by the team, never where the photo was taken
        where = f"{_demo_words(e)} (demo place)"
    left = (f"{max(1, int(days - limit))} days over" if band == "overdue" else
            f"{max(0, limit - days):.0f} days to the " + ("limit" if level not in RECHECK else "new photo"))
    conf = d.get("confidence")
    facts = [("Widest", _width_words(d)), ("Position", position), ("Model sure", "—" if conf is None else f"{conf:.0%}"),
             ("Priority", why), ("Received", got), ("Place", where), ("Building", _building_line(e))]
    return (f'<div class="wo-row"><img src="data:image/jpeg;base64,{base64.b64encode(e.thumb).decode()}" '
            f'alt="Result {e.number}"><div class="wo-main"><div class="wo-id">#{e.number:03d} {said(level)}'
            + _app_said(e, level)
            + (label("TEST", "demo") if d.get("test") else "") + (label("DEMO PLACE", "demo") if _demo_words(e) else "")
            + (label("✓ RATED", "rated") if _rated(e) else "")
            + ("" if t else label(WAITING_SHORT, "done"))
            + (f'<span class="wo-miss" title="{escape(", ".join(w for w, _ in gone))}"><i>!</i>{len(gone)} missing or not clear</span>'
               if (gone := _missing(e)) else "")
            + _thin_labels(e, d)
            + f'</div><div class="wo-title">{_case_title(d)}</div><p class="wo-why">'
            + ('<span class="wo-steel">Exposed steel.</span> ' if _steel_seen(d) else "")
            + f'{_why(d)}</p><div class="wo-facts">'
            + "".join(f"<div><small>{k}</small>{v}</div>" for k, v in facts if v)
            + f'<div{" class=late" if band == "overdue" else ""}><small>{_age_words(days)}</small>{left}</div></div></div>'
            '<i class="b-go"></i></div>')


PRIORITY_COLOURS = ("#f85149", "#e5a50a", "#22d3ee")  # the most urgent first, as the age bands


def category_board(mine: list, level: str) -> None:
    """One tab's cases by priority (D153): counters on top, from the most to the least urgent, each one a filter; then
    the cases, the most urgent first and the longest waiting first inside each. Priority by written rules
    (src/triage/priority.py); it never changes the level."""
    import time
    from triage.priority import priority, tiers
    now, ts = time.time(), tiers(level)
    ages = {e.number: age_days(e.stats, now) for e in mine}
    why = {e.number: priority(level, e.stats, ages[e.number]) for e in mine}
    groups = {k: sorted([e for e in mine if why[e.number][0] == k], key=lambda e: -ages[e.number]) for k, *_ in ts}
    colour = {k: PRIORITY_COLOURS[min(i, 2)] if len(ts) > 2 or i == 0 else PRIORITY_COLOURS[2] for i, (k, *_) in enumerate(ts)}
    pick_key = f"prio_{level}"
    picked = st.session_state.get(pick_key)
    with st.container(key="wo-picks", horizontal=True, gap="small"):
        for k, name, sub in (("all", f"All {said(level)}", "every case of this tab"), *ts):
            n = len(mine) if k == "all" else len(groups[k])
            on = picked == k or (picked is None and k == "all")
            with st.container(key=f"card-pick-{k}"):
                st.markdown(f'<div class="wo-stat{" on" if on else ""}" style="--band:{colour.get(k, "var(--gh-accent)")}">'
                            f'<b>{n}</b><span>{name}</span><small>{sub}</small></div>', unsafe_allow_html=True)
                st.button(f"Show {name}", key=f"open-item-pick-{level}-{k}", on_click=st.session_state.__setitem__,
                          args=(pick_key, None if k == "all" else k))
    for k, name, sub in ts:
        if not groups[k] or picked not in (None, k):
            continue
        st.markdown(f'<p class="wo-head" style="--band:{colour[k]}">{name} <span>({len(groups[k])}) · {sub}'
                    '</span></p>', unsafe_allow_html=True)
        for e in groups[k]:
            with st.container(key=f"card-{e.number}"):
                st.markdown(_wo_row(e, ages[e.number], level, why[e.number][1]), unsafe_allow_html=True)
                matrix_pop(e)  # D231
                if st.button(f"Open result {e.number}", key=f"open-item-{e.number}"):
                    st.session_state["item"] = e.number
                    st.rerun(scope="app")
    if picked is not None and not groups.get(picked):
        st.markdown('<div class="gh-blank">No case at this priority.</div>', unsafe_allow_html=True)


def _photo_badge(stats: dict) -> str:
    """Under the photo in the gallery, as labels: TEST, the widest width when measured, the level once given, and
    the element (D53)."""
    c = stats.get("crack") or {}
    out = label("TEST", "demo") if stats.get("test") else ""
    if stats.get("measured") and c.get("width_max_mm") is not None:
        out += label(f'{c["width_max_mm"]:.2f} mm', "accent")
    elif ((stats.get("scale_estimate") or {}).get("crack") or {}).get("width_max_mm") is not None:  # D116
        out += label(f'≈ {stats["scale_estimate"]["crack"]["width_max_mm"]:.2f} mm', "accent")
    t, e = stats.get("triage"), stats.get("element")
    if t:
        out += label(t["level"]) + f'<span>{(t["element_name"] or "element unknown").capitalize()}</span>'
    else:
        out += label(WAITING_SHORT, "done")
        if e:
            out += f'<span>{(e["name"] or ELEMENT_WORDS.get(e["answer"], e["answer"])).capitalize()}</span>'
    return out


def where_what_html(d: dict) -> str:
    """The result page's block: element, position, type and level, each with where it comes from (D53)."""
    t, e, s = d.get("triage"), d.get("element"), d.get("pattern_suggestion")
    if not (t or e):
        return ""
    if t:
        cells = [_big("Element", (t["element_name"] or "not clear").capitalize(), "",
                      f'element model, {t["element_probability"]:.0%}'),
                 _big("Position", t["position_name"].split(" (")[0].capitalize(), "",
                      position_source(t) if t.get("position") in ("end_zone", "middle") else "counts as an end zone"),
                 _big("Type", (t["pattern_name"] or "not clear").capitalize(), "", "written rules"),
                 *_parts_big(d),
                 _big("Level", state(t["level"]), "", "risk matrix, written rules")]
        tail = (f'<p class="d-line">{t["reason"]} {t.get("why") or ""} {t["next_step"]}</p>'
                + ('<p class="d-line d-red"><b>An expert must confirm this result.</b></p>'
                   if t["engineer_review"] else ""))
    else:
        cells = [_big("Element", (e["name"] or ELEMENT_WORDS.get(e["answer"], e["answer"])).capitalize(), "",
                      f'model, {e["probability"]:.0%}', red=e["could_be_column"]),
                 _big("Type", (s["pattern_name"] or "not clear").capitalize() if s else "—", "",
                      "suggested by the written rules" if s and s["pattern_name"] else "not clear"),
                 *_parts_big(d)]
        tail = f'<p class="d-line">{WAITING}</p>'
    return '<div class="d-grid d-words">' + "".join(cells) + "</div>" + tail


def _parts_big(d: dict) -> list[str]:
    """The result page's 'Lies on' cell from SAM 3.1 (D70), when it ran; shown only, not used by the level."""
    if not d.get("parts"):
        return []
    value, sub = parts_words(d["parts"])
    return [_big("Lies on", value, "", sub)]


def _big(label: str, value: str, unit: str = "", sub: str = "", red: bool = False) -> str:
    return (f'<div class="d-cell"><div class="d-lab">{label}</div><div class="d-val{" d-red" if red else ""}">'
            f'{value}<span class="d-unit">{unit}</span></div><div class="d-sub">{sub}</div></div>')


def _img(data: bytes, alt: str) -> str:
    return f'<img class="d-photo" src="data:image/jpeg;base64,{base64.b64encode(data).decode()}" alt="{alt}">'


def _head_html(entry) -> str:
    """D273: the case's number and its category, pinned at the top; the app's answer stays beside the expert's own."""
    from app import case_panel
    d = entry.stats
    group = risk_group(d) or (d.get("triage") or {}).get("level") or entry.statement
    mine = (_confirmed().get(_case_of(entry)) or {}).get("level") or engineer_level(entry)
    return case_panel.head(entry.number, mine or group, group, bool(mine) and mine != group, d)


def _read_html(entry) -> str:
    """D273: what the app read, in four pictures, and what else counts in short labels."""
    from app import case_panel
    d = _edited(entry, live=True)  # D272
    from app.missing import line
    return line(_missing(entry)) + case_panel.tiles(d) + case_panel.signs(d)


def _missing(entry) -> list:
    """D285: what is missing or not clear in this case; words only."""
    from app.missing import missing
    return missing(entry.stats, bool(getattr(entry, "photo2", None)), getattr(entry, "building", None))


def _views_html(entry) -> str:
    """Photo 1 seen three more ways (D81): width heatmap, confidence heatmap, enhanced view (not an X-ray)."""
    views = getattr(entry, "views", None) or {}
    if not views:
        return ""
    cells = "".join(f'<div><p class="d-lab">{name}</p>{_img(data, f"Result {entry.number}, {name}")}</div>'
                    for name, data in views.items())
    return _box("Photo 1 · heatmaps and enhanced view",
                f'<div class="d-views">{cells}</div><p class="d-note">Shown only: the level does not use them. No '
                'stress map: that needs a structural model with the loads and materials, not a photo.</p>')


def _steps_html(entry) -> str:
    """The photo in steps, for the expert (review 26 Nov 2026): photo, crack over it, crack alone, unusual surface."""
    from app.sequence import steps_from_entry
    s = steps_from_entry(entry.zoom, entry.marks)
    if len(s) < 2:
        return ""
    cells = "".join(f'<div><p class="d-lab">{cap}</p>{_img(jpg, f"Result {entry.number}, {cap}")}</div>' for cap, jpg in s)
    return _box("Photo 1 · step by step", f'<div class="d-views">{cells}</div>')


def _photo2_html(entry) -> str:
    d = entry.stats
    return ((_box("Photo 2 · the whole element", _img(entry.photo2, f"Result {entry.number}, photo 2"))
             if entry.photo2 else _box("Photo 2 · the whole element",
                                       '<p class="d-note">No photo of the whole element yet.</p>'))
            + (_box("Photo 2 read by SAM 3.1 · the parts it found",
                    _img(entry.parts_img, f"Result {entry.number}, parts found by SAM 3.1")
                    + f'<p class="d-note">{(d.get("parts") or {}).get("reason", "")} Shown only: the level '
                    'does not use it.</p>') if entry.parts_img else ""))


def _facts_html(d: dict) -> str:
    """The measurement, element, position, type and level, and the notes."""
    card, c = d.get("card"), d.get("crack") or {}
    conf = d.get("confidence")
    html = []
    if d.get("measured"):
        html.append('<div class="d-hero">' + _big("Width, widest point", f'{c["width_max_mm"]:.2f}', " mm",
                                                  f'± {c["width_uncertainty_mm"]:.2f} mm') + "</div>")
        cells = [_big("Width, median", f'{c["width_median_mm"]:.2f}', " mm"),
                 _big("Length", f'{c["length_main_mm"]:.0f}', " mm", f'all branches {c["length_total_mm"]:.0f} mm')]
    elif (d.get("scale_estimate") or {}).get("crack"):  # D116: from a door in photo 2, an estimate
        e = d["scale_estimate"]
        html.append('<div class="d-hero">' + _big("Width, widest point, ESTIMATED", f'≈ {e["crack"]["width_max_mm"]:.2f}',
                                                  " mm", f'± {e["crack"]["uncertainty_mm"]:.2f} mm · {e["basis"]}')
                    + "</div>")
        cells = [_big("Length, estimated", f'≈ {e["crack"]["length_mm"]:.0f}', " mm", e["name"])] \
            if e["crack"].get("length_mm") is not None else []
    elif d.get("estimate"):  # TEST cases only (D62): an estimate, never a measurement
        e = d["estimate"]
        html.append('<div class="d-hero">' + _big("Width of the marked damage, ESTIMATED (not measured)",
                                                  f'≈ {e["width_max_mm"]:g}', " mm",
                                                  f'± {e["uncertainty_mm"]:g} mm · {e["basis"]}') + "</div>")
        cells = [_big("Length, estimated", f'≈ {e["length_mm"]}', " mm", "from photo 2")]
    else:
        why = d.get("measure_note") or "No bank card in the photo: no measurement in mm."
        html.append(f'<p class="d-none">Width not measured</p><p class="d-line">{why}</p>')
        cells = []
    if card:
        cells.append(_big("Camera angle to the wall", f'{90 - card["tilt_deg"]:.0f}', "°",
                          f'90° = straight on · {card["status"]} · left-right {abs(card["tilt_left_right_deg"]):.0f}°, '
                          f'up-down {abs(card["tilt_up_down_deg"]):.0f}° off', red=card["status"] == "retake"))
    if conf is not None:
        cells.append(_big("Model confidence", f"{conf:.0%}"))
    if cells:
        html.append('<div class="d-grid">' + "".join(cells) + "</div>")
    html = [_box("Measurement", "".join(html))]
    if where_what_html(d):
        html.append(_box("Element, position, type and level", where_what_html(d)))
    if d.get("width_band_of_upper_end"):
        html.append(f'<p class="d-line">Width band of the risk matrix: <b>{d["width_band_of_upper_end"]}</b>. Not a '
                    'level: the level also needs the crack pattern and the element.</p>')
    sh = (c.get("shape") if c.get("found") else None) or d.get("shape_in_pixels") or {}
    if sh.get("angle_to_vertical_deg") is not None:
        html.append(f'<p class="d-note">Crack shape{" (in the photo, no card)" if sh.get("source") else ""}: '
                    f'{sh["angle_to_vertical_deg"]:.0f}° from vertical · straightness '
                    f'{sh["straightness"]:.2f} · coherence {sh["coherence"]:.2f} · {sh["n_loops"]} closed cells · '
                    f'branches {sh["branch_ratio"]:.1f}x main length</p>')
    for w in d.get("warnings") or []:
        html.append(f'<p class="d-note">{w}</p>')
    html.append(f'<p class="d-note">{NOT_A_SAFETY_CHECK} Thresholds illustrative until calibrated.</p>')
    return "".join(html)


def result_page(number: int) -> None:
    """One shared result on its own page (a direct link, /?wall=...&item=<n>), laid out as a GitHub issue (D76).
    From the wall, a card opens the same result over the wall instead (result_overlay, D77)."""
    entry = shared()[3].get(number)
    st.markdown(wall_css(), unsafe_allow_html=True)  # the same design as the wall
    _mode_watcher()(key="sl_mode")
    from app import case_panel, matrix_view
    st.markdown(f"<style>{REVEAL_CSS}{matrix_view.CSS}{case_panel.css()}</style>", unsafe_allow_html=True)
    _reveal()(key="sl_reveal")
    st.markdown(WALL_HEAD_STYLE, unsafe_allow_html=True)  # D195: the same name at the top as on the wall
    wall_head()
    st.markdown(f'<a class="d-back" href="{_wall_href(**({"open": risk_group(entry.stats)} if entry and risk_group(entry.stats) else {}))}" '
                'target="_self">&larr; Back to the wall</a>', unsafe_allow_html=True)
    if entry is None:
        st.markdown('<p class="d-title">Result gone</p><p class="d-line">The wall keeps only the newest 200 shared '
                    'results, and none after the app stops.</p>', unsafe_allow_html=True)
        return
    st.markdown(_head_html(entry), unsafe_allow_html=True)
    left, right = st.columns([1.4, 1], gap="large")
    with left:
        entry_viewer(entry, 640)
    with right:
        st.markdown(_read_html(entry), unsafe_allow_html=True)  # D273
        ask_panel(entry)  # Luis, 14 Dec 2026
        confirm_panel(entry, overlay=False)  # D227
        case_tabs(entry, number)


def _teach(entry, case: str, element: str | None) -> str:
    """D228: what a confirmation teaches: the expert's crack edits retrain the crack model (behind its gate, D133),
    and his element is saved as a label for the element model's next batch retraining. Words for the toast."""
    from app import learning
    from element import labels
    words = ""
    draft = (st.session_state.get("corr_draft") or {}).pop(entry.number, None)
    if draft:
        e = blocks.save_entry_corrections(entry, draft, shared()[3])
        model, device, gpu = shared()[:3]
        words += (" The crack model is learning from your edits." if e.get("learn") and learning.request(model, device, gpu)
                  else " Your crack edits are kept.")
    if element:
        photo = entry.photo2_clean if blocks.may_train(entry) else None  # rule 9: a resident's consent does not cover training
        if labels.save(case, element, photo):
            words += f" Element saved for training ({labels.trainable()} of {labels.MIN_TO_RETRAIN} before a retraining)."
    return words


def ask_panel(entry) -> None:
    """Luis, 14 Dec 2026 (feedback.py): what the case lacks, and the expert asks the resident for it. The resident's
    page shows the ask within seconds; a confirmed case asks nothing more."""
    from html import escape
    from app import feedback
    case = _case_of(entry)
    if case in _confirmed() or entry.stats.get("statement") not in (CRACK, UNSURE):
        return
    lacks = feedback.missing(entry.stats)
    asks = _asks().get(case, {})
    if not lacks and not asks:
        return
    with st.container(key=f"sl-ask-{entry.number}"):
        head = "Serious, but much is missing" if feedback.thin(entry.stats) else "Missing"
        st.markdown(f'<p class="cc-ask">{head}</p><p class="d-note">'
                    + " · ".join(escape(feedback.MISSING[k]) for k in lacks) + "</p>", unsafe_allow_html=True)
        kinds = list(dict.fromkeys([feedback.FILLS[k] for k in lacks] + list(asks)))
        for k in kinds:
            name = feedback.ASKS[k][0]
            if k in asks:
                if st.button(f"Asked: {name} · take back", key=f"ask_undo_{k}_{entry.number}", icon=":material/undo:",
                             width="stretch"):
                    feedback.take_back(case, k)
                    st.session_state.pop("_asks_now", None)
                    st.rerun(scope="app")
            elif st.button(f"Ask the resident: {name}", key=f"ask_{k}_{entry.number}", icon=":material/send:",
                           width="stretch"):
                feedback.ask(case, entry.number, k)
                st.session_state.pop("_asks_now", None)
                st.toast("Sent: the resident's page shows it within seconds.")
                st.rerun(scope="app")


def confirm_panel(entry, overlay: bool) -> None:
    """D227: the expert confirms the app's level, or corrects it with one sentence why; a confirmed case shows both
    levels and can be undone. The app's level is never changed (rule 5)."""
    from html import escape
    from app import confirm
    case, row = _case_of(entry), _confirmed().get(_case_of(entry))
    app_level = (entry.stats.get("triage") or {}).get("level") or risk_group(entry.stats) or entry.statement

    def leave(words: str) -> None:
        st.toast(words)
        st.session_state.pop("_confirmed_now", None)
        if overlay:
            close_result()
        st.rerun(scope="app")

    with st.container(key=f"sl-confirm-{entry.number}"):
        if row:
            changed = (f' · <b>changed by you</b> (the app said {escape(said(row.get("app_level")))})'
                       if row.get("changed") else f' · the app said the same')
            st.markdown(f'<div class="sl-confirmed" style="--c:{CATEGORY_HEX.get(row["level"], "#8b949e")}">'
                        f'<span class="sl-conf-level">✓ Confirmed: {escape(row["level"])}'
                        f'</span><span class="d-note">{row.get("at")}{changed}</span>'
                        + (f'<p class="d-line">{escape(row["why"])}</p>' if row.get("why") else "")
                        + (f'<p class="d-note">Element: {escape(row["element"])}</p>' if row.get("element") else "")
                        + "</div>",
                        unsafe_allow_html=True)
            if st.button("Undo: back to To review", key=f"undo_{entry.number}", icon=":material/undo:"):
                confirm.undo(case, entry.number)
                leave("Back in To review.")
            return
        from app import case_panel, matrix_edit
        mx = _matrix_edits().get(case)  # D231: his level from the matrix is the one he confirms, unless he picks another
        picked = st.session_state.get(f"cc_pick_{entry.number}")
        level = picked or (mx or {}).get("level") or (app_level if app_level in confirm.LEVELS else None)
        st.markdown('<p class="cc-ask">Your category <small>click one</small></p>', unsafe_allow_html=True)
        with st.container(key=f"cc-cats-{entry.number}"):
            for name in reversed(confirm.LEVELS):
                state_ = ("-on" if name == level else "") + ("-app" if name == app_level else "")
                with st.container(key=f"cc-cat-{name[-1]}{state_}-{entry.number}"):
                    st.button(name, key=f"cc_cat_{name[-1]}_{entry.number}", width="stretch",
                              on_click=st.session_state.__setitem__, args=(f"cc_pick_{entry.number}", name))
        why, element = "", None
        if level is not None and level != app_level:  # rule: a changed level carries its reason
            from element import labels
            own = matrix_edit.changes(mx, (entry.stats.get("triage") or {}).get("score")) if mx and mx["level"] == level else ""
            wrong = st.pills("What was wrong?", list(case_panel.WRONG), selection_mode="multi", key=f"cc_wrong_{entry.number}",
                             format_func=lambda k: f"{case_panel.WRONG[k]} {k}")
            if "Element" in wrong:
                element = st.pills("Which element is it?", list(labels.CHOICES), key=f"conf_element_{entry.number}")
            typed = st.text_input("Or in your words", key=f"conf_why_{entry.number}", label_visibility="collapsed",
                                 placeholder="Or in your words")
            why = "; ".join(x for x in (", ".join(wrong) and "Wrong: " + ", ".join(wrong), typed.strip(), own) if x)
        draft = (st.session_state.get("corr_draft") or {}).get(entry.number)
        if draft:
            st.caption(f":material/draw: {len(draft.get('removed') or [])} cracks removed, {len(draft.get('added') or [])} "
                       "drawn: saved with it, and the crack model learns.")
        words = "Click a category first" if level is None else f"Case done: {level}"  # D285
        if st.button(words, key=f"conf_go_{entry.number}", type="primary", disabled=level is None, width="stretch",
                     icon=":material/task_alt:", help="Saves your category and your drawings, and moves the case to Confirmed"):
            err = confirm.problem(app_level, level, why)
            if err:
                st.error("Tap what was wrong, or write it.")
            else:
                confirm.save(case, entry.number, app_level, level, why, element=element)
                st.session_state.pop(f"cc_pick_{entry.number}", None)
                leave(f"Confirmed: {level}. It is now in Confirmed." + _teach(entry, case, element))


def close_result() -> None:
    st.session_state["item"] = None
    # the map keeps the dot that opened it selected: a new map key clears it, else the case opens again at once
    st.session_state["map_gen"] = st.session_state.get("map_gen", 0) + 1


def result_overlay(number: int) -> None:
    """A result opened from the wall, on the same page (D77): the wall behind goes blurred and light, the clicked
    crack stays sharp, and a window next to it holds everything else, scrolled inside. A click beside them or the
    close button brings the wall back."""
    entry = shared()[3].get(number)
    if entry is None:
        close_result()
        return
    with st.container(key="sl-overlay"):
        st.button("Close", key="sl-backdrop", on_click=close_result)  # the blurred area itself closes it
        with st.container(key="sl-stage", horizontal=True):
            entry_viewer(entry, 0)  # D171: 0 = the screen's full height
            with st.container(key="sl-window"):
                st.button("✕", key="sl-close", on_click=close_result, help="Back to the wall")
                with st.container(key="sl-casehead"):  # D195: pinned at the top of the panel, with the tab names
                    st.markdown(_head_html(entry), unsafe_allow_html=True)
                st.markdown(_read_html(entry), unsafe_allow_html=True)  # D273
                ask_panel(entry)  # Luis, 14 Dec 2026
                confirm_panel(entry, overlay=True)  # D227
                case_tabs(entry, number)


def entry_viewer(entry, height: int) -> None:
    """Photo 1 to explore (D83): zoom, drag, the loupe on the narrowest and widest point. D253: drawing works on every
    case, also without a crack; a result without the clean photo is drawn on its picture, and that never trains."""
    photo = entry.zoom or entry.large
    # the expert's viewer: corrections (add, remove) come back and are kept with the result (D119)
    mine = [c for c in entry.stats.get("corrections") or [] if c.get("by") == "engineer"]
    corr = blocks.viewer(crack_view.viewer_html(photo, entry.marks, entry.large, engineer=True,
                                                corrected=mine[-1] if mine else recall(
                                                    photo, (entry.marks or {}).get("cracks") or [])),
                         f"wall_viewer_{entry.number}", height)
    seen = st.session_state.setdefault("wall_corr_seen", {})
    if corr and seen.get(entry.number) != json.dumps(corr, sort_keys=True):
        seen[entry.number] = json.dumps(corr, sort_keys=True)
        drafts = st.session_state.setdefault("corr_draft", {})
        if corr.get("draft"):  # D227: kept until "Confirm" (or "Done") saves it
            drafts[entry.number] = corr
            return
        drafts.pop(entry.number, None)
        e = blocks.save_entry_corrections(entry, corr, shared()[3])
        from app import learning
        model, device, gpu = shared()[:3]
        started = e.get("learn") and learning.request(model, device, gpu)
        st.toast(f"Saved: {len(e['removed'])} crack(s) removed, {len(e['added'])} drawn. "
                 + ("The app is learning from it now." if started else
                    "Kept; learning is switched off." if e.get("learn") else
                    "Kept with the case, not used for learning: it has no clean photo." if entry.zoom is None else
                    "Kept without the photo: the sender did not agree to training."))


@st.fragment(run_every=5)
def learning_line() -> None:
    """D133: what the last retraining did, for the expert."""
    from segmentation import learn
    s = learn.read_status()
    if s.get("state") and s["state"] != "idle":
        st.caption("Learning from corrections: " + str(s.get("text") or ""))


def _window_html(entry) -> str:
    """Beside the crack: level first, everything else folded away (D83). The numbers are in the picture."""
    d = entry.stats
    out = ""
    if (d.get("exposed_steel") or {}).get("seen"):  # D115: first
        out += ('<div class="sl-alert"><b>⚠ Exposed steel seen: critical.</b> An expert must look, whatever the '
                'crack looks like.</div>')
    causes = [c["kind"] for c in (d.get("exposed_steel") or {}).get("causes") or []]
    if causes:
        out += f'<div class="sl-alert cause"><b>Possible {", ".join(blocks.CAUSE_WORDS.get(c, c) for c in causes)}' \
               '</b> near the crack (SAM 3.1).</div>'
    out += _box("Element, position, type and level", where_what_html(d)) if where_what_html(d) else ""
    if d.get("advice"):  # D142: the expert reads what the app told the resident
        out += _box("What the app told the resident", '<ul class="todo told">' + "".join(
            f"<li>{s}</li>" for s in d["advice"]) + f'</ul><p class="d-note">{blocks.ADVICE_NOTE}</p>')
    out += _when_where_html(d)
    out += _resident_html(d)
    if d.get("statement") in ("Crack found", "Not sure yet"):  # D99: the crack read as a crack expert reads it
        from app import engineer
        out += _box("Read like an expert", engineer.html(d))
    more = _facts_html(d) + _photo2_html(entry)  # D195: the heatmaps and the steps have their own tab
    return out + f'<details class="more"><summary>Measurement and photo 2</summary>{more}</details>'


def _when_where_html(d: dict) -> str:
    """When the photo was taken (its own record) and where, if the sender shared it (review 26 Nov 2026)."""
    p = d.get("place") or {}
    rows = [f'<p class="d-line">Taken: <b>{d.get("taken_at") or "not in the photo"}</b></p>']
    if p.get("source") == "demo":  # D152: a place chosen by the team; the city only, never a home's coordinates
        rows.append('<p class="d-line">Place: <b>a demo place chosen by the team</b>, not where the photo was taken</p>')
    elif p.get("lat") is not None:
        src = "the photo's record" if p.get("source") == "photo" else "the team: a demo place, not where the photo was taken" if p.get("source") == "demo" else "the sender's phone" + (
            f", ± {p['accuracy_m']} m" if p.get("accuracy_m") else "")
        rows.append(f'<p class="d-line">Place: <b>{p["lat"]:.5f}, {p["lon"]:.5f}</b> (from {src}) · '
                    f'<a href="https://www.openstreetmap.org/?mlat={p["lat"]}&mlon={p["lon"]}#map=19/{p["lat"]}/{p["lon"]}" '
                    'target="_blank">open map</a></p>')
    else:
        rows.append('<p class="d-line">Place: not shared</p>')
    return _box("When and where", "".join(rows))


def _resident_html(d: dict) -> str:
    """D119, D120: what the resident answered, the knock's numbers and their corrections, for the expert."""
    who = lambda c: "Expert's" if c.get("by") == "engineer" else "Resident's"  # noqa: E731
    from app.questions import knock_guess, words
    rows = [f'<p class="d-line">{q} <b>{a}</b></p>' for q, a in words(d.get("answers") or {})]
    if d.get("tap"):
        t = d["tap"]
        g = knock_guess(t)  # D152: a written guess for the expert, illustrative until calibrated
        rows.append(f'<p class="d-line">Knock: {t["knocks"]} knock(s), pitch {t["pitch_hz"]} Hz, rings '
                    f'{t["ring_ms"]:.0f} ms.</p>' + (f'<p class="d-line">Guess: <b>{g["words"]}</b> ({g["why"]}). '
                    'Written rule, illustrative until calibrated; not used by the level.</p>' if g else ""))
    for c in d.get("corrections") or []:
        rows.append(f'<p class="d-line d-red">{who(c)} correction: {len(c["removed"])} crack(s) marked as wrong, '
                    f'{len(c["added"])} drawn ({", ".join(a["kind"] for a in c["added"]) or "none"}). Check them.</p>')
    return _box("What the resident told us", "".join(rows)) if rows else ""


# D195: the name sits at the very top and stays there, the same before and after a scroll; an opened case starts
# under it (--sl-head), so the name never leaves the screen
WALL_HEAD_STYLE = ("<style>:root { --sl-head: 84px; } .block-container { max-width: 100% !important; "
                   "padding: 0 clamp(16px, 3vw, 48px) 2rem !important; }</style>")


def wall_head() -> None:
    with st.container(key="sl-wallhead"):  # D192: the name stays at the top while the wall scrolls
        # D227: To review and Confirmed on the name's own line, so they stay with it
        with st.container(key="sl-headrow", horizontal=True, vertical_alignment="center", gap="large"):
            st.markdown(f'<div class="gh-header gh-large">{logo_title()}</div>', unsafe_allow_html=True,
                        width="content")
            view_switch()
            st.markdown('<div class="gh-header gh-large"><span class="gh-right"><span class="gh-dot"></span>'
                        'Live</span></div>', unsafe_allow_html=True, width="stretch")


def wall_page() -> None:
    """GitHub's layout (D76): header with the logo, one tab per risk level with its counter (D78),
    the opened tab's cards, the model in the footer. No QR here (1 Nov): it has its own page, /?qr."""
    st.markdown(WALL_HEAD_STYLE, unsafe_allow_html=True)  # the full width, as a website; the name at the very top
    st.markdown(wall_css(), unsafe_allow_html=True)  # the phone page's design, in VS Code's colours
    _mode_watcher()(key="sl_mode")  # light or dark, as chosen in the menu
    st.markdown(f"<style>{REVEAL_CSS}</style>", unsafe_allow_html=True)
    from app import matrix_view
    from app import case_panel
    st.markdown(f"<style>{matrix_view.CSS}{case_panel.css()}</style>", unsafe_allow_html=True)  # D231, D273
    _reveal()(key="sl_reveal")
    wall_head()  # with To review and Confirmed on its line (D227)
    wall_map()  # D192: the map first, open, right under the name; then the queue
    wall_grid()
    learning_line()  # D252: at the foot of the wall, not above a case
    learned = ", retrained on the expert's corrections" if current_model() != MODEL else ""
    st.markdown(f'<div class="gh-footer">{MODEL_LINE}{learned}.</div>', unsafe_allow_html=True)


from app.theme import CATEGORY_HEX  # noqa: E402  one colour per category (never green)
MAP_COLOURS = {k: [int(v[i:i + 2], 16) for i in (1, 3, 5)] for k, v in CATEGORY_HEX.items()}


# D196: the map's rectangle and the zoom at which the world, once, fills its width on a laptop screen (about 1350 px:
# 512 * 2^1.4), from about 45 S to 70 N in Web Mercator; the map never zooms out past it, so it never repeats
MAP_HEIGHT = 600


def _opening() -> None:
    """How many cases wait for a person, in one sentence, and the way to the first of them."""
    shown = [(e, group_of(e)) for e in wall_entries()]
    need = [e for e, g in shown if g in ("Category 3", "Not sure yet")]
    if wall_view() == "confirmed":
        n = sum(g is not None for _, g in shown)
        eye, big = "Confirmed", f"You confirmed {n} case{'' if n == 1 else 's'}."
        sub = "Open one to see your level next to ours, or to change your mind."
    else:
        n = len(need)
        eye = "Your cases"
        big = ("No cases yet." if not shown else "Nothing needs your attention." if not n else "1 case needs your attention." if n == 1
               else f"{n} cases need your attention.")
        sub = "We measured the cracks and gave each case a level. Tell us if we got it right."
    st.markdown(f'<p class="b-eye">{eye}</p><p class="b-h1">{big}</p><p class="b-sub">{sub}</p>', unsafe_allow_html=True)
    first = _most_urgent([e for e, g in shown if g == "Category 3"]) if wall_view() != "confirmed" else None
    if first is not None and st.button("Open the most urgent", key="b-first", type="primary"):
        st.session_state["item"] = first.number
        st.rerun(scope="app")


def _most_urgent(es: list):
    """The case at the top of the Category 3 list: by written priority, then the longest waiting (D153)."""
    from triage.priority import priority, tiers
    rank = {k: i for i, (k, *_) in enumerate(tiers("Category 3"))}
    age = lambda e: age_days(e.stats)  # noqa: E731
    return min(es, key=lambda e: (rank.get(priority("Category 3", e.stats, age(e))[0], 99), -age(e)), default=None)


@st.fragment(run_every=8)
def wall_map() -> None:
    """The wall's opening (D252): how many cases wait, and where the shared results were taken, on one map (review 26
    Nov 2026). Only results whose sender shared the place; a click on a point opens that result. Locations stay on this
    laptop's wall."""
    from app.place import valid
    pts, countries = [], {}
    with st.container(key="b-hero"):
        words, globe = st.columns([5, 7], vertical_alignment="center")
    with words:
        _opening()
    for e in wall_entries():
        p, g = e.stats.get("place") or {}, group_of(e)
        if g and valid(p.get("lat"), p.get("lon")):
            demo = getattr(e, "demo", None) or {}
            floors = (getattr(e, "building", None) or {}).get("floors")  # D197: the lit building's height
            pts.append({"number": e.number, "lat": p["lat"], "lon": p["lon"], "level": g,
                        "floors": floors if isinstance(floors, int) and 0 < floors < 100 else 0,
                        "when": e.stats.get("taken_at") or "time not in the photo",
                        "outline": _outline_at(e, p),
                        "source": {"photo": "the photo's record", "demo": "the team: a demo place"}.get(
                            p.get("source"), "the sender's phone"), "colour": MAP_COLOURS[g],
                        "where": _demo_words(e) or f'{p["lat"]:.4f}, {p["lon"]:.4f}'})
            if demo.get("country"):
                countries.setdefault((demo.get("continent") or "", demo["country"]), []).append(e.number)
    from html import escape
    from app import world_map  # D196: MapLibre: one world, never repeated, names, darker tiles
    with globe:
        picked, here = world_map.show([{**p, "colour": CATEGORY_HEX[p["level"]], "tip": f'<b>#{p["number"]}</b> · {escape(said(p["level"]))}'
                                  f'<br>{escape(str(p["where"]))}<br>{escape(str(p["when"]))}<br>place from {escape(p["source"])}'}
                                 for p in pts], key="wall-world-map", height=MAP_HEIGHT,
                                open_item=st.session_state.get("item"))  # D197: a closed card flies back to the world
    if not pts:  # D201: the globe shows even before anything is shared
        words.markdown('<p class="d-note">No shared places yet. A result appears on the globe when the sender ticks '
                    '"Share where the photo was taken".</p>', unsafe_allow_html=True)
    here = here or st.session_state.get("item")  # D200: the place the map is down at, or the open card's
    level = {p["number"]: p["level"] for p in pts}

    def chip(continent, country, n):  # D200: the place's country in bold, in its risk colour
        mark = f' class="here" style="--c:{CATEGORY_HEX[level[here]]}"' if here in n and here in level else ""
        return f'<span{mark}>{country} <small>#{", #".join(map(str, sorted(n)))}</small></span>'

    if len(countries) > 12:  # D254: too many for a list: the number by continent, and the country the map is at
        by, at = {}, ""
        for (continent, country), n in countries.items():
            by[continent or "Elsewhere"] = by.get(continent or "Elsewhere", 0) + len(n)
            at = at or (chip(continent, country, [here]) if here in n else "")
        words.markdown(f'<div class="map-countries"><b>{len(pts)} cases in {len(countries)} countries</b>{at}' + "".join(
            f"<span>{k} <small>{v}</small></span>" for k, v in sorted(by.items())) + "</div>", unsafe_allow_html=True)
    elif countries:  # D152: under the map, the countries of the places shown, by continent
        words.markdown('<div class="map-countries"><b>Cases on the globe</b>' + "".join(
            chip(continent, country, n) for (continent, country), n in sorted(countries.items())) + "</div>",
            unsafe_allow_html=True)
    if picked and st.session_state.get("item") != picked:
        st.session_state["item"] = picked
        st.rerun(scope="app")

def qr_page() -> None:
    """The QR alone, to show on the projector when students should scan it."""
    if not PUBLIC_URL:
        st.error("No phone link: start the app with src/app/launch.py.")
        return
    buf = io.BytesIO()
    make_qr(PUBLIC_URL).save(buf, "PNG")
    st.markdown(f'<div class="qr-alone"><img src="data:image/png;base64,{base64.b64encode(buf.getvalue()).decode()}" '
                'alt="QR code"></div>', unsafe_allow_html=True)


def on_this_laptop() -> bool:
    """Opened in the laptop's own browser: host is localhost and the request did not come through the
    Cloudflare link (which adds Cf-* headers and keeps the public host name)."""
    headers = {k.lower(): v for k, v in st.context.headers.items()}
    host = headers.get("host", "").split(":")[0]
    return host in ("localhost", "127.0.0.1") and not any(k.startswith("cf-") for k in headers)


def page_title() -> str:
    """D161: each page its own tab title."""
    q = st.query_params
    if q.get("wall") is not None:
        return f'Case #{q.get("item")} · Second Look' if q.get("item", "").isdigit() else "Wall · Second Look"
    return {"qr": "Join · Second Look", "build": "Your building · Second Look"}.get(
        next((k for k in ("qr", "build") if q.get(k) is not None), ""), "Second Look")


@st.cache_resource
def _favicon():
    from app.logo import favicon
    return favicon(64)  # a bracket with the crack (D252)


st.set_page_config(page_title=page_title(), page_icon=_favicon(),
                   layout="wide" if st.query_params.get("wall") is not None else "centered")
st.markdown(STYLE, unsafe_allow_html=True)
if st.query_params.get("wall") is not None:
    if on_this_laptop() or wall_key_ok(st.query_params.get("wall"), WALL_KEY):
        item = st.query_params.get("item", "")
        if item.isdigit():
            st.markdown(DETAIL_STYLE, unsafe_allow_html=True)
            result_page(int(item))
        else:
            wall_page()
            if st.session_state.get("item"):  # a card was clicked: its result over the wall (D77)
                st.markdown(DETAIL_STYLE.replace(".block-container {", ".x-unused {"), unsafe_allow_html=True)
                result_overlay(st.session_state["item"])
    else:
        st.error("This page is only shown on the presenter's screen.")
elif st.query_params.get("qr") is not None:
    qr_page()
elif re.fullmatch(r"[0-9a-f]{12}", st.query_params.get("case", "") or ""):
    case_page(st.query_params["case"])  # the resident's case link (Luis, 14 Dec 2026)
elif st.query_params.get("build") is not None:
    build_page()  # first trial: the building first, then the photo
else:
    phone_page()
