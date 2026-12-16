#!/usr/bin/env python3
"""Build the Mission 003 PM contact sheet from captured screenshots.

Writes _audit/mission003/contact-sheet.html (links the PNG evidence in place) and,
with --share DIR, a self-contained copy using compressed JPEGs for hand-off.
Requires ImageMagick for the --share copy.
"""
import pathlib
import subprocess
import sys
from html import escape

ROOT = pathlib.Path(__file__).resolve().parents[1]
A = ROOT / "_audit" / "mission003"

PAIRS = [
    ("Homepage", [
        ("home-1440", "Desktop, first viewport (1440×900)"),
        ("home-390", "Mobile, first viewport (390×844)"),
        ("home-768", "Tablet (768×1024)"),
        ("home-1440-full", "Desktop, full page"),
        ("home-390-full", "Mobile, full page"),
    ]),
    ("Article", [
        ("article-1440", "Desktop, opening"),
        ("article-reading-1440", "Desktop, reading section"),
        ("article-390", "Mobile, opening"),
        ("article-reading-390", "Mobile, reading section"),
        ("article-sources-1440", "Sources"),
        ("article-connected-1440", "Connected discoveries"),
    ]),
    ("Discovery", [
        ("explore-1440", "Tradition hub"),
        ("tradition-1440", "Individual tradition"),
        ("object-1440", "Object of the Day"),
        ("challenge-before-1440", "Daily Challenge, before answering"),
        ("challenge-after-1440", "Daily Challenge, after answering"),
        ("search-initial-1440", "Search, initial state"),
        ("search-results-1440", "Search, results"),
        ("search-empty-1440", "Search, no results"),
        ("nav-open-390", "Mobile navigation, open"),
    ]),
]
AFTER_ONLY = [
    ("More of the Mission 003 build (no Mission 002 equivalent captured)", [
        ("essay-landscape-1440", "Essay with a landscape object"),
        ("essay-text-1440", "Text-led essay (no suitable image)"),
        ("essays-1440", "Essays index"),
        ("entity-1440", "Record page"),
        ("notfound-1440", "Not-found page"),
        ("home-1920", "Homepage at 1920"),
        ("home-320", "Homepage at 320"),
        ("home-landscape-844x390", "Homepage, phone landscape"),
        ("object-390", "Object of the Day, mobile (detail crop)"),
        ("challenge-after-wrong-390", "Challenge, wrong answer, mobile"),
        ("search-results-390", "Search results, mobile"),
        ("tradition-390", "Tradition, mobile"),
        ("state-focus-nav-1440", "Keyboard focus in the navigation"),
        ("state-challenge-hover-focus-1440", "Challenge: hover (B) and focus (C)"),
        ("state-hover-gallery-1440", "Gallery row hover"),
    ]),
]
CSS = """
body{margin:0;background:#f3eee6;color:#191613;font:16px/1.5 Georgia,serif}
main{max-width:1500px;margin:0 auto;padding:2rem 1.25rem 5rem}
h1{font-weight:400;font-size:2.25rem;margin:0 0 .5rem}h2{font-weight:400;font-size:1.5rem;border-top:1px solid #191613;padding-top:.75rem;margin:3.5rem 0 1rem}
p{max-width:46rem}.pair{display:grid;grid-template-columns:1fr 1fr;gap:1rem;margin:0 0 2.25rem}.pair.solo{grid-template-columns:1fr}
figure{margin:0;min-width:0}figcaption{font:500 .75rem/1.4 Helvetica,Arial,sans-serif;letter-spacing:.08em;text-transform:uppercase;margin-bottom:.4rem}
.shot{display:block;max-height:760px;overflow:auto;border:1px solid #cfc5b4;background:#fff}.shot img{display:block;width:100%;height:auto}
.narrow .shot{max-width:390px}h3{font:500 1rem Helvetica,Arial,sans-serif;margin:0 0 .5rem}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(320px,1fr));gap:1.25rem}
@media(max-width:800px){.pair{grid-template-columns:1fr}}
"""


def page(src):
    out = ['<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">',
           "<title>Mythos Learn: Mission 003 contact sheet</title><style>" + CSS + "</style></head><body><main>",
           "<h1>Mythos Learn: Mission 003 contact sheet</h1>",
           "<p>Real browser captures (headless Chromium via Playwright) of the Mission 002 build (before) and the Mission 003 editorial preview (after), at identical viewports. Tall captures scroll inside their frame. The dark bar at the top of every after capture is the preview notice; it is not part of the release build.</p>"]
    for title, items in PAIRS:
        out.append(f"<h2>{escape(title)}: before and after</h2>")
        for name, label in items:
            narrow = " narrow" if any(t in name for t in ("-390", "-320")) else ""
            out.append(f'<h3>{escape(label)}</h3><div class="pair{narrow}">')
            for side, folder in (("Before (Mission 002)", "baseline"), ("After (Mission 003)", "after")):
                out.append(f'<figure><figcaption>{side}</figcaption><a class="shot" href="{src(folder, name)}"><img loading="lazy" src="{src(folder, name)}" alt="{escape(label)}, {side}"></a></figure>')
            out.append("</div>")
    for title, items in AFTER_ONLY:
        out.append(f'<h2>{escape(title)}</h2><div class="grid">')
        for name, label in items:
            out.append(f'<figure><figcaption>{escape(label)}</figcaption><a class="shot" href="{src("after", name)}"><img loading="lazy" src="{src("after", name)}" alt="{escape(label)}"></a></figure>')
        out.append("</div>")
    out.append("<h2>Three art directions explored</h2><div class=\"grid\">")
    for n, label in (("a-living-museum", "A · The Living Museum"), ("b-mythological-journal", "B · The Mythological Journal (selected backbone)"), ("c-ancient-world", "C · The Ancient World Reimagined")):
        for w in ("1440", "390"):
            out.append(f'<figure><figcaption>{label}, {w}</figcaption><a class="shot" href="{src("directions", n + "-" + w)}"><img loading="lazy" src="{src("directions", n + "-" + w)}" alt="{label} at {w}"></a></figure>')
    out.append("</div></main></body></html>")
    return "\n".join(out)


def main():
    missing = [f"{folder}/{name}.png" for _, items in PAIRS for name, _ in items for folder in ("baseline", "after") if not (A / folder / f"{name}.png").exists()]
    missing += [f"after/{name}.png" for _, items in AFTER_ONLY for name, _ in items if not (A / "after" / f"{name}.png").exists()]
    if missing:
        sys.exit("missing screenshots: " + ", ".join(missing))
    (A / "contact-sheet.html").write_text(page(lambda folder, name: f"{folder}/{name}.png"))
    print("wrote", A / "contact-sheet.html")
    if "--share" in sys.argv:
        dest = pathlib.Path(sys.argv[sys.argv.index("--share") + 1])
        (dest / "img").mkdir(parents=True, exist_ok=True)

        def conv(folder, name):
            out = dest / "img" / f"{folder}-{name}.jpg"
            if not out.exists():
                subprocess.check_call(["magick", str(A / folder / f"{name}.png"), "-resize", "1100x>", "-background", "white", "-flatten", "-strip", "-interlace", "Plane", "-quality", "74", str(out)])
            return f"img/{folder}-{name}.jpg"
        (dest / "index.html").write_text(page(conv))
        total = sum(p.stat().st_size for p in (dest / "img").iterdir())
        print(f"wrote share copy: {dest} ({total/1e6:.1f} MB of images)")


if __name__ == "__main__":
    main()
