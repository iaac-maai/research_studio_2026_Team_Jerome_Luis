"""Luis, 15 Dec 2026: "Done" closes the case: a page with a green tick, sent, whether an expert reviews it, and a
button to report another crack."""
from app import second_look as sl


def test_the_line_says_whether_an_expert_reviews_it():
    assert "An expert reviews" in sl.review_line({"level": "Category 3", "stage": "sent"})
    assert "An expert reviews" in sl.review_line({"level": "Not sure yet", "stage": "sent"})
    assert "no expert review" in sl.review_line({"level": "Category 1", "stage": "sent"})
    assert "no expert sees it" in sl.review_line({"level": "Category 3", "stage": "private"})
    assert "new photo" in sl.review_line({"level": "Retake", "stage": "sent"})


def test_done_closes_the_case_and_is_blue():
    src = (sl.Path(sl.__file__)).read_text(encoding="utf-8")
    assert 'st.session_state["closed"] = {' in src and "closed_page(st.session_state[\"closed\"])" in src
    assert "background: #22d3ee" in sl.DONE_CSS and ".stApp.stApp.stApp.stApp.stApp" in sl.DONE_CSS and "Case sent successfully" in src and "Report another crack" in src
