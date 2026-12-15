#!/usr/bin/env python3
"""Generate article pages, catalog, sitemap from content/articles.json."""
from __future__ import annotations

import json
import pathlib
from html import escape
from datetime import date

ROOT = pathlib.Path(__file__).resolve().parents[1]
DATA = json.loads((ROOT / "content" / "articles.json").read_text())
TODAY = date.today().isoformat()


def asset(path: str, depth: int) -> str:
    prefix = "../" * depth
    if path.startswith("../"):
        path = path[3:]
    if path.startswith("assets/") or path.startswith("content/"):
        return prefix + path
    return path


def chrome(depth: int, current: str = "") -> tuple[str, str]:
    p = "../" * depth
    def nav_link(href: str, label: str, key: str) -> str:
        cur = ' aria-current="page"' if current == key else ""
        return f'<a href="{p}{href}"{cur}>{label}</a>'

    header = f'''<a class="skip-link" href="#main">Skip to content</a>
<header class="site-header">
  <div class="wrap">
    <a class="brand" href="{p}index.html">
      <img src="{p}assets/images/brand/logo.webp" width="64" height="64" alt="">
      <div class="brand-mark">Mythos <span>Learn</span></div>
    </a>
    <button class="nav-toggle" type="button" aria-expanded="false" aria-controls="site-nav">Menu</button>
    <nav id="site-nav" class="primary-nav" aria-label="Primary">
      {nav_link("explore/index.html", "Traditions", "explore")}
      {nav_link("search.html", "Search", "search")}
      {nav_link("index.html#essays", "Essays", "essays")}
      {nav_link("support.html", "Support", "support")}
      <a class="nav-cta" href="{p}index.html#notify">Get the app</a>
    </nav>
  </div>
</header>'''

    footer = f'''<footer class="site-footer">
  <div class="wrap">
    <div class="footer-brand">Mythos Learn</div>
    <div class="footer-links">
      <a href="{p}explore/index.html">Traditions</a>
      <a href="{p}search.html">Search</a>
      <a href="{p}privacy.html">Privacy</a>
      <a href="{p}terms.html">Terms</a>
      <a href="{p}support.html">Support</a>
      <a href="{p}delete-account.html">Delete account</a>
      <a href="https://struthersstudio.com">Struthers Studios</a>
    </div>
    <p class="footer-note">A living archive of world mythology for curious readers. Essays cite primary sources; images carry license credits. © {date.today().year} Mythos · Struthers Studios LLC</p>
  </div>
</footer>
<script src="{p}js/site.js" defer></script>'''
    return header, footer


def head(title: str, description: str, depth: int, path: str, og_image: str | None = None) -> str:
    p = "../" * depth
    canon = f"https://mythoslearn.com/{path.lstrip('/')}"
    og = og_image or f"{p}assets/images/heroes/athena-khm.jpg"
    if og.startswith("../"):
        og_abs = "https://mythoslearn.com/" + og.split("assets/", 1)[-1]
        og_abs = "https://mythoslearn.com/assets/" + og.split("assets/", 1)[-1] if "assets/" in og else canon
    else:
        og_abs = "https://mythoslearn.com/" + og.lstrip("./")
    if "assets/" in (og_image or ""):
        rel = (og_image or "").split("assets/", 1)[1]
        og_abs = "https://mythoslearn.com/assets/" + rel.replace(".webp", ".jpg")
    return f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(title)}</title>
<meta name="description" content="{escape(description)}">
<link rel="canonical" href="{canon}">
<meta property="og:title" content="{escape(title)}">
<meta property="og:description" content="{escape(description)}">
<meta property="og:type" content="article">
<meta property="og:url" content="{canon}">
<meta property="og:image" content="{og_abs}">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="{p}assets/images/brand/favicon-64.png" type="image/png">
<link rel="stylesheet" href="{p}css/tokens.css">
<link rel="stylesheet" href="{p}css/base.css">
<link rel="stylesheet" href="{p}css/site.css">
</head>
<body>
'''


def render_body(blocks: list[dict]) -> str:
    out = []
    for b in blocks:
        t = b.get("type")
        text = escape(b.get("text", ""))
        if t == "p":
            out.append(f"<p>{text}</p>")
        elif t == "h2":
            out.append(f"<h2>{text}</h2>")
        elif t == "pull":
            out.append(f'<p class="pull">{text}</p>')
    return "\n".join(out)


def by_id(items: list[dict]) -> dict:
    return {i["id"]: i for i in items}


def write_article(item: dict, index: dict) -> None:
    depth = 1
    published = item["status"] == "published"
    folder = "articles" if published else "articles/drafts"
    out_dir = ROOT / folder
    out_dir.mkdir(parents=True, exist_ok=True)
    path = f"{folder}/{item['id']}.html"
    header, footer = chrome(depth, "essays")
    hero = item.get("hero") or {}
    src = hero.get("src", "")
    fallback = hero.get("fallback", src)
    draft_banner = (
        '<p class="draft-banner" role="status"><strong>Draft / preview.</strong> This essay is not editorially approved for teaching use.</p>'
        if not published
        else ""
    )
    related_html = []
    for rid in item.get("related", []):
        rel = index.get(rid)
        if not rel or rel["status"] != "published":
            continue
        related_html.append(
            f'<li><a href="{rel["id"]}.html">{escape(rel["title"])}</a>'
            f'<span>{escape(rel["tradition"])} · {escape(rel["dek"][:110])}…</span></li>'
            if len(rel["dek"]) > 110
            else f'<li><a href="{rel["id"]}.html">{escape(rel["title"])}</a>'
            f'<span>{escape(rel["tradition"])} · {escape(rel["dek"])}</span></li>'
        )
    # drafts live in subdirectory — adjust related links
    if not published:
        related_html = [
            r.replace('href="', 'href="../') for r in related_html
        ]

    sources = "".join(f"<li>{escape(s)}</li>" for s in item.get("sources", []))
    html = head(
        f"{item['title']} — Mythos Learn",
        item.get("summary") or item.get("dek"),
        depth if published else 2,
        path,
        hero.get("fallback") or hero.get("src"),
    )
    # Fix depth for drafts (deeper)
    if not published:
        header, footer = chrome(2, "essays")
        html = head(
            f"{item['title']} — Mythos Learn (draft)",
            item.get("summary") or item.get("dek"),
            2,
            path,
            hero.get("fallback") or hero.get("src"),
        )
        if src.startswith("../"):
            src = "../" + src
            fallback = "../" + fallback

    figure = ""
    if src:
        figure = f'''<figure class="article-figure wrap">
  <picture>
    <source type="image/webp" srcset="{escape(src)}">
    <img src="{escape(fallback)}" alt="{escape(hero.get('alt', ''))}" width="1400" height="900" loading="eager">
  </picture>
  <figcaption>{escape(hero.get('credit', ''))}</figcaption>
