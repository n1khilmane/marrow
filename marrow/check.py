"""Check a digest against the article with plain code, not another model."""

import re
import unicodedata

SMALL = "zero one two three four five six seven eight nine ten eleven twelve".split()
NUMBER = re.compile(r"\d[\d,]*(?:\.\d+)?")


def flatten(text: str) -> str:
    """Reduce text to lowercase letters and digits, so punctuation and spacing can't hide a match."""
    text = unicodedata.normalize("NFKC", text).lower()
    return "".join(ch for ch in text if ch.isalnum())


def has_quote(quote: str, flat_source: str) -> bool:
    """True when every part of the quote is in the source, in order. '...' may skip text."""
    parts = [flatten(p) for p in re.split(r"\.{3,}|…|\[[^\]]*\]", quote)]
    parts = [p for p in parts if p]
    if sum(map(len, parts)) < 12:
        return False
    at = 0
    for part in parts:
        found = flat_source.find(part, at)
        if found < 0:
            return False
        at = found + len(part)
    return True


def numbers(text: str) -> set[str]:
    found = set()
    for raw in NUMBER.findall(text):
        value = raw.replace(",", "")
        found.add(value.rstrip("0").rstrip(".") if "." in value else value.lstrip("0") or "0")
    return found


def source_numbers(text: str) -> set[str]:
    words = set(re.findall(r"[a-z]+", text.lower()))
    return numbers(text) | {str(i) for i, word in enumerate(SMALL) if word in words}


def _claims(digest: dict) -> list[tuple[str, str]]:
    """Text the model wrote about the article, with a name for each piece."""
    picture = digest["picture"]
    claims = [("headline", digest["headline"]), ("gist", digest["gist"]), ("claim", digest["claim"])]
    claims += [(f"point {i}", f"{p['point']} {p['detail']}") for i, p in enumerate(digest["points"], 1)]
    claims.append(("picture title", picture["title"]))
    for item in picture["items"]:
        value = "" if item["value"] is None or picture["kind"] != "bars" else f"{abs(item['value']):.10g}"
        claims.append((f"picture item '{item['label']}'", f"{item['label']} {item['note']} {value}"))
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
    return problems


def stamp(digest: dict, text: str) -> dict:
    """Record what passed. Unverified quotes stay visible but marked, never shown as real."""
    flat = flatten(text)
    for point in digest["points"]:
        point["checked"] = has_quote(point["quote"], flat)
    picture = digest["picture"]
    if any(p.startswith("picture: ") for p in find_problems(digest, text)):
        picture["kind"] = "steps"
    digest["unknown_numbers"] = sorted({n for _, n in unknown_numbers(digest, text)})
    return digest
