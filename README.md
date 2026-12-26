<div align="center">

# marrow

**Research papers and articles, explained like a friend at a whiteboard.**

Send a link. Keep what matters.

<a href="https://nikhilmane.com/marrow/"><img src="docs/hero.gif" width="800" alt="A stick person turns a 20 minute page of scribbles into a 3 minute note"></a>

[Read ten papers as comics](https://nikhilmane.com/marrow/library.html) · [Set it up](#laptop) · [How it works](#how-it-fits-together)

</div>

You save research papers and long articles. You don't read them. Marrow does, then gives you the point in minutes: a comic strip, one clear picture, plain words, and every quote checked. It also tells you honestly whether the original is worth your time.

## Watch one get explained

<div align="center"><img src="docs/digest.gif" width="720" alt="A research paper as a digest: a guessing question, a five-panel comic that draws itself, and a click that shows the exact line behind a point"></div>

That's "Attention Is All You Need", the paper behind today's AI chatbots. 20 minutes of dense reading, in about 3.

## Research papers, but fun

Papers get extra treatment, because they're the hardest to finish:

- **Guess before you read.** One surprising result, three options. Guessing first helps it stick.
- **The paper in five panels.** The puzzle, the idea, the test, what happened, and the catch.
- **Think of it this way.** An everyday comparison, and where it stops being true.
- **What to open.** The one to three figures or sections worth seeing in the original.

No formulas and no background needed. Works for any field, not only AI.

**[Start with one of these](https://nikhilmane.com/marrow/library.html):** five AI papers everyone quotes, and five on what your watch knows about your heart and sleep. Free, no sign-up.

## Read the colors

| Marker | Means |
|---|---|
| 🟡 Yellow | The words to read if you read nothing else |
| 🟢 Green | Shown with evidence, or the digest is enough |
| 🟠 Orange | Argued but not shown. Think twice. |
| 🔴 Red | Just asserted, or a quote that couldn't be verified |
| 🟣 Lilac | The part of the picture that matters most |

## Why trust it?

AI summaries can make up quotes, so marrow doesn't take the AI's word for it:

1. Claude writes the digest and must back every point with a line from the original.
2. Ordinary code looks for that line, **word for word**. It checks the digits too.
3. Mistakes go back to Claude once. Whatever still fails gets a red warning.

Click **See the line it came from** under any point to check it yourself.

## What's in a digest

- **A verdict:** skip it, the digest is enough, or read the original (and which sections)
- **The motive:** what the author wants you to believe, and what they gain
- **One picture** that draws itself, and jargon in everyday words
- **10 seconds, 1 minute, or all of it:** you choose how deep to go
- **Recall:** questions that come back after 1, 3, 7, 21 and 60 days
- **Connections** to things you've already read

It reads articles, research papers, PDFs, X posts and threads. Share a paper's abstract page (arXiv, Hugging Face, bioRxiv, PubMed Central, a DOI) and it finds the full text when a free copy exists.

<div align="center"><img src="docs/phone.png" width="760" alt="Three phone screens: the verdict, the guessing question, and the comic strip"></div>

## Laptop

Needs Python 3.11+ and [Claude Code](https://claude.com/claude-code), logged in. No API key.

```bash
git clone https://github.com/n1khilmane/marrow && cd marrow
python3.12 -m venv .venv && .venv/bin/pip install -e .
.venv/bin/marrow serve            # paste links at http://localhost:4747
```

| Command | Does |
|---|---|
| `marrow digest <link>` | Digest in the terminal. `--again` redoes it. |
| `marrow digest <link> --file page.txt` | Use saved text, for paywalled pages (`-` reads stdin) |
| `marrow read <link>` | Show the clean text only |
| `marrow sync` | Bring in digests made on your phone |
| `marrow build` | Write everything as a static site in `site/`. `--public` builds the public paper library instead of yours. |

`MARROW_MODEL` picks the model (default `opus`). `MARROW_HOME` moves the library (default `~/.marrow`).

## Phone

Share a link, get the digest as a GitHub comment a few minutes later. Digests are posted as comments, so this runs only in a **private copy** of the repo; on this public one the workflow does nothing.

1. Once, on your laptop:
   ```bash
   gh repo create marrow-inbox --private
   git push https://github.com/YOU/marrow-inbox main
   claude setup-token
   gh secret set CLAUDE_CODE_OAUTH_TOKEN --repo YOU/marrow-inbox
   ```
   Then set `MARROW_REPO=YOU/marrow-inbox` in your shell so `marrow sync` looks there.
2. On iPhone, in Shortcuts, make a shortcut that shows in the share sheet and accepts URLs:
   - **URL Encode** the Shortcut Input
   - **Open URL** `https://github.com/YOU/marrow-inbox/issues/new?title=` followed by the encoded text
3. In X: Share, pick the shortcut, tap **Create**. GitHub notifies you when the digest is ready.

Paywalled article or paper: paste its text into the issue body.

## How it fits together

```mermaid
flowchart LR
  L[Link] --> F[fetch: clean text, warnings]
  F --> B[brain: Claude writes, no tools]
  B --> C[check: quotes and numbers]
  C -- mistakes, once --> B
  C --> S[(library: ~/.marrow)]
  S --> W[pages, recall]
  C --> P[GitHub comment]
  P -- marrow sync --> S
```

## Limits

- The interpretation is still AI judgement. Only quotes and digits are checked.
- X posts are read through the public FxTwitter mirror. If it goes down, use `--file`.
- Recall progress stays in one browser.
- Sites that need JavaScript or a login need saved text or a saved PDF (`--file paper.pdf`). OpenReview is one of them.
- Digests summarise other people's work. Think about copyright before publishing a library.

## Development

```bash
.venv/bin/pip install -e ".[dev]" && .venv/bin/pytest
```

To add a paper to the public library, write its digest into the shelf, read it against the original, then draw its share pictures (needs Chrome):

```bash
MARROW_HOME=marrow/shelf .venv/bin/marrow digest <link>
.venv/bin/python tools/pictures.py
```

Tests refuse a shelf paper with an unverified quote, an unknown number, or a missing picture.
