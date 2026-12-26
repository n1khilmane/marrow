"""The public site must stand alone and never show the reader's own library."""

import re

from marrow import check, library, render, shelf
from marrow.cli import main


def test_public_build_leaves_the_library_out(draft, text, tmp_path):
    source = {"url": "https://example.com/private-thing", "warnings": [], "minutes": 4}
    library.save(library.assemble(check.stamp(draft | {"headline": "Secret reading"}, text), source))
    assert main(["build", "--public", "--out", str(tmp_path / "out")]) == 0
    built = {p.name: p.read_text() for p in (tmp_path / "out").rglob("*.html")}
    assert set(built) == {"index.html", "sample.html", "library.html", *(f"{d['id']}.html" for d in shelf.papers())}
    assert not any("Secret reading" in html for html in built.values())


def test_public_links_all_lead_somewhere(tmp_path):
    render.build_public(tmp_path)
    for html in tmp_path.rglob("*.html"):
        for link in re.findall(r'(?:href|src)="([^"#]+)"', html.read_text()):
            assert link.startswith(("https://", "http://")) or (html.parent / link).is_file(), f"{html.name}: {link}"


def test_every_shelf_paper_is_fit_to_publish():
    digests = shelf.papers()
    assert digests
    for d in digests:
        assert d["source"]["kind"] == "paper" and d["source"]["url"].startswith("https://"), d["id"]
        assert all(p["checked"] for p in d["points"]), f"{d['id']} has a quote that isn't in the paper"
        assert not d["unknown_numbers"] and not d["source"]["warnings"], d["id"]
        assert not d["source"]["shared_by"] and not d["source"]["shared_note"], d["id"]
        assert shelf.picture_of(d, "card") and shelf.picture_of(d, "comic"), f"run tools/pictures.py for {d['id']}"


def test_shared_link_shows_the_paper(tmp_path):
    render.build_public(tmp_path)
    d = shelf.papers()[0]
    html = (tmp_path / "d" / f"{d['id']}.html").read_text()
    assert f'property="og:image" content="{render.SITE}pictures/{d["id"]}-card.png"' in html
    assert "recall.html" not in html


def test_next_paper_goes_round_the_whole_shelf(tmp_path):
    render.build_public(tmp_path)
    ids = [d["id"] for d in shelf.papers()]
    seen, at = [], ids[0]
    while at not in seen:
        seen.append(at)
        at = re.search(r'Next paper:</p>\s*<p class="lead"><a href="([^"]+)\.html"', (tmp_path / "d" / f"{at}.html").read_text())[1]
    assert sorted(seen) == sorted(ids)
