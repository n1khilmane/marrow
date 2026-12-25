import json

import pytest

from marrow import cli, fetch, library, papers
from marrow.fetch import FetchError, Source

BODY = "We measured how fast a cache answers and explain each step here. " * 200
REFS = "\n".join(f"[{n}] A. Author. Some title. Journal, 20{n:02}." for n in range(10, 20))
ABSTRACT = """<html><head><title>x</title><meta name="citation_title" content="Fast &amp; Close">
<meta content="Lee, Ada" name="citation_author"><meta name="citation_journal_title" content="Cache Letters">
<meta name="citation_publication_date" content="2024/03/01">%s</head><body><article><h1>Fast</h1>
<p>Abstract. We show that caches are fast in a short summary of the paper that has enough words to count.</p></article></body></html>"""


def web(monkeypatch, pages):
    seen = []

    def download(url):
        seen.append(url)
        if url not in pages:
            raise FetchError("The site answered with error 404.")
        kind, body = pages[url]
        return body.encode() if isinstance(body, str) else body, kind, url

    monkeypatch.setattr(fetch, "download", download)
    return seen


@pytest.mark.parametrize("url", [
    "https://arxiv.org/abs/1706.03762", "https://www.arxiv.org/pdf/1706.03762v7", "https://arxiv.org/pdf/1706.03762.pdf",
    "https://arxiv.org/html/1706.03762v2", "https://huggingface.co/papers/1706.03762", "https://www.alphaxiv.org/abs/1706.03762",
])  # fmt: skip
def test_every_arxiv_link_is_one_paper(url):
    assert papers.arxiv_id(url) == "1706.03762"
    assert library.key(url) == library.key("https://arxiv.org/abs/1706.03762")


def test_other_links_are_not_arxiv():
    assert papers.arxiv_id("https://arxiv.org/list/cs.AI/recent") == ""
    assert papers.arxiv_id("https://arxiv.org.evil.com/abs/1706.03762") == ""
    assert papers.arxiv_id("https://arxiv.org/abs/hep-th/9901001v1") == "hep-th/9901001"


@pytest.mark.parametrize("url,doi", [
    ("https://doi.org/10.1000/xyz", "10.1000/xyz"),
    ("https://www.biorxiv.org/content/10.1101/2021.10.04.463034v1.full.pdf", "10.1101/2021.10.04.463034"),
    ("https://www.nature.com/articles/s41586-021-03819-2", "10.1038/s41586-021-03819-2"),
    ("https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0185809", "10.1371/journal.pone.0185809"),
    ("https://example.com/post/10", ""),
])  # fmt: skip
def test_doi_in_address(url, doi):
    assert papers.doi_in(url) == doi


def test_arxiv_abstract_link_reads_the_whole_paper(monkeypatch):
    base = "https://arxiv.org/"
    web(monkeypatch, {base + "abs/2401.00001": ("text/html", ABSTRACT % ""), base + "pdf/2401.00001": ("text/plain", BODY)})
    source = fetch.read(base + "abs/2401.00001v2")
    assert source.words > 1500 and source.kind == "paper" and not source.warnings
    assert (source.title, source.author, source.date) == ("Fast & Close", "Lee, Ada", "2024-03-01")
    assert source.url == base + "abs/2401.00001"


def test_abstract_page_follows_its_pdf_link(monkeypatch):
    page = ABSTRACT % '<meta name="citation_pdf_url" content="/full.pdf">'
    web(monkeypatch, {"https://j.example/a": ("text/html", page), "https://j.example/full.pdf": ("text/plain", BODY)})
    source = fetch.read("https://j.example/a")
    assert source.words > 1500 and source.site == "Cache Letters" and source.url == "https://j.example/a"


def test_abstract_only_is_said_out_loud(monkeypatch):
    web(monkeypatch, {"https://j.example/a": ("text/html", ABSTRACT % "")})
    assert "Only the abstract" in fetch.read("https://j.example/a").warnings[0]


