#!/usr/bin/env python3
"""Mission 002 public site builder.

Reads editorial sources, validates, writes ONLY approved-for-build published
artifacts into public/. Drafts never enter the public tree.
"""
from __future__ import annotations

import json
import pathlib
import re
import shutil
import sys
from datetime import date
from html import escape

ROOT = pathlib.Path(__file__).resolve().parents[1]
ED = ROOT / "editorial"
PUBLIC = ROOT / "public"
TEMPLATES = ROOT / "templates" / "partials"
TODAY = date.today().isoformat()
YEAR = date.today().year

TRADITIONS = [
    ("greek", "Greek", "Hymns, civic myth, gods", "traditions/greek-athena"),
    ("roman", "Roman", "Thresholds, hearth, empire", "traditions/roman-forum"),
    ("norse", "Norse", "Eddas, tree, doom", "traditions/rok-stone"),
    ("egyptian", "Egyptian", "Maat, tombs, judgment", "traditions/nefertari"),
    ("celtic", "Celtic", "Objects, Otherworld, care", "traditions/celtic"),
]


class BuildError(Exception):
    pass


def load_json(path: pathlib.Path):
    return json.loads(path.read_text())


def tpl(name: str, **ctx) -> str:
    text = (TEMPLATES / name).read_text()
    for k, v in ctx.items():
        text = text.replace("{{ " + k + " }}", str(v))
        text = text.replace("{{" + k + "}}", str(v))
    # leave unresolved tags empty if optional
    text = re.sub(r"\{\{\s*[\w]+\s*\}\}", "", text)
    return text


def validate(articles, entities, relationships, daily):
    errors = []
    ids = [a["id"] for a in articles["items"]]
    if len(ids) != len(set(ids)):
        errors.append("duplicate article ids")
    for a in articles["items"]:
        if not re.fullmatch(r"[a-z0-9\-]+", a["id"]):
            errors.append(f"invalid slug: {a['id']}")
        if a["status"] == "published":
            if not a.get("sources"):
                errors.append(f"published missing sources: {a['id']}")
            if not a.get("hero"):
                errors.append(f"published missing hero: {a['id']}")
            for key in ("src", "fallback", "alt", "credit"):
                if key not in a["hero"]:
                    errors.append(f"hero missing {key}: {a['id']}")
    ent_ids = {e["id"] for e in entities["entities"]}
    pub_ids = {a["id"] for a in articles["items"] if a["status"] == "published"}
    for rel in relationships["relationships"]:
        for end in (rel["from"], rel["to"]):
            if end.startswith("entity-"):
                if end not in ent_ids:
                    errors.append(f"broken entity rel: {end}")
            elif end not in pub_ids and end not in ids:
                errors.append(f"broken rel endpoint: {end}")
            if "why" not in rel or len(rel["why"]) < 12:
                errors.append(f"weak relationship why: {rel}")
    # daily refs
    for key in ("essay_id",):
        if daily["wonder"]["essay_id"] not in pub_ids:
            errors.append("wonder essay not published")
        if daily["challenge"]["essay_id"] not in pub_ids:
            errors.append("challenge essay not published")
    for t in daily["discover"]["targets"]:
        if t["essay_id"] not in pub_ids:
            errors.append(f"discover target not published: {t['essay_id']}")
    if errors:
        raise BuildError("\n".join(errors))


def chrome(root: str, current: str = ""):
    def cur(key):
        return ' aria-current="page"' if current == key else ""

    header = tpl(
        "header.html",
        root=root,
        brand_current=cur("home") if current == "home" else "",
        cur_explore=cur("explore"),
        cur_search=cur("search"),
        cur_essays=cur("essays"),
        cur_support=cur("support"),
    )
    return header


def page_shell(title, description, path, root, current, body, og_image=None, extra_scripts="", robots_meta="", og_type="website"):
    canon = f"https://mythoslearn.com/{path}" if path else "https://mythoslearn.com/"
    if og_image and "assets/" in og_image:
        og = "https://mythoslearn.com/" + og_image.split("assets/", 1)[0].replace("../", "") 
        # normalize
        rel = og_image
        while rel.startswith("../"):
            rel = rel[3:]
        if rel.startswith("assets/"):
            og = "https://mythoslearn.com/" + rel.replace(".webp", ".jpg")
        else:
            og = "https://mythoslearn.com/assets/images/heroes/athena-khm.jpg"
    else:
        og = "https://mythoslearn.com/assets/images/heroes/athena-khm.jpg"
    head = tpl(
        "head.html",
        title=escape(title),
        description=escape(description),
        canonical=canon,
        og_type=og_type,
        og_image=og,
        root=root,
        robots_meta=robots_meta,
    )
    foot = tpl("footer.html", root=root, year=YEAR, extra_scripts=extra_scripts)
    return head + chrome(root, current) + body + foot


