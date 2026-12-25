import json

import pytest

from marrow import check, library, phone, pipeline
from marrow.fetch import FetchError


@pytest.fixture
def digest(draft, text):
    meta = {"url": "https://example.com/a", "title": "", "author": "Ada", "site": "Ex", "date": "", "kind": "article",
            "shared_by": "", "shared_note": "", "warnings": [], "words": 900, "minutes": 4}  # fmt: skip
    return library.assemble(check.stamp(draft, text), meta)


def test_comment_carries_the_digest(digest):
    assert phone.unpack(phone.comment(digest)) == digest


def test_article_text_cannot_ping_or_embed(digest):
    digest["headline"] = digest["points"][0]["quote"] = "@octocat ![x](http://evil/x.png) <img src=x> -->"
    body = phone.DATA.sub("", phone.comment(digest))
    assert "@octocat" not in body and "![x]" not in body and "<img" not in body


def test_damaged_data_is_ignored():
    assert phone.unpack("<!-- marrow:AAAA -->") is None
    assert phone.unpack("hello") is None


def test_sync_adds_once(digest, monkeypatch):
    lines = "\n".join(json.dumps(b) for b in [phone.comment(digest), "plain comment"])
    monkeypatch.setattr(phone, "gh", lambda *a, **k: lines)
    assert (phone.sync(), phone.sync()) == (1, 0)
    assert library.load_all()[0]["id"] == digest["id"]


@pytest.fixture
def github(monkeypatch):
    calls = []
    monkeypatch.setenv("GITHUB_REPOSITORY", "me/marrow")
    monkeypatch.setattr(phone, "sync", lambda: 0)
    monkeypatch.setattr(phone, "gh", lambda *a, stdin=None: calls.append((a[1], stdin)))
    return calls


def test_issue_is_answered_and_closed(digest, github, monkeypatch):
    seen = {}
    monkeypatch.setattr(pipeline, "run", lambda url, text, again: seen.update(url=url, text=text) or digest)
    assert phone.answer_issue(7, "https://example.com/a", "")
    assert seen == {"url": "https://example.com/a", "text": None}
    assert [c[0] for c in github] == ["comment", "close"]


def test_pasted_text_is_used(digest, github, monkeypatch):
    seen = {}
    monkeypatch.setattr(pipeline, "run", lambda url, text, again: seen.update(text=text) or digest)
    phone.answer_issue(7, "https://example.com/a", "word " * 200)
    assert seen["text"].startswith("word")


def test_failure_is_explained_and_left_open(github, monkeypatch):
    def fail(*a, **k):
        raise FetchError("The site answered with error 403.")

    monkeypatch.setattr(pipeline, "run", fail)
    assert not phone.answer_issue(7, "https://example.com/a", "")
    assert [c[0] for c in github] == ["comment"] and "403" in github[0][1]
