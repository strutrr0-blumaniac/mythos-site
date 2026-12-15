# Mission 002 evidence

Branch: `mission/002-from-functional-to-exceptional`  
Baseline Mission 001: `8af8073771885dcade6c2690a22b4f97add91924`

## Baseline findings

See `_audit/mission002/top-10-weaknesses.md` and `_audit/mission002/baseline/`.

Critical: drafts + `content/articles.json` returned HTTP 200 from repo-root hosting.

## Implemented improvements

- Public artifact `public/` — drafts/editorial excluded
- Templates for head/header/footer; validated build
- Today’s Wonder, Object of the Day, Daily Challenge, Discover, Continue in Mythos
- Relationship model with “why”; 6 entity records
- Article footnotes, reading time, progress bar, shorter mobile heroes
- Local OFL fonts (no Google Fonts CDN)
- Search filters + aliases; drafts excluded from catalog
- Axe contrast fixes; lab + Lighthouse measurements

## Before / after evidence

| | Path |
|--|------|
| Baseline shots | `_audit/mission002/baseline/` |
| After shots | `_audit/mission002/after/` |
| Interactions | `_audit/mission002/after/verify-report.json` |
| Axe recheck | `_audit/mission002/after/axe-recheck.json` (0 violations on home/article/search) |
| Perf lab | `_audit/mission002/after/perf-lab.json` |
| Lighthouse home | `_audit/mission002/after/lighthouse-summary.json` |

## Editorial approval register

`editorial/approval-register.json` — 11 published essays marked `awaiting_pm_signoff`; 5 drafts remain draft. Not production-authorized by PM.

## Draft protection verification

Against `public/` served locally:

| URL | Result |
|-----|--------|
| `/articles/drafts/...` | **404** |
| `/editorial/articles.json` | **404** |
| `/content/articles.json` | **404** |
| `/content/catalog.json` | 200, **0 drafts** |

**Limitation:** If Porkbun continues to publish the entire git repository root (not `public/`), `editorial/` source files in git remain fetchable. Release blocker: point document root to `public/` (or sync only `public/`) before production.

Local editorial preview: `python3 scripts/preview_editorial.py` (port 8766).

## Accessibility

- Automated axe (WCAG 2 A/AA + 2.2 AA tags) on home, article, search after contrast fix: **0 violations**
- Manual: skip link focuses; mobile menu Escape/focus; challenge keyboard buttons; aria-live on challenge/discover/search
- Not a full WCAG conformance claim

## Performance (lab)

Lighthouse mobile home (localhost): performance **0.9**, accessibility **1.0**, LCP **3.2s**, CLS **0**, TBT **0ms**.  
These are laboratory measurements, not field INP/CWV.

Homepage still loads multiple webfont files (~250KB fonts) and hero imagery — further subsetting possible later.

## Known limitations / release blockers

1. Production host must serve `public/` only  
2. PM formal sign-off still required on 11 essays  
3. Mailto waitlist (no unauthorized CRM)  
4. Met Museum live page not inspected (timeout)  
5. Design research 25 refs total vs ~100 aspirational target  

## Preview

Local: `python3 scripts/build_site.py && python3 scripts/serve_public.py` → http://127.0.0.1:8765/  
No authorized hosted preview infrastructure detected. PR URL is not a rendered preview.