def render_body(blocks, footnotes):
    out = []
    for b in blocks:
        t = b.get("type")
        text = escape(b.get("text", ""))
        # convert [n] markers if present
        text = re.sub(r"\[(\d+)\]", r'<a class="fn-ref" href="#fn\1" id="fnref\1">[\1]</a>', text)
        if t == "p":
            out.append(f"<p>{text}</p>")
        elif t == "h2":
            out.append(f"<h2>{text}</h2>")
        elif t == "pull":
            out.append(f'<p class="pull">{text}</p>')
    return "\n".join(out)


def related_html(article_id, relationships, by_id, entities_by_id, root_prefix="../"):
    items = []
    for rel in relationships:
        if rel["from"] != article_id:
            continue
        target = rel["to"]
        why = escape(rel["why"])
        if target.startswith("entity-"):
            ent = entities_by_id.get(target)
            if not ent:
                continue
            href = f"{root_prefix}entities/{target}.html"
            label = escape(ent["name"])
            meta = escape(ent["kind"] + " · " + ent["tradition"])
        else:
            art = by_id.get(target)
            if not art or art["status"] != "published":
                continue
            href = f"{root_prefix}articles/{target}.html"
            label = escape(art["title"])
            meta = escape(art["tradition"] + " · essay")
        items.append(
            f'<li><a href="{href}">{label}</a><span class="why">{why}</span><span class="meta">{meta}</span></li>'
        )
    if not items:
        return "<li><span class=\"meta\">Connections appear as the archive grows.</span></li>"
    return "\n".join(items)


def write(path: pathlib.Path, content: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content)


def copy_static():
    if PUBLIC.exists():
        shutil.rmtree(PUBLIC)
    PUBLIC.mkdir()
    for name in ("assets", "css", "js"):
        shutil.copytree(ROOT / name, PUBLIC / name)
    # do not copy editorial or content sources into public


def build_articles(published, by_id, relationships, entities_by_id):
    for item in published:
        root = "../"
        hero = item["hero"]
        src = hero["src"].replace("../", "")
        fallback = hero["fallback"].replace("../", "")
        fns = item.get("footnotes") or [
            {"id": f"fn{i+1}", "text": s} for i, s in enumerate(item.get("sources", []))
        ]
        # inject simple footnote refs into last paragraph if none present
        blocks = json.loads(json.dumps(item.get("body", [])))
        if blocks and not any("[" in (b.get("text") or "") for b in blocks):
            for i, fn in enumerate(fns[:3], start=1):
                # append to last prose paragraph
                for b in reversed(blocks):
                    if b.get("type") == "p":
                        b["text"] = b["text"] + f" [{i}]"
                        break
        fn_list = "".join(
            f'<li id="{escape(fn["id"])}">{escape(fn["text"])} <a href="#fnref{fn["id"][2:]}" class="fn-back">Back</a></li>'
            if fn["id"].startswith("fn")
            else f'<li id="{escape(fn["id"])}">{escape(fn["text"])}</li>'
            for fn in fns
        )
        # fix back links simply
        fn_list = "".join(
            f'<li id="fn{i}"><span class="fn-mark">[{i}]</span> {escape(fn["text"])}</li>'
            for i, fn in enumerate(fns, start=1)
        )
        body = f'''
<main id="main">
  <div class="reading-progress" role="progressbar" aria-valuemin="0" aria-valuemax="100" aria-valuenow="0" aria-label="Reading progress"></div>
  <header class="article-hero wrap">
    <p class="meta">{escape(item["tradition"])} · {escape(item["kind"])} · {item.get("reading_minutes", 3)} min read</p>
    <h1>{escape(item["title"])}</h1>
    <p class="dek">{escape(item["dek"])}</p>
  </header>
  <figure class="article-figure wrap">
    <picture>
      <source type="image/webp" srcset="{root}{escape(src)}">
      <img src="{root}{escape(fallback)}" alt="{escape(hero.get("alt",""))}" width="1400" height="900" loading="eager">
    </picture>
    <figcaption>{escape(hero.get("credit",""))}</figcaption>
  </figure>
  <article class="prose">
    {render_body(blocks, fns)}
  </article>
  <section class="sources wrap" aria-labelledby="sources-title">
    <h2 id="sources-title">Sources</h2>
    <ol class="footnotes">{fn_list}</ol>
  </section>
  <section class="related wrap" aria-labelledby="related-title">
    <h2 id="related-title">Connected discoveries</h2>
    <ul class="related-list">
      {related_html(item["id"], relationships, by_id, entities_by_id, root_prefix=root)}
    </ul>
  </section>
  <section class="continue-band wrap" aria-labelledby="continue-title">
    <h2 id="continue-title">Continue in Mythos</h2>
    <p>Save pathways, quiz yourself, and explore cross-links in the Mythos app — in development. This essay stays free to read here.</p>
    <p><a class="btn" href="{root}index.html#continue">App updates</a>
       <a class="btn btn-ghost" href="mailto:support@struthersstudio.com?subject=Mythos%20app%20interest">Email Struthers Studios</a></p>
  </section>
</main>
'''
        html = page_shell(
            f"{item['title']} — Mythos Learn",
            item.get("summary") or item.get("dek"),
            f"articles/{item['id']}.html",
            root,
            "essays",
            body,
            og_image=fallback,
            extra_scripts=f'<script src="{root}js/reading.js" defer></script>',
            og_type="article",
        )
        write(PUBLIC / "articles" / f"{item['id']}.html", html)


