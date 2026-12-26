"""Draw the share pictures for papers on the public shelf. Needs Chrome.

Run it from the repo after adding a paper: python tools/pictures.py
Set CHROME if Chrome is somewhere unusual. Pass --all to redraw every picture.
"""

import os
import subprocess
import sys
import tempfile
from pathlib import Path

from marrow import render, shelf
from marrow.render import e
from marrow.schema import PANELS
from marrow.sketch import doodle

CHROME = os.environ.get("CHROME", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
SIZES = {"card": (1200, 630), "comic": (1080, 1350)}
STYLE = """body{overflow:hidden;display:flex;flex-direction:column}h1{text-wrap:balance}.foot{display:flex;justify-content:space-between;align-items:baseline;gap:40px;margin-top:auto}.foot span{color:var(--soft)}.foot b{flex:none;font-weight:400;white-space:nowrap}
.card{height:630px;padding:52px 64px 44px}.card h1{font-size:68px;max-width:1040px}.card .row{display:flex;gap:44px;margin-top:38px}.card .doodle{width:150px;height:150px}.card .doodle:nth-child(2){background:var(--lilac);border-radius:var(--wobble)}.card .foot{font-size:27px}.card .foot b{font-size:38px}
.comic{height:1350px;padding:44px 48px 36px}.comic h1{font-size:50px;margin-bottom:28px}.comic ol{list-style:none;padding:0;margin:0;display:grid;grid-template-columns:1fr 1fr;gap:24px;flex:1}.comic li{margin:0;padding:16px 24px}.comic li:last-child{grid-column:1/-1;display:flex;gap:26px;align-items:center}
.comic .doodle{width:88px;height:88px}.comic h2{font-size:34px;margin:4px 0 6px}.comic h2::after{display:none}.comic p{font-size:29px;line-height:1.32;margin:0;max-width:none}.comic .foot{font-size:22px;margin-top:26px}.comic .foot b{font-size:30px}.catch h2{color:var(--orange)}"""


def html(digest: dict, kind: str) -> str:
    story, source = digest["paper"]["story"], digest["source"]
    if kind == "card":
        inside = '<div class="row">' + "".join(doodle(story[key]["doodle"]) for key, _, _ in PANELS) + "</div>"
    else:
        inside = "<ol>" + "".join(
            f'<li class="box {key}{" key" if key == "idea" else ""}">{doodle(story[key]["doodle"])}<div><h2>{title}</h2><p>{e(story[key]["text"])}</p></div></li>'
            for key, title, _ in PANELS
        ) + "</ol>"  # fmt: skip
    where = "marrow" if kind == "card" else "nikhilmane.com/marrow"
    return f"""<!DOCTYPE html><meta charset="utf-8"><link rel="stylesheet" href="style.css"><style>{STYLE}</style>
<body class="{kind}"><h1>{e(digest["headline"])}</h1>{inside}<div class="foot"><span>{e(source["title"])}, {e(source["date"][:4])}</span><b>{where}</b></div><script src="app.js"></script></body>"""


def draw(digest: dict, kind: str, folder: Path) -> None:
    width, height = SIZES[kind]
    (folder / "picture.html").write_text(html(digest, kind))
    target = shelf.SHELF / "pictures" / f"{digest['id']}-{kind}.png"
    subprocess.run(
        [CHROME, "--headless=new", "--hide-scrollbars", "--force-prefers-reduced-motion", "--allow-file-access-from-files",
         f"--user-data-dir={folder / 'chrome'}", f"--window-size={width},{height}", "--virtual-time-budget=4000",
         f"--screenshot={target}", (folder / "picture.html").as_uri()],
        check=True, capture_output=True, timeout=90,
    )  # fmt: skip
    print(target.name)


def main() -> None:
    digests = shelf.papers()
    wanted = {f"{d['id']}-{kind}.png" for d in digests for kind in SIZES}
    (shelf.SHELF / "pictures").mkdir(exist_ok=True)
    for old in (shelf.SHELF / "pictures").glob("*.png"):
        if old.name not in wanted:
            old.unlink()
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as name:
        folder = Path(name)
        render.copy_assets(folder)
        for digest in digests:
            for kind in SIZES:
                if "--all" in sys.argv or not shelf.picture_of(digest, kind):
                    draw(digest, kind, folder)


if __name__ == "__main__":
    main()
