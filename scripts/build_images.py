#!/usr/bin/env python3
"""Build responsive image variants from media/masters into assets/img (Mission 003).

Requires ImageMagick (`magick`). Masters are never copied into public/.
Writes content/images.json with intrinsic sizes so templates can emit correct
width/height (no layout shift) and srcset.
"""
import json
import pathlib
import subprocess

ROOT = pathlib.Path(__file__).resolve().parents[1]
MASTERS = ROOT / "media" / "masters"
OUT = ROOT / "assets" / "img"
WIDTHS = [400, 640, 800, 1100, 1400, 2000]


def size(path):
    out = subprocess.check_output(["magick", "identify", "-format", "%w %h", str(path)], text=True)
    w, h = out.split()
    return int(w), int(h)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    manifest = {}
    for master in sorted(MASTERS.glob("*.jpg")):
        name = master.stem
        mw, mh = size(master)
        widths = [w for w in WIDTHS if w <= mw] or [mw]
        if mw not in widths and mw < WIDTHS[-1] and mw - widths[-1] > 120:
            widths.append(mw)
        for w in widths:
            dest = OUT / f"{name}-{w}.webp"
            if not dest.exists() or dest.stat().st_mtime < master.stat().st_mtime:
                subprocess.check_call(["magick", str(master), "-resize", f"{w}x", "-strip", "-quality", "72", "-define", "webp:method=6", str(dest)])
        fb_w = min(mw, 1400)
        fb = OUT / f"{name}-{fb_w}.jpg"
        if not fb.exists() or fb.stat().st_mtime < master.stat().st_mtime:
            subprocess.check_call(["magick", str(master), "-resize", f"{fb_w}x", "-strip", "-interlace", "Plane", "-quality", "80", str(fb)])
        manifest[name] = {"width": mw, "height": mh, "widths": widths, "fallback": f"{name}-{fb_w}.jpg"}
    (ROOT / "content" / "images.json").write_text(json.dumps(manifest, indent=2) + "\n")
    total = sum(p.stat().st_size for p in OUT.iterdir())
    print(f"images ok · {len(manifest)} masters · {total/1024:.0f} KB in assets/img")


if __name__ == "__main__":
    main()