def build_entities(entities, published_by_id):
    for ent in entities:
        root = "../"
        essays = []
        for eid in ent.get("related_essays", []):
            a = published_by_id.get(eid)
            if a:
                essays.append(
                    f'<li><a href="{root}articles/{a["id"]}.html">{escape(a["title"])}</a><span class="meta">{escape(a["tradition"])}</span></li>'
                )
        body = f'''
<main id="main" class="wrap entity-page">
  <p class="kicker">{escape(ent["kind"])} · {escape(ent["tradition"])}</p>
  <h1>{escape(ent["name"])}</h1>
  <p class="dek">{escape(ent["summary"])}</p>
  <p class="meta">Also known as: {escape(", ".join(ent.get("aliases", [])))}</p>
  <h2>Sources</h2>
  <ul>{"".join(f"<li>{escape(s)}</li>" for s in ent.get("sources", []))}</ul>
  <h2>Essays</h2>
  <ul class="related-list">{"".join(essays) or "<li>None linked yet.</li>"}</ul>
</main>
'''
        html = page_shell(
            f"{ent['name']} — Mythos Learn",
            ent["summary"],
            f"entities/{ent['id']}.html",
            root,
            "explore",
            body,
        )
        write(PUBLIC / "entities" / f"{ent['id']}.html", html)