</figure>'''

    html += header
    html += f'''
<main id="main">
  <header class="article-hero wrap">
    <p class="meta">{escape(item['tradition'])} · {escape(item['kind'])} · {'Published' if published else 'Draft'}</p>
    <h1>{escape(item['title'])}</h1>
    <p class="dek">{escape(item['dek'])}</p>
    {draft_banner}
  </header>
  {figure}
  <article class="prose">
    {render_body(item.get('body', []))}
  </article>
  <section class="sources" aria-labelledby="sources-title">
    <h2 id="sources-title">Sources &amp; verification</h2>
    <ol>{sources}</ol>
  </section>
  <section class="related" aria-labelledby="related-title">
    <h2 id="related-title">Connected discoveries</h2>
    <ul class="related-list">
      {''.join(related_html) or '<li><span>More connections arriving as essays are approved.</span></li>'}
    </ul>
  </section>
</main>
'''
    html += footer + "\n</body>\n</html>\n"
    (out_dir / f"{item['id']}.html").write_text(html)
    print("wrote", path)


def write_catalog(items: list[dict]) -> None:
    catalog_items = []
    for item in items:
        published = item["status"] == "published"
        url = (
            f"articles/{item['id']}.html"
            if published
            else f"articles/drafts/{item['id']}.html"
        )
        catalog_items.append(
            {
                "id": item["id"],
                "title": item["title"],
                "tradition": item["tradition"],
                "kind": item["kind"],
                "summary": item.get("summary"),
                "tags": item.get("tags", []),
                "status": item["status"],
                "url": url,
            }
        )
    # traditions as searchable entries
    for trad, slug in [
        ("Greek", "greek"),
        ("Roman", "roman"),
        ("Norse", "norse"),
        ("Egyptian", "egyptian"),
        ("Celtic", "celtic"),
    ]:
        catalog_items.append(
            {
                "id": f"tradition-{slug}",
                "title": f"{trad} tradition",
                "tradition": trad,
                "kind": "tradition",
                "summary": f"Explore the {trad} archive pathway on Mythos Learn.",
                "tags": [trad, "tradition", "explore"],
                "status": "published",
                "url": f"explore/{slug}.html",
            }
        )
    payload = {"generated": TODAY, "items": catalog_items}
    (ROOT / "content" / "catalog.json").write_text(json.dumps(payload, indent=2))
    print("wrote content/catalog.json", len(catalog_items))


def write_sitemap(items: list[dict]) -> None:
    urls = [
        "",
        "explore/",
        "explore/greek.html",
        "explore/roman.html",
        "explore/norse.html",
        "explore/egyptian.html",
        "explore/celtic.html",
        "search.html",
        "privacy.html",
        "terms.html",
        "support.html",
        "delete-account.html",
    ]
    for item in items:
        if item["status"] == "published":
            urls.append(f"articles/{item['id']}.html")
    body = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
    ]
    for u in urls:
        loc = f"https://mythoslearn.com/{u}" if u else "https://mythoslearn.com/"
        body.append("  <url>")
        body.append(f"    <loc>{loc}</loc>")
        body.append(f"    <lastmod>{TODAY}</lastmod>")
        body.append("  </url>")
    body.append("</urlset>")
    (ROOT / "sitemap.xml").write_text("\n".join(body) + "\n")
    print("wrote sitemap.xml")


def main() -> None:
    items = DATA["items"]
    index = by_id(items)
    for item in items:
        write_article(item, index)
    write_catalog(items)
    write_sitemap(items)
    published = sum(1 for i in items if i["status"] == "published")
    drafts = sum(1 for i in items if i["status"] == "draft")
    print(f"build ok · published={published} drafts={drafts}")


if __name__ == "__main__":
    main()
