"""Turn a link into clean text, and say so when part of it is missing."""

import http.client
import io
import ipaddress
import json
import re
import socket
import urllib.error
import urllib.request
from dataclasses import asdict, dataclass, field
from urllib.parse import quote, urlsplit, urlunsplit

from .check import is_cjk

MAX_BYTES = 25_000_000
MAX_CHARS = 600_000
WORDS_PER_MINUTE = 230
X_HOSTS = {"x.com", "twitter.com", "mobile.twitter.com", "mobile.x.com"}
X_STATUS = re.compile(r"/(?:[^/]+|i/web)/(?:status|article)/(\d+)")
# Public mirror that returns a post as JSON without an X API key.
X_API = "https://api.fxtwitter.com/2/thread/"
WALL = re.compile(
    r"subscribe to (?:continue|keep) reading|sign in to continue|create a free account to|"
    r"this (?:post|article) is for (?:paid|paying) subscribers|enable javascript",
    re.I,
)
# "Are you human" pages arrive as normal pages and must not be digested.
BLOCKED = re.compile(
    r"verifying your browser|checking your browser|just a moment\.\.\.|verify (?:that )?you are (?:a )?human|"
    r"are you a robot|complete the (?:captcha|security check|check below|verification)",
    re.I,
)


class FetchError(Exception):
    """The link could not be read. The message is safe to show the user."""


def count_words(text: str) -> int:
    """Chinese and Japanese have no spaces, so two characters count as a word there."""
    cjk = sum(map(is_cjk, text))
    return len("".join(" " if is_cjk(ch) else ch for ch in text).split()) + cjk // 2


@dataclass
class Source:
    url: str
    title: str = ""
    author: str = ""
    site: str = ""
    date: str = ""
    text: str = ""
    kind: str = "article"
    shared_by: str = ""
    shared_note: str = ""
    warnings: list[str] = field(default_factory=list)

    @property
    def words(self) -> int:
        return count_words(self.text)

    @property
    def minutes(self) -> int:
        return max(1, round(self.words / WORDS_PER_MINUTE))

    def meta(self) -> dict:
        data = asdict(self)
        data.pop("text")
        return data | {"words": self.words, "minutes": self.minutes}


def check_url(url: str) -> str:
    """Allow only public http(s) addresses, so a link can't reach the local network."""
    parts = urlsplit(url.strip())
    if parts.scheme not in ("http", "https") or not parts.hostname:
        raise FetchError("That isn't a web link. It should start with https://")
    try:
        found = socket.getaddrinfo(parts.hostname, parts.port or 443, type=socket.SOCK_STREAM)
    except (OSError, ValueError) as err:
        raise FetchError(f"Can't find the site {parts.hostname}.") from err
    if any(not ipaddress.ip_address(item[4][0].split("%")[0]).is_global for item in found):
        raise FetchError("That link points to a private network address.")
    # Links copied from a phone often hold raw spaces or non-English letters.
    path, query = (quote(p, safe="%/:=&?~+!$,;'@()*[]") for p in (parts.path, parts.query))
    host = parts.netloc if parts.netloc.isascii() else parts.netloc.encode("idna").decode()
    return urlunsplit((parts.scheme, host, path, query, ""))


