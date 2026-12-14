"""UX round (14 Dec 2026): the result's small helpers (src/app/ux.py)."""
from datetime import datetime, timezone

from PIL import Image

from app import ux


def test_a_reminder_only_for_levels_the_resident_handles_alone():  # rule 4: Category 3 and referrals go to an engineer
    assert ux.recheck_ics("Category 3", 1) is None and ux.recheck_ics("Expert needed", 1) is None
    assert ux.recheck_ics("Retake", 1) is None and ux.recheck_ics(None, 1) is None


def test_the_reminder_is_a_calendar_day_after_the_wall_band():
    ics = ux.recheck_ics("Category 2", 7, datetime(2026, 12, 14, tzinfo=timezone.utc))
    assert "BEGIN:VCALENDAR" in ics and "DTSTART;VALUE=DATE:20270113" in ics and "result 7" in ics
    assert "safe" not in ics.lower()  # rule 1


def test_closer_only_for_a_photo_taken_too_far():
    assert ux.wants_closer("This looks like a whole building, not a wall with a crack: go closer, about 1 m")
    assert not ux.wants_closer("The photo is blurred; please take it again.")


def test_the_closer_picture_keeps_the_photo_and_frames_its_middle():
    im = ux.closer_hint(Image.new("RGB", (400, 300), (200, 200, 200)))
    assert im.size == (400, 300)
    assert im.getpixel((200, 150)) == (200, 200, 200) and im.getpixel((10, 10))[0] < 200


def test_read_aloud_escapes_the_text():
    h = ux.speak_html('He said "</script>"', "es")
    assert h.count("</script>") == 1  # the text cannot end the script early
    assert '"es"' in h
