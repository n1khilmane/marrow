"""The public site must stand alone and never show the reader's own library."""

import re

from marrow import check, library, render
from marrow.cli import main


def test_public_build_leaves_the_library_out(draft, text, tmp_path):
    source = {"url": "https://example.com/private-thing", "warnings": [], "minutes": 4}
    library.save(library.assemble(check.stamp(draft | {"headline": "Secret reading"}, text), source))
    assert main(["build", "--public", "--out", str(tmp_path / "out")]) == 0
    built = {p.name: p.read_text() for p in (tmp_path / "out").glob("*.html")}
    assert set(built) == {"index.html", "sample.html"}
    assert not any("Secret reading" in html for html in built.values())


def test_public_links_all_lead_somewhere(tmp_path):
    render.build_public(tmp_path)
    for html in tmp_path.glob("*.html"):
        for link in re.findall(r'(?:href|src)="([^"#]+)"', html.read_text()):
            assert link.startswith("https://") or (tmp_path / link).is_file(), link
