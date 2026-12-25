"""Digests on disk: one JSON file each, in ~/.marrow unless MARROW_HOME says otherwise."""

import hashlib
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

from .papers import arxiv_id

ID = re.compile(r"[a-z0-9-]{1,80}")


def home() -> Path:
    return Path(os.environ.get("MARROW_HOME", "~/.marrow")).expanduser()


def key(url: str) -> str:
    """Same article, same key: ignores tracking parameters, www and trailing slashes."""
    if paper := arxiv_id(url):
        url = f"https://arxiv.org/abs/{paper}"  # the abs, pdf and html pages are one paper
    parts = urlsplit(url)
    host = (parts.hostname or "").removeprefix("www.").replace("twitter.com", "x.com")
    noise = r"utm_|fbclid=|gclid=" + (r"|s=|t=" if host == "x.com" else "")
    query = "&".join(sorted(q for q in parts.query.split("&") if q and not re.match(noise, q)))
    return hashlib.sha256(f"{host}{parts.path.rstrip('/')}?{query}".encode()).hexdigest()[:8]


def make_id(headline: str, url: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", headline.lower()).strip("-")[:50].strip("-") or "digest"
    return f"{slug}-{key(url or headline)}"


def assemble(digest: dict, source_meta: dict) -> dict:
    return digest | {
        "id": make_id(digest["headline"], source_meta["url"]),
        "source": source_meta,
        "made": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }


def save(digest: dict) -> Path:
    if not ID.fullmatch(digest["id"]):
        raise ValueError("bad digest id")
    folder = home() / "digests"
    folder.mkdir(parents=True, exist_ok=True)
    if (old := same_article(digest)) and old["id"] != digest["id"]:
        (folder / f"{old['id']}.json").unlink()
    path = folder / f"{digest['id']}.json"
    draft = path.with_suffix(".tmp")
    draft.write_text(json.dumps(digest, ensure_ascii=False, indent=2))
    draft.replace(path)
    return path


def load_all() -> list[dict]:
    """Newest first."""
    found = [json.loads(p.read_text()) for p in (home() / "digests").glob("*.json")]
    return sorted(found, key=lambda d: d["made"], reverse=True)


def find(url: str) -> dict | None:
    wanted = key(url)
    for digest in load_all():
        source = digest["source"]
        if source["url"] and wanted in (key(source["url"]), key(source.get("asked") or source["url"])):
            return digest
    return None


def same_article(digest: dict) -> dict | None:
    """The saved digest of the same link, or of the same pasted text."""
    if digest["source"]["url"]:
        return find(digest["source"]["url"])
    return next((d for d in load_all() if d["id"] == digest["id"]), None)
