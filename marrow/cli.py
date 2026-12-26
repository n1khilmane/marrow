"""Command line entry point."""

import argparse
import os
import sys
from pathlib import Path

from . import brain, fetch, library, phone, pipeline, render, server
from .schema import VERDICTS


def saved_text(args) -> str | None:
    if not args.file:
        return None
    if args.file == "-":
        return sys.stdin.read()
    body = Path(args.file).expanduser().read_bytes()
    return fetch.read_pdf(body, "").text if body[:5] == b"%PDF-" else body.decode("utf-8", "replace")


def cmd_read(args) -> None:
    source = pipeline.get_source(args.url or "", saved_text(args), args.title)
    print(f"{source.title or source.url}\n{source.author} · {source.site} · {source.date} · {source.minutes} min\n")
    for warning in source.warnings:
        print(f"! {warning}")
    print(source.text)


def cmd_digest(args) -> None:
    digest = pipeline.run(
        args.url or "",
        text=saved_text(args),
        title=args.title,
        again=args.again,
        say=lambda text: print(text, file=sys.stderr),
    )
    checked = sum(p["checked"] for p in digest["points"])
    print(f"\n{digest['headline']}\n{VERDICTS[digest['verdict']['call']]}: {digest['verdict']['why']}\n")
    print(f"{digest['gist']}\n")
    for point in digest["points"]:
        print(f"- {point['point']}{'' if point['checked'] else ' [quote not verified]'}")
    print(f"\n{checked} of {len(digest['points'])} quotes found word for word in the original.")


def cmd_build(args) -> None:
    out = Path(args.out).expanduser()
    if args.public:
        render.build_public(out)
        print(f"Built the public site: front page and the paper library. Open {(out / 'index.html').resolve()}")
        return
    digests = library.load_all()
    render.build(digests, out)
    print(f"Built {len(digests)} digests. Open {(out / 'index.html').resolve()}")


def cmd_sync(args) -> None:
    print(f"{phone.sync()} new from your phone.")


def cmd_issue(args) -> None:
    if not phone.answer_issue(args.number, os.environ.get("ISSUE_TITLE", ""), os.environ.get("ISSUE_BODY", "")):
        raise SystemExit(1)


def cmd_serve(args) -> None:
    try:
        cmd_sync(args)
    except phone.PhoneError as err:
        print(f"Skipped phone sync: {err}")
    server.serve(args.port)


def add_source_args(parser) -> None:
    parser.add_argument("url", nargs="?", help="link to an article, research paper, PDF or X post")
    parser.add_argument("--file", help="read a saved PDF or text file instead (- for stdin), for paywalled pages")
    parser.add_argument("--title", default="", help="title to use with --file")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="marrow", description="Research papers and articles, explained simply. Send a link, keep what matters.")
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
    cmd.add_argument("--public", action="store_true", help="only the front page and the public papers, not your library")
    cmd.set_defaults(run=cmd_build)
    cmd = commands.add_parser("serve", help="open marrow in your browser and paste links there")
    cmd.add_argument("--port", type=int, default=4747)
    cmd.set_defaults(run=cmd_serve)
    cmd = commands.add_parser("sync", help="bring in digests made from your phone")
    cmd.set_defaults(run=cmd_sync)
    cmd = commands.add_parser("issue", help="used by the GitHub workflow")
    cmd.add_argument("number", type=int)
    cmd.set_defaults(run=cmd_issue)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        args.run(args)
    except BrokenPipeError:
        sys.stderr.close()
    except (fetch.FetchError, brain.BrainError, phone.PhoneError, OSError) as err:
        print(f"marrow: {err}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
