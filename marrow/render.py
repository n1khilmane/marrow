"""Draw digests as static pages. All digest text is untrusted, so everything is escaped."""

import json
import shutil
from html import escape
from importlib.resources import files
from pathlib import Path
from urllib.parse import urlsplit

from .check import show_number
from .fetch import WORDS_PER_MINUTE
from .schema import PANELS, VERDICTS
from .sketch import arrow, doodle, svg

WEB = Path(str(files("marrow") / "web"))
ASSETS = (
    "style.css", "app.js", "icon.svg", "app.webmanifest",
    "excalifont.woff2", "excalifont-ext.woff2", "excalifont-license.txt",
)  # fmt: skip
STRENGTH = {"shown": "Shown with evidence", "argued": "Argued, not shown", "asserted": "Just asserted"}
RELATION = {"agrees": "Agrees with", "disagrees": "Disagrees with", "builds on": "Builds on"}
CSP = (
    "default-src 'none'; script-src 'self'; connect-src 'self'; img-src 'self' data:; manifest-src 'self'; "
    "style-src 'self'; font-src 'self'; "
    "base-uri 'none'; form-action 'none'"
)


def e(value) -> str:
    return escape(str(value or ""), quote=True)


def marked(text: str, mark: str | None) -> str:
    """Escaped text with one phrase highlighted. Older digests have no phrase."""
    before, found, after = text.partition(mark) if mark else (text, "", "")
    return f"{e(before)}<mark>{e(found)}</mark>{e(after)}" if found else e(text)


def link(url: str) -> str:
    return e(url) if urlsplit(url or "").scheme in ("http", "https") else ""


def embed(data) -> str:
    """JSON that can't close its own script tag."""
    return json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")


REPO = "https://github.com/n1khilmane/marrow"
SITE = "https://nikhilmane.com/marrow/"
ABOUT = "Research papers and articles, explained like a friend at a whiteboard. The point in minutes, with every quote checked."


def page(
    title: str, body: str, root: str = "", here: str = "", script: str = "", public: bool = False, about: str = ABOUT, image: str = ""
) -> str:
    """With public=True, link only to pages the public site has. The image is a path on that site, shown when a link is shared."""
    if public:
        current = " aria-current=page" if here == "library" else ""
        nav = f'<a href="{root}library.html"{current}>Papers</a><a href="{REPO}">GitHub</a>'
    else:
        nav = "".join(
            f'<a href="{root}{name}.html"{" aria-current=page" if name == here else ""}>{label}</a>'
            for name, label in (("library", "Library"), ("recall", "Recall"))
        )
    preview = f'\n<meta property="og:image" content="{SITE}{e(image)}"><meta name="twitter:card" content="summary_large_image">' if image else ""
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="{CSP}">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(about)}"><meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(about)}">{preview}
<link rel="icon" href="{root}icon.svg"><link rel="manifest" href="{root}app.webmanifest">
<link rel="stylesheet" href="{root}style.css"></head>
<body><nav><a class="logo" href="{root}index.html">marrow</a>{nav}</nav>
{body}
{script}<script src="{root}app.js"></script></body></html>
"""


def digest_minutes(digest: dict) -> int:
    parts = [digest["gist"], digest["claim"], digest["stake"], *digest["doubts"], *digest["use"]]
    parts += [f"{p['point']} {p['detail']}" for p in digest["points"]]
    parts += [f"{i['label']} {i['note']}" for i in digest["picture"]["items"]]
    if paper := digest.get("paper"):
        parts += [panel["text"] for panel in paper["story"].values()] + [paper["like"], paper["unlike"]]
    return max(1, round(len(" ".join(parts).split()) / WORDS_PER_MINUTE))


def picture(pic: dict) -> str:
    """Items carry .word so app.js can write them in turn, like someone at a whiteboard."""
    kind, items, defs = pic["kind"], pic["items"], ""

    def key(item: dict) -> str:
        return " key" if item.get("key") else ""

    def words(item: dict) -> str:
        return f'<div class="word"><b>{e(item["label"])}</b><span>{e(item["note"])}</span></div>'

    if kind == "bars":
        top = max((abs(i["value"] or 0) for i in items), default=0) or 1
        defs = """<svg width="0" height="0" aria-hidden="true"><defs><pattern id="hatch" width="9" height="9" patternUnits="userSpaceOnUse" patternTransform="rotate(38)"><line x1="0" y1="0" x2="0" y2="9" stroke="#1a1a1a" stroke-width="3"/></pattern>
