"""The front page. Its example is a real digest, so it can't promise what the tool doesn't do."""

import json

from .render import REPO, STRENGTH, WEB, digest_body, digest_minutes, e, marked, page, picture, strip
from .sketch import scene


PIPELINE = {
    "kind": "steps",
    "title": "From your feed to your memory",
    "items": [
        {"label": "Share", "note": "A link from X, a blog, a paper or a newsletter", "doodle": "person"},
        {"label": "Read", "note": "Pulls the full text, says if some is missing, and writes it in plain words", "doodle": "document"},
        {"label": "Check", "note": "Code tests quotes and numbers against the text", "doodle": "search"},
        {"label": "Recall", "note": "Questions bring it back before you forget", "doodle": "brain"},
    ],
}


def sample() -> dict:
    return json.loads((WEB / "sample.json").read_text())


def landing_page(count: int, live: bool = False, public: bool = False) -> str:
    d = sample()
    source, points = d["source"], d["points"]
    checked = [p for p in points if p["checked"]]
    example = f"d/{d['id']}.html" if public else "sample.html"
    if live:
        start = """<form id="add"><label for="url">Paste a link to an article, paper, PDF or X post</label>
<div class="row"><input id="url" type="url" required placeholder="https://"><button>Digest it</button></div><p id="status" role="status"></p></form>"""
    elif public:
        start = '<p><a class="button" href="library.html">Read a paper</a></p>'
    else:
        start = '<p><a class="button" href="sample.html">See a real digest</a></p>'
    more = f'<a href="library.html">Open your library ({count})</a>' if count else '<a href="sample.html">See a real digest</a>'
    more = f"<p>{more}</p>" if live or count else ""
    if public:
        more = f'<p>Free, no sign-up. To digest your own links, <a href="{REPO}">run it on your computer</a>.</p>'
    body = f"""<main class="home"><header><div><h1>Send a link. Keep what matters.</h1>
<p class="gist">Research papers and articles, explained like a friend at a whiteboard. Get the point in minutes, see what's backed up and what's only claimed, and know if the original is worth your time.</p>{start}{more}</div>
{scene(source["minutes"], digest_minutes(d), min(len(points), 4))}</header>
{strip(d["paper"], "Research papers become a comic strip")}
<p>That's "Attention Is All You Need", the paper behind today's AI chatbots. No formulas, no background needed. <a href="{example}">Guess its surprising result</a></p>
<section><h2>Every digest answers the same questions</h2><dl class="asks">
<div><dt>Should I read the original?</dt><dd>Skip it, the digest is enough, or go read it. If it's worth reading, it names the sections.</dd></div>
<div><dt>What does the author want from me?</dt><dd>The belief they're selling, and what they gain if you buy it.</dd></div>
<div><dt>Is it shown or just said?</dt><dd>Each point is marked as shown with evidence, argued, or just asserted.</dd></div>
<div><dt>How does it work?</dt><dd>One picture of the main idea, and jargon in everyday words.</dd></div>
<div><dt>Will I remember it?</dt><dd>Two or three questions come back after a day, then further apart.</dd></div>
<div><dt>Have I seen this before?</dt><dd>New digests are linked to earlier ones they agree with, dispute or build on.</dd></div></dl></section>
<section class="proof"><h2>You can check every point</h2><p>AI summaries can make up quotes. Marrow searches the original for each one, word for word, using ordinary code. A quote that isn't there gets a warning.</p>
<div class="pairing"><div><small>The digest says</small><h3>{marked(checked[0]["point"], checked[0].get("mark"))}</h3><span class="tag {e(checked[0]["strength"])}">{STRENGTH[checked[0]["strength"]]}</span></div>
<div><small>The original says</small><p class="box">{e(checked[0]["quote"])}</p></div></div>
<p>In this example, {len(checked)} of {len(points)} quotes were found. <a href="{example}">Read the whole digest</a></p></section>
<section>{picture(PIPELINE)}</section>
<section class="limits"><h2>What it won't do</h2><ul><li>Get past a paywall. Save the text yourself and it will digest that.</li>
<li>Guarantee the interpretation. Quotes and digits are checked, but judgement is still the AI's.</li><li>Replace a great piece of writing. When the original is the point, it says so.</li></ul></section></main>"""
    return page("marrow: research papers and articles, made easy", body, public=public)


def sample_page(public: bool = False) -> str:
    d = sample()
    return page(d["headline"], digest_body(d, {}, root="", public=public), public=public)
