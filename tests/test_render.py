import json
import re

import pytest

from marrow import check, library, render


@pytest.fixture
def digest(draft, text):
    meta = {"url": "https://example.com/a", "title": "", "author": "Ada", "site": "Ex", "date": "", "kind": "article",
            "shared_by": "", "shared_note": "", "warnings": [], "words": 900, "minutes": 4}  # fmt: skip
    return library.assemble(check.stamp(draft, text), meta)


def test_hostile_text_is_escaped(digest):
    bad = "</script><img src=x onerror=alert(1)>"
    digest["headline"] = digest["gist"] = digest["topic"] = digest["points"][0]["quote"] = bad
    digest["recall"][0]["question"] = digest["picture"]["items"][0]["label"] = bad
    pages = [render.digest_page(digest, {}), render.library_page([digest]), render.recall_page([digest])]
    assert not any("<img" in p for p in pages)
    cards = re.search(r'id="cards">(.*?)</script>', pages[2], re.S).group(1)
    assert json.loads(cards)[0]["question"] == bad


def test_script_links_are_dropped(digest):
    digest["source"]["url"] = "javascript:alert(1)"
    assert "javascript:" not in render.digest_page(digest, {})


def test_unverified_quote_is_labelled(digest):
    digest["points"][0]["checked"] = False
    html = render.digest_page(digest, {})
    assert html.count("Quote not verified") == 1 and html.count("Found word for word") == 1


@pytest.mark.parametrize("kind", ["steps", "loop", "timeline", "bars", "versus", "layers"])
def test_every_picture_draws(digest, kind):
    pic = digest["picture"] | {"kind": kind, "sides": ["Before", "After"], "unit": "%"}
    for n, item in enumerate(pic["items"]):
        item |= {"value": 10 * (n + 1), "side": "ab"[n]}
    html = render.picture(pic)
    assert "Check copy" in html and f"pic {kind}" in html


def test_build_removes_old_pages(digest, tmp_path):
    render.build([digest], tmp_path)
    (tmp_path / "d" / "old.html").write_text("x")
    render.build([digest], tmp_path)
    assert [p.stem for p in (tmp_path / "d").iterdir()] == [digest["id"]]


def test_empty_library_explains_itself(tmp_path):
    render.build([], tmp_path)
    assert "Nothing here yet" in (tmp_path / "library.html").read_text()
