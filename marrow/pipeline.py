"""Link in, saved digest out. Used by the command line and the local server."""

from collections.abc import Callable

from . import brain, fetch, library


def get_source(url: str, text: str | None = None, title: str = "") -> fetch.Source:
    if text is not None:
        return fetch.from_text(text, url=url, title=title)
    if not url:
        raise fetch.FetchError("Give a link, or use --file for saved text.")
    return fetch.read(url)


def run(
    url: str,
    text: str | None = None,
    title: str = "",
    again: bool = False,
    say: Callable[[str], None] = lambda note: None,
) -> dict:
    if url and text is None and not again and (known := library.find(url)):
        say("Already in your library. Use --again to redo it.")
        return known
    say("Reading the link...")
    source = get_source(url, text, title)
    for warning in source.warnings:
        say(f"! {warning}")
    say(f"{source.words:,} words, about {source.minutes} min to read. Writing the digest...")
    earlier = [d for d in library.load_all() if d["source"]["url"] != source.url][:40]
    digest = library.assemble(brain.write_digest(source, earlier), source.meta() | {"asked": url})
    library.save(digest)
    return digest
