# Mission 003 — baseline visual diagnosis

The Mission 002 build (`91f8398`) reviewed in headless Chromium on 2026-12-16 at 320, 375, 390, 430, 768, 1024, 1440 and 1920 px, as if it were an outside agency's work. Screenshots: `baseline/`. Ranked by visitor impact. Twenty-five findings; none was added to reach a number.

| # | Weakness | Evidence |
|--:|---|---|
| 1 | The lead image is cropped so that Athena has no head on a phone. | `baseline/home-390.png` |
| 2 | The article hero at desktop shows only a raised arm and a helmet crest. | `baseline/article-1440.png` |
| 3 | The lead image for an essay on classical Athens is a nineteenth-century rooftop statue in Vienna against a blue sky. Emotional hook and subject do not match. | `baseline/home-1440.png` |
| 4 | Object of the Day describes a weighing of the heart, but the sheet shown (Papyrus of Ani, sheet 12) has no scales in it. | `baseline/object-1440.png` |
| 5 | An essay on medieval Irish literature is illustrated with the Gundestrup plate, which the essay itself says to keep separate. The same file doubles as the Celtic tradition image. | `content/image-provenance.json` |
| 6 | The Greek tradition image is an out-of-focus gallery snapshot; the Roman one is a tourist photograph with scaffolding. | `baseline/tradition-1440.png` |
| 7 | Homepage content sits at opacity 0 until a scroll observer fires. "Five doorways" and "From the archive" are blank without JavaScript and in a fast scroll. | `baseline/home-1440-full.png` |
| 8 | The article figure breaks the grid: it bleeds off the left edge and its caption touches the viewport edge. | `baseline/article-1440-full.png`, `baseline/article-390.png` |
| 9 | Every heading is Fraunces at weight 650. No italic exists in the font files, so emphasis is synthesised. Type is acceptable, not a signature. | `css/fonts.css` at `91f8398` |
| 10 | The masthead is an app icon beside "Mythos / Learn · living archive" at 19px. It reads as product chrome, not a publication. | `baseline/home-1440.png` |
| 11 | The homepage is one pattern repeated: full-width rule, heading, block, five times. No change of scale or tone. | `baseline/home-1440-full.png` |
| 12 | The tradition hub is five identical bordered boxes with no imagery. | `baseline/explore-1440.png` |
| 13 | The challenge question is set as a bold full-width headline over boxed answers. Feedback is mostly a pink or green tint, and answering scrolls the page. | `baseline/challenge-after-wrong-1440.png` |
| 14 | "Discover something new" is a full-width black bar that looks like a primary purchase button. | `baseline/home-1440-full.png` |
| 15 | The interface explains itself to the visitor: "Wonder first — then follow the sources", "Formal PM production sign-off is tracked separately", "no fake randomness, no empty categories", "No fake subscribe success states", "Unapproved drafts are excluded". | homepage and search copy |
| 16 | Footnote markers `[1] [2] [3]` are appended together after the last paragraph. Notes have no return links and are numbered twice ("1. [1]"). | `baseline/article-sources-1440.png` |
| 17 | Connected discoveries is a plain text list with no image, no type distinction and little hierarchy. | `baseline/article-connected-1440.png` |
| 18 | The mobile menu is a bordered "Menu" box that drops a partial sheet over the page. It does not show the current location. | `baseline/nav-open-390.png` |
| 19 | Search uses default selects, a field labelled "Query" and undifferentiated result rows. Layout shift on load measured 0.31. | `baseline/search-results-1440.png`, `perf/before-m002.json` |
| 20 | The sticky header takes 68px of every screen for four links. | all baseline captures |
| 21 | Legal pages use a different hand-written header, with a "Get the app" link to an anchor that does not exist. | `baseline/legal-1440.png` |
| 22 | Images declare fixed width and height that are not their real dimensions. | `scripts/build_site.py` at `91f8398` |
| 23 | 236 KB of fonts load on every page: full variable files, no subsetting. | `perf/before-m002.json` |
| 24 | "Continue in Mythos" is a boxed card with two heavy buttons, the most button-like thing on a reading site. | `baseline/home-1440-full.png` |
| 25 | The object label is written as sentences ("Holding institution: … Canonical reference: …") and the credit repeats "public domain" twice. | `baseline/object-1440.png` |
