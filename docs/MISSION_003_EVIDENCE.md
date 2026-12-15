# Mission 003 evidence — The Art of Discovery

Branch `mission/003-the-art-of-discovery`, from Mission 002 `91f8398`. Not merged, not deployed. All measurements are from headless Chromium on localhost on 2026-12-16; they are laboratory results.

## How to review

```bash
python3 scripts/build_site.py     # builds preview/ (awaiting-approval content, noindex)
python3 scripts/serve.py          # http://127.0.0.1:8765/
```

Open `_audit/mission003/contact-sheet.html` for before and after at matching viewports.

## 1. Baseline diagnosis

25 ranked weaknesses in `_audit/mission003/baseline-diagnosis.md`, each with a screenshot or file reference. The five that mattered most: the lead image decapitated on phones; the article hero cropped to an arm; a nineteenth-century Vienna statue leading an essay on classical Athens; an Object of the Day image that did not show the scene described; content hidden until a scroll script ran.

## 2. Research actually inspected

Pages were rendered in a browser at 1440 and 390 px and the screenshots read. Tables with URL, observation and application:

| File | Scope | Rendered | Blocked |
|---|---|--:|--:|
| `_audit/mission003/research/institutions.md` | Met, British Museum, Louvre, Rijksmuseum, Getty, V&A, Google Arts & Culture, MoMA, National Gallery | 30 rows (several partial) | Smithsonian si.edu, and others listed |
| `_audit/mission003/research/editorial.md` | National Geographic, Public Domain Review, Aeon, Emergence, New Yorker, Monocle, Gentlewoman, Kinfolk and ten independents | 25 | Antigone |
| `_audit/mission003/research/craft.md` | Apple, Pentagram, AREA 17, type foundries, Stripe Press, three Awwwards-listed sites, digital exhibitions | 27 | Aesop |
| `_audit/mission003/research/patterns.md` | Search, object labels, footnotes, subject peers, quizzes | 28 | 10 |

With the 25 references from Missions 001 and 002 (`_audit/design-research.md`) the total is a little over 100 distinct pages. Some sites recur across files. **Gap:** no reference showed live quiz answer states, so the Daily Challenge feedback was designed from accessibility principles.