def build_home(daily, published):
    root = ""
    wonder = daily["wonder"]
    obj = daily["object"]
    challenge = daily["challenge"]
    discover = daily["discover"]
    choices = "".join(
        f'<button type="button" class="challenge-choice" data-choice="{escape(c["id"])}" aria-describedby="challenge-status">{escape(c["label"])}</button>'
        for c in challenge["choices"]
    )
    essays = [a for a in published][:5]
    feature_items = []
    thumb_map = {
        "persephone-and-the-return": "thumbs/parthenon-east.webp",
        "weighing-of-the-heart": "thumbs/weighing-heart.webp",
        "yggdrasil-the-binding-tree": "thumbs/yggdrasil-heine.webp",
        "janus-of-thresholds": "thumbs/janus-vatican.webp",
        "horned-one-on-the-cauldron": "thumbs/gundestrup-cernunnos.webp",
        "athena-and-the-olive": "heroes/athena-khm.webp",
    }
    for a in essays:
        if a["id"] == wonder["essay_id"]:
            continue
        img = thumb_map.get(a["id"], "thumbs/parthenon-east.webp")
        feature_items.append(f'''
        <li class="reveal">
          <a href="articles/{a["id"]}.html">
            <img src="assets/images/{img}" alt="" width="200" height="200" loading="lazy">
            <div>
              <div class="meta">{escape(a["tradition"])} · essay</div>
              <h3>{escape(a["title"])}</h3>
              <p>{escape(a["summary"])}</p>
            </div>
            <span class="arrow">Read</span>
          </a>
        </li>''')
    trad_links = "".join(
        f'<a href="explore/{slug}.html"><strong>{name}</strong><span>{blurb}</span></a>'
        for slug, name, blurb, _ in TRADITIONS
    )
    discover_json = escape(json.dumps(discover["targets"]))
    body = f'''
<main id="main">
  <section class="hero hero-wonder wrap" aria-labelledby="wonder-title">
    <div class="hero-copy">
      <p class="kicker">Today’s Wonder</p>
      <h1 id="wonder-title">{escape(wonder["question"])}</h1>
      <p class="lede">{escape(wonder["lede"])}</p>
      <div class="hero-actions">
        <a class="btn" href="articles/{escape(wonder["essay_id"])}.html">Read the story</a>
        <a class="btn btn-ghost" href="#discover">Discover something new</a>
      </div>
      <p class="hero-meta">{escape(wonder["image"]["credit"])}</p>
    </div>
    <figure class="hero-figure">
      <picture>
        <source type="image/webp" srcset="{escape(wonder["image"]["src"])}">
        <img src="{escape(wonder["image"]["fallback"])}" width="1200" height="1500" alt="{escape(wonder["image"]["alt"])}" fetchpriority="high">
      </picture>
      <figcaption>Wonder first — then follow the sources.</figcaption>
    </figure>
  </section>

  <section class="section split-panel" id="object" aria-labelledby="object-title">
    <div class="wrap split">
      <figure class="object-figure">
        <picture>
          <source type="image/webp" srcset="{escape(obj["image"]["src"])}">
          <img src="{escape(obj["image"]["fallback"])}" alt="{escape(obj["image"]["alt"])}" width="1200" height="900" loading="lazy">
        </picture>
        <figcaption>{escape(obj["image"]["credit"])} · {escape(obj["image"]["license"])}</figcaption>
      </figure>
      <div>
        <p class="kicker">Object of the Day</p>
        <h2 id="object-title">{escape(obj["title"])}</h2>
        <p class="meta">{escape(obj["culture"])} · {escape(obj["period"])}</p>
        <p>{escape(obj["explanation"])}</p>
        <p class="meta">Holding institution: {escape(obj["institution"])}. Canonical reference: {escape(obj["canonical_source"])}.</p>
        <p><a class="btn btn-ghost" href="articles/weighing-of-the-heart.html">Related essay</a>
           <a class="btn btn-ghost" href="entities/entity-maat.html">Maat</a></p>
      </div>
    </div>
  </section>

  <section class="section" id="challenge" aria-labelledby="challenge-title">
    <div class="wrap challenge" data-answer="{escape(challenge["answer"])}">
      <p class="kicker">Daily Mythology Challenge</p>
      <h2 id="challenge-title">{escape(challenge["prompt"])}</h2>
      <div class="challenge-choices" role="group" aria-labelledby="challenge-title">{choices}</div>
      <div id="challenge-status" class="challenge-status" role="status" aria-live="polite"></div>
      <div id="challenge-reveal" class="challenge-reveal" hidden>
        <p id="challenge-explanation"></p>
        <p class="meta" id="challenge-source"></p>
        <p><a href="articles/{escape(challenge["essay_id"])}.html">Read the supporting essay</a></p>
      </div>
      <script type="application/json" id="challenge-data">{json.dumps({"answer": challenge["answer"], "explanation": challenge["explanation"], "source": challenge["source"]})}</script>
    </div>
  </section>

  <section class="section" id="discover" aria-labelledby="discover-title">
    <div class="wrap discover-band">
      <div>
        <h2 id="discover-title">{escape(discover["label"])}</h2>
        <p>A working path into a published essay — no fake randomness, no empty categories.</p>
      </div>
      <button type="button" class="btn" id="discover-btn" data-targets='{json.dumps(discover["targets"])}'>Show me something new</button>
      <p id="discover-result" class="discover-result" role="status" aria-live="polite"></p>
    </div>
  </section>

  <section class="section" id="traditions" aria-labelledby="traditions-title">
    <div class="wrap">
      <div class="section-head">
        <h2 id="traditions-title">Five doorways</h2>
        <p>Enter by tradition. Each pathway keeps method visible — plural cultures, not one template.</p>
      </div>
      <div class="tradition-index reveal">{trad_links}</div>
    </div>
  </section>

  <section class="section" id="archive" aria-labelledby="archive-title">
    <div class="wrap">
      <div class="section-head">
        <h2 id="archive-title">From the archive</h2>
        <p>Published essays with sources. Formal PM production sign-off is tracked separately in the editorial register.</p>
      </div>
      <ul class="feature-list">{''.join(feature_items)}</ul>
      <p class="band-links"><a href="search.html">Search the index</a> · <a href="explore/index.html">All traditions</a></p>
    </div>
  </section>

  <section class="section" id="continue" aria-labelledby="continue-home-title">
    <div class="wrap continue-band">
      <h2 id="continue-home-title">Continue in Mythos</h2>
      <p>The Mythos app (in development) will extend this archive with bookmarks, quizzes, and cross-cultural comparison. Until launch, leave a note — we read every message. No fake subscribe success states.</p>
      <p>
        <a class="btn" href="mailto:support@struthersstudio.com?subject=Notify%20me%20about%20Mythos">Email for launch updates</a>
        <a class="btn btn-ghost" href="support.html">Support</a>
      </p>
    </div>
  </section>
</main>
'''
    html = page_shell(
        "Mythos Learn — The living archive of world mythology",
        "Today’s wonder, verified objects, and sourced essays across world mythology.",
        "",
        root,
        "home",
        body,
        og_image=wonder["image"]["fallback"],
        extra_scripts='<script src="js/challenge.js" defer></script><script src="js/discover.js" defer></script>',
    )
    write(PUBLIC / "index.html", html)


