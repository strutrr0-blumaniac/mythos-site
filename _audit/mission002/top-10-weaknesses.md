# Mission 002 — Top 10 product weaknesses (baseline)

Ranked by visitor impact. Observed via real browser against local Mission 001 build (`8af8073`) on 2026-12-16. Notes: `_audit/mission002/baseline/audit-notes.json`.

| Rank | Weakness | Visitor impact | Evidence |
|-----:|----------|----------------|----------|
| 1 | Unapproved drafts + full `articles.json` are HTTP 200 | Trust / editorial integrity failure if repo root is hosted | `draftHttp: 200`, `articlesJsonHttp: 200` |
| 2 | Search index includes draft records | Visitors can discover unfinished teaching content | `catalogHasDraft: true` |
| 3 | No Today's Wonder / Object of the Day / Challenge / Discover actions | Homepage is static brochure; curiosity loops are missing | DOM counts all false |
| 4 | Related links lack “why this connection” | Discoveries feel generic, not curated | Related list is titles only |
| 5 | Article mobile image height (`max-height: 70vh`) dominates reading | Hard to reach text quickly on phones | `articleImgMaxH: 630px` on desktop CSS rule |
| 6 | No footnotes / citation anchors | Sources feel bolted on; hard to verify claims inline | `hasFootnotes: 0` |
| 7 | Google Fonts CDN on every page | Privacy, FOIT/FOUT, extra RTT; Mission 002 requires local fonts | `css/base.css` `@import` |
| 8 | App conversion is mailto-only, low context | Weak bridge from learning → Mythos app | Homepage notify section |
| 9 | Duplicated chrome across hand-written HTML | Drift risk; hard to ship consistent a11y fixes | index/explore/legal vs build_site chrome |
| 10 | Thin empty-state / no tradition or type filters in search | Power users stall; mobile search is bare | Empty state text only; no filters |

Screenshots: `_audit/mission002/baseline/`.