What changed the design: headline on paper beside the image, never over it (Met, MoMA, New Yorker); tight detail crop for the lead and the whole object for the record (Louvre, Rijksmuseum, Met); hairline rules instead of cards (Getty, Monocle, Kinfolk); a 650–690px reading measure at 19–21px (PDR, Noema, V&A); museum label as ruled label/value rows with rights beside the image (Cleveland, Met, Harvard); search field as the page headline with the query echoed in the count (Cleveland, Met); one inverted band per page (New Yorker, Lapham's). None of the ten institutions uses a warm paper page.

## 3. Three art directions

Prototypes with the real headline and the real object, in `_audit/mission003/directions/` (HTML plus 1440 and 390 screenshots).

| | A · Living Museum | B · Mythological Journal | C · Ancient World Reimagined |
|---|---|---|---|
| Brand distinctiveness | Low: resembles a museum template | High: roman and italic wordmark, italic word in the headline | Medium: striking, but any image-led site looks like this |
| Emotional impact | Calm | Strong and immediate | Strongest |
| Reading comfort | Good | Good | Text over image; contrast depends on the photograph |
| Mobile | Object falls below the fold | Image, question, introduction and link in one screen | Works, heavy |
| Scales to weaker images | Yes | Yes, falls back to type | No: needs a great photograph every day |
| Performance | Light | Light | Largest lead image |

**Selected: B as the backbone**, with A's museum label for objects and C's dark field used once per homepage, for Object of the Day. The prototypes are not in the production stylesheet.

## 4. Typography

Fraunces, Source Serif 4 and IBM Plex Sans were kept; what changed is how they are cut and used.

- Display is Fraunces at weight 350 instead of 650, with a true italic used for one word of emphasis, the wordmark and pull quotes. The Mission 002 files had no italic.
- Fraunces is pinned to a single optical size (100) with soft and wonk axes off. Small headings compensate with weight (430–460). This is a trade against file size, noted under weaknesses.
- Body is Source Serif 4 at 18–20px on a 39rem measure with old-style figures; labels use Plex Sans in tracked capitals with lining figures.
- Fonts are instanced and subset by `scripts/build_fonts.py` into a Latin core and an extended file fetched only when a page uses macrons, Old Norse, Irish or Egyptological characters. Coverage test in the script output; ǫ is absent from Source Serif 4 itself.

| | Mission 002 | Mission 003 |
|---|--:|--:|
| Font bytes on a typical page | 236 KB | 123 KB |
| Files loaded | 3 | 4 (adds real italic) |

## 5. Design system

Tokens in `css/tokens.css`: two paper tones, near-black ink, one oxide accent, one night tone, five gallery tints taken from object materials; a nine-step spacing scale; a fluid type scale. Components in `css/components.css`, page compositions in `css/pages.css`. One link-as-action style (`.go`), one solid button used for nothing on the homepage. No rounded corners except the app icon. No shadows. Rules, not boxes. Detail in `DESIGN.md`.

## 6. What changed, by surface

| Surface | Before | After |
|---|---|---|
| Masthead | App icon and small lockup, sticky | Typographic wordmark between an ink rule and a hairline; not sticky |
| Mobile menu | Dropdown sheet | Full-screen list in display type, numbered, current location marked, focus contained, Escape closes |
| Today's Wonder | Statue photo, bold headline, two buttons | Detail of a prize jar that held oil from Athena's olives; the question at 84px with one italic word; label, credit and one text link |
| Homepage rhythm | Five identical bands | Lead split; one feature with four entries in type; dark object band; tinted challenge; large type list of galleries; ruled invitation |
| Object of the Day | Wrong sheet, sentences | Nauny's weighing scene, detail crop on phones, ruled museum label, two related links with reasons |
| Daily Challenge | Boxed buttons, tint feedback, page jumps | Lettered rows; result stated in words with ✓ and ✕; explanation and source; no scroll jump |
| Traditions | Five boxes | Five panels with an authentic object, the method note and entry counts; gallery pages with entry points only for categories that exist |
| Essay | One template, hero cropped | Three openings chosen by the image (portrait, landscape, text-led); drop cap; pull quote breaking the measure; captions written per image |
| Footnotes | `[1][2][3]` after the last paragraph | A marker at the sentence that names the source; return link on each note; target highlighted; sources the text never names listed without an invented marker |
| Connected discoveries | Text list | Three doors with type, tradition, title and the reason; essays carry their object, records are set in type |
| Search | Selects, "Query" | The field is the headline; text filters; query echoed in the count; match highlighted; editor-chosen starting points; helpful no-result state |
| App invitation | Boxed card, two buttons | Ruled text section saying plainly that the app has not launched and there is no sign-up form |

## 7. Imagery

Every displayed image is registered in `editorial/images.json` with alt text, credit and licence; the build fails otherwise. Provenance in `content/image-provenance.json`.

- Added three Metropolitan Museum objects, each confirmed `isPublicDomain: true` through the Met collection API: Panathenaic prize amphora 14.130.12, Great Eleusinian Relief 14.130.9, Book of the Dead of Nauny 30.3.31.
- Retired six images, with reasons recorded.
- "Thresholds of the Otherworld" is now text-led: no suitable licensed image was found and Wikimedia Commons was unreachable during the session.
- Captions say what an image is not, where that matters (the Yggdrasil engraving is 1886; the Rök stone is not an illustration of Ragnarök).
- Responsive variants at six widths from `scripts/build_images.py`; real intrinsic dimensions on every `img`.

## 8. Accessibility

`node scripts/m003_verify.mjs` → `_audit/mission003/after/verify-report.json`: **56 of 56 checks pass.**

- axe-core, WCAG 2.0–2.2 A and AA plus best-practice rules: 0 violations on 11 page types at 390 and 1440 px.
- One `h1` per page, no skipped levels; every image has an alt attribute.
- Keyboard: skip link first; closed menu is inert; open menu contains focus; Escape returns focus to the toggle.
- Challenge feedback is carried by text and symbols as well as weight; status is announced through a live region.
- 200% text size at 1280 px: no horizontal scrolling on any page type. No overflow from 320 to 1920 px.
- No standalone touch target under 24 px; primary controls are 44 px.
- Reduced motion honoured. With JavaScript off, no content is hidden.

Not done: testing with a real screen reader, real devices, Safari or Firefox. This is not a WCAG conformance claim.

## 9. Performance

Lighthouse mobile preset (simulated slow 4G, 4× CPU), median of three runs, both builds served by the same local server without compression. `_audit/mission003/perf/`.

| Page | LCP before | LCP after | CLS before | CLS after | Bytes before | Bytes after |
|---|--:|--:|--:|--:|--:|--:|
| Home | 2.03 s | 1.80 s | 0 | 0.003 | 512 KB | 337 KB |
| Essay | 2.18 s | 1.43 s | 0.02 | 0.03 | 359 KB | 276 KB |
| Tradition | 2.70 s | 1.58 s | 0 | 0.02 | 585 KB | 284 KB |
| Search | 2.78 s | 0.90 s | 0.31 | 0.014 | 311 KB | 202 KB |

Mission 002 reported a 3.2 s homepage LCP. Under these conditions the same build measures 2.03 s, so the comparison above is like for like and the 3.2 s figure was not reproduced. What moved the numbers: one stylesheet and one script instead of four and three; subset fonts with metric-matched fallbacks and no font preload, so the lead image is not delayed; responsive images with a preload for the lead. Lighthouse reports SEO 66–69 on the preview only because the preview is deliberately noindex.

## 10. Functional regression

Covered by the same verification run: build, draft exclusion (404), editorial sources absent from the artifact, catalog free of drafts, search, filters, tradition navigation, related discoveries, challenge, discover, legal pages, SEO metadata, og:image, image attribution, sitemap (30 URLs resolve), robots, 33 internal link targets, designed 404.

## 11. Approval gate (changed behaviour)

Mission 002 built all 11 "published" essays into `public/`. All 11 are still `awaiting_pm_signoff`, so:

- The default build writes `preview/`: noindex on every page, `robots.txt` disallows everything, a visible preview notice.
- `--release` writes `public/` with only essays marked `pm_approved`, and stops with exit code 1 if the homepage features depend on unapproved essays. Today it stops and writes nothing.
- A dry run of the release pipeline into a temporary directory (`--assume-approved`, which refuses to write to `public/`) confirms the release artifact builds, is indexable and contains no drafts or sources.
- `public/` and `preview/` are no longer committed. Legacy hand-written pages at the repository root were removed; they pointed at assets that no longer exist.

## 12. Remaining weaknesses

1. Eleven essays of about 300 words. The reading design cannot be judged on long-form until long-form exists.
2. Image quality is uneven: Met studio photography beside Commons snapshots (Janus, Rök stone, the low-resolution Newark Torc).
3. Record pages and record doors are typographic only; no imagery for figures, symbols or places.
4. Tradition identity rests on one tint, one object and one note; the five galleries share a template.
5. No approved app screenshots were found, so the app invitation is text.
6. Fraunces at one optical size: small headings lean on weight, not a text cut.
7. At 1024 px the lead headline runs to five lines.
8. Layout shift of 0.02–0.03 on essay and tradition pages from the font swap.
9. "Today's" features change only when the site is rebuilt.
10. New copy written in this mission (captions, the Object of the Day text, tradition blurbs, interface copy, the app invitation) has had no editorial review.
11. Footnotes are placed by matching the source's name in the text. It is right for the essays checked, but it is a heuristic.
12. No real-device, Safari, Firefox or screen-reader testing.

## 13. Decisions made without PM guidance

1. Treated "published" as not approved and split preview from release (section 11).
2. Replaced the lead, Persephone and Object of the Day images with Met open-access objects and rewrote the Object of the Day around Nauny's papyrus, because the previous image did not show the scene.
3. Removed the hero from "Thresholds of the Otherworld".
4. Removed sticky navigation; moved Support to the footer; added an Essays index page and a 404 page.
5. Kept the three typefaces; added italics; dropped font preloads.
6. Did not use the app icon in the masthead; it appears in the invitation and as the favicon.
7. Removed legacy root HTML, `public/` from version control and the Mission 002 one-off scripts.
8. Did not push the branch.

## 14. Release blockers

1. PM sign-off on 11 essays and on the new copy.
2. Production host must serve the release artifact only. The document-root question from Mission 002 is unresolved and untouched; `public/` is now a build output, so hosting needs a build or sync step.
3. Editorial check of the three new object records against the museum pages.
4. Cross-browser and assistive-technology testing.