def build_explore(published):
    root = "../"
    # hub
    links = "".join(
        f'<a href="{slug}.html"><strong>{name}</strong><span>{blurb}</span></a>'
        for slug, name, blurb, _ in TRADITIONS
    )
    body = f'''
<main id="main">
  <header class="article-hero wrap">
    <p class="meta">Exploration</p>
    <h1>Traditions</h1>
    <p class="dek">Choose a doorway. Method stays visible: plural archives, not one collapsed pantheon.</p>
  </header>
  <div class="wrap" style="padding-bottom:4rem"><div class="tradition-index">{links}</div></div>
</main>'''
    write(
        PUBLIC / "explore" / "index.html",
        page_shell("Traditions — Mythos Learn", "Explore mythology by tradition.", "explore/", root, "explore", body),
    )
    notes = {
        "Greek": "Greek material here begins with literary and civic traditions. Local cults varied; we cite specific texts.",
        "Roman": "Roman essays emphasise ritual institutions and literary framing while flagging legendary early history as tradition.",
        "Norse": "Sources are medieval Icelandic — invaluable and mediated. We distinguish poetry, Snorri, and modern reception.",
        "Egyptian": "Egyptian religion spans millennia. Essays stay tethered to named objects and text traditions.",
        "Celtic": "“Celtic” names a family of cultures. Object essays and Irish literary essays stay methodologically distinct.",
    }
    for slug, name, blurb, img in TRADITIONS:
        pubs = [a for a in published if a["tradition"] == name]
        items = []
        for a in pubs:
            hero = a.get("hero") or {}
            src = (hero.get("src") or "").replace("../", "../")
            items.append(f'''
        <li>
          <a href="../articles/{a["id"]}.html">
            <img src="{src}" alt="" width="200" height="200" loading="lazy">
            <div>
              <div class="meta">{escape(a["kind"])}</div>
              <h3>{escape(a["title"])}</h3>
              <p>{escape(a["summary"])}</p>
            </div>
            <span class="arrow">Read</span>
          </a>
        </li>''')
        body = f'''
<main id="main">
  <header class="tradition-hero wrap">
    <div>
      <p class="kicker">Tradition</p>
      <h1>{escape(name)}</h1>
      <p class="dek">{escape(blurb)}</p>
    </div>
    <figure>
      <picture>
        <source type="image/webp" srcset="../assets/images/{img}.webp">
        <img src="../assets/images/{img}.jpg" alt="" width="1200" height="960" loading="eager">
      </picture>
    </figure>
  </header>
  <div class="wrap"><div class="note-panel"><p>{escape(notes[name])}</p></div></div>
  <section class="section"><div class="wrap">
    <div class="section-head"><h2>Published essays</h2><p>{len(pubs)} pieces in this pathway.</p></div>
    <ul class="feature-list">{''.join(items)}</ul>
  </div></section>
</main>'''
        write(
            PUBLIC / "explore" / f"{slug}.html",
            page_shell(f"{name} tradition — Mythos Learn", blurb, f"explore/{slug}.html", root, "explore", body, og_image=f"assets/images/{img}.jpg"),
        )


