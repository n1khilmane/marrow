import copy

import pytest

TEXT = (
    "Caches keep a copy of data close by. In our test, reads were 40% faster with a cache. "
    "Stale copies are the main risk, and three teams reported wrong results. We sell a cache product."
)
DIGEST = {
    "headline": "A nearby copy makes reads 40% faster",
    "gist": "Keeping a copy close saves time. The copy can go out of date.",
    "claim": "You should add a cache.",
    "stake": "The author sells a cache product.",
    "verdict": {"call": "enough", "why": "The idea is simple.", "sections": []},
    "points": [
        {"point": "Reads get faster", "detail": "40% in their test.", "quote": "reads were 40% faster with a cache", "strength": "shown"},
        {"point": "Copies go stale", "detail": "3 teams saw it.", "quote": "Stale copies are the main risk", "strength": "argued"},
    ],
    "picture": {
        "kind": "steps", "title": "How a cache answers", "unit": "", "sides": [],
        "items": [
            {"label": "Ask", "note": "You want data", "value": None, "side": ""},
            {"label": "Check copy", "note": "Is it close by?", "value": None, "side": ""},
        ],
    },
    "doubts": ["One test only."], "use": ["Check how old a copy may be."],
    "jargon": [{"term": "cache", "plain": "a copy kept close"}],
    "recall": [{"question": "Why?", "answer": "Speed."}, {"question": "Risk?", "answer": "Old data."}],
    "connections": [], "topic": "Software",
}  # fmt: skip


@pytest.fixture
def text():
    return TEXT


@pytest.fixture
def draft():
    return copy.deepcopy(DIGEST)


@pytest.fixture(autouse=True)
def own_library(tmp_path, monkeypatch):
    monkeypatch.setenv("MARROW_HOME", str(tmp_path / "home"))
