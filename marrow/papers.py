"""Find the full text of a research paper. Shared links often lead only to the abstract."""

import json
import re
from html import unescape
from html.parser import HTMLParser
from urllib.parse import quote, urljoin, urlsplit

from . import fetch

ABSTRACT_ONLY = 1500  # words; full papers are longer than this
ARXIV_ID = r"(\d{4}\.\d{4,5}|[a-z-]+(?:\.[A-Z]{2})?/\d{7})(?:v\d+)?"
ARXIV_PAGES = {
    "arxiv.org": rf"/(?:abs|pdf|html)/{ARXIV_ID}",
    "alphaxiv.org": rf"/(?:abs|pdf|overview)/{ARXIV_ID}",
    "huggingface.co": rf"/papers/{ARXIV_ID}",
}
OPENALEX = "https://api.openalex.org/works/doi:"  # public index of free, legal copies
PMC_PAGE = re.compile(r"//(?:www\.)?(?:pmc\.ncbi\.nlm\.nih\.gov|ncbi\.nlm\.nih\.gov/pmc|europepmc\.org)/articles?/(?:pmc/)?(PMC\d+)", re.I)
EUROPE_PMC = "https://www.ebi.ac.uk/europepmc/webservices/rest/{}/fullTextXML"  # made for programs, unlike the PMC site
PMC_SEARCH = "https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=PMCID:{}&format=json"
HEADING = re.compile(r"^[#\s\d.]*(?:references(?: and notes)?|bibliography|literature cited|works cited)\s*:?$", re.I)
# Many papers go on after the reference list, and that part should be kept.
AFTER = re.compile(
    r"^[#\s\d.]*(?:appendix\b.{0,80}|appendices|supplementa\w+ \w.{0,60}|(?:online )?methods|extended data\b.{0,60}|A\.?\s+[A-Z][^,.\d]{3,70})$",
    re.I,
)


def arxiv_id(url: str) -> str:
    parts = urlsplit(url)
    host = (parts.hostname or "").removeprefix("www.").removeprefix("export.")
    match = re.match(ARXIV_PAGES[host], parts.path) if host in ARXIV_PAGES else None
    return match.group(1) if match else ""


def doi_in(url: str) -> str:
    """The DOI, when the address itself holds one."""
    parts = urlsplit(url)
    if (parts.hostname or "").endswith("nature.com") and (match := re.match(r"/articles/([\w.-]+?)(?:\.pdf)?$", parts.path)):
        return f"10.1038/{match.group(1)}"
    match = re.search(r"10\.\d{4,9}/[^?#&\s]+", f"{parts.path}?{parts.query}".replace("%2F", "/"))
    return re.sub(r"(?:v\d+)?(?:\.(?:full|abstract))?(?:\.pdf)?/?$", "", match.group(0)) if match else ""


class _Tags(HTMLParser):
    """Collects the citation_* tags that journals and preprint sites publish for search engines."""

    def __init__(self):
        super().__init__()
        self.found: dict[str, list[str]] = {}

    def handle_starttag(self, tag, attrs):
        given = dict(attrs)
        name, value = (given.get("name") or "").lower(), (given.get("content") or "").strip()
        if tag == "meta" and name.startswith("citation_") and value:
            self.found.setdefault(name.removeprefix("citation_"), []).append(value)


def citation(html: str) -> dict[str, list[str]]:
    parser = _Tags()
    parser.feed(html)
    return parser.found


def looks_like_paper(text: str) -> bool:
    """For PDFs and pasted text, which carry no tags."""
    lines = [line.strip() for line in text.splitlines()]
    start = "\n".join(lines[:150])
    cites = len(re.findall(r"\[\d{1,3}(?:[,;\u2013-] ?\d{1,3})*\]|\((?:[^()]{2,60}, )?(?:19|20)\d\d[a-z]?\)|et al\.", text))
    return bool(re.search(r"^\W*abstract\b", start, re.I | re.M)) and any(map(HEADING.match, lines)) and cites >= 5


def drop_references(text: str) -> str:
    """Leave out the reference list, so the reading time is honest. Keep what follows it."""
    lines = text.splitlines()
    for start in range(len(lines) - 1, 0, -1):
        if not HEADING.match(lines[start].strip()) or len("\n".join(lines[:start])) < len(text) / 4:
            continue
        end = next((n for n in range(start + 5, len(lines)) if AFTER.match(lines[n].strip())), len(lines))
        if len(re.findall(r"\b(?:19|20)\d\d\b", "\n".join(lines[start:end]))) >= 5:
            return "\n".join(lines[:start] + lines[end:])
    return text


def describe(source: "fetch.Source", tags: dict[str, list[str]]) -> "fetch.Source":
    """Prefer the publisher's own title and authors over what a PDF happens to say."""
    source.kind = "paper"
    source.title = " ".join(tags.get("title", [source.title])[:1])
    if names := tags.get("author"):
        source.author = "; ".join(names[:3]) + (f" and {len(names) - 3} more" if len(names) > 3 else "")
    source.date = source.date or " ".join((tags.get("publication_date") or tags.get("date") or [""])[:1]).replace("/", "-")
    source.site = " ".join(tags.get("journal_title", [source.site])[:1]) or source.site
    return source


