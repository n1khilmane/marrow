"""Marker drawings: small doodles for picture items, and the front page scene."""

import random

# Each doodle is a few pen strokes in a 48 x 48 square.
DOODLES = {
    "person": ["M24 6c5 0 8 4 7 8s-4 7-8 6-7-4-6-8 3-6 7-6", "M24 21c1 6 0 9 0 14", "M11 29c5-4 9-5 13-4s8-1 13-4", "M24 35c-3 3-6 6-8 10M24 35c3 3 5 6 9 9"],
    "people": ["M15 10c4 0 6 3 5 7s-4 5-6 5-6-3-5-7 3-5 6-5", "M34 8c4 0 6 3 5 7s-3 5-6 5-6-3-5-7 3-5 6-5", "M5 42c0-9 4-15 10-15s9 6 9 15", "M25 41c0-9 4-16 9-16s9 6 10 16"],
    "robot": ["M10 17c9-1 19-1 28 0 1 8 1 15 0 22-9 1-19 1-28 0-1-8-1-15 0-22", "M24 17c0-4 0-6 1-9", "M22 6c2-2 5-1 5 1s-4 3-5-1", "M17 25c2-1 3 1 2 2s-3 0-2-2M30 25c2-1 3 1 2 2s-3 0-2-2", "M17 33c5 2 9 2 14 0"],
    "brain": ["M23 9c-5-4-12-1-12 5-6 2-7 10-3 13-1 7 5 12 10 10 2 3 5 3 6 1", "M24 9c5-5 12-1 12 4 6 2 8 10 4 14 1 7-5 12-10 10-2 3-5 3-6 1", "M24 9c1 10-1 19 0 29", "M15 18c3-1 5 1 5 4M33 18c-3 0-5 2-4 5M15 30c2 1 4 0 5-2M34 30c-3 1-5 0-5-2"],
    "idea": ["M17 32c0-5-6-8-6-16 0-7 6-11 13-11s13 5 12 12-6 10-6 15", "M17 33c4 1 9 1 13 0M18 38c4 1 8 1 11 0M21 42c2 1 4 1 5 0", "M20 19c2 3 3 7 3 12M28 19c-2 3-3 7-3 12"],
    "document": ["M11 5c7 0 13 0 19 1l8 8c1 10 0 20 0 29-9 1-18 1-27 0-1-13-1-25 0-38", "M29 6c0 3 0 6 1 8 2 1 5 1 8 1", "M17 21c5-1 10 0 15 0M17 28c5 0 9-1 14 0M17 35c3 0 7 0 10-1"],
    "chart": ["M7 6c0 12-1 24 0 36 12 1 24 0 35 0", "M13 34c4-7 7-9 11-8 5 1 9-9 15-15", "M31 11c3-1 6-1 9-1 0 3 0 6-1 9"],
    "money": ["M24 5c11 0 19 8 19 19s-8 19-19 19S5 35 5 24 13 5 24 5", "M31 17c-3-4-13-4-13 1 0 6 13 4 13 11 0 5-10 6-14 1", "M24 10c0 9 1 18 0 28"],
    "clock": ["M24 5c11 0 19 9 19 19s-9 19-19 19S5 34 5 24 13 6 24 5", "M24 13c0 4 0 8 0 12 3 2 6 4 9 5"],
    "warning": ["M24 6c6 11 13 23 19 35-13 1-25 1-38 0C11 29 18 18 24 6", "M24 19c0 4 0 7 0 11", "M24 35c1 0 1 1 0 1"],
    "lock": ["M10 22c9-1 19-1 28 0 1 7 1 14 0 21-9 1-19 1-28 0-1-7-1-14 0-21", "M15 21c-1-10 3-16 9-16s10 6 9 16", "M24 30c2 0 2 3 0 4 0 2 0 3 0 4"],
    "globe": ["M24 5c11 0 19 9 19 19s-9 19-19 19S5 34 5 24 13 6 24 5", "M6 24c12 1 24 0 36 0", "M24 5c-10 11-10 27 0 38M24 5c10 11 10 27 0 38"],
    "chat": ["M6 9c12-2 24-2 36 0 1 8 1 15 0 22-7 1-13 1-19 1-4 4-7 7-11 10 0-4 0-7 1-10-3 0-5 0-7-1-1-8-1-15 0-22", "M14 17c7-1 13 0 20 0M14 24c5 0 9-1 13 0"],
    "gear": ["M24 15c6 0 9 5 9 9s-4 9-9 9-9-4-9-9 4-9 9-9", "M24 14V6M24 42v-8M14 24H6M42 24h-8M17 17l-6-6M31 31l6 6M31 17l6-6M17 31l-6 6"],
    "heart": ["M24 41C12 32 5 25 6 16c1-9 13-11 18-1C29 5 41 8 42 16c1 9-7 16-18 25"],
    "search": ["M20 6c9 0 15 6 14 14s-6 14-14 14S6 28 6 20 12 6 20 6", "M31 30c4 4 8 8 11 12"],
    "computer": ["M6 9c12-1 24-1 36 0 1 8 1 15 0 23-12 1-24 1-36 0-1-8-1-15 0-23", "M20 33c0 3-1 5-2 8M28 33c0 3 1 5 2 8M13 42c7-1 14-1 22 0"],
    "music": ["M17 37c0 4-4 6-7 5s-4-5 0-7 7-1 7 2c0-9 0-18 1-27 7 0 13-2 20-3 0 9 1 17 0 26 0 4-4 6-7 5s-4-5 0-7 7-1 7 2"],
    "flag": ["M12 5c0 13 0 26 0 39", "M12 7c9-3 16 5 26 1-1 6-1 11 0 17-10 3-17-4-26-1"],
    "rocket": ["M24 4c8 7 9 18 6 28-4 1-8 1-12 0-3-10-2-21 6-28", "M24 15c3 0 4 5 0 6s-4-6 0-6", "M17 23c-5 3-7 7-7 13 3-1 5-3 8-4M31 23c5 3 7 7 7 13-3-1-5-3-8-4", "M21 36c0 3 1 5 3 8 2-3 3-5 3-8"],
    "yes": ["M8 26c5 4 7 8 10 13C24 26 31 16 41 8"],
    "no": ["M10 9c9 10 18 20 28 30", "M38 8C29 18 19 29 10 40"],
}  # fmt: skip