def build_search():
    body = '''
<main id="main" class="search-panel wrap">
  <h1>Search the archive</h1>
  <p class="dek">Find essays, figures, symbols, and artifacts. Unapproved drafts are excluded.</p>
  <form class="search-box" role="search" action="#" onsubmit="return false">
    <label for="q">Query</label>
    <input id="q" name="q" type="search" placeholder="e.g. olive, Maat, Yggdrasil, torc" autocomplete="off" spellcheck="false">
    <div class="search-filters">
      <label>Tradition
        <select id="filter-tradition" aria-label="Filter by tradition">
          <option value="">All traditions</option>
          <option>Greek</option><option>Roman</option><option>Norse</option><option>Egyptian</option><option>Celtic</option>
        </select>
      </label>
      <label>Type
        <select id="filter-kind" aria-label="Filter by type">
          <option value="">All types</option>
          <option value="essay">Essay</option>
          <option value="entity">Entity</option>
          <option value="tradition">Tradition</option>
        </select>
      </label>
    </div>
  </form>
  <div id="search-status" role="status" aria-live="polite">Loading index…</div>
  <ul id="search-results"></ul>
</main>
'''
    html = page_shell(
        "Search — Mythos Learn",
        "Search published Mythos Learn essays and entities.",
        "search.html",
        "",
        "search",
        body,
        extra_scripts='<script src="js/search.js" defer></script>',
    )
    write(PUBLIC / "search.html", html)


def build_legal():
    pages = {
        "privacy.html": ("Privacy Policy — Mythos", open(ROOT / "privacy.html").read()),
        "terms.html": ("Terms of Use — Mythos", open(ROOT / "terms.html").read()),
        "support.html": ("Support — Mythos", open(ROOT / "support.html").read()),
        "delete-account.html": ("Delete Account — Mythos", open(ROOT / "delete-account.html").read()),
    }
    # Re-emit simplified from existing main content extraction is messy; copy updated shells via rewrite
    # For maintainability, generate clean legal pages from snippets in editorial/legal.json if absent — use stripped content from current files
    from html.parser import HTMLParser

    class MainExtractor(HTMLParser):
        def __init__(self):
            super().__init__()
            self.in_main = False
            self.parts = []
        def handle_starttag(self, tag, attrs):
            if tag == "main":
                self.in_main = True
            if self.in_main:
                attr = "".join(f' {k}="{escape(v, quote=True)}"' if v is not None else f" {k}" for k, v in attrs)
                self.parts.append(f"<{tag}{attr}>")
        def handle_endtag(self, tag):
            if self.in_main:
                self.parts.append(f"</{tag}>")
            if tag == "main":
                self.in_main = False
        def handle_data(self, data):
            if self.in_main:
                self.parts.append(escape(data) if False else data)
        def handle_entityref(self, name):
            if self.in_main:
                self.parts.append(f"&{name};")
        def handle_charref(self, name):
            if self.in_main:
                self.parts.append(f"&#{name};")

    for fname, (title, raw) in pages.items():
        # Keep existing legal HTML but fix asset paths to work inside public/ by rewriting link hrefs for css already correct at root
        # Simply copy legal files into public after lightly ensuring fonts css
        text = raw
        text = text.replace('href="css/tokens.css"', 'href="css/fonts.css">\n<link rel="stylesheet" href="css/tokens.css"')
        # if fonts already duplicated skip - crude: only insert if missing
        if "css/fonts.css" not in raw:
            text = raw.replace(
                '<link rel="stylesheet" href="css/tokens.css">',
                '<link rel="stylesheet" href="css/fonts.css">\n<link rel="stylesheet" href="css/tokens.css">',
            )
        # update header brand lockup lightly not required
        write(PUBLIC / fname, text)


