"""Check a digest against the article with plain code, not another model."""

import random
import re
import unicodedata

SMALL = "zero one two three four five six seven eight nine ten eleven twelve".split()
NUMBER = re.compile(r"\d[\d,]*(?:\.\d+)?")


def is_cjk(ch: str) -> bool:
    """Scripts written without spaces between words."""
    return "\u3040" <= ch <= "\u30ff" or "\u3400" <= ch <= "\u9fff" or "\uf900" <= ch <= "\ufaff"


def flatten(text: str) -> str:
    """Text as space-separated words, so spacing and punctuation don't matter but words and numbers do."""
    text = unicodedata.normalize("NFKC", text).lower()
    text = re.sub(r"(?<=[^\W\d_])[-\u2010\u2011\u00ad]\s*(?=[^\W\d_])", "", text)  # line-break and compound hyphens
    text = re.sub(r"(?<=\w)['\u2019](?=\w)", "", text)
    out = []
    for i, ch in enumerate(text):
        before, after = text[i - 1 : i], text[i + 1 : i + 2]
        if is_cjk(ch):
            out.append(f" {ch} ")
        elif ch.isalnum() or unicodedata.category(ch)[0] == "M":
            out.append(ch)
        elif ch in ".," and before.isdigit() and after.isdigit():
            out.append(ch)
        elif ch in "-\u2212" and after.isdigit() and not before.isalnum():
            out.append(" -")
        else:
            out.append(" ")
    return f" {' '.join(''.join(out).split())} "


def has_quote(quote: str, flat_source: str) -> bool:
    """True only for one unbroken passage. Skipped words could drop a 'not'."""
    flat = flatten(quote)
    return len(flat.replace(" ", "")) >= 12 and flat in flat_source


def _plain(value: str) -> str:
    return value.rstrip("0").rstrip(".") if "." in value else value.lstrip("0") or "0"


def _ascii_digits(text: str) -> str:
    return "".join(str(unicodedata.digit(ch)) if ch.isdecimal() else ch for ch in text)


def numbers(text: str) -> set[str]:
    return {_plain(raw.replace(",", "")) for raw in NUMBER.findall(_ascii_digits(text))}


def source_numbers(text: str) -> set[str]:
    """Numbers in the article, reading the 1,234.5, 1.234,5 and 1 234 styles."""
    words = set(re.findall(r"[a-z]+", text.lower()))
    european = {_plain(r.replace(".", "").replace(",", ".")) for r in re.findall(r"\d[\d.]*(?:,\d+)?", _ascii_digits(text))}
    spaced = {re.sub(r"\s", "", r) for r in re.findall(r"(?<![\d.,])\d{1,3}(?:[ \u00a0\u2009\u202f]\d{3})+(?!\d)", _ascii_digits(text))}
    return numbers(text) | european | spaced | {str(i) for i, word in enumerate(SMALL) if word in words}


def show_number(value: float) -> str:
    """1500000 -> 1,500,000 and never 1.5e+06."""
    text = f"{value:,.6f}"
    return text.rstrip("0").rstrip(".")


def _claims(digest: dict) -> list[tuple[str, str]]:
    """Text the model wrote about the article, with a name for each piece."""
    picture = digest["picture"]
    claims = [("headline", digest["headline"]), ("gist", digest["gist"]), ("claim", digest["claim"])]
    claims += [(f"point {i}", f"{p['point']} {p['detail']}") for i, p in enumerate(digest["points"], 1)]
    claims.append(("picture title", picture["title"]))
    for item in picture["items"]:
        value = "" if item["value"] is None or picture["kind"] != "bars" else show_number(abs(item["value"]))
        claims.append((f"picture item '{item['label']}'", f"{item['label']} {item['note']} {value}"))
    claims += [("stake", digest["stake"]), ("verdict", digest["verdict"]["why"])]
    claims += [("doubts", text) for text in digest["doubts"]] + [("use", text) for text in digest["use"]]
    claims += [("jargon", j["plain"]) for j in digest["jargon"]]
    claims += [("recall", f"{r['question']} {r['answer']}") for r in digest["recall"]]
    if paper := digest.get("paper"):
        guess = paper["guess"]
        claims += [(f"story {key}", panel["text"]) for key, panel in paper["story"].items()]
        claims += [("like", f"{paper['like']} {paper['unlike']}")]
        # Wrong options are meant to be wrong, so only the right one is checked
        claims.append(("guess", f"{guess['question']} {guess['options'][guess['answer']]} {guess['why']}"))
    return claims


def unknown_numbers(digest: dict, text: str) -> list[tuple[str, str]]:
    known = source_numbers(text)
    return [(where, n) for where, claim in _claims(digest) for n in sorted(numbers(claim) - known)]


def find_problems(digest: dict, text: str) -> list[str]:
    flat = flatten(text)
    problems = [
        f"point {i}: this quote is not in the article word for word: {p['quote']!r}"
        for i, p in enumerate(digest["points"], 1)
        if not has_quote(p["quote"], flat)
    ]
    problems += [f"{where}: the number {n} is not in the article" for where, n in unknown_numbers(digest, text)]
    picture = digest["picture"]
    if picture["kind"] == "bars" and any(i["value"] is None for i in picture["items"]):
        problems.append("picture: every bar needs a value")
    if picture["kind"] == "versus" and (
        len(picture["sides"]) != 2 or {i["side"] for i in picture["items"]} != {"a", "b"}
    ):
        problems.append("picture: versus needs two side names and items on both sides a and b")
    if (paper := digest.get("paper")) and len(set(paper["guess"]["options"])) != 3:
        problems.append("guess: the three options must be different")
    return problems


def valid_mark(mark: str, text: str) -> str:
    """Highlight only words that are really there, and never the whole sentence."""
    mark = mark.strip()
    return mark if mark and mark in text and len(mark) < 0.8 * len(text) else ""


def shuffle(guess: dict) -> None:
    """Claude tends to put the right answer last, which gives the game away."""
    right = guess["options"][guess["answer"]]
    random.Random(guess["question"]).shuffle(guess["options"])
    guess["answer"] = guess["options"].index(right)


def stamp(digest: dict, text: str) -> dict:
    """Record what passed. Unverified quotes stay visible but marked, never shown as real."""
    flat = flatten(text)
    for point in digest["points"]:
        point["checked"] = has_quote(point["quote"], flat)
        point["mark"] = valid_mark(point.get("mark", ""), point["point"])
    digest["gist_mark"] = valid_mark(digest.get("gist_mark", ""), digest["gist"])
    picture = digest["picture"]
    if any(p.startswith("picture: ") for p in find_problems(digest, text)):
        picture["kind"] = "steps"
    keys = [item for item in picture["items"] if item.get("key")]
    for item in keys[2:]:  # colour everything and nothing stands out
        item["key"] = False
    if paper := digest.get("paper"):
        shuffle(paper["guess"])
    digest["unknown_numbers"] = sorted({n for _, n in unknown_numbers(digest, text)})
    return digest
