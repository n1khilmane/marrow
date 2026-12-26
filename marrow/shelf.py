"""The public library: papers picked and read by a person before they go on the site."""

import json
import shutil
from importlib.resources import files
from pathlib import Path

from .render import digest_body, e, page
from .sketch import doodle

SHELF = Path(str(files("marrow") / "shelf"))


def papers() -> list[dict]:
    """Newest first."""
    found = [json.loads(p.read_text()) for p in (SHELF / "digests").glob("*.json")]
    return sorted(found, key=lambda d: d["made"], reverse=True)


def picture_of(digest: dict, kind: str) -> str:
    """Path of a saved picture ("card" for link previews, "comic" for sharing), or nothing if it was never drawn."""
    name = f"{digest['id']}-{kind}.png"
    return f"pictures/{name}" if (SHELF / "pictures" / name).is_file() else ""


def paper_page(digest: dict, following: dict, titles: dict[str, str]) -> str:
    comic = picture_of(digest, "comic")
    save = f'<p><a href="../{e(comic)}" download>Save the comic as a picture</a></p>' if comic else ""
    after = f"""<div class="next">{save}<p>Next paper:</p>
<p class="lead"><a href="{e(following["id"])}.html">{e(following["headline"])}</a></p><p><a href="../library.html">See all papers</a></p></div>"""
    body = digest_body(digest, titles, public=True, after=after)
    return page(digest["headline"], body, root="../", public=True, about=digest["gist"], image=picture_of(digest, "card"))


def shelf_page(digests: list[dict]) -> str:
    rows = "".join(
        f'<li><a href="d/{e(d["id"])}.html">{doodle(d["paper"]["story"]["idea"]["doodle"])}<div><h2>{e(d["headline"])}</h2>'
        f"<p>{e(d['paper']['guess']['question'])}</p>"
        f'<small>{e(d["topic"])} · {e(d["source"]["title"])}, {e(d["source"]["date"][:4])}</small></div></a></li>'
        for d in digests
    )
    body = f"""<main class="list"><header><h1>Papers worth knowing</h1>
<p class="gist">{len(digests)} research papers as comics. Each starts with a guess. No background needed.</p>
<p>These are explanations of research, not medical advice.</p></header>
<ul class="cards shelf">{rows}</ul></main>"""
    return page("Papers worth knowing · marrow", body, here="library", public=True)


def build(out: Path) -> None:
    digests = papers()
    titles = {d["id"]: d["headline"] for d in digests}
    for name in ("d", "pictures"):
        shutil.rmtree(out / name, ignore_errors=True)
        (out / name).mkdir(parents=True)
    for n, digest in enumerate(digests):
        following = digests[(n + 1) % len(digests)]
        (out / "d" / f"{digest['id']}.html").write_text(paper_page(digest, following, titles))
        for kind in ("card", "comic"):
            if path := picture_of(digest, kind):
                shutil.copy(SHELF / path, out / path)
    (out / "library.html").write_text(shelf_page(digests))
