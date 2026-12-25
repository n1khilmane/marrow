"""Command line entry point."""

import argparse
import sys
from pathlib import Path

from . import brain, fetch, library, render
from .schema import VERDICTS


def get_source(args) -> fetch.Source:
    if args.file:
        text = sys.stdin.read() if args.file == "-" else Path(args.file).expanduser().read_text()
        return fetch.from_text(text, url=args.url or "", title=args.title)
    if not args.url:
        raise fetch.FetchError("Give a link, or use --file for saved text.")
    return fetch.read(args.url)


def cmd_read(args) -> None:
    source = get_source(args)
    print(f"{source.title or source.url}\n{source.author} · {source.site} · {source.date} · {source.minutes} min\n")
    for warning in source.warnings:
        print(f"! {warning}")
    print(source.text)


def make_digest(args, say=lambda text: None) -> dict:
    """Read, write, check and save. Returns the saved digest."""
    if args.url and not args.file and not args.again and (known := library.find(args.url)):
        say("Already in your library. Use --again to redo it.")
        return known
    say("Reading the link...")
    source = get_source(args)
    for warning in source.warnings:
        say(f"! {warning}")
    say(f"{source.words:,} words, about {source.minutes} min to read. Writing the digest...")
    written = brain.write_digest(source, library.load_all()[:40])
    digest = library.assemble(written, source.meta() | {"asked": args.url or ""})
    library.save(digest)
    return digest


def cmd_digest(args) -> None:
    digest = make_digest(args, say=lambda text: print(text, file=sys.stderr))
    checked = sum(p["checked"] for p in digest["points"])
    print(f"\n{digest['headline']}\n{VERDICTS[digest['verdict']['call']]}: {digest['verdict']['why']}\n")
    print(f"{digest['gist']}\n")
    for point in digest["points"]:
        print(f"- {point['point']}{'' if point['checked'] else ' [quote not verified]'}")
    print(f"\n{checked} of {len(digest['points'])} quotes found word for word in the article.")


def cmd_build(args) -> None:
    out = Path(args.out).expanduser()
    digests = library.load_all()
    render.build(digests, out)
    print(f"Built {len(digests)} digests. Open {(out / 'index.html').resolve()}")


def add_source_args(parser) -> None:
    parser.add_argument("url", nargs="?", help="link to an article, PDF or X post")
    parser.add_argument("--file", help="read saved text instead (- for stdin), for paywalled pages")
    parser.add_argument("--title", default="", help="title to use with --file")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="marrow", description="Send a link, keep what matters.")
    commands = parser.add_subparsers(dest="command", required=True)
    cmd = commands.add_parser("read", help="show the clean text of a link")
    add_source_args(cmd)
    cmd.set_defaults(run=cmd_read)
    cmd = commands.add_parser("digest", help="write a digest of a link and save it")
    add_source_args(cmd)
    cmd.add_argument("--again", action="store_true", help="redo a link that is already saved")
    cmd.set_defaults(run=cmd_digest)
    cmd = commands.add_parser("build", help="write your library as a static site")
    cmd.add_argument("--out", default="site", help="folder to write to (default: site)")
    cmd.set_defaults(run=cmd_build)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        args.run(args)
    except BrokenPipeError:
        sys.stderr.close()
    except (fetch.FetchError, brain.BrainError, OSError) as err:
        print(f"marrow: {err}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
