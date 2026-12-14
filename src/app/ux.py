"""Small helpers of the resident's result (UX round, 14 Dec 2026): the own photo with the part to come closer to, a
calendar reminder to photograph the crack again, and a button that reads the answer aloud. Wording and pictures only:
nothing here changes a level (rule 5)."""

from __future__ import annotations

import html
import json
from datetime import datetime, timedelta, timezone

from PIL import Image, ImageDraw

# when to photograph it again: the wall's bands (triage/priority.py OVERDUE), for the levels the resident handles alone
RECHECK_DAYS = {"Category 2": 30, "Category 1": 183}
CLOSER_SHARE = 0.4  # assumption: the middle 40 % of the photo is about what a close-up within 1 m would show


def wants_closer(reason: str | None) -> bool:
    """A Retake because the photo was taken too far away (the scene check), not because of blur or light."""
    r = (reason or "").lower()
    return "go closer" in r or "whole building" in r or "too far" in r


def closer_hint(img: Image.Image) -> Image.Image:
    """The resident's own photo, darkened outside the middle, a frame around it: "about this close"."""
    im = img.convert("RGB").copy()
    im.thumbnail((900, 900))
    w, h = im.size
    bw, bh = int(w * CLOSER_SHARE), int(h * CLOSER_SHARE)
    x0, y0 = (w - bw) // 2, (h - bh) // 2
    shade = Image.new("L", im.size, 150)
    ImageDraw.Draw(shade).rectangle((x0, y0, x0 + bw, y0 + bh), fill=0)
    im = Image.composite(Image.new("RGB", im.size, (0, 0, 0)), im, shade)
    d = ImageDraw.Draw(im)
    lw = max(3, w // 150)
    d.rectangle((x0, y0, x0 + bw, y0 + bh), outline=(10, 108, 255), width=lw)  # the app's blue (builder_art.js C.pick)
    return im


def recheck_ics(level: str | None, number: int | None, now: datetime | None = None) -> str | None:
    """A calendar file that reminds the resident to photograph the crack again; None for levels an engineer handles."""
    days = RECHECK_DAYS.get(level or "")
    if days is None:
        return None
    now = now or datetime.now(timezone.utc)
    day = (now + timedelta(days=days)).strftime("%Y%m%d")
    ref = f" (result {number})" if number is not None else ""
    text = (f"Photograph the crack again with Second Look{ref}, with the bank card beside it, from the same place. "
            "The app compares it with the first photo.")
    stamp = now.strftime("%Y%m%dT%H%M%SZ")
    return "\r\n".join([
        "BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Second Look//recheck//EN", "BEGIN:VEVENT",
        f"UID:second-look-{number if number is not None else 'x'}-{stamp}", f"DTSTAMP:{stamp}",
        f"DTSTART;VALUE=DATE:{day}", "SUMMARY:Second Look: photograph the crack again",
        "DESCRIPTION:" + text.replace(",", "\\,"), "BEGIN:VALARM", "TRIGGER:PT9H", "ACTION:DISPLAY",
        "DESCRIPTION:Second Look: photograph the crack again", "END:VALARM", "END:VEVENT", "END:VCALENDAR", ""])


def speak_html(text: str, lang: str = "en", label: str = "Read aloud") -> str:
    """A small button that reads the text aloud with the phone's own voice (no sound leaves the phone)."""
    said = json.dumps(text).replace("</", "<\\/")  # the text cannot end the script early
    lang_js = json.dumps(lang[:5]).replace("</", "<\\/")
    return (f'<button id="say" style="font:600 15px -apple-system,sans-serif;min-height:44px;padding:0 16px;'
            f'border-radius:999px;border:1.5px solid #0a6cff;background:#fff;color:#0a6cff;cursor:pointer">'
            f'&#128264; {html.escape(label)}</button><script>document.getElementById("say").onclick=function(){{'
            f'try{{speechSynthesis.cancel();var u=new SpeechSynthesisUtterance({said});'
            f'u.lang={lang_js};u.rate=.9;speechSynthesis.speak(u);}}catch(e){{}}}};</script>')
