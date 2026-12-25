import json
import threading
import time
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

import pytest

from marrow import landing, pipeline, server
from marrow.fetch import FetchError


@pytest.fixture
def base():
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{httpd.server_port}"
    httpd.shutdown()
    httpd.server_close()


def call(url, data=None, **headers):
    request = urllib.request.Request(url, data=data, headers=headers)
    try:
        with urllib.request.urlopen(request) as reply:
            return reply.status, reply.read().decode()
    except urllib.error.HTTPError as err:
        return err.code, err.read().decode()


def finished(base, body):
    _, text = call(f"{base}/api/digest", body, **{"X-Marrow": "1"})
    for _ in range(100):
        state = json.loads(call(f"{base}/api/jobs/{json.loads(text)['job']}")[1])
        if "page" in state or "error" in state:
            return state
        time.sleep(0.02)
    raise AssertionError("job never finished")


@pytest.mark.parametrize("path", ["", "library.html", "recall.html", "sample.html", "style.css", "app.js", "icon.svg", "excalifont-license.txt"])
def test_pages_open(base, path):
    assert call(f"{base}/{path}")[0] == 200


def test_unknown_and_sneaky_paths(base):
    assert call(f"{base}/../pyproject.toml")[0] == 404
    assert call(f"{base}/d/%2e%2e%2fx.html")[0] == 404


def test_other_sites_are_refused(base):
    assert call(f"{base}/library.html", Host="evil.example")[0] == 403
    assert call(f"{base}/api/digest", b'{"url":"https://example.com"}')[0] == 403


def test_bad_body(base):
    assert call(f"{base}/api/digest", b"[]", **{"X-Marrow": "1"})[0] == 400


def test_job_success_and_failure(base, monkeypatch):
    monkeypatch.setattr(pipeline, "run", lambda url, say: {"id": "abc"})
    assert finished(base, b'{"url":"https://example.com"}')["page"] == "d/abc.html"

    def fail(url, say):
        raise FetchError("No text there.")

    monkeypatch.setattr(pipeline, "run", fail)
    assert finished(base, b'{"url":"https://example.com"}')["error"] == "No text there."


def test_only_live_front_page_has_the_form():
    assert 'id="add"' in landing.landing_page(0, live=True)
    assert 'id="add"' not in landing.landing_page(3)


def test_every_asset_has_a_type_and_exists():
    from pathlib import Path

    from marrow import render

    for name in render.ASSETS:
        assert (render.WEB / name).is_file() and Path(name).suffix in server.TYPES


def test_pages_load_nothing_from_other_sites():
    html = landing.landing_page(1)
    assert "googleapis" not in html and "https://" not in html.split("<body>")[0]