def read_arxiv(paper: str) -> "fetch.Source":
    url = f"https://arxiv.org/abs/{paper}"
    body, _, _ = fetch.download(url)
    tags = citation(body.decode("utf-8", "replace"))
    best = None
    for kind in ("html", "pdf"):  # not every paper has a web version, and some are broken
        try:
            best = longer(best, fetch.read_page(f"https://arxiv.org/{kind}/{paper}")[0])
        except fetch.FetchError:
            continue
        if best.words >= ABSTRACT_ONLY:
            break
    best = longer(best, fetch.parse_html(body, url))
    best.url, best.site, best.date = url, "arXiv preprint", ""  # the date in the tags is the real one
    return describe(best, tags)


def longer(one: "fetch.Source | None", two: "fetch.Source") -> "fetch.Source":
    return one if one and one.words >= two.words else two


def fuller(source: "fetch.Source", tags: dict[str, list[str]]) -> "fetch.Source":
    """Swap an abstract page for the whole paper when a free copy exists."""
    best, url = source, source.url
    links = [urljoin(url, link) for link in tags.get("pdf_url", [])[:1]]
    doi = doi_in(url) or re.sub(r"^doi:\s*", "", " ".join(tags.get("doi", [])[:1]), flags=re.I)
    for link in links:
        best = try_copy(link, best)
    if best.words < ABSTRACT_ONLY and doi:
        best = open_copy(doi, best) or best
    best.url, best.date = url, source.date
    return describe(best, tags)


def parse_jats(xml: str, url: str) -> "fetch.Source":
    """The XML format journals send to PubMed Central."""

    def plain(part: str) -> str:
        part = re.sub(r"</(?:p|title|label|tr|caption|abstract)>", "\n", re.sub(r"\s+", " ", part))
        part = re.sub(r"</t[dh]>", " | ", part)
        return re.sub(r" *\n[ \n]*", "\n\n", unescape(re.sub(r"<[^>]*>", "", part))).strip()

    def first(tag: str, inside: str) -> str:
        match = re.search(rf"<{tag}\b[^>]*>(.*?)</{tag}>", inside, re.S)
        return match.group(1) if match else ""

    # Leave out LaTeX copies of formulas; they repeat the text.
    front = first("front", xml)
    parts = [re.sub(r"<(tex-math|ref-list)\b.*?</\1>", "", first(tag, xml), flags=re.S) for tag in ("abstract", "body", "floats-group")]
    names = re.findall(r"<surname>(.*?)</surname>\s*<given-names[^>]*>(.*?)</given-names>", first("contrib-group", front), re.S)
    return fetch.Source(
        url=url,
        title=" ".join(plain(first("article-title", front)).split()),
        author="; ".join(f"{given} {last}" for last, given in names[:3]) + (f" and {len(names) - 3} more" if len(names) > 3 else ""),
        site=plain(first("journal-title", front)) or "PubMed Central",
        date="-".join(n.zfill(2) for t in ("year", "month", "day") if (n := first(t, first("pub-date", front))).isdigit()),
        text="Abstract\n\n" + "\n\n".join(map(plain, parts)).removeprefix("Abstract").strip(),
        kind="paper",
    )


def read_pmc(paper: str, elsewhere: bool = True) -> "fetch.Source":
    url = f"https://pmc.ncbi.nlm.nih.gov/articles/{paper}/"
    try:
        source = parse_jats(fetch.download(EUROPE_PMC.format(paper))[0].decode("utf-8", "replace"), url)
        if source.words >= 300:
            return source
    except fetch.FetchError:
        pass  # not every article is in the open set
    try:
        source, tags = fetch.read_page(url)
        return describe(source, tags)
    except fetch.FetchError:
        copy = open_copy(doi) if elsewhere and (doi := pmc_doi(paper)) else None
        if not copy:
            raise
        copy.url = url
        return copy


def pmc_doi(paper: str) -> str:
    try:
        found = json.loads(fetch.download(PMC_SEARCH.format(paper))[0])["resultList"]["result"]
        return found[0].get("doi", "") if found else ""
    except (fetch.FetchError, ValueError, KeyError):
        return ""


def try_copy(link: str, best: "fetch.Source | None") -> "fetch.Source | None":
    pmc = PMC_PAGE.search(link)
    try:
        return longer(best, read_pmc(pmc.group(1), elsewhere=False) if pmc else fetch.read_page(link)[0])
    except fetch.FetchError:
        return best


def open_copy(doi: str, best: "fetch.Source | None" = None) -> "fetch.Source | None":
    """Try the free copies that OpenAlex knows about. Only the DOI is sent."""
    try:
        data = json.loads(fetch.download(OPENALEX + quote(doi, safe="/"))[0])
        places = [p for p in data.get("locations") or [] if p.get("is_oa")]
    except (fetch.FetchError, ValueError, AttributeError):
        return best
    links = [link for p in places for link in (p.get("pdf_url"), p.get("landing_page_url")) if link]
    for link in links[:5]:
        if paper := arxiv_id(link):
            try:
                return read_arxiv(paper)
            except fetch.FetchError:
                continue
        best = try_copy(link, best)
        if best and best.words >= ABSTRACT_ONLY:
            break
    if best:
        best.kind = "paper"
        best.title = best.title or data.get("title") or ""
        best.date = best.date or data.get("publication_date") or ""
    return best
