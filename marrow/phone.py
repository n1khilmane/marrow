"""Phone route: a GitHub issue holds the link, a comment holds the digest.

The comment also carries the digest as data, so `marrow sync` can bring it into
the library on your computer without committing anything to the repo.
"""

import base64
import json
import os
import re
import subprocess
import traceback
import zlib
from pathlib import Path

from . import library, pipeline
from .brain import BrainError
from .check import show_number
from .fetch import FetchError, count_words
from .render import RELATION, STRENGTH, digest_minutes, link
from .schema import PANELS, VERDICTS

DATA = re.compile(r"<!-- marrow:([A-Za-z0-9+/=]+) -->")
MAX_DATA = 1_000_000
NEEDED = {"id", "headline", "gist", "claim", "stake", "verdict", "points", "picture", "doubts", "use",
          "jargon", "recall", "connections", "topic", "unknown_numbers", "source", "made"}  # fmt: skip


class PhoneError(Exception):
    """GitHub could not be reached. The message is safe to show the user."""


def md(value) -> str:
    """Article text can't add links, images, HTML or @mentions to a comment."""
    text = " ".join(str(value or "").split())
    text = re.sub(r"([\\`*_\[\]#|~!])", r"\\\1", text)
    text = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    text = text.replace("://", ":\u200b//").replace("www.", "www\u200b.")
    return text.replace("@", "@\u200b")


def md_marked(text: str, mark: str | None) -> str:
    """GitHub comments have no highlighter, so the phrase is bold there."""
    before, found, after = text.partition(mark) if mark else (text, "", "")
    if not found.strip():
        return md(text)
    gap = " " if before.endswith(" ") else ""
    return f"{md(before)}{gap}**{md(found)}**{' ' if after.startswith(' ') else ''}{md(after)}"


def pack(digest: dict) -> str:
    raw = zlib.compress(json.dumps(digest, ensure_ascii=False).encode(), 9)
    return f"<!-- marrow:{base64.b64encode(raw).decode()} -->"


def unpack(comment: str) -> dict | None:
    match = DATA.search(comment)
    if not match:
        return None
    try:
        raw = zlib.decompressobj().decompress(base64.b64decode(match.group(1)), MAX_DATA)
        digest = json.loads(raw)
    except (ValueError, zlib.error):
        return None
    return digest if isinstance(digest, dict) and NEEDED <= digest.keys() else None


def comment(digest: dict) -> str:
    source, verdict, pic = digest["source"], digest["verdict"], digest["picture"]
    lines = [f"## {md(digest['headline'])}", f"**{VERDICTS[verdict['call']]}.** {md(verdict['why'])}"]
    if verdict["sections"]:
        lines.append("Go straight to: " + "; ".join(md(s) for s in verdict["sections"]))
    lines.append(md_marked(digest["gist"], digest.get("gist_mark")))
    original = f"[Original]({link(source['url']).replace(')', '%29')})" if link(source["url"]) else "Original"
    lines.append(f"_{digest_minutes(digest)} min here. {original}: {source['minutes']} min._")
    lines += [f"> ⚠️ {md(w)}" for w in source["warnings"]]
    if digest["unknown_numbers"]:
        lines.append("> ⚠️ Not found in the article: " + ", ".join(digest["unknown_numbers"]))
    if paper := digest.get("paper"):
        guess = paper["guess"]
        options = "\n".join(f"- {md(o)}" for o in guess["options"])
        lines.append(
            f"### Guess before you read\n{md(guess['question'])}\n\n{options}\n\n<details><summary>Show me the answer</summary>\n\n"
            f"**{md(guess['options'][guess['answer']])}.** {md(guess['why'])}\n\n</details>"
        )
        lines.append("### The paper in five panels\n" + "\n".join(f"1. **{t}.** {md(paper['story'][k]['text'])}" for k, t, _ in PANELS))
        lines.append(f"### Think of it this way\n{md(paper['like'])}\n\n**Where that breaks down:** {md(paper['unlike'])}")
    lines += [f"### What the author wants you to believe\n{md(digest['claim'])}", f"**Who's talking:** {md(digest['stake'])}"]

    items = []
    for item in pic["items"]:
        value = f" {show_number(item['value'])} {md(pic['unit'])}" if pic["kind"] == "bars" and item["value"] is not None else ""
        side = ""
        if pic["kind"] == "versus" and item["side"] in ("a", "b"):
            side = md(pic["sides"]["ab".index(item["side"])]) + ": "
        items.append(f"1. {side}**{md(item['label'])}**{value} {md(item['note'])}")
    lines.append(f"### {md(pic['title'])}\n" + "\n".join(items))

    points = []
    for p in digest["points"]:
        label = "The line it came from" if p["checked"] else "⚠️ Quote not verified"
        points.append(
            f"**{md(p['point'])}** {md(p['detail'])} _{STRENGTH[p['strength']]}._\n"
            f"<details><summary>{label}</summary>\n\n> {md(p['quote'])}\n\n</details>"
        )
    lines.append("### The points that matter\n" + "\n\n".join(points))
    for title, texts in (("Where to be careful", digest["doubts"]), ("What you can use", digest["use"])):
        if texts:
            lines.append(f"### {title}\n" + "\n".join(f"- {md(t)}" for t in texts))
    if digest["jargon"]:
        lines.append("### Jargon in plain words\n" + "\n".join(f"- **{md(j['term'])}**: {md(j['plain'])}" for j in digest["jargon"]))
    if digest["connections"]:
        titles = {d["id"]: d["headline"] for d in library.load_all()}
        linked = [f"- {RELATION[c['relation']]} **{md(titles.get(c['id'], c['id']))}**: {md(c['note'])}" for c in digest["connections"]]
        lines.append("### Next to what you've read\n" + "\n".join(linked))
    recall = "\n".join(f"<details><summary>{md(r['question'])}</summary>\n\n{md(r['answer'])}\n\n</details>" for r in digest["recall"])
    lines += [f"### Say it back from memory\n{recall}", pack(digest)]
    return "\n\n".join(lines)


