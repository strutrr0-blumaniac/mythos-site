#!/usr/bin/env python3
"""Mythos Learn site builder (Mission 003).

Two targets, one pipeline:

  python3 scripts/build_site.py            -> preview/  (editorial preview)
  python3 scripts/build_site.py --release  -> public/   (production artifact)

The preview contains every essay whose status is "published", including essays
still awaiting PM sign-off. It is marked noindex, its robots.txt disallows all
crawling, and every page carries a visible preview notice.

The release artifact contains only essays whose approval status is
"pm_approved". A status of "published" is NOT treated as approval. If the
homepage's daily features depend on unapproved essays the release build stops
and writes nothing.

Drafts and editorial source files never enter either tree.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import re
import shutil
import sys
from datetime import date
from html import escape as esc

ROOT = pathlib.Path(__file__).resolve().parents[1]
ED = ROOT / "editorial"
TEMPLATES = ROOT / "templates"
SITE = "https://mythoslearn.com/"
TODAY = date.today().isoformat()
YEAR = date.today().year
APPROVED = "pm_approved"

TRADITIONS = [
    {
        "slug": "greek", "name": "Greek", "image": "athena-amphora-detail",
        "blurb": "Hymns, civic myth and the gods of the city.",
        "note": "Greek material here begins with literary and civic traditions. Local cults varied; we cite specific texts.",
    },
    {
        "slug": "roman", "name": "Roman", "image": "janus-vatican",
        "blurb": "Thresholds, the public hearth and the offices of ritual.",
        "note": "Roman essays emphasise ritual institutions and literary framing while flagging legendary early history as tradition.",
    },
    {
        "slug": "norse", "name": "Norse", "image": "rok-stone",
        "blurb": "The Eddas, the world-tree and the doom of the gods.",
        "note": "Sources are medieval Icelandic: invaluable and mediated. We distinguish poetry, Snorri, and modern reception.",
    },
    {
        "slug": "egyptian", "name": "Egyptian", "image": "nefertari",
        "blurb": "Maat, the tomb and the judgment of the heart.",
        "note": "Egyptian religion spans millennia. Essays stay tethered to named objects and text traditions.",
    },
    {
        "slug": "celtic", "name": "Celtic", "image": "gundestrup-cernunnos",
        "blurb": "Worked metal, the Otherworld and the limits of naming.",
        "note": "“Celtic” names a family of cultures. Object essays and Irish literary essays stay methodologically distinct.",
    },
]
TRAD_BY_NAME = {t["name"]: t for t in TRADITIONS}
KIND_PLURAL = {"figure": "Figures", "symbol": "Symbols", "artifact": "Artifacts", "place": "Places"}
LEGAL = ["privacy", "terms", "support", "delete-account"]


class BuildError(Exception):
    pass


def load(path: pathlib.Path):
    return json.loads(path.read_text())


def write(path: pathlib.Path, content: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content)


def plural(n: int, word: str, many: str | None = None) -> str:
    return f"{n} {word if n == 1 else (many or word + 's')}"


# --------------------------------------------------------------------------
# validation
# --------------------------------------------------------------------------
def validate(articles, entities, relationships, daily, images, manifest):
    errors = []
    items = articles["items"]
    ids = [a["id"] for a in items]
    if len(ids) != len(set(ids)):
        errors.append("duplicate article ids")
    pub_ids = {a["id"] for a in items if a["status"] == "published"}

    def check_image(name, where):
        if name not in images:
            errors.append(f"{where}: image '{name}' missing from editorial/images.json")
            return
        if name not in manifest:
            errors.append(f"{where}: image '{name}' has no built variants (run scripts/build_images.py)")
        for key in ("alt", "credit", "license"):
            if not images[name].get(key):
                errors.append(f"{where}: image '{name}' missing {key}")

    for a in items:
        if not re.fullmatch(r"[a-z0-9\-]+", a["id"]):
            errors.append(f"invalid slug: {a['id']}")
        if a["status"] == "published":
            if not a.get("sources"):
                errors.append(f"published missing sources: {a['id']}")
            if a["tradition"] not in TRAD_BY_NAME:
                errors.append(f"unknown tradition: {a['id']}")
            if a.get("hero"):
                check_image(a["hero"]["image"], a["id"])
    ent_ids = {e["id"] for e in entities}
    for rel in relationships:
        for end in (rel["from"], rel["to"]):
            if end.startswith("entity-"):
                if end not in ent_ids:
                    errors.append(f"broken entity rel: {end}")
            elif end not in ids:
                errors.append(f"broken rel endpoint: {end}")
        if len(rel.get("why", "")) < 12:
            errors.append(f"weak relationship why: {rel}")
    if daily["wonder"]["essay_id"] not in pub_ids:
        errors.append("wonder essay not published")
    if daily["challenge"]["essay_id"] not in pub_ids:
        errors.append("challenge essay not published")
    for t in daily["discover"]["targets"]:
        if t["essay_id"] not in pub_ids:
            errors.append(f"discover target not published: {t['essay_id']}")
    for key in ("desktop", "mobile"):
        check_image(daily["wonder"]["image"][key], "wonder")
    check_image(daily["object"]["image"], "object")
    check_image(daily["object"]["detail"], "object")
    for t in TRADITIONS:
        check_image(t["image"], f"tradition {t['slug']}")
    if errors:
        raise BuildError("\n".join(errors))


# --------------------------------------------------------------------------
# builder
# --------------------------------------------------------------------------
class Site:
    def __init__(self, out: pathlib.Path, preview: bool, assume_approved: bool = False):
        self.out = out
        self.preview = preview
        self.assume_approved = assume_approved
        articles = load(ED / "articles.json")
        self.entities_all = load(ED / "entities.json")["entities"]
        self.rels = load(ED / "relationships.json")["relationships"]
        self.daily = load(ED / "daily.json")
        self.images = load(ED / "images.json")["images"]
        self.manifest = load(ROOT / "content" / "images.json")
        validate(articles, self.entities_all, self.rels, self.daily, self.images, self.manifest)

        published = [a for a in articles["items"] if a["status"] == "published"]
        if preview or assume_approved:
            self.essays = published
        else:
            self.essays = [a for a in published if (a.get("approval") or {}).get("status") == APPROVED]
        self.awaiting = [a["id"] for a in published if (a.get("approval") or {}).get("status") != APPROVED]
        self.by_id = {a["id"]: a for a in self.essays}
        self.entities = [e for e in self.entities_all if any(x in self.by_id for x in e.get("related_essays", []))]
        self.ent_by_id = {e["id"]: e for e in self.entities}
        self.assets_v = ""

    # ---- release gate ----------------------------------------------------
    def gate(self):
        if self.preview:
            return
        need = {
            "Today's Wonder": self.daily["wonder"]["essay_id"],
            "Daily Challenge": self.daily["challenge"]["essay_id"],
        }
        blocked = [f"{label} depends on '{eid}'" for label, eid in need.items() if eid not in self.by_id]
        if not self.essays or blocked:
            lines = [
                "RELEASE BLOCKED: content is awaiting PM sign-off.",
                f"  approved essays: {len(self.essays)}",
                f"  awaiting sign-off: {len(self.awaiting)} ({', '.join(self.awaiting)})",
            ] + [f"  {b}" for b in blocked] + [
                "  Record approvals in editorial/articles.json (approval.status = \"pm_approved\").",
                "  Nothing was written. Use the default preview build for review.",
            ]
            raise BuildError("\n".join(lines))

    # ---- images ----------------------------------------------------------
    def img_url(self, root, name, w, ext="webp"):
        return f"{root}assets/img/{name}-{w}.{ext}"

    def srcset(self, root, name):
        m = self.manifest[name]
        return ", ".join(f"{self.img_url(root, name, w)} {w}w" for w in m["widths"])

    def picture(self, root, name, sizes, eager=False, mobile=None, alt=None, mobile_sizes="100vw"):
        m = self.manifest[name]
        meta = self.images[name]
        alt_text = meta["alt"] if alt is None else alt
        sources = ""
        if mobile and mobile != name:
            sources += f'<source media="(max-width: 47.99rem)" type="image/webp" srcset="{self.srcset(root, mobile)}" sizes="{mobile_sizes}">'
        sources += f'<source type="image/webp" srcset="{self.srcset(root, name)}" sizes="{sizes}">'
        load_attr = 'fetchpriority="high" decoding="async"' if eager else 'loading="lazy" decoding="async"'
        return (
            f'<picture>{sources}<img src="{root}assets/img/{m["fallback"]}" width="{m["width"]}" height="{m["height"]}" '
            f'alt="{esc(alt_text)}" {load_attr}></picture>'
        )

    def preload(self, root, name, sizes, mobile=None):
        if mobile and mobile != name:
            return (
                f'<link rel="preload" as="image" type="image/webp" media="(max-width: 47.99rem)" imagesrcset="{self.srcset(root, mobile)}" imagesizes="100vw" fetchpriority="high">'
                f'<link rel="preload" as="image" type="image/webp" media="(min-width: 48rem)" imagesrcset="{self.srcset(root, name)}" imagesizes="{sizes}" fetchpriority="high">'
            )
        return f'<link rel="preload" as="image" type="image/webp" imagesrcset="{self.srcset(root, name)}" imagesizes="{sizes}" fetchpriority="high">'

    def thumb(self, root, name, sizes="7rem"):
        m = self.manifest[name]
        small = [w for w in m["widths"] if w <= 960] or m["widths"][:1]
        srcset = ", ".join(f"{self.img_url(root, name, w)} {w}w" for w in small)
        return (
            f'<img src="{self.img_url(root, name, small[0])}" srcset="{srcset}" sizes="{sizes}" '
            f'width="{m["width"]}" height="{m["height"]}" alt="" loading="lazy" decoding="async">'
        )

    def credit_line(self, name, short=False):
        meta = self.images[name]
        parts = [meta.get("object"), meta.get("date"), meta["credit"], meta["license"]]
        if short:
            parts = [meta.get("object"), meta.get("date"), meta["credit"].split(" · ")[0], meta["license"].split(" (")[0]]
        return " · ".join(p for p in parts if p)

    # ---- structured data -------------------------------------------------
    def json_ld(self, *, path, title, description, url, image, og_type, date=None):
        """WebSite + Organization + BreadcrumbList on every page, plus an
        Article node for essays. Dates are only emitted when supplied."""
        graph = [
            {"@type": "WebSite", "name": "Mythos Learn", "url": SITE},
            {"@type": "Organization", "name": "Mythos Learn", "url": SITE},
        ]

        if path.strip("/"):
            items = [{"@type": "ListItem", "position": 1, "name": "Home", "item": SITE}]
            section = path.split("/")[0]
            hubs = {"articles": ("Essays", "articles/"), "explore": ("Galleries", "explore/"),
                    "entities": ("Galleries", "explore/")}
            if section in hubs and path != hubs[section][1]:
                name, hub = hubs[section]
                items.append({"@type": "ListItem", "position": 2, "name": name, "item": SITE + hub})
            items.append({"@type": "ListItem", "position": len(items) + 1,
                          "name": title.split(" | ")[0], "item": url})
            graph.append({"@type": "BreadcrumbList", "itemListElement": items})

        if og_type == "article":
            article = {
                "@type": "Article",
                "headline": title,
                "description": description,
                "url": url,
                "image": image,
                "author": {"@type": "Organization", "name": "Mythos Learn"},
                "publisher": {"@type": "Organization", "name": "Mythos Learn"},
            }
            if date:
                article["datePublished"] = date
            graph.append(article)

        payload = json.dumps({"@context": "https://schema.org", "@graph": graph}).replace("<", r"\u003c")
        return f'<script type="application/ld+json">{payload}</script>'

    # ---- chrome ----------------------------------------------------------
    def shell(self, *, title, description, path, root, current, body, og_image=None, og_type="website",
              preload="", tradition=None, index=True, date=None):
        canon = SITE + path
        og = SITE + "assets/img/" + self.manifest[og_image or "athena-amphora-detail"]["fallback"]
        robots = '<meta name="robots" content="noindex, nofollow">' if (self.preview or not index) else ""

        def cur(key):
            return ' aria-current="page"' if current == key else ""

        head = (TEMPLATES / "partials" / "head.html").read_text()
        header = (TEMPLATES / "partials" / "header.html").read_text()
        footer = (TEMPLATES / "partials" / "footer.html").read_text()
        flag = (
            '<aside class="preview-flag" aria-label="Preview notice">Editorial preview · awaiting PM approval · not indexed</aside>'
            if self.preview else ""
        )
        ctx = {
            "title": esc(title), "description": esc(description), "canonical": canon, "og_type": og_type,
            "og_image": og, "root": root, "robots_meta": robots, "preload": preload, "v": self.assets_v,
            "twitter_title": esc(title), "twitter_description": esc(description), "twitter_image": og,
            "json_ld": self.json_ld(path=path or "/", title=title, description=description,
                                    url=canon, image=og, og_type=og_type, date=date),
            "body_attrs": f' data-tradition="{tradition}"' if tradition else "",
            "cur_home": cur("home"), "cur_explore": cur("explore"), "cur_essays": cur("essays"),
            "cur_search": cur("search"), "cur_app": cur("app"), "year": str(YEAR), "preview_flag": flag,
        }
        html = head + header + body + footer
        for k, v in ctx.items():
            html = html.replace("{{ " + k + " }}", v)
        left = re.findall(r"\{\{\s*\w+\s*\}\}", html)
        if left:
            raise BuildError(f"unresolved template tags in {path or 'index'}: {sorted(set(left))}")
        return html

    # ---- shared fragments --------------------------------------------------
    def essay_hero(self, a):
        return (a.get("hero") or {}).get("image")

    def entry(self, root, a, sizes="7rem", show_tradition=True):
        name = self.essay_hero(a)
        label = f'{esc(a["tradition"])} · Essay' if show_tradition else "Essay"
        thumb = f'<span class="entry-thumb">{self.thumb(root, name, sizes)}</span>' if name else ""
        cls = "entry entry--thumb" if name else "entry"
        return (
            f'<li class="{cls}" data-tradition="{TRAD_BY_NAME[a["tradition"]]["slug"]}"><a href="{root}articles/{a["id"]}.html">{thumb}'
            f'<p class="label">{label}</p><h3>{esc(a["title"])}</h3>'
            f'<p>{esc(a["summary"])}</p><span class="meta entry-min">{a.get("reading_minutes", 3)} min</span></a></li>'
        )

    def door(self, root, target, why, sizes="(min-width: 56rem) 26vw, 8rem"):
        why = esc(why)
        if target.startswith("entity-"):
            ent = self.ent_by_id.get(target)
            if not ent:
                return ""
            slug = TRAD_BY_NAME[ent["tradition"]]["slug"]
            kind = ent["kind"].capitalize()
            return (
                f'<li class="door door--record" data-tradition="{slug}"><a href="{root}entities/{target}.html">'
                f'<span class="label"><span>{kind}</span><span>{esc(ent["tradition"])}</span></span>'
                f'<span class="door-title"><span>{esc(ent["name"])}</span></span>'
                f'<span class="door-why">{why}</span>'
                f'<span class="door-kind" aria-hidden="true">{kind}</span>'
                f'<span class="meta door-more">Open the record</span></a></li>'
            )
        art = self.by_id.get(target)
        if not art:
            return ""
        slug = TRAD_BY_NAME[art["tradition"]]["slug"]
        name = self.essay_hero(art)
        media = (
            f'<span class="door-thumb">{self.thumb(root, name, sizes)}</span>' if name
            else '<span class="door-kind" aria-hidden="true">Essay</span>'
        )
        cls = "door door--essay" if name else "door door--record"
        return (
            f'<li class="{cls}" data-tradition="{slug}"><a href="{root}articles/{target}.html">'
            f'<span class="label"><span>Essay</span><span>{esc(art["tradition"])}</span></span>'
            f'<span class="door-title"><span>{esc(art["title"])}</span></span>'
            f'<span class="door-why">{why}</span>{media}'
            f'<span class="meta door-more">{art.get("reading_minutes", 3)} min read</span></a></li>'
        )

    def invite(self, root, slim=False):
        if slim:
            return f'''
<aside class="invite invite--slim wrap" aria-label="The Mythos app">
  <div class="invite-inner">
    <img src="{root}assets/images/brand/logo-144.webp" width="144" height="144" alt="" loading="lazy">
    <p>This essay stays free to read here. Explore the stories, gods and places behind it in <a href="https://www.mythosarchive.org/">Mythos Archive</a>.</p>
  </div>
</aside>'''
        return f'''
<section class="invite wrap" id="app" aria-labelledby="app-title">
  <div class="invite-inner">
    <div>
      <img src="{root}assets/images/brand/logo-144.webp" width="144" height="144" alt="" loading="lazy">
      <h2 id="app-title">Continue in <em>Mythos</em></h2>
    </div>
    <div class="invite-body">
      <p class="lede">Mythos Learn is the reading room. The Mythos app, now in development, is planned as the place to keep going: bookmarks, quizzes and side-by-side comparison of traditions.</p>
      <p>Visit Mythos Archive for app availability and early access.</p>
      <p class="invite-actions">
        <a class="go" href="https://www.mythosarchive.org/">Explore Mythos Archive</a>
        <a class="go" href="mailto:support@struthersstudio.com?subject=Notify%20me%20about%20Mythos">Email for launch news</a>
        <a class="go" href="{root}support.html">Support and corrections</a>
      </p>
    </div>
  </div>
</section>'''

    # ---- home ------------------------------------------------------------
    def build_home(self):
        root = ""
        d = self.daily
        wonder, obj, ch, disc = d["wonder"], d["object"], d["challenge"], d["discover"]
        lead = self.by_id[wonder["essay_id"]]
        trad = TRAD_BY_NAME[lead["tradition"]]
        desk, mob = wonder["image"]["desktop"], wonder["image"]["mobile"]
        lead_sizes = "(min-width: 86rem) 46rem, (min-width: 60rem) 54vw, 100vw"
        q = esc(re.sub(r"(?<=\w)-(?=\w)", "\u2011", wonder["question"]))
        if wonder.get("emphasis"):
            q = q.replace(esc(wonder["emphasis"]), f'<em>{esc(wonder["emphasis"])}</em>', 1)

        others = [a for a in self.essays if a["id"] != lead["id"]]
        feature = next((a for a in others if self.essay_hero(a) and self.manifest[self.essay_hero(a)]["height"] > self.manifest[self.essay_hero(a)]["width"]), None)
        rest, seen = [], {lead["tradition"], feature["tradition"]} if feature else {lead["tradition"]}
        for a in others:
            if feature and a["id"] == feature["id"]:
                continue
            if a["tradition"] not in seen:
                rest.append(a)
                seen.add(a["tradition"])
        for a in others:
            if len(rest) >= 4:
                break
            if a not in rest and (not feature or a["id"] != feature["id"]):
                rest.append(a)
        rest = rest[:4]
        shelf_feature = ""
        if feature:
            fname = self.essay_hero(feature)
            shelf_feature = f'''
        <article class="shelf-feature" data-tradition="{TRAD_BY_NAME[feature["tradition"]]["slug"]}">
          <a href="articles/{feature["id"]}.html">
            <span class="frame">{self.thumb(root, fname, "(min-width: 62rem) 22vw, 40vw")}</span>
            <span>
              <span class="label">{esc(feature["tradition"])} · Essay</span>
              <h3>{esc(feature["title"])}</h3>
              <p>{esc(feature["dek"])}</p>
              <span class="meta">{feature.get("reading_minutes", 3)} min read</span>
            </span>
          </a>
        </article>'''
        shelf_items = "".join(
            f'<li><a href="articles/{a["id"]}.html"><p class="label">{esc(a["tradition"])}</p><h3>{esc(a["title"])}</h3><p>{esc(a["summary"])}</p></a></li>'
            for a in rest
        )

        related = ""
        for r in obj.get("related", []):
            if r["id"].startswith("entity-"):
                ent = self.ent_by_id.get(r["id"])
                if not ent:
                    continue
                related += f'<li><a href="entities/{r["id"]}.html"><span class="label">{ent["kind"].capitalize()}</span><strong>{esc(ent["name"])}</strong><span class="why">{esc(r["why"])}</span></a></li>'
            else:
                art = self.by_id.get(r["id"])
                if not art:
                    continue
                related += f'<li><a href="articles/{r["id"]}.html"><span class="label">Essay</span><strong>{esc(art["title"])}</strong><span class="why">{esc(r["why"])}</span></a></li>'
        oimg = self.images[obj["image"]]
        tomb = "".join(
            f"<dt>{k}</dt><dd>{v}</dd>" for k, v in [
                ("Object", esc(obj["object"])), ("Date", esc(obj["period"])), ("Culture", esc(obj["culture"])),
                ("Medium", esc(obj["medium"])), ("Size", esc(obj["dimensions"])),
                ("Collection", f'{esc(obj["institution"])}, {esc(obj["accession"])}'),
                ("Image", f'{esc(oimg["credit"])}. {esc(oimg["license"])}. <a href="{esc(obj["source_url"])}" rel="noopener">Museum record</a>'),
            ]
        )
        keys = "ABCDEFGH"
        choices = "".join(
            f'<button type="button" class="challenge-choice" data-choice="{esc(c["id"])}"><span class="choice-key" aria-hidden="true">{keys[i]}</span><span class="choice-text">{esc(c["label"])}</span><span class="choice-flag"></span></button>'
            for i, c in enumerate(ch["choices"])
        )
        ch_data = json.dumps({"answer": ch["answer"], "explanation": ch["explanation"], "source": ch["source"]}).replace("</", "<\\/")

        counts = {t["name"]: sum(1 for a in self.essays if a["tradition"] == t["name"]) for t in TRADITIONS}
        galleries = "".join(
            f'<li data-tradition="{t["slug"]}"><a href="explore/{t["slug"]}.html"><span class="name">{t["name"]}</span>'
            f'<span class="what">{esc(t["blurb"])} <span class="meta">{plural(counts[t["name"]], "essay")}</span></span>'
            f'<span class="thumb">{self.thumb(root, t["image"], "9rem")}</span></a></li>'
            for t in TRADITIONS if counts[t["name"]]
        )
        targets = [t for t in disc["targets"] if t["essay_id"] in self.by_id]
        targets_json = esc(json.dumps(targets), quote=True)

        body = f'''
<main id="main">
  <section class="lead wrap" aria-labelledby="wonder-title" data-tradition="{trad["slug"]}">
    <div class="lead-copy">
      <p class="label">Today’s Wonder · <a href="explore/{trad["slug"]}.html">{trad["name"]}</a></p>
      <h1 id="wonder-title">{q}</h1>
      <p class="lede">{esc(wonder["lede"])}</p>
      <a class="go" href="articles/{lead["id"]}.html">Read the story <span class="meta">{lead.get("reading_minutes", 3)} min</span></a>
    </div>
    <figure class="lead-figure">
      <a href="articles/{lead["id"]}.html" tabindex="-1" aria-hidden="true">{self.picture(root, desk, lead_sizes, eager=True, mobile=mob)}</a>
      <figcaption class="cap"><span class="cap-text">{esc(wonder["image"]["caption"])}</span> <span class="credit">{esc(self.credit_line(desk, short=True))}</span></figcaption>
    </figure>
  </section>

  <section class="shelf wrap" aria-labelledby="shelf-title">
    <div class="sec-head"><h2 id="shelf-title">Also on the table</h2><a class="go" href="articles/index.html">All {len(self.essays)} essays</a></div>
    <div class="shelf-grid">{shelf_feature}
      <ol class="shelf-list">{shelf_items}</ol>
    </div>
  </section>

  <section class="object night" id="object" aria-labelledby="object-title">
    <div class="wrap">
      <p class="label object-top"><span>Object of the Day</span><span>{esc(obj["culture"])}, {esc(obj["period"].split(", ")[-1])}</span></p>
      <figure class="object-figure">
        {self.picture(root, obj["image"], "(min-width: 86rem) 86rem, 100vw", mobile=obj["detail"], mobile_sizes="92vw", alt=self.images[obj["image"]]["alt"])}
      </figure>
      <div class="object-body">
        <div>
          <h2 id="object-title">{esc(obj["title"])}</h2>
          <p class="lede">{esc(obj["explanation"])}</p>
          <p class="object-note">{esc(obj["significance"])}</p>
          <ul class="object-links">{related}</ul>
        </div>
        <dl class="tombstone">{tomb}</dl>
      </div>
    </div>
  </section>

  <section class="challenge-sec tone-2" id="challenge" aria-labelledby="challenge-title">
    <div class="wrap challenge" data-answer="{esc(ch["answer"])}">
      <div>
        <p class="label">Daily Challenge</p>
        <h2 id="challenge-title">{esc(ch["prompt"])}</h2>
        <p class="meta challenge-hint" id="challenge-hint">One question. Choose an answer to see the source.</p>
      </div>
      <div>
        <div class="choices" role="group" aria-labelledby="challenge-title" aria-describedby="challenge-hint">{choices}</div>
        <p id="challenge-status" class="challenge-status" role="status" aria-live="polite"></p>
        <div id="challenge-reveal" class="challenge-reveal" tabindex="-1" hidden>
          <p id="challenge-explanation"></p>
          <p class="meta" id="challenge-source"></p>
          <a class="go" href="articles/{esc(ch["essay_id"])}.html">Read the essay behind the answer</a>
        </div>
        <noscript><p class="meta">The answer and its sources are in <a href="articles/{esc(ch["essay_id"])}.html">the supporting essay</a>.</p></noscript>
        <script type="application/json" id="challenge-data">{ch_data}</script>
      </div>
    </div>
  </section>

  <section class="section" id="traditions" aria-labelledby="traditions-title">
    <div class="wrap">
      <div class="sec-head"><h2 id="traditions-title">Five galleries</h2><a class="go" href="explore/index.html">How the galleries are arranged</a></div>
      <ul class="galleries">{galleries}</ul>
      <div class="discover" id="discover">
        <p class="label" id="discover-title">Not sure where to begin?</p>
        <button type="button" class="go" id="discover-btn" data-targets="{targets_json}">Show me something</button>
        <p id="discover-result" class="discover-result" role="status" aria-live="polite"></p>
      </div>
    </div>
  </section>
{self.invite(root)}
</main>
'''
        write(self.out / "index.html", self.shell(
            title="Mythos Learn: world mythology, read from the sources",
            description="A daily wonder, a museum object and sourced essays across Greek, Roman, Norse, Egyptian and Celtic traditions.",
            path="", root=root, current="home", body=body, og_image=desk,
            preload=self.preload(root, desk, lead_sizes, mobile=mob),
        ))

    # ---- essays ----------------------------------------------------------
    def place_notes(self, blocks, notes):
        """Attach each source to the first sentence that names it. Sources the text
        never names are listed as further reading instead of receiving an invented marker."""
        placed, order = {}, []
        for idx, note in enumerate(notes):
            first = re.split(r"[,(—]| – ", note)[0].strip()
            segs = [s.strip() for s in note.split(",")[:2]]
            cands = [first] + [re.split(r"\s*\(", s)[0].strip() for s in segs]
            words = first.split()
            cands += [w for w in (words[-1:] + words[:1]) if len(w) > 4 and w[0].isupper()]
            cands = [c for c in dict.fromkeys(cands) if len(c) > 4 and not c.lower().startswith("note")]
            for bi, b in enumerate(blocks):
                if b.get("type") != "p":
                    continue
                hit = next((c for c in cands if c in b["text"]), None)
                if not hit:
                    continue
                pos = b["text"].index(hit)
                m = re.search(r"[.!?](?=\s|$)", b["text"][pos:])
                end = pos + (m.end() if m else len(b["text"]) - pos)
                placed[idx] = (bi, end)
                order.append(idx)
                break
        order.sort(key=lambda i: placed[i])
        number = {idx: n for n, idx in enumerate(order, start=1)}
        inserts = {}
        for idx in order:
            bi, end = placed[idx]
            inserts.setdefault(bi, []).append((end, number[idx]))
        return number, inserts

    def render_body(self, blocks, inserts):
        out = []
        for bi, b in enumerate(blocks):
            text = b.get("text", "")
            if b.get("type") == "p":
                parts, last = [], 0
                for end, n in sorted(inserts.get(bi, [])):
                    parts.append(esc(text[last:end]))
                    parts.append(f'<sup class="fn"><a href="#fn{n}" id="fnref{n}" aria-label="Note {n}">{n}</a></sup>')
                    last = end
                parts.append(esc(text[last:]))
                out.append(f"<p>{''.join(parts)}</p>")
            elif b.get("type") == "h2":
                out.append(f"<h2>{esc(text)}</h2>")
            elif b.get("type") == "pull":
                out.append(f'<p class="pull">{esc(text)}</p>')
        return "\n".join(out)

    def build_essays(self):
        root = "../"
        for a in self.essays:
            trad = TRAD_BY_NAME[a["tradition"]]
            name = self.essay_hero(a)
            notes = [f["text"] for f in a.get("footnotes") or []] or list(a.get("sources", []))
            blocks = a.get("body", [])
            number, inserts = self.place_notes(blocks, notes)
            numbered = sorted(number, key=lambda i: number[i])
            ol = "".join(
                f'<li id="fn{number[i]}"><span>{esc(notes[i])}&nbsp;<a class="fn-back" href="#fnref{number[i]}" aria-label="Back to the text at note {number[i]}">&#8617;</a></span></li>'
                for i in numbered
            )
            further = "".join(f"<li><span>{esc(n)}</span></li>" for i, n in enumerate(notes) if i not in number)
            notes_html = (f"<ol>{ol}</ol>" if ol else "") + (
                f'<h2 id="further-title" style="margin-top:var(--s-6)">Further sources</h2><ul>{further}</ul>' if further and ol else
                (f"<ul>{further}</ul>" if further else "")
            )
            figure, preload, layout = "", "", "text"
            if name:
                m = self.manifest[name]
                layout = "portrait" if m["height"] > m["width"] else "landscape"
                sizes = "(min-width: 56rem) 38vw, 24rem" if layout == "portrait" else "(min-width: 86rem) 86rem, 100vw"
                caption = esc(a["hero"].get("caption", ""))
                figure = f'''
    <figure class="essay-figure">
      {self.picture(root, name, sizes, eager=True)}
      <figcaption class="cap">{caption} <span class="credit">{esc(self.credit_line(name))}</span></figcaption>
    </figure>'''
                preload = self.preload(root, name, sizes)
            doors = "".join(self.door(root, r["to"], r["why"]) for r in self.rels if r["from"] == a["id"])
            n_doors = doors.count('class="door ')
            doors_html = f'''
  <section class="doors connected" aria-labelledby="doors-title">
    <div class="wrap">
      <div class="sec-head"><h2 id="doors-title">Connected discoveries</h2><p class="meta">{plural(n_doors, "door")} out of this story, and why each one opens</p></div>
      <ul class="door-list">{doors}</ul>
    </div>
  </section>''' if n_doors else ""
            body = f'''
<main id="main">
  <div class="progress" role="progressbar" aria-label="Reading progress" aria-valuemin="0" aria-valuemax="100" aria-valuenow="0"><span></span></div>
  <article class="essay essay--{layout}">
    <header class="essay-head wrap">
      <div class="essay-title">
        <p class="label"><a href="{root}explore/{trad["slug"]}.html">{trad["name"]}</a> · Essay · {a.get("reading_minutes", 3)} min read</p>
        <h1>{esc(a["title"])}</h1>
        <p class="lede">{esc(a["dek"])}</p>
      </div>{figure}
    </header>
    <div class="prose">
      {self.render_body(blocks, inserts)}
    </div>
    <section class="notes sources" id="sources" aria-labelledby="sources-title">
      <h2 id="sources-title">Sources</h2>
      {notes_html}
      <p class="meta">Spotted an error? <a href="{root}support.html">Tell us</a> and we will check it against the source.</p>
    </section>
  </article>
{doors_html}
{self.invite(root, slim=True)}
</main>
'''
            write(self.out / "articles" / f"{a['id']}.html", self.shell(
                title=f"{a['title']} | Mythos Learn", description=a.get("summary") or a["dek"],
                path=f"articles/{a['id']}.html", root=root, current="essays", body=body,
                og_image=name, og_type="article", preload=preload, tradition=trad["slug"],
            ))

        groups = ""
        for t in TRADITIONS:
            pubs = [a for a in self.essays if a["tradition"] == t["name"]]
            if not pubs:
                continue
            groups += f'''
  <section class="group wrap" data-tradition="{t["slug"]}" aria-labelledby="g-{t["slug"]}">
    <div class="sec-head"><h2 id="g-{t["slug"]}"><em>{t["name"]}</em></h2><a class="go" href="{root}explore/{t["slug"]}.html">The {t["name"]} gallery</a></div>
    <ul class="entry-list">{"".join(self.entry(root, a, show_tradition=False) for a in pubs)}</ul>
  </section>'''
        body = f'''
<main id="main">
  <header class="page-head wrap">
    <p class="label">The archive</p>
    <h1>Essays</h1>
    <p class="lede">{plural(len(self.essays), "short essay")}, each tied to named texts or objects and each with its sources listed.</p>
  </header>
{groups}
</main>
'''
        write(self.out / "articles" / "index.html", self.shell(
            title="Essays | Mythos Learn", description="Every published Mythos Learn essay, arranged by tradition.",
            path="articles/", root=root, current="essays", body=body,
        ))

    # ---- records ---------------------------------------------------------
    def build_entities(self):
        root = "../"
        for ent in self.entities:
            trad = TRAD_BY_NAME[ent["tradition"]]
            essays = "".join(self.entry(root, self.by_id[e]) for e in ent.get("related_essays", []) if e in self.by_id)
            rows = [("Kind", ent["kind"].capitalize()), ("Tradition", f'<a href="{root}explore/{trad["slug"]}.html">{trad["name"]}</a>')]
            if ent.get("aliases"):
                rows.append(("Also known as", esc(", ".join(ent["aliases"]))))
            for s in ent.get("sources", []):
                rows.append(("Sources", esc(s)))
            tomb = "".join(f"<dt>{k}</dt><dd>{v}</dd>" for k, v in rows)
            body = f'''
<main id="main" class="record wrap">
  <header class="page-head">
    <p class="label">{ent["kind"].capitalize()} · <a href="{root}explore/{trad["slug"]}.html">{trad["name"]}</a></p>
    <h1>{esc(ent["name"])}</h1>
    <p class="lede">{esc(ent["summary"])}</p>
  </header>
  <dl class="tombstone">{tomb}</dl>
  <section aria-labelledby="context-title">
    <div class="sec-head"><h2 id="context-title">Read in context</h2><a class="go" href="{root}explore/{trad["slug"]}.html">The {trad["name"]} gallery</a></div>
    <ul class="entry-list">{essays}</ul>
  </section>
</main>
'''
            write(self.out / "entities" / f"{ent['id']}.html", self.shell(
                title=f"{ent['name']} | Mythos Learn", description=ent["summary"],
                path=f"entities/{ent['id']}.html", root=root, current="explore", body=body, tradition=trad["slug"],
            ))

    # ---- galleries ---------------------------------------------------------
    def tradition_counts(self, t):
        pubs = [a for a in self.essays if a["tradition"] == t["name"]]
        ents = [e for e in self.entities if e["tradition"] == t["name"]]
        by_kind = {k: [e for e in ents if e["kind"] == k] for k in KIND_PLURAL}
        return pubs, {k: v for k, v in by_kind.items() if v}

    def build_explore(self):
        root = "../"
        halls = ""
        for t in TRADITIONS:
            pubs, kinds = self.tradition_counts(t)
            if not pubs:
                continue
            bits = [plural(len(pubs), "story", "stories")] + [plural(len(v), k) for k, v in kinds.items()]
            halls += f'''
  <section class="hall wrap" data-tradition="{t["slug"]}" aria-labelledby="hall-{t["slug"]}">
    <a class="hall-figure" href="{t["slug"]}.html" tabindex="-1" aria-hidden="true">{self.thumb(root, t["image"], "(min-width: 56rem) 45vw, 100vw")}</a>
    <div>
      <p class="label">Gallery</p>
      <h2 id="hall-{t["slug"]}"><a href="{t["slug"]}.html">{t["name"]}</a></h2>
      <p class="lede">{esc(t["blurb"])}</p>
      <p>{esc(t["note"])}</p>
      <p class="meta">{" · ".join(bits)}</p>
      <a class="go" href="{t["slug"]}.html">Enter the {t["name"]} gallery</a>
    </div>
  </section>'''
        body = f'''
<main id="main">
  <header class="page-head wrap">
    <p class="label">Explore</p>
    <h1>Traditions</h1>
    <p class="lede">Five galleries, kept separate on purpose. Each tradition is read from its own sources, with its own cautions, before any comparison is drawn.</p>
  </header>
{halls}
</main>
'''
        write(self.out / "explore" / "index.html", self.shell(
            title="Traditions | Mythos Learn", description="Enter Greek, Roman, Norse, Egyptian and Celtic mythology by gallery.",
            path="explore/", root=root, current="explore", body=body,
        ))

        for t in TRADITIONS:
            pubs, kinds = self.tradition_counts(t)
            if not pubs:
                continue
            anchors = f'<li><a href="#stories">Stories <small>{len(pubs)}</small></a></li>' + "".join(
                f'<li><a href="#{k}">{KIND_PLURAL[k]} <small>{len(v)}</small></a></li>' for k, v in kinds.items()
            )
            records = ""
            if kinds:
                doors = ""
                for k, v in kinds.items():
                    for i, e in enumerate(v):
                        d = self.door(root, e["id"], e["summary"])
                        doors += d.replace('<li class="door', f'<li id="{k}" class="door', 1) if i == 0 else d
                names = [KIND_PLURAL[k].lower() for k in kinds]
                heading = (", ".join(names[:-1]) + " and " + names[-1]) if len(names) > 1 else names[0]
                records = f'''
  <section class="group wrap" id="records" aria-labelledby="h-records">
    <div class="sec-head"><h2 id="h-records">{heading.capitalize()}</h2><p class="meta">Short records with aliases and sources</p></div>
    <ul class="door-list door-list--records">{doors}</ul>
  </section>'''
            others = "".join(
                f'<li data-tradition="{o["slug"]}"><a href="{o["slug"]}.html">{o["name"]}</a></li>'
                for o in TRADITIONS if o["slug"] != t["slug"] and any(a["tradition"] == o["name"] for a in self.essays)
            )
            sizes = "(min-width: 56rem) 46vw, 100vw"
            body = f'''
<main id="main">
  <header class="gallery-head wrap">
    <div>
      <p class="label">Gallery</p>
      <h1>{t["name"]}</h1>
      <p class="lede">{esc(t["blurb"])}</p>
      <p class="gallery-note">{esc(t["note"])}</p>
      <ul class="anchors" aria-label="In this gallery">{anchors}</ul>
    </div>
    <figure class="gallery-figure">
      {self.picture(root, t["image"], sizes, eager=True)}
      <figcaption class="cap"><span class="credit">{esc(self.credit_line(t["image"]))}</span></figcaption>
    </figure>
  </header>
  <section class="group wrap" id="stories" aria-labelledby="h-stories">
    <div class="sec-head"><h2 id="h-stories">Stories</h2><p class="meta">{plural(len(pubs), "essay")}</p></div>
    <ul class="entry-list">{"".join(self.entry(root, a, "7rem", show_tradition=False) for a in pubs)}</ul>
  </section>
{records}
  <section class="group wrap" aria-labelledby="h-else">
    <div class="sec-head"><h2 id="h-else">The other galleries</h2></div>
    <ul class="elsewhere">{others}</ul>
  </section>
</main>
'''
            write(self.out / "explore" / f"{t['slug']}.html", self.shell(
                title=f"{t['name']} gallery | Mythos Learn", description=t["blurb"],
                path=f"explore/{t['slug']}.html", root=root, current="explore", body=body,
                og_image=t["image"], preload=self.preload(root, t["image"], sizes), tradition=t["slug"],
            ))

    # ---- search ----------------------------------------------------------
    def build_search(self):
        root = ""
        trads = "".join(
            f'<label><input type="radio" name="tradition" value="{t["name"]}">{t["name"]}</label>'
            for t in TRADITIONS if any(a["tradition"] == t["name"] for a in self.essays)
        )
        present = {e["kind"] for e in self.entities}
        kinds = '<label><input type="radio" name="kind" value="essay">Essays</label>' + "".join(
            f'<label><input type="radio" name="kind" value="{k}">{v}</label>' for k, v in KIND_PLURAL.items() if k in present
        ) + '<label><input type="radio" name="kind" value="tradition">Galleries</label>'
        suggest = "".join(
            f'<li><a href="articles/{t["essay_id"]}.html"><span>{esc(t["teaser"])}</span><span class="label">{esc(self.by_id[t["essay_id"]]["tradition"])}</span></a></li>'
            for t in self.daily["discover"]["targets"] if t["essay_id"] in self.by_id
        )
        body = f'''
<main id="main" class="search wrap">
  <h1 class="sr-only">Search the archive</h1>
  <form class="search-form" role="search" action="search.html" method="get">
    <label class="label" for="q">Search the archive</label>
    <div class="search-field">
      <input id="q" name="q" type="search" placeholder="olive, Maat, threshold" autocomplete="off" autocapitalize="off" spellcheck="false" enterkeyhint="search">
      <button type="button" class="search-clear" id="search-clear" hidden>Clear</button>
    </div>
    <fieldset class="filters"><legend class="label">Tradition</legend><label><input type="radio" name="tradition" value="" checked>All</label>{trads}</fieldset>
    <fieldset class="filters"><legend class="label">Type</legend><label><input type="radio" name="kind" value="" checked>All</label>{kinds}</fieldset>
  </form>
  <div class="search-status meta"><p id="search-status" role="status" aria-live="polite" style="margin:0"></p><button type="button" id="search-reset" hidden>Reset filters</button></div>
  <ol id="search-results" class="entry-list" style="list-style:none"></ol>
  <section class="search-suggest" id="search-suggest" aria-labelledby="suggest-title">
    <h2 id="suggest-title">Or start with one of these</h2>
    <ul class="suggest-list">{suggest}</ul>
    <p class="meta" style="margin-top:var(--s-4)">Chosen by the editors, not ranked by popularity. <a href="articles/index.html">See every essay</a> or <a href="explore/index.html">enter by tradition</a>.</p>
  </section>
  <noscript><p>Search needs JavaScript. You can still <a href="articles/index.html">browse every essay</a> or <a href="explore/index.html">enter by tradition</a>.</p></noscript>
</main>
'''
        write(self.out / "search.html", self.shell(
            title="Search | Mythos Learn", description="Search Mythos Learn essays, figures, symbols, artifacts and places.",
            path="search.html", root=root, current="search", body=body, index=False,
        ))

    # ---- legal, 404 ------------------------------------------------------
    def build_legal(self):
        for name in LEGAL:
            raw = (TEMPLATES / "legal" / f"{name}.html").read_text()
            title = re.search(r"<!-- title: (.*?) -->", raw).group(1)
            desc = re.search(r"<!-- description: (.*?) -->", raw).group(1)
            inner = re.sub(r"<!--.*?-->\n?", "", raw)
            body = f'\n<main id="main" class="legal">\n{inner}</main>\n'
            write(self.out / f"{name}.html", self.shell(
                title=title, description=desc, path=f"{name}.html", root="", current="", body=body,
            ))
        body = '''
<main id="main" class="wrap notfound">
  <header class="page-head">
    <p class="label">Page not found</p>
    <h1>Nothing is shelved here</h1>
    <p class="lede">The address may have changed, or the page may not be published. The archive itself is intact.</p>
  </header>
  <p class="invite-actions"><a class="go" href="/index.html">Today’s Wonder</a><a class="go" href="/articles/index.html">All essays</a><a class="go" href="/search.html">Search</a></p>
</main>
'''
        html = self.shell(title="Page not found | Mythos Learn", description="This page could not be found.",
                          path="404.html", root="/", current="", body=body, index=False)
        write(self.out / "404.html", html)

    # ---- data files ------------------------------------------------------
    def build_catalog(self):
        items = []
        for a in self.essays:
            name = self.essay_hero(a)
            items.append({
                "id": a["id"], "title": a["title"], "tradition": a["tradition"], "kind": "essay", "label": "Essay",
                "summary": a.get("summary"), "tags": a.get("tags", []), "aliases": a.get("aliases", []),
                "minutes": a.get("reading_minutes", 3), "status": "published", "url": f"articles/{a['id']}.html",
                "thumb": f"assets/img/{name}-{self.manifest[name]['widths'][0]}.webp" if name else None,
            })
        for e in self.entities:
            items.append({
                "id": e["id"], "title": e["name"], "tradition": e["tradition"], "kind": e["kind"],
                "label": e["kind"].capitalize(), "summary": e["summary"], "tags": [e["kind"], e["tradition"]],
                "aliases": e.get("aliases", []), "status": "published", "url": f"entities/{e['id']}.html", "thumb": None,
            })
        for t in TRADITIONS:
            if not any(a["tradition"] == t["name"] for a in self.essays):
                continue
            items.append({
                "id": f"tradition-{t['slug']}", "title": f"The {t['name']} gallery", "tradition": t["name"],
                "kind": "tradition", "label": "Gallery", "summary": t["blurb"], "tags": [t["name"], "tradition", "gallery"],
                "aliases": [t["name"]], "status": "published", "url": f"explore/{t['slug']}.html",
                "thumb": f"assets/img/{t['image']}-{self.manifest[t['image']]['widths'][0]}.webp",
            })
        write(self.out / "content" / "catalog.json", json.dumps({"generated": TODAY, "items": items}, ensure_ascii=False))

    def build_robots_sitemap(self):
        if self.preview:
            write(self.out / "robots.txt", "# Editorial preview: not for indexing\nUser-agent: *\nDisallow: /\n")
        else:
            write(self.out / "robots.txt", f"User-agent: *\nAllow: /\n\nSitemap: {SITE}sitemap.xml\n")
        urls = ["", "explore/", "articles/"] + [f"{n}.html" for n in LEGAL]
        urls += [f"explore/{t['slug']}.html" for t in TRADITIONS if any(a["tradition"] == t["name"] for a in self.essays)]
        urls += [f"articles/{a['id']}.html" for a in self.essays]
        urls += [f"entities/{e['id']}.html" for e in self.entities]
        lines = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
        for u in urls:
            lines += ["  <url>", f"    <loc>{SITE}{u}</loc>", "  </url>"]
        lines.append("</urlset>")
        write(self.out / "sitemap.xml", "\n".join(lines) + "\n")

    # ---- static assets ---------------------------------------------------
    def copy_static(self):
        if self.out.exists():
            shutil.rmtree(self.out)
        self.out.mkdir(parents=True)
        used = {self.daily["wonder"]["image"]["desktop"], self.daily["wonder"]["image"]["mobile"],
                self.daily["object"]["image"], self.daily["object"]["detail"]}
        used |= {t["image"] for t in TRADITIONS}
        used |= {self.essay_hero(a) for a in self.essays if self.essay_hero(a)}
        (self.out / "assets" / "img").mkdir(parents=True)
        for name in sorted(used):
            for f in (ROOT / "assets" / "img").glob(f"{name}-*"):
                if re.fullmatch(re.escape(name) + r"-\d+\.(webp|jpg)", f.name):
                    shutil.copy2(f, self.out / "assets" / "img" / f.name)
        shutil.copytree(ROOT / "assets" / "fonts", self.out / "assets" / "fonts")
        shutil.copytree(ROOT / "assets" / "images" / "brand", self.out / "assets" / "images" / "brand")
        css = ""
        for name in ("fonts.css", "tokens.css", "base.css", "components.css", "pages.css"):
            css += (ROOT / "css" / name).read_text() + "\n"
        css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
        css = re.sub(r"\s+", " ", css)
        css = re.sub(r"\s*([{};,>])\s*", r"\1", css).replace(";}", "}").strip()
        css = "/* Mythos Learn. Built from css/*.css by scripts/build_site.py. Fonts: SIL OFL 1.1 (see assets/fonts). */\n" + css
        write(self.out / "css" / "mythos.css", css)
        js = (ROOT / "js" / "site.js").read_text()
        write(self.out / "js" / "site.js", js)
        self.assets_v = hashlib.sha1((css + js).encode()).hexdigest()[:8]

    def safety(self):
        text_leaks = []
        if (self.out / "editorial").exists():
            raise BuildError("editorial/ must not be copied into the artifact")
        if list(self.out.rglob("drafts")):
            raise BuildError("drafts leaked into the artifact")
        draft_ids = [a["id"] for a in load(ED / "articles.json")["items"] if a["status"] != "published"]
        banned = draft_ids if (self.preview or self.assume_approved) else draft_ids + self.awaiting
        for p in self.out.rglob("*"):
            if p.suffix in (".html", ".json", ".xml") and p.is_file():
                body = p.read_text()
                text_leaks += [f"{p.relative_to(self.out)}: {b}" for b in banned if b in body]
        if text_leaks:
            raise BuildError("unapproved content referenced in the artifact:\n" + "\n".join(text_leaks))

    def build(self):
        self.gate()
        self.copy_static()
        self.build_home()
        self.build_essays()
        self.build_entities()
        self.build_explore()
        self.build_search()
        self.build_legal()
        self.build_catalog()
        self.build_robots_sitemap()
        self.safety()
        kind = "preview (noindex, awaiting PM sign-off)" if self.preview else "RELEASE"
        print(f"build ok · {kind} · essays={len(self.essays)} · records={len(self.entities)} · awaiting sign-off={len(self.awaiting)}")
        print(f"artifact: {self.out}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--release", action="store_true", help="build the production artifact (approved content only)")
    ap.add_argument("--out", help="output directory (default: preview/ or public/)")
    ap.add_argument("--assume-approved", action="store_true",
                    help="TEST ONLY: exercise the release pipeline as if every published essay were approved; refuses to write to public/")
    args = ap.parse_args()
    out = pathlib.Path(args.out).resolve() if args.out else ROOT / ("public" if args.release else "preview")
    if args.assume_approved and (not args.release or out == ROOT / "public"):
        raise BuildError("--assume-approved requires --release and an --out directory other than public/")
    if ROOT in out.parents and out.name in {"editorial", "content", "css", "js", "assets", "scripts", "templates", "docs", "media"}:
        raise BuildError(f"refusing to build into source directory {out}")
    Site(out, preview=not args.release, assume_approved=args.assume_approved).build()


if __name__ == "__main__":
    try:
        main()
    except BuildError as e:
        print("BUILD FAILED:\n" + str(e), file=sys.stderr)
        sys.exit(1)