class _SafeRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        check_url(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def download(url: str) -> tuple[bytes, str, str]:
    """Return (body, content type, final URL)."""
    request = urllib.request.Request(
        check_url(url),
        headers={
            "User-Agent": "Mozilla/5.0 (compatible; marrow/0.1)",
            "Accept": "text/html,application/pdf,application/json,text/plain;q=0.9,*/*;q=0.5",
        },
    )
    opener = urllib.request.build_opener(_SafeRedirect)
    try:
        with opener.open(request, timeout=40) as reply:
            body = reply.read(MAX_BYTES + 1)
            if len(body) > MAX_BYTES:
                raise FetchError("That file is over 25 MB.")
            return body, reply.headers.get("Content-Type", ""), reply.geturl()
    except urllib.error.HTTPError as err:
        hint = " The site blocks automated readers. Save the text and use --file." if err.code in (401, 402, 403, 429) else ""
        raise FetchError(f"The site answered with error {err.code}.{hint}") from err
    except (http.client.HTTPException, ValueError, OSError) as err:
        raise FetchError(f"Couldn't reach the site: {getattr(err, 'reason', err)}") from err


def read(url: str) -> Source:
    url = url.strip()
    parts = urlsplit(url)
    match = X_STATUS.match(parts.path)
    if (parts.hostname or "").removeprefix("www.") in X_HOSTS:
        if not match:
            raise FetchError("Share the link to one X post, not a profile or search page.")
        source = _read_x(url, match.group(1))
    else:
        source = _read_web(url)
    return finish(source)


def from_text(text: str, url: str = "", title: str = "") -> Source:
    """For paywalled pages: text the reader saved or pasted themselves."""
    return finish(Source(url=url, title=title, text=text, kind="text"))


def finish(source: Source) -> Source:
    from . import papers

    source.text = re.sub(r"\n{3,}", "\n\n", source.text).strip()
    if source.words < 8:
        raise FetchError("Found almost no text there. It may need a login. Save the text and use --file.")
    if source.kind in ("pdf", "text") and papers.looks_like_paper(source.text):
        source.kind = "paper"
    if source.kind == "paper":
        source.text = papers.drop_references(source.text).strip()
        if source.words < papers.ABSTRACT_ONLY:
            source.warnings.append("Only the abstract or a short part of this paper was found. For all of it, save the PDF and use --file.")
    if len(source.text) > MAX_CHARS:
        kept = MAX_CHARS * 100 // len(source.text)
        source.text = source.text[:MAX_CHARS]
        source.warnings.append(f"Very long: only the first {kept}% was read.")
    if source.kind == "article" and source.words < 600 and WALL.search(source.text):
        source.warnings.append("This looks like a preview. The rest may be behind a login or paywall.")
    return source


def _read_web(url: str) -> Source:
    from . import papers

    if paper := papers.arxiv_id(url):
        return papers.read_arxiv(paper)
    if match := papers.PMC_PAGE.search(url):
        return papers.read_pmc(match.group(1).upper())
    try:
        source, tags = read_page(url)
    except FetchError:
        # The publisher refused. A free copy may be somewhere else.
        copy = papers.open_copy(doi) if (doi := papers.doi_in(url)) else None
        if not copy:
            raise
        copy.url = url
        return copy
    if "title" not in tags or source.kind == "pdf":
        return source
    if source.words < papers.ABSTRACT_ONLY:
        return papers.fuller(source, tags)
    return papers.describe(source, tags)


def read_page(url: str) -> tuple[Source, dict[str, list[str]]]:
    """One page or PDF as it is, plus its citation tags."""
    from . import papers

    body, content_type, final = download(url)
    if "pdf" in content_type or body[:5] == b"%PDF-":
        return read_pdf(body, final), {}
    text = body.decode("utf-8", "replace")
    if "text/plain" in content_type:
        return Source(url=final, text=text, site=urlsplit(final).hostname or ""), {}
    source = parse_html(body, final)
    if source.words < 200 and BLOCKED.search(f"{source.title}\n{source.text}"):
        raise FetchError("The site wants to check that you're human. Save the PDF or text and use --file.")
    return source, papers.citation(text)


def parse_html(body: bytes | str, url: str) -> Source:
    import warnings

    with warnings.catch_warnings():
        warnings.simplefilter("ignore")  # urllib3 complains about an unused SOCKS extra
        import trafilatura

    text = trafilatura.extract(body, url=url, include_tables=True, include_comments=False) or ""
    meta = trafilatura.extract_metadata(body, default_url=url)
    host = (urlsplit(url).hostname or "").removeprefix("www.")
    return Source(
        url=url,
        title=(meta.title if meta else "") or "",
        author=(meta.author if meta else "") or "",
        site=(meta.sitename if meta else "") or host,
        date=(meta.date if meta else "") or "",
        text=text,
    )


def read_pdf(body: bytes, url: str) -> Source:
    import logging

    from pypdf import PdfReader
    from pypdf.errors import DependencyError, PyPdfError

    logging.getLogger("pypdf").setLevel(logging.ERROR)  # its font warnings mean nothing to the reader
    try:
        reader = PdfReader(io.BytesIO(body))
        pages = [page.extract_text() or "" for page in reader.pages]
        info = reader.metadata
    except (PyPdfError, DependencyError, ValueError, KeyError) as err:
        raise FetchError("Couldn't open that PDF. It may be damaged or locked.") from err
    source = Source(url=url, text="\n\n".join(pages), kind="pdf", site=urlsplit(url).hostname or "")
    source.title = str(info.title or "") if info else ""
    source.author = str(info.author or "") if info else ""
    empty = sum(len(page.strip()) < 40 for page in pages)
    if empty:
        source.warnings.append(f"{empty} of {len(pages)} PDF pages had no readable text.")
    return source


def _read_x(url: str, post_id: str) -> Source:
    body, _, _ = download(X_API + post_id)
    try:
        data = json.loads(body)
    except ValueError as err:
        raise FetchError("Couldn't read that X post.") from err
    source, link = parse_x(data, url)
    if link:
        # A post that only points at an article: read the article, keep who shared it.
        try:
            article = _read_web(link)
            if article.words > 150:
                article.shared_by, article.shared_note = source.author, source.text
                return article
        except FetchError as err:
            source.warnings.append(f"The post links to {link}, which couldn't be read. {err}")
        else:
            source.warnings.append(f"The post links to {link}, but almost no text was found there.")
    return source


def parse_x(data: dict, url: str) -> tuple[Source, str]:
    """Return the post, thread or X article, plus an outside link worth following."""
    status = data.get("status") or data.get("tweet")
    if not isinstance(status, dict):
        raise FetchError("That X post is private, deleted or unavailable.")
    who = status.get("author") or {}
    author = f"{who.get('name', '')} (@{who.get('screen_name', '')})"
    source = Source(url=url, author=author, site="X", kind="post", date=_x_date(status))

    quoted = status.get("quote") or {}
    article = status.get("article") or quoted.get("article")
    if article:
        if not status.get("article"):  # a short post pointing at someone else's X article
            source.shared_by, source.shared_note = author, status.get("text", "")
            writer = quoted.get("author") or {}
            source.author = f"{writer.get('name', '')} (@{writer.get('screen_name', '')})"
            source.date, source.url = _x_date(quoted), quoted.get("url") or url
        blocks = (article.get("content") or {}).get("blocks") or []
        source.title = article.get("title") or ""
        source.text = "\n\n".join(b.get("text", "") for b in blocks) or article.get("preview_text", "")
        source.kind = "article"
        if not blocks:
            source.warnings.append("Only the preview of this X article was available.")
        return source, ""

    posts = [p for p in data.get("thread") or [status] if isinstance(p, dict)] or [status]
    own = [p for p in posts if (p.get("author") or {}).get("id") == who.get("id")]
    texts = [p.get("text", "") for p in own]
    if quoted.get("text"):
        name = (quoted.get("author") or {}).get("screen_name", "")
        texts.append(f"[Quoted post by @{name}] {quoted['text']}")
    source.text = "\n\n".join(texts)
    source.title = texts[0][:80] if texts else ""
    if len(own) > 1:
        source.kind = "thread"
    return source, _outside_link(own) if source.words < 300 else ""


def _x_date(status: dict) -> str:
    from datetime import datetime, timezone

    stamp = status.get("created_timestamp")
    return datetime.fromtimestamp(stamp, timezone.utc).date().isoformat() if stamp else ""


def _outside_link(posts: list[dict]) -> str:
    for post in posts:
        for link in re.findall(r"https?://[^\s<>\"')\]]+", post.get("text", "")):
            host = (urlsplit(link).hostname or "").removeprefix("www.")
            if host not in X_HOSTS | {"t.co", "pic.x.com", "pic.twitter.com", "youtube.com", "youtu.be"}:
                return link.rstrip(".,;:!?")
    return ""
