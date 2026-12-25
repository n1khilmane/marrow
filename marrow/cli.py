"""Command line entry point."""

import argparse
import sys
from pathlib import Path

from . import fetch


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
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        args.run(args)
    except (fetch.FetchError, OSError) as err:
        print(f"marrow: {err}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