<filter id="wobble" x="-2%" y="-20%" width="104%" height="140%"><feTurbulence baseFrequency=".03" numOctaves="2" seed="4"/><feDisplacementMap in="SourceGraphic" scale="4"/></filter></defs></svg>"""
        rows = "".join(
            f'<li class="item{key(i)}"><b>{e(i["label"])}</b><span class="value">{show_number(i["value"] or 0)} {e(pic["unit"])}</span>'
            f'<svg class="bar" aria-hidden="true"><rect class="fill" y="2" width="{abs(i["value"] or 0) / top * 100:.1f}%" height="22"/><rect y="2" width="{abs(i["value"] or 0) / top * 100:.1f}%" height="22" fill="url(#hatch)" stroke="#1a1a1a" stroke-width="2.2" filter="url(#wobble)"/></svg>'
            f"<small>{e(i['note'])}</small></li>"
            for i in items
        )
    elif kind == "versus":
        rows = "".join(
            f"<li><h4>{e(name)}</h4><ul>"
            + "".join(f"<li class='item{key(i)}'>{doodle(i.get('doodle', ''))}{words(i)}</li>" for i in items if i["side"] == side)
            + "</ul></li>"
            for side, name in zip("ab", pic["sides"])
        )
    elif kind == "timeline":
        rows = "".join(
            f'<li class="item{key(i)}"><b class="word">{e(i["label"])}</b><div>{doodle(i.get("doodle", ""))}<span class="word">{e(i["note"])}</span></div></li>'
            for i in items
        )
    else:
        joined = kind in ("steps", "loop")
        rows = "".join(
            f'<li class="box{key(i)}">{doodle(i.get("doodle", ""))}{words(i)}{arrow() if joined and n < len(items) else ""}</li>'
            for n, i in enumerate(items, 1)
        )
    again = ""
    if kind == "loop":
        back = svg(["M52 8c4 26-22 34-44 22", "M17 22c-4 3-7 5-11 7 4 3 7 7 9 11"], "0 0 60 44", "back")
        again = f'<p class="again">{back}<span class="word">then round again</span></p>'
    return (
        f'<figure class="board">{defs}<figcaption>{e(pic["title"])}</figcaption><ol class="pic {e(kind)}">{rows}</ol>{again}'
        f'<button class="replay" hidden>Draw it again</button></figure>'
    )


def guess_game(guess: dict) -> str:
    """Guessing first makes the answer stick. Without scripts it is a plain question with an answer to open."""
    options = "".join(
        f'<button{" data-right" if n == guess["answer"] else ""}>{e(text)}</button>' for n, text in enumerate(guess["options"])
    )
    return f"""<section class="guess"><h2>Guess before you read</h2><p class="lead">{e(guess["question"])}</p>
<div class="options" hidden>{options}</div><p class="verdictline" role="status"></p>
<details><summary>Show me the answer</summary><p><b>{e(guess["options"][guess["answer"]])}.</b> {e(guess["why"])}</p></details></section>"""


def strip(paper: dict, title: str = "The paper in five panels") -> str:
    """The paper as a five-panel comic."""
    panels = "".join(
        f'<li class="box {key}{" key" if key == "idea" else ""}">{doodle(paper["story"][key]["doodle"])}'
        f'<div class="word"><h3>{title}</h3><p>{e(paper["story"][key]["text"])}</p></div></li>'
        for key, title, _ in PANELS
    )
    return f"""<section data-depth="2"><div class="board"><h2>{title}</h2><ol class="strip">{panels}</ol></div>
