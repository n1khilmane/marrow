import pytest

from marrow import fetch
from marrow.fetch import FetchError

AUTHOR = {"id": "1", "name": "Ada", "screen_name": "ada"}
LONG = "Real sentences about how a cache works and why it matters. " * 40


def post(text, author=AUTHOR, **extra):
    return {"text": text, "author": author, "created_timestamp": 1142974214, **extra}


@pytest.mark.parametrize("url", ["http://127.0.0.1/", "http://169.254.169.254/latest", "http://[::1]/", "http://10.0.0.8/"])
def test_private_addresses_refused(url):
    with pytest.raises(FetchError, match="private"):
        fetch.check_url(url)


@pytest.mark.parametrize("url", ["file:///etc/passwd", "javascript:alert(1)", "hello"])
def test_only_web_links(url):
    with pytest.raises(FetchError, match="web link"):
        fetch.check_url(url)


def test_thread_keeps_only_the_authors_posts():
    first = post("One")
    reply = post("Spam", author={"id": "2", "name": "Bo", "screen_name": "bo"})
    source, link = fetch.parse_x({"status": first, "thread": [first, reply, post("Two")]}, "u")
    assert source.text == "One\n\nTwo"
    assert source.kind == "thread" and source.date == "2006-03-21" and link == ""


def test_post_pointing_at_article_returns_link():
    _, link = fetch.parse_x({"status": post("Read this: https://example.com/a.")}, "u")
    assert link == "https://example.com/a"


def test_x_article_text():
    article = {"title": "T", "content": {"blocks": [{"text": "A"}, {"text": "B"}]}}
    source, _ = fetch.parse_x({"status": post("", article=article)}, "u")
    assert (source.title, source.text, source.kind) == ("T", "A\n\nB", "article")


def test_missing_post():
    with pytest.raises(FetchError, match="unavailable"):
        fetch.parse_x({"code": 404}, "u")


def test_linked_article_records_sharer(monkeypatch):
    import json

    body = json.dumps({"status": post("Great https://example.com/a")}).encode()
    monkeypatch.setattr(fetch, "download", lambda url: (body, "application/json", url))
    monkeypatch.setattr(fetch, "_read_web", lambda url: fetch.Source(url=url, text=LONG))
    source = fetch.read("https://x.com/ada/status/123")
    assert source.url == "https://example.com/a" and source.shared_by == "Ada (@ada)"


def test_paywall_and_length_are_reported():
    wall = fetch.finish(fetch.Source(url="u", text="Some opening words here for you. Subscribe to continue reading now."))
    assert "preview" in wall.warnings[0]
    long = fetch.finish(fetch.Source(url="u", text="word " * 200_000))
    assert "first 60%" in long.warnings[0]


def test_empty_page_fails_loudly():
    with pytest.raises(FetchError, match="almost no text"):
        fetch.from_text("nope")


def test_html_extraction():
    page = f"<html><head><title>Caches</title></head><body><article><h1>Caches</h1><p>{LONG}</p></article></body></html>"
    source = fetch.parse_html(page, "https://www.example.com/x")
    assert "how a cache works" in source.text and source.title == "Caches"
