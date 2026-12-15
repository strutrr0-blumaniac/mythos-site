#!/usr/bin/env python3
"""Serve the public deployment artifact (Mission 002)."""
import argparse
import functools
import http.server
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / "public"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    if not PUBLIC.exists():
        raise SystemExit("public/ missing — run: python3 scripts/build_site.py")
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(PUBLIC))
    print(f"Serving {PUBLIC} at http://127.0.0.1:{args.port}/")
    print("Drafts and editorial/ are NOT in this tree.")
    http.server.HTTPServer(("127.0.0.1", args.port), handler).serve_forever()


if __name__ == "__main__":
    main()
