# Mission 001 — Design research log

Only references actually inspected are listed. Findings are actionable; counts are not a goal.

## Inspected references

| # | Source | URL | Date inspected | Notes |
|---|--------|-----|----------------|-------|
| 1 | Apollo Magazine (live site) | https://www.apollo-magazine.com | 2026-12-16 | Art magazine: image-led features, restrained chrome, custom display personality via type |
| 2 | Mark Porter case study — Apollo | https://markporter.com/work/apollo | 2026-12-16 | Art as star; typographic system; restrained reinvention |
| 3 | V&A Explore the Collections | https://www.vam.ac.uk/collections | 2026-12-16 | Multiple entry modes (search, themes, editorial); curated hero; story carousel |
| 4 | V&A redesign write-up | https://www.vam.ac.uk/blog/digital/reimagining-the-vas-explore-the-collections-designing-a-more-inspiring-way-in | 2026-12-16 | Goals: first impression, open exploration, deeper engagement |
| 5 | Veduta 19 / OOF | https://www.oof.pt/en/projetos/veduta-19-magazine/ | 2026-12-16 | Index as stroll; author-linked scatter; time-responsive atmosphere |
| 6 | Bauhaus Stories (case) | https://www.esned.art/bauhaus-stories | 2026-12-16 | Magazine sections; playful discovery tools; staff voices |
| 7 | Repérages / Int. Studio | https://int.studio/works/reperages-journal-of-the-cinematheque-suisse/ | 2026-12-16 | Dense long-form; marginal media; footnote hover; archive notes |
| 8 | Public Domain Review (live) | https://publicdomainreview.org | 2026-12-16 | Essay-first culture journal; provenance foregrounded; spacious reading |
| 9 | PDR redesign notes | https://publicdomainreview.org/blog/2019/11/welcome-to-our-shiny-new-website | 2026-12-16 | Roomier essays; explore shortcuts; source institutions emphasized |
| 10 | PDR about / mission | https://publicdomainreview.org/about/ | 2026-12-16 | Cabinet of curiosities framing; essays + collections duality |

## Strongest findings

1. **Lead with one object or story**, not a product pitch (Apollo, V&A, PDR).
2. **Spacious long-form reading** with provenance at the edge of the text (PDR, Repérages).
3. **Multiple ways in**: search, tradition, thematic story — equal dignity (V&A).
4. **Restrained surfaces** so historical imagery and type carry authority (Apollo).
5. **Avoid SaaS card grids**; prefer editorial lists, featured strips, and essay openers.

## Decisions for Mythos Learn

- Warm limestone / ink editorial system (not navy-gold app marketing).
- Homepage opens on a single verified discovery (Athena / olive contest framing).
- Tradition pages as essays + linked articles, not pantheon emoji cards.
- Search is local JSON index (no paid infra).
- Every published image carries license + Commons/source credit.

## Rejected alternatives

| Alternative | Why rejected |
|-------------|--------------|
| Keep navy/gold dark launch theme | Reads as fantasy app marketing; fights “cultural publication” brief |
| Card-grid feature modules | Explicitly forbidden by mission; V&A/Apollo avoid this for editorial heroes |
| Stock fantasy illustrations | Mission bans decorative fantasy; use museum photography only |
| CMS / paid hosting stack | Unnecessary for static Porkbun deploy; mission forbids unpaid cost creep |
| Fabricated “200+ records” hero metric | Editorial integrity; replace with real published essay count |