def svg(strokes: list[str], box: str, kind: str, label: str = "") -> str:
    paths = "".join(f'<path pathLength="1" d="{d}"/>' for d in strokes)
    about = f'role="img" aria-label="{label}"' if label else 'aria-hidden="true"'
    return f'<svg class="ink {kind}" viewBox="{box}" {about}>{paths}</svg>'


def doodle(name: str) -> str:
    return svg(DOODLES[name], "0 0 48 48", "doodle") if name in DOODLES else ""


def arrow() -> str:
    return svg(["M12 3c3 9-3 17 0 32", "M4 26c3 4 5 7 8 11 3-4 5-7 9-10"], "0 0 24 40", "arrow")


def _line(rng: random.Random, x: float, y: float, width: float) -> str:
    """One scribbled line of writing."""
    path, step = f"M{x:.0f} {y:.0f}", 13
    for _ in range(int(width / step)):
        path += f"q{step / 2:.1f} {rng.uniform(-4, 4):.1f} {step} {rng.uniform(-1.2, 1.2):.1f}"
    return path


def scene(long: int, short: int, kept: int) -> str:
    """A stick person turning a long scribbled page into a short note."""
    rng = random.Random(7)
    strokes = ["M22 44c62-3 124-2 188 0 2 122 3 242 0 364-62 3-126 2-187 0-3-120-3-243-1-364"]
    rows = 22
    marked = {2 + i * (rows - 3) // max(kept - 1, 1) for i in range(kept)}
    strokes += [_line(rng, 40, 66 + r * 15.4, 118 if r % 6 == 5 else 148) for r in range(rows)]
    for r in sorted(marked):
        y = 66 + r * 15.4
        strokes.append(f"M34 {y:.0f}c2-12 150-13 164-3 9 12-40 14-92 13-46 0-78-3-71-13")
    strokes += ["M222 214c22-26 48-30 72-12", "M279 192c6 3 11 7 17 11-7 3-13 5-19 9"]
    strokes += ["M306 134c42-3 84-2 128 0 2 46 2 92 0 138-43 3-86 2-128 0-2-46-3-92 0-138"]
    for n in range(3):
        y = 168 + n * 36
        strokes += [f"M320 {y}c4 3 6 6 8 9 4-9 8-14 14-19", _line(rng, 352, y, 66)]
    strokes += [
        "M388 306c11 0 18 8 17 18s-9 17-18 16-17-8-16-18 7-16 17-16", "M381 319c1 1 1 2 0 3M394 318c1 1 1 2 0 3", "M380 329c5 5 11 5 16-1",
        "M387 341c1 16 0 28 0 42", "M387 358c-14-8-26-22-34-40", "M387 358c12 3 20 10 28 20", "M387 383c-6 9-10 17-16 25M387 383c7 8 12 16 19 24",
    ]  # fmt: skip
    drawing = svg(strokes, "0 0 450 420", "scene", f"A long page of writing with {kept} lines circled becomes a short note")
    words = f'<text x="116" y="32">{long} min</text><text x="370" y="122">{short} min</text>'
    return drawing.replace("</svg>", words + "</svg>")