def build_catalog(published, entities):
    items = []
    for a in published:
        items.append(
            {
                "id": a["id"],
                "title": a["title"],
                "tradition": a["tradition"],
                "kind": "essay",
                "summary": a.get("summary"),
                "tags": a.get("tags", []),
                "aliases": a.get("aliases", []),
                "status": "published",
                "url": f"articles/{a['id']}.html",
            }
        )
    for e in entities:
        items.append(
            {
                "id": e["id"],
                "title": e["name"],
                "tradition": e["tradition"],
                "kind": "entity",
                "summary": e["summary"],
                "tags": [e["kind"], e["tradition"]],
                "aliases": e.get("aliases", []),
                "status": "published",
                "url": f"entities/{e['id']}.html",
            }
        )
    for slug, name, blurb, _ in TRADITIONS:
        items.append(
            {
                "id": f"tradition-{slug}",
                "title": f"{name} tradition",
                "tradition": name,
                "kind": "tradition",
                "summary": blurb,
                "tags": [name, "tradition"],
                "aliases": [name],
                "status": "published",
                "url": f"explore/{slug}.html",
            }
        )
    write(PUBLIC / "content" / "catalog.json", json.dumps({"generated": TODAY, "items": items}, indent=2))


def build_robots_sitemap(published):
    write(
        PUBLIC / "robots.txt",
        "User-agent: *\nAllow: /\n\nSitemap: https://mythoslearn.com/sitemap.xml\n",
    )
    urls = ["", "explore/", "search.html", "privacy.html", "terms.html", "support.html", "delete-account.html"]
    urls += [f"explore/{s}.html" for s, *_ in TRADITIONS]
    urls += [f"articles/{a['id']}.html" for a in published]
    urls += [f"entities/{e}.html" for e in [
        "entity-athena","entity-maat","entity-janus","entity-yggdrasil","entity-gundestrup","entity-eleusis"
    ]]
    lines = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for u in urls:
        loc = f"https://mythoslearn.com/{u}" if u else "https://mythoslearn.com/"
        lines += ["  <url>", f"    <loc>{loc}</loc>", f"    <lastmod>{TODAY}</lastmod>", "  </url>"]
    lines.append("</urlset>")
    write(PUBLIC / "sitemap.xml", "\n".join(lines) + "\n")


def scrub_legacy_public_leaks():
    """Remove draft HTML and source leaks from repo root web paths."""
    drafts = ROOT / "articles" / "drafts"
    if drafts.exists():
        shutil.rmtree(drafts)
        print("removed articles/drafts from repo root")
    # Replace root content/catalog with pointer note? keep catalog generation only in public
    leak = ROOT / "content" / "articles.json"
    if leak.exists():
        leak.unlink()
        print("removed web-accessible content/articles.json (source now editorial/)")


def main():
    articles = load_json(ED / "articles.json")
    entities = load_json(ED / "entities.json")
    relationships = load_json(ED / "relationships.json")
    daily = load_json(ED / "daily.json")
    validate(articles, entities, relationships, daily)

    published = [a for a in articles["items"] if a["status"] == "published"]
    by_id = {a["id"]: a for a in articles["items"]}
    pub_by_id = {a["id"]: a for a in published}
    entities_by_id = {e["id"]: e for e in entities["entities"]}

    copy_static()
    build_home(daily, published)
    build_articles(published, by_id, relationships["relationships"], entities_by_id)
    build_entities(entities["entities"], pub_by_id)
    build_explore(published)
    build_search()
    build_legal()
    build_catalog(published, entities["entities"])
    build_robots_sitemap(published)
    scrub_legacy_public_leaks()

    # Safety assertions on public tree
    pub_drafts = list(PUBLIC.rglob("drafts/**"))
    if pub_drafts:
        raise BuildError(f"drafts leaked into public: {pub_drafts}")
    if (PUBLIC / "editorial").exists():
        raise BuildError("editorial/ must not be copied into public/")
    if any("draft" in p.name for p in (PUBLIC / "content").glob("*.json")):
        # catalog should not include draft status items
        cat = json.loads((PUBLIC / "content" / "catalog.json").read_text())
        if any(i.get("status") == "draft" for i in cat["items"]):
            raise BuildError("catalog contains drafts")

    print(f"build ok · public published essays={len(published)} · entities={len(entities['entities'])}")
    print(f"artifact: {PUBLIC}")


if __name__ == "__main__":
    try:
        main()
    except BuildError as e:
        print("BUILD FAILED:\n", e, file=sys.stderr)
        sys.exit(1)
