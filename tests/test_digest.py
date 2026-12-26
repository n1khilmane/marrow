import json
import subprocess

import pytest

from marrow import brain, check, library
from marrow.fetch import from_text


def test_good_draft_passes(draft, text):
    assert check.find_problems(draft, text) == []


def test_quote_ignores_punctuation_but_not_words(text):
    flat = check.flatten(text)
    assert check.has_quote("“Reads were  40% faster, with a cache”", flat)
    assert not check.has_quote("reads were 40% slower with a cache", flat)
    assert not check.has_quote("reads were 40% faster ... the main risk", flat)  # stitched together
    assert not check.has_quote("cache", flat)  # too short to prove anything


def test_invented_number_is_caught(draft, text):
    draft["points"][0]["detail"] = "It was 72% faster."
    assert any("72" in p for p in check.find_problems(draft, text))


def test_numbers_grouped_with_spaces_match():
    found = check.source_numbers("a cohort of 60\u2009977 people, > 60 000 in all, over 10 1234")
    assert {"60977", "60000"} <= found and "101234" not in found


def test_number_formats_match():
    assert check.numbers("1,200 and 4.50 and 007") == {"1200", "4.5", "7"}


def test_bad_draft_is_sent_back_once(draft, text):
    bad = json.loads(json.dumps(draft))
    bad["points"][0]["quote"] = "caches are always the best choice ever"
    replies, prompts = [bad, draft], []

    def ask(system, prompt, schema):
        prompts.append(prompt)
        return replies.pop(0)

    result = brain.write_digest(from_text(text), [], ask=ask)
    assert "always the best" in prompts[1] and all(p["checked"] for p in result["points"])


def test_still_wrong_after_retry_is_marked(draft, text):
    draft["points"][0]["quote"] = "caches are always the best choice ever"
    result = brain.write_digest(from_text(text), [], ask=lambda *a: json.loads(json.dumps(draft)))
    assert [p["checked"] for p in result["points"]] == [False, True]


def test_unknown_connections_are_dropped(draft, text):
    draft["connections"] = [{"id": "made-up", "relation": "agrees", "note": "x"}]
    assert brain.write_digest(from_text(text), [], ask=lambda *a: draft)["connections"] == []


def test_claude_runs_without_tools(monkeypatch):
    seen = {}

    def run(command, **kwargs):
        seen["command"] = command
        return subprocess.CompletedProcess(command, 0, json.dumps({"structured_output": {"ok": 1}}), "")

    monkeypatch.setattr(subprocess, "run", run)
    assert brain.ask_claude("s", "p", {}) == {"ok": 1}
    assert seen["command"][seen["command"].index("--tools") + 1] == ""


def test_claude_error_is_readable(monkeypatch):
    reply = json.dumps({"is_error": True, "result": "Not logged in"})
    monkeypatch.setattr(subprocess, "run", lambda c, **k: subprocess.CompletedProcess(c, 1, reply, ""))
    with pytest.raises(brain.BrainError, match="Not logged in"):
        brain.ask_claude("s", "p", {})


def test_library_round_trip(draft):
    meta = {"url": "https://www.example.com/a/?utm_source=x", "asked": "https://x.com/ada/status/1"}
    first = library.assemble(draft, meta)
    library.save(first)
    assert library.find("https://example.com/a")["id"] == first["id"]
    assert library.find("https://twitter.com/ada/status/1?s=20")["id"] == first["id"]
    assert library.find("https://example.com/b") is None
    library.save(library.assemble(draft | {"headline": "New words"}, meta))
    assert [d["headline"] for d in library.load_all()] == ["New words"]


def test_library_refuses_path_tricks(draft):
    digest = library.assemble(draft, {"url": "u"}) | {"id": "../evil"}
    with pytest.raises(ValueError):
        library.save(digest)
