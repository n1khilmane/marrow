# marrow

Send a link. Keep what matters. **[See an example](https://nikhilmane.com/marrow/)**

Marrow reads a long article, PDF, X post or thread and gives you a digest you can trust:

- **Verdict:** skip it, the digest is enough, or read the original (and which sections)
- **Motive:** what the author wants you to believe, and what they gain
- **Points:** each marked shown, argued or just asserted, with the line it came from
- **One picture** of the main idea, and jargon in everyday words
- **Recall:** questions that come back after 1, 3, 7, 21 and 60 days
- **Connections** to things you've already read

Code checks each point's quote, and the digits in the digest, against the article. Anything it can't find is marked.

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
| `marrow build` | Write everything as a static site in `site/`. `--public` leaves your library out. |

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

Paywalled article: paste its text into the issue body.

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
- Sites that need JavaScript or a login need saved text.
- Digests summarise other people's work. Think about copyright before publishing a library.

## Development

```bash
.venv/bin/pip install -e ".[dev]" && .venv/bin/pytest
```