def test_refused_paper_is_read_from_a_free_copy(monkeypatch):
    places = [{"is_oa": False, "landing_page_url": "https://closed.example/"}, {"is_oa": True, "pdf_url": None, "landing_page_url": "https://free.example/p"}]
    seen = web(monkeypatch, {
        papers.OPENALEX + "10.1000/xyz": ("application/json", json.dumps({"title": "T", "locations": places})),
        "https://free.example/p": ("text/plain", BODY),
    })  # fmt: skip
    source = fetch.read("https://doi.org/10.1000/xyz")
    assert source.words > 1500 and source.title == "T" and source.kind == "paper"
    assert "https://closed.example/" not in seen


def test_human_check_page_is_refused(monkeypatch):
    page = "<html><head><title>Verifying your browser</title></head><body><p>Complete the check below to continue to the site and read the paper you asked for.</p></body></html>"
    web(monkeypatch, {"https://j.example/a": ("text/html", page)})
    with pytest.raises(FetchError, match="human"):
        fetch.read("https://j.example/a")


def test_references_go_but_the_appendix_stays():
    text = f"Abstract\n{BODY}\nReferences\n{REFS}\nAppendix A Extra tests\nMore detail."
    kept = papers.drop_references(text)
    assert "Some title" not in kept and "More detail." in kept


def test_a_heading_without_a_list_is_left_alone():
    text = f"{BODY}\nReferences\nAsk your doctor for these.\nThe end."
    assert papers.drop_references(text) == text


def test_saved_paper_is_recognised_and_essay_is_not():
    cited = " As shown by Lee et al. and others [3]." * 6
    assert fetch.from_text(f"Title\nAbstract\n{BODY}{cited}\nReferences\n{REFS}").kind == "paper"
    assert fetch.from_text(BODY).kind == "text"


def test_saved_pdf_can_be_used(tmp_path, monkeypatch):
    file = tmp_path / "a.pdf"
    file.write_bytes(b"%PDF-1.4 x")
    monkeypatch.setattr(fetch, "read_pdf", lambda body, url: Source(url=url, text="from the pdf"))
    args = cli.build_parser().parse_args(["read", "--file", str(file)])
    assert cli.saved_text(args) == "from the pdf"


def test_pubmed_central_uses_the_open_service(monkeypatch):
    xml = f"""<article><front><journal-title>Cell Notes</journal-title><article-title>Small <i>cells</i></article-title>
<contrib-group><name><surname>Lee</surname><given-names>Ada</given-names></name></contrib-group>
<pub-date><day>3</day><month>2</month><year>2020</year></pub-date><abstract><p>Short &amp; clear.</p></abstract></front>
<body><sec><title>Results</title><p>{BODY}<tex-math>\\frac</tex-math></p></sec></body><back><ref-list>Old</ref-list></back></article>"""
    seen = web(monkeypatch, {papers.EUROPE_PMC.format("PMC123"): ("text/xml", xml)})
    source = fetch.read("https://www.ncbi.nlm.nih.gov/pmc/articles/PMC123/")
    assert (source.title, source.author, source.site, source.date) == ("Small cells", "Ada Lee", "Cell Notes", "2020-02-03")
    assert "Short & clear." in source.text and "frac" not in source.text and len(seen) == 1


def test_blocked_pmc_paper_does_not_loop(monkeypatch):
    page = "https://pmc.ncbi.nlm.nih.gov/articles/PMC123/"
    seen = web(monkeypatch, {
        papers.PMC_SEARCH.format("PMC123"): ("application/json", json.dumps({"resultList": {"result": [{"doi": "10.1000/xyz"}]}})),
        papers.OPENALEX + "10.1000/xyz": ("application/json", json.dumps({"locations": [{"is_oa": True, "landing_page_url": page}]})),
    })  # fmt: skip
    with pytest.raises(FetchError):
        fetch.read(page)
    assert len(seen) < 8
