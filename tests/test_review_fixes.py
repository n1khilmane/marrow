"""Bugs found in review. Each of these used to go wrong."""

import http.client

import pytest

from marrow import check, fetch, library, phone, pipeline, render


@pytest.mark.parametrize(
    ("source", "quote"),
    [
        ("Sales grew 1.5 percent last year", "sales grew 15 percent last year"),
        ("The drug cures cancer in mice", "The drug [never helps with] cancer in mice"),
        ("We do not recommend it. Deleting data is safe", "We ... recommend ... Deleting data is safe"),
        ("a notable result came from this", "not able result came from this"),
        ("the change was -5 percent overall", "the change was 5 percent overall"),
        ("यह किताब बहुत अच्छी है", "यह कताब बहुत अच्छा है"),
    ],
)
def test_altered_quotes_fail(source, quote):
    assert not check.has_quote(quote, check.flatten(source))


@pytest.mark.parametrize(
    ("source", "quote"),
    [
        ("relying on self-\nattention and trans-\nlation quality", "relying on self-attention and translation quality"),
        ("It’s the author’s “best” idea", "It's the author's \"best\" idea"),
        ("これは新しいモデルの説明です。とても速い。", "これは新しいモデルの説明です"),
    ],
)
def test_faithful_quotes_pass(source, quote):
    assert check.has_quote(quote, check.flatten(source))


def test_numbers_checked_in_every_part(draft, text):
    draft["doubts"], draft["recall"][0]["answer"] = ["Only 87 people."], "It was 91."
    assert {n for _, n in check.unknown_numbers(draft, text)} == {"87", "91"}


def test_other_number_styles():
    known = check.source_numbers("Es waren 3,5 Prozent von 1.234.567 und ४२")
    assert {"3.5", "1234567", "42"} <= known


def test_large_values_stay_readable(draft, text):
    draft["picture"] |= {"kind": "bars", "unit": "users"}
    for item in draft["picture"]["items"]:
        item["value"] = 20_000_000_000
    assert check.find_problems(draft, text + " 20000000000") == []
    assert "20,000,000,000 users" in render.picture(draft["picture"])


def test_sync_never_goes_backwards(draft, monkeypatch):
    def made(headline, when):
        source = {"url": "https://example.com/a", "warnings": [], "minutes": 4}
        return library.assemble(draft | {"headline": headline, "unknown_numbers": []}, source) | {"made": when}

    import json

    bodies = [phone.pack(made("New", "2026-02")), phone.pack(made("Old", "2026-01"))]
    monkeypatch.setattr(phone, "gh", lambda *a, **k: "\n".join(map(json.dumps, bodies)))
    assert [phone.sync(), phone.sync()] == [1, 0]
    assert [d["headline"] for d in library.load_all()] == ["New"]


def test_japanese_article_is_accepted():
    source = fetch.from_text("これは新しいモデルの説明です。" * 100)
    assert 600 < source.words <= 800


def test_awkward_links_are_encoded(monkeypatch):
    public = [(0, 0, 0, "", ("93.184.216.34", 443))]
    monkeypatch.setattr(fetch.socket, "getaddrinfo", lambda *a, **k: public)
    assert fetch.check_url("https://example.com/日本 x?q=a%20b") == "https://example.com/%E6%97%A5%E6%9C%AC%20x?q=a%20b"


def test_cut_off_download_is_explained(monkeypatch):
    class Opener:
        def open(self, *a, **k):
            raise http.client.IncompleteRead(b"")

    monkeypatch.setattr(fetch, "check_url", lambda url: url)
    monkeypatch.setattr(fetch.urllib.request, "build_opener", lambda *a: Opener())
    with pytest.raises(fetch.FetchError, match="reach"):
        fetch.download("https://example.com")


def test_quoted_x_article_is_read():
    bo = {"id": "2", "name": "Bo", "screen_name": "bo"}
    article = {"title": "T", "content": {"blocks": [{"text": "The long part"}]}}
    status = {"text": "must read", "author": {"id": "1", "name": "Ada", "screen_name": "ada"},
              "quote": {"text": "", "author": bo, "article": article}}  # fmt: skip
    source, _ = fetch.parse_x({"status": status}, "u")
    assert (source.text, source.author, source.shared_by) == ("The long part", "Bo (@bo)", "Ada (@ada)")


@pytest.mark.parametrize(
    ("title", "url"),
    [("https://en.wikipedia.org/wiki/Python_(language)", "https://en.wikipedia.org/wiki/Python_(language)"),
     ("(see https://example.com/a)", "https://example.com/a")],
)  # fmt: skip
def test_phone_crash_is_answered_and_link_kept_whole(title, url, monkeypatch):
    seen, posted = [], []

    def crash(link, **kwargs):
        seen.append(link)
        raise RuntimeError("boom")

    monkeypatch.setenv("GITHUB_REPOSITORY", "me/marrow")
    monkeypatch.setattr(phone, "sync", lambda: 0)
    monkeypatch.setattr(pipeline, "run", crash)
    monkeypatch.setattr(phone, "gh", lambda *a, stdin=None: posted.append(stdin))
    assert not phone.answer_issue(1, title, "")
    assert seen == [url] and "RuntimeError" in posted[0]


def test_bare_links_do_not_become_clickable():
    assert "https://" not in phone.md("go to https://evil.example") and "www.e" not in phone.md("www.evil.example")
