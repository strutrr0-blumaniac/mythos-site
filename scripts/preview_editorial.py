#!/usr/bin/env python3
"""Local-only editorial preview including drafts.

Not a public deployment artifact. Do not point Porkbun here.
"""
from __future__ import annotations

import functools
import http.server
import json
import pathlib
import shutil
import tempfile
from html import escape

ROOT = pathlib.Path(__file__).resolve().parents[1]
ED = ROOT / "editorial"


def main(port: int = 8766):
    articles = json.loads((ED / "articles.json").read_text())
    drafts = [a for a in articles["items"] if a["status"] == "draft"]
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="mythos-editorial-"))
    (tmp / "index.html").write_text(
        "<!doctype html><meta charset=utf-8><title>Editorial preview</title>"
        "<body style='font-family:Georgia;max-width:40rem;margin:2rem auto'>"
        "<p><strong>Local editorial preview</strong> — drafts listed below. Not for production.</p><ul>"
        + "".join(
            f"<li><a href='{escape(a['id'])}.html'>{escape(a['title'])}</a> ({escape(a['tradition'])})</li>"
            for a in drafts
        )
        + "</ul></body>"
    )
    for a in drafts:
        body = "".join(f"<p>{escape(b.get('text',''))}</p>" for b in a.get("body", []) if b.get("type") == "p")
        (tmp / f"{a['id']}.html").write_text(
            f"<!doctype html><meta charset=utf-8><title>{escape(a['title'])} (draft)</title>"
            f"<body style='font-family:Georgia;max-width:40rem;margin:2rem auto'>"
            f"<p style='background:#efe2c8;padding:.75rem'>DRAFT — not approved</p>"
            f"<h1>{escape(a['title'])}</h1>{body}"
            f"<h2>Sources</h2><ul>{''.join(f'<li>{escape(s)}</li>' for s in a.get('sources',[]))}</ul>"
            f"<p><a href='index.html'>Back</a></p></body>"
        )
    print(f"Editorial preview at http://127.0.0.1:{port}/ (tmp {tmp})")
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(tmp))
    try:
        http.server.HTTPServer(("127.0.0.1", port), handler).serve_forever()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
