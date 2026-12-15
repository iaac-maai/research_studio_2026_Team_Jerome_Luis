"""Luis, 15 Dec 2026: what comes after the photos is in the language chosen in the drawing, from the table's "after"
part (i18n.json): the answer, the tiles, the advice, the status and the closed case's page."""
import json

from app import builder, second_look as sl, verdict

T = json.loads(builder.I18N.read_text(encoding="utf-8"))["after"]


def test_every_answer_and_closing_text_has_all_five_languages():
    want = {t for pair in verdict.PLAIN.values() for t in pair}
    want |= {"Case sent successfully", "Report another crack", "Done", "Save as picture", "Save as PDF", "Share",
             "about {0} mm wide", "Measured", "Read aloud"}
    want |= {sl.review_line({"level": lv, "stage": "sent"}) for lv in ("Category 1", "Category 3", "Retake")}
    want |= set(sl.TILE_WHY["Where"]) | set(sl.TYPE_WHY[("along_bar", "column")])
    for code in ("es", "fr", "pt", "de", "ar"):
        missing = sorted(w for w in want if w not in T[code])
        assert not missing, (code, missing)


def test_the_page_after_the_photos_is_translated_on_the_phone():
    src = sl.Path(sl.__file__).read_text(encoding="utf-8")
    assert "after_lang()  # Luis, 15 Dec 2026" in src and "createTreeWalker(m, NodeFilter.SHOW_TEXT)" in sl.AFTER_JS
    assert "data-sl-rtl" in sl.AFTER_JS  # Arabic right to left