<div class="like"><h3>Think of it this way</h3><p class="lead">{e(paper["like"])}</p><p><b>Where that breaks down:</b> {e(paper["unlike"])}</p></div></section>"""


def receipt(point: dict) -> str:
    if point["checked"]:
        label, note = "See the line it came from", "Found word for word in the article."
    else:
        label, note = "Quote not verified", "This wording was not found in the article. Treat the point with care."
    return (
        f'<details class="receipt{"" if point["checked"] else " bad"}"><summary>{label}</summary>'
        f"<blockquote>{e(point['quote'])}</blockquote><small>{note}</small></details>"
    )


def digest_body(digest: dict, titles: dict[str, str], root: str = "../", public: bool = False, after: str = "") -> str:
    source, verdict = digest["source"], digest["verdict"]
    url = link(source["url"])
    byline = " · ".join(e(x) for x in (source["author"], source["site"], source["date"]) if x)
    notes = list(source["warnings"])
    if digest["unknown_numbers"]:
        notes.append("Not found in the article: " + ", ".join(digest["unknown_numbers"]) + ". Check before relying on it.")
    shared = ""
    if source["shared_by"]:
        shared = f'<p class="shared"><b>Shared by {e(source["shared_by"])}</b> {e(source["shared_note"])}</p>'
    sections = ""
    if verdict["sections"]:
        sections = "<p>Go straight to: " + "; ".join(e(s) for s in verdict["sections"]) + "</p>"
    points = "".join(
        f'<li><h3>{marked(p["point"], p.get("mark"))}</h3><p>{e(p["detail"])}</p>'
        f'<span class="tag {e(p["strength"])}">{STRENGTH[p["strength"]]}</span>{receipt(p)}</li>'
        for p in digest["points"]
    )

    def bullets(items):
        return "<ul>" + "".join(f"<li>{e(i)}</li>" for i in items) + "</ul>"

    use = f"<div><h2>What you can use</h2>{bullets(digest['use'])}</div>" if digest["use"] else ""
    jargon = ""
    if digest["jargon"]:
        terms = "".join(f"<div><dt>{e(j['term'])}</dt><dd>{e(j['plain'])}</dd></div>" for j in digest["jargon"])
        jargon = f'<section data-depth="3"><h2>Jargon in plain words</h2><dl>{terms}</dl></section>'
    related = "".join(
        f'<li><b>{RELATION[c["relation"]]}</b> <a href="{root}d/{e(c["id"])}.html">{e(titles[c["id"]])}</a><br>{e(c["note"])}</li>'
        for c in digest["connections"]
        if c["id"] in titles
    )
    related = f'<section data-depth="3"><h2>Next to what you\'ve read</h2><ul>{related}</ul></section>' if related else ""
    recall = "".join(
        f"<details><summary>{e(r['question'])}</summary><p>{e(r['answer'])}</p></details>" for r in digest["recall"]
    )
    later = "Close the page and try these again tomorrow. That's what makes it stick."
    if not public:
        later = f'These come back in <a href="{root}recall.html">Recall</a> tomorrow, then further apart as you get them right.'
    original = f'<a class="button" href="{url}" rel="noreferrer">Open the original</a>' if url else ""
    minutes = digest_minutes(digest)
    paper = digest.get("paper")
    game, story = (guess_game(paper["guess"]), strip(paper)) if paper else ("", "")
    claim = f"""<section data-depth="{3 if paper else 2}" class="claim"><h2>What the author{"s want" if paper else " wants"} you to believe</h2><p class="lead">{e(digest["claim"])}</p><p><b>Who's talking:</b> {e(digest["stake"])}</p>{shared}</section>"""
    drawing = f'<section data-depth="2" class="picture">{picture(digest["picture"])}</section>'
    return f"""<main class="digest" data-id="{e(digest["id"])}">
<header><p>{e(digest["topic"])}</p><h1>{e(digest["headline"])}</h1><p class="gist">{marked(digest["gist"], digest.get("gist_mark"))}</p>
<div class="box verdict {e(verdict["call"])}"><b>{VERDICTS[verdict["call"]]}</b><p>{e(verdict["why"])}</p>{sections}</div>
<p class="time"><b>{minutes} min</b> here, <b>{source["minutes"]} min</b> for the original. {byline}</p></header>
{"".join(f'<p class="warn">{e(n)}</p>' for n in notes)}
<fieldset class="depth" hidden><legend>How long do you have?</legend>
<label><input type="radio" name="depth" value="1">10 seconds</label><label><input type="radio" name="depth" value="2">1 minute</label><label><input type="radio" name="depth" value="3" checked>All of it</label></fieldset>
{game}{story}{drawing + claim if paper else claim + drawing}
<section data-depth="3"><h2>The points that matter</h2><ol class="points">{points}</ol></section>
<section data-depth="3" class="pair"><div class="careful"><h2>Where to be careful</h2>{bullets(digest["doubts"])}</div>{use}</section>
{jargon}{related}
<section data-depth="3" class="recall"><h2>Say it back from memory</h2>{recall}<p>{later}</p></section>
<footer>{original}<p>Written by AI from the original. Quotes are checked by code; the interpretation isn't.</p>{after}</footer></main>"""