def gh(*args: str, stdin: str | None = None) -> str:
    try:
        done = subprocess.run(
            ["gh", *args], input=stdin, capture_output=True, text=True, timeout=120, cwd=Path(__file__).parent
        )
    except (FileNotFoundError, subprocess.TimeoutExpired) as err:
        raise PhoneError("GitHub's gh tool is missing or didn't answer.") from err
    if done.returncode:
        raise PhoneError(done.stderr.strip()[-300:] or "GitHub refused the request.")
    return done.stdout


def sync() -> int:
    """Bring digests made on the phone into the local library. Returns how many are new."""
    repo = os.environ.get("MARROW_REPO") or os.environ.get("GITHUB_REPOSITORY") or "{owner}/{repo}"
    # Only the workflow's own comments count, so nobody else can plant a digest.
    only_bot = '.[] | select(.user.login == "github-actions[bot]") | .body | @json'
    out = gh("api", "--paginate", f"repos/{repo}/issues/comments?per_page=100", "--jq", only_bot)
    new = 0
    for line in out.splitlines():
        digest = unpack(json.loads(line))
        if not digest or not library.ID.fullmatch(str(digest["id"])):
            continue
        known = library.same_article(digest)
        if known is None or digest["made"] > known["made"]:
            library.save(digest)
            new += 1
    return new


def answer_issue(number: int, title: str, body: str) -> bool:
    """Digest the link in an issue and post the result there."""
    found = re.search(r"https?://\S+", f"{title}\n{body}")
    url = found.group(0).rstrip(".,>") if found else ""
    while url.endswith(")") and url.count(")") > url.count("("):
        url = url[:-1]
    pasted = body if count_words(body) > 150 else None
    try:
        sync()
        if not url and pasted is None:
            raise FetchError("No link found. Put it in the issue title.")
        reply, ok = comment(pipeline.run(url, text=pasted, again=True)), True
    except (FetchError, BrainError) as err:
        reply, ok = f"Couldn't digest this one. {md(err)}\n\nPaywalled? Open a new issue and paste the full text in the body.", False
    except Exception as err:  # someone is waiting on their phone, so always answer
        traceback.print_exc()
        reply, ok = f"Something broke ({type(err).__name__}). Details are in this repo's Actions log.", False
    gh("issue", "comment", str(number), "--repo", os.environ["GITHUB_REPOSITORY"], "--body-file", "-", stdin=reply)
    if ok:
        gh("issue", "close", str(number), "--repo", os.environ["GITHUB_REPOSITORY"])
    return ok
