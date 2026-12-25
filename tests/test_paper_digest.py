import pytest

from marrow import brain, check, phone, render
from marrow.fetch import Source
from marrow.schema import DIGEST, PANELS, PAPER


@pytest.fixture
def paper(draft):
    story = {key: {"text": f"<b>{title}</b> 40%", "doodle": "bug"} for key, title, _ in PANELS}
    guess = {"question": "How much faster?", "options": ["About 90%", "About 5%", "About 40%"], "answer": 2, "why": "Reads came from close by."}
    return draft | {"paper": {"story": story, "like": "Like a snack drawer.", "unlike": "Snacks do not go stale at once.", "guess": guess}}


def finished(digest, text):
    meta = Source(url="https://e.com/a", text=text, kind="paper").meta()
    return check.stamp(digest, text) | {"id": "a-1", "source": meta, "made": "2026-12-25T00:00:00+00:00"}


def test_only_papers_get_the_paper_questions(draft, paper, text):
    asked = []

    def ask(rules, prompt, schema):
        asked.append((schema, "research paper. The reader" in rules))
        return paper if schema is PAPER else draft

    brain.write_digest(Source(url="u", text=text, kind="paper"), [], ask)
    brain.write_digest(Source(url="u", text=text), [], ask)
    assert asked == [(PAPER, True), (DIGEST, False)]


def test_wrong_options_may_hold_wrong_numbers_but_the_right_one_may_not(paper, text):
    assert check.find_problems(paper, text) == []
    paper["paper"]["guess"]["answer"] = 0
    assert "guess: the number 90" in check.find_problems(paper, text)[0]


def test_story_numbers_are_checked(paper, text):
    paper["paper"]["story"]["result"]["text"] = "It was 77 times faster"
    assert "story result: the number 77" in check.find_problems(paper, text)[0]


def test_shuffling_keeps_the_right_answer():
    places = set()
    for n in range(30):
        guess = {"question": f"q{n}", "options": ["x", "y", "right"], "answer": 2}
        check.shuffle(guess)
        assert guess["options"][guess["answer"]] == "right"
        places.add(guess["answer"])
    assert places == {0, 1, 2}


def test_paper_page_shows_story_and_game_safely(paper, text):
    page = render.digest_page(finished(paper, text), {})
    assert page.count("data-right") == 1 and "Guess before you read" in page
    assert "&lt;b&gt;The catch" in page and "<b>The catch" not in page


def test_article_page_has_no_paper_parts(draft, text):
    page = render.digest_page(finished(draft, text), {})
    assert "Guess before" not in page and "five panels" not in page


def test_phone_comment_tells_the_story(paper, text):
    comment = phone.comment(finished(paper, text))
    assert "The paper in five panels" in comment and "Show me the answer" in comment


def test_library_counts_papers(paper, text):
    assert "1 paper, newest first" in render.library_page([finished(paper, text)])