def digest_page(digest: dict, titles: dict[str, str]) -> str:
    return page(digest["headline"], digest_body(digest, titles), root="../")


def library_page(digests: list[dict]) -> str:
    rows = "".join(
        f'<li data-topic="{e(d["topic"])}"><a href="d/{e(d["id"])}.html"><span class="chip {e(d["verdict"]["call"])}">{VERDICTS[d["verdict"]["call"]]}</span>'
        f"<h2>{e(d['headline'])}</h2><p>{e(d['gist'])}</p>"
        f"<small>{"Paper · " if d["source"].get("kind") == "paper" else ""}{e(d['topic'])} · {e(d['source']['site'])} · {d['source']['minutes']} min original</small></a></li>"
        for d in digests
    )
    topics = "".join(f"<option>{e(t)}</option>" for t in sorted({d["topic"] for d in digests}))
    tools = f"""<div class="tools"><label>Search<input id="find" type="search" placeholder="A word or a name"></label>
<label>Topic<select id="topic"><option value="">All topics</option>{topics}</select></label></div>"""
    empty = '<p class="empty">Nothing here yet. Run <code>marrow digest &lt;link&gt;</code> to add your first article or paper.</p>'
    papers = sum(d["source"].get("kind") == "paper" for d in digests)
    counts = ((papers, "paper"), (len(digests) - papers, "article"))
    count = " and ".join(f"{n} {name}{'' if n == 1 else 's'}" for n, name in counts if n) or "0 articles"
    body = f"""<main class="list"><header><h1>Your library</h1><p>{count}, newest first.</p></header>
{tools if digests else ""}{f'<ul class="cards">{rows}</ul><p id="none" class="empty" hidden>No match. Try another word.</p>' if digests else empty}</main>"""
    return page("Library · marrow", body, here="library")


def recall_page(digests: list[dict]) -> str:
    cards = [
        {"key": f"{d['id']}:{n}", "made": d["made"], "from": d["headline"], "page": f"d/{d['id']}.html", **card}
        for d in digests
        for n, card in enumerate(d["recall"])
    ]
    body = """<main class="list"><header><h1>Recall</h1><p id="due">Loading your questions.</p></header>
<div id="card" class="flash" aria-live="polite"></div>
<p class="hint">Progress is kept in this browser only.</p></main>"""
    data = f'<script type="application/json" id="cards">{embed(cards)}</script>'
    return page("Recall · marrow", body, here="recall", script=data)


def copy_assets(out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    for name in ASSETS:
        shutil.copy(WEB / name, out / name)


def build_public(out: Path) -> None:
    """The front page, the example and the shelf of public papers. Never reads the reader's library, so it can't leak one."""
    from . import shelf
    from .landing import landing_page, sample_page

    copy_assets(out)
    shelf.build(out)
    (out / "index.html").write_text(landing_page(0, public=True))
    (out / "sample.html").write_text(sample_page(public=True))


def build(digests: list[dict], out: Path) -> None:
    from .landing import landing_page, sample_page

    copy_assets(out)
    (out / "d").mkdir(exist_ok=True)
    titles = {d["id"]: d["headline"] for d in digests}
    for old in (out / "d").glob("*.html"):
        if old.stem not in titles:
            old.unlink()
    for digest in digests:
        (out / "d" / f"{digest['id']}.html").write_text(digest_page(digest, titles))
    (out / "library.html").write_text(library_page(digests))
    (out / "recall.html").write_text(recall_page(digests))
    (out / "index.html").write_text(landing_page(len(digests)))
    (out / "sample.html").write_text(sample_page())
