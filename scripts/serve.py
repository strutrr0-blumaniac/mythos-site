#!/usr/bin/env python3
"""Serve a built artifact locally. Default: the editorial preview on port 8765.

  python3 scripts/serve.py              # preview/  (awaiting-approval content, noindex)
  python3 scripts/serve.py --release    # public/   (approved content only)
"""
import argparse
import functools
import http.server
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class Handler(http.server.SimpleHTTPRequestHandler):
    extensions_map = {
        **http.server.SimpleHTTPRequestHandler.extensions_map,
        ".webp": "image/webp", ".avif": "image/avif",
        ".woff2": "font/woff2", ".woff": "font/woff",
    }

    def list_directory(self, path):
        self.send_error(404)
        return None

    def send_error(self, code, message=None, explain=None):
        page = Path(self.directory) / "404.html"
        if code == 404 and page.exists():
            body = page.read_bytes()
            self.send_response(404)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(body)
            return
        super().send_error(code, message, explain)

    def log_message(self, *args):
        pass


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bind", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=int(os.getenv("PORT", "8765")))
    ap.add_argument("--release", action="store_true")
    ap.add_argument("--dir")
    args = ap.parse_args()
    target = Path(args.dir).resolve() if args.dir else ROOT / ("public" if args.release else "preview")
    if not target.exists():
        raise SystemExit(f"{target} missing. Run: python3 scripts/build_site.py{' --release' if args.release else ''}")
    print(f"Serving {target} at http://{args.bind}:{args.port}/")
    http.server.ThreadingHTTPServer((args.bind, args.port), functools.partial(Handler, directory=str(target))).serve_forever()


if __name__ == "__main__":
    main()
