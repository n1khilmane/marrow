"""The front page. Its example is a real digest, so it can't promise what the tool doesn't do."""

import json

from .render import STRENGTH, VERDICTS, WEB, digest_body, digest_minutes, e, page


def sample() -> dict:
    return json.loads((WEB / "sample.json").read_text())


def sheet(kept: int) -> str:
    """The article as a wall of lines, with the few that matter picked out."""
    rows, marked = 46, {5 + i * 40 // max(kept, 1) for i in range(kept)}
    bars = ""
    for row in range(rows):
        width = 300 if row % 7 != 6 else 150
        width -= (row * 37) % 29
        if row in marked:
            bars += f'<rect class="keep" x="22" y="{20 + row * 11}" width="300" height="9" rx="2"/>'
        else:
            bars += f'<rect x="30" y="{22 + row * 11}" width="{width - 16}" height="4" rx="2"/>'
    return f'<svg class="sheet" viewBox="0 0 344 536" role="img" aria-label="A long article with {kept} key lines picked out">{bars}</svg>'


def landing_page(count: int, live: bool = False) -> str:
    d = sample()
    source, points = d["source"], d["points"]
    checked = [p for p in points if p["checked"]]
    if live:
        start = """<form id="add"><label for="url">Paste a link to an article, PDF or X post</label>
<div class="row"><input id="url" type="url" required placeholder="https://"><button>Digest it</button></div><p id="status" role="status"></p></form>"""
    else:
        start = '<p><a class="button" href="sample.html">See a real digest</a></p>'
    more = f'<a href="library.html">Open your library ({count})</a>' if count else '<a href="sample.html">See a real digest</a>'
    more = f"<p>{more}</p>" if live or count else ""
    body = f"""<main class="home"><header><div><h1>Send a link. Keep what matters.</h1>
<p class="gist">Marrow reads the long article for you. It tells you if the original is worth your time, what the author wants you to believe, and how well they back it up.</p>{start}{more}</div>
<div class="boil">{sheet(len(points))}<div class="out"><small>{source["minutes"]} minutes, down to {digest_minutes(d)}</small><b>{e(d["headline"])}</b><span class="chip {e(d["verdict"]["call"])}">{VERDICTS[d["verdict"]["call"]]}</span></div></div></header>
<section><h2>Every digest answers the same questions</h2><dl class="asks">
<div><dt>Should I read the original?</dt><dd>Skip it, the digest is enough, or go read it. If it's worth reading, it names the sections.</dd></div>
<div><dt>What does the author want from me?</dt><dd>The belief they're selling, and what they gain if you buy it.</dd></div>
<div><dt>Is it shown or just said?</dt><dd>Each point is marked as shown with evidence, argued, or just asserted.</dd></div>
<div><dt>How does it work?</dt><dd>One picture of the main idea, and jargon in everyday words.</dd></div>
<div><dt>Will I remember it?</dt><dd>Two or three questions come back after a day, then further apart.</dd></div>
<div><dt>Have I seen this before?</dt><dd>New digests are linked to earlier ones they agree with, dispute or build on.</dd></div></dl></section>
<section class="proof"><h2>You can check every point</h2><p>AI summaries can make up quotes. Marrow searches the article for each one, word for word, using ordinary code. A quote that isn't there gets a warning.</p>
<div class="pairing"><div><small>The digest says</small><h3>{e(checked[0]["point"])}</h3><span class="tag {e(checked[0]["strength"])}">{STRENGTH[checked[0]["strength"]]}</span></div>
<div><small>The article says</small><blockquote>{e(checked[0]["quote"])}</blockquote></div></div>
<p>In this example, {len(checked)} of {len(points)} quotes were found. <a href="sample.html">Read the whole digest</a></p></section>
<section><h2>From your feed to your memory</h2><ol class="pic steps">
<li><b>Share</b><span>A link from X, a blog, a paper or a newsletter</span></li><li><b>Read</b><span>Pulls the full text and says if some is missing</span></li>
<li><b>Digest</b><span>Claude writes it in plain words</span></li><li><b>Check</b><span>Code tests quotes and numbers against the text</span></li><li><b>Recall</b><span>Questions bring it back before you forget</span></li></ol></section>
<section class="limits"><h2>What it won't do</h2><ul><li>Get past a paywall. Save the text yourself and it will digest that.</li>
<li>Guarantee the interpretation. Quotes and digits are checked, but judgement is still the AI's.</li><li>Replace a great piece of writing. When the original is the point, it says so.</li></ul></section></main>"""
    return page("marrow: keep what matters", body)


def sample_page() -> str:
    d = sample()
    return page(d["headline"], digest_body(d, {}, root=""))
