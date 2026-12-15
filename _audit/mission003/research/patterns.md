# Mission 003 research — search, object labels, reading, quizzes

Inspected 2026-12-16 as rendered pages (Playwright, desktop 1440×900 and mobile 390×844, screenshots opened and read). 28 rows rendered at least partly; 10 URLs blocked. Nothing was clicked: no consent buttons, no quiz "Start". "(sub)" marks a substitute for a blocked site.

| # | URL | Rendered | Type measured | Observation | Application to Mythos Learn |
|---|---|---|---|---|---|
| 1 | metmuseum.org/art/collection/search?q=athena | d+m | Inter 39/46.8 | "1-42 of 467 results for athena"; cards of title, culture, date; mobile sticky Filter bar | Echo the query in the count line; three-line result anatomy |
| 2 | metmuseum.org/art/collection/search/251476 | d+m | Austin 39/46.8; Inter 16/25.6 | ~35/65 split; "Public Domain" directly under the image; details as label/value lines | Licence line directly under the image |
| 3 | clevelandart.org/art/collection/search?search=athena | d+m (desktop thumbs not loaded) | Roboto Serif 62/68.5 | The query is the page headline, set large in serif inside the input with a heavy underline; reset link | Make the search field the page's serif headline; one reset control |
| 4 | clevelandart.org/art/1916.992 | d+m (desktop image blank) | — | Hairline-ruled two-column tombstone; plain-language reuse sentence | Hairline-ruled label rows; plain-language rights |
| 5 | harvardartmuseums.org/collections?q=athena | d+m | NeutralBP 36/40 | Heavy-bordered input, "Showing 12 of 1,627 objects"; grey type label under titles | Grey type label on each result |
| 6 | harvardartmuseums.org/collections/object/287968 | d+m | Neutral 30/36 | Photo credit directly under the image; label/value pairs stack on mobile | Credit immediately under the image |
| 7 | rijksmuseum.nl/en/collection/search?query=athena + one object | d+m (dimmed behind cookie panel) | RijksText 23.3/29.7 | Text-free mosaic tiles; object page gives the image a full dark viewport | Dark field for the object; avoid text-free result tiles |
| 8 | collections.vam.ac.uk/search/?q=athena + /item/O91003/ | d+m (mostly behind consent modal) | Spiller 41/52 | Small-caps letterspaced labels with rules | Letterspaced caps for label terms |
| 9 | vam.ac.uk/collections/search/?q=athena | 404 page | Spiller 23/28 | 404 shows an apt collection object with its real label | Give error and empty states real content |
| 10 | getty.edu/art/collection/search?q=athena (sub) | d+m | Graphik | Mobile reduces to input, count and one Filters link | Keep mobile filters compact |
| 11 | getty.edu/art/collection/object/103V32 (sub) | partial (image did not load) | Graphik | Rights block states text and image licences separately | State image rights per image |
| 12 | collections.artsmia.org/search/athena + /art/3955 (sub) | d+m | MiaGrotesk 27.1/36.6 | "showing 9 results matching athena"; matched word highlighted in the title; thumbnail-left rows on mobile | Highlight the matched term; thumbnail-left rows |
| 13 | art.thewalters.org/search/?query=athena (sub) | d+m (query not applied: empty state) | Milo 20/24 | Empty state offers a "Were you looking for…" panel of links | Suggestion panel on the empty and no-result states |
| 14 | nga.gov/ + one object page | home d+m; object mobile only (desktop 403) | Empirica 56/67; Mallory 18/27 | One plain sentence of licence directly under the image | Plain-sentence licence |
| 15 | publicdomainreview.org/search/?q=myth | partial (rows did not render) | Alegreya 32/36.8 | "You might also be interested in…" jump to the matching theme | Tradition pages appear as results |
| 16 | publicdomainreview.org/essay/philip-sidney-and-the-extreme-disgraces-of-the-parenthesis/ | d+m | body 19.6/32.4 at 665px | Single serif column at ~1.65; images wider than the text | Confirms the reading measure |
| 17 | wellcomecollection.org/stories + one story | d+m (dimmed behind cookie banner) | — | Format tag per story; "Part of" link | Kind and tradition in the essay kicker |
| 18 | edwardtufte.github.io/tufte-css/ | d+m | et-book 21/30 at 693px; bg rgb(255,255,248) | Margin sidenotes on desktop; inline toggle on mobile; ink-coloured underlined links | Ink-coloured underlined links; notes kept simple on mobile |
| 19 | gwern.net/sidenote | d+m | Source Serif 4 50/57.5 | Floating utilities overlap the title on mobile | Keep floating utilities off mobile |
| 20 | en.m.wikipedia.org/wiki/Athena (+ #cite_note-1) | d+m | body 16/26.4 | Target note highlighted; each note starts with a return link | Return link on every note; highlight the targeted note |
| 21 | britannica.com/topic/Athena-Greek-mythology | d+m | Georgia 18/28.8 at 1028px | Widgets before the first paragraph; over-long lines | Avoid both |
| 22 | theoi.com/ + /Olympios/Athena.html | d+m | Gotham 14/20 | Useful name table and at-a-glance box; 14px body, watermarks and ads | Aliases and sources as a label on record pages; avoid the density |
| 23 | mythopedia.com/ + /topics/athena/ | d+m | 101/101; 76/76 | Kicker, large name; caption ends in institution / photographer / licence; empty ad boxes | Three-part credit; no placeholder boxes |
| 24 | perseus.tufts.edu/hopper/ | d+m (overflows at 390px) | Lucida Grande 13px | Three example queries under the search box | Example queries as the placeholder hint |
| 25 | worldhistory.org/mythology/ + /athena/ | d+m | 18/28.8 at 780px | Caption with licence; fundraising, video and ads interrupt reading | Nothing interrupts the essay |
| 26 | britannica.com/quiz/browse + one quiz | browse mobile only; quiz d+m | Georgia 28–30 | Start card with question count and a timer toggle; no answer states visible without clicking | No timers or scores |
| 27 | my.uscis.gov/en/prep/test/civics/view (sub) | d+m | Merriweather 40/40 | Intro states scope in one sentence | One sentence of context is enough |
| 28 | design-system.service.gov.uk/components/radios/ (sub) | d+m | GDS Transport 19/25 | Large targets, nothing pre-selected | Large answer targets; state shown with icon and text, not colour alone |

## Blocked or failed

artic.edu (403), wellcomecollection.org search (403), europeana.eu (403), collection.cooperhewitt.org (403), smarthistory.org (403), nytimes.com news quiz (403), theguardian.com quiz (consent wall), nga.gov desktop object pages (403), britannica.com/quiz/browse desktop (403), one guessed BBC Bitesize URL (404).

**Gap:** no reference showed a live quiz question or any selected, correct or incorrect state. The Daily Challenge feedback states were designed from accessibility principles, not from an observed reference.

## Most transferable patterns

1. Search field as headline, query echoed in the count (Cleveland, Met, Harvard, Mia).
2. Filters that stay compact on mobile (Getty, Met, Walters).
3. Helpful empty and error states (Perseus, Walters, PDR, V&A).
4. Result row anatomy: type label, title with the match highlighted, one line of context (Mia, Harvard, Met).
5. Museum label order as hairline-ruled label/value rows (Cleveland, Met, Harvard).
6. Image first, rights adjacent (Met, NGA, Harvard, Mia).
7. Reading column 650–700px with return links on notes (Tufte CSS, PDR, Wikipedia).
8. Scholarly apparatus without the clutter that surrounds it on the subject peers (Theoi, Mythopedia, World History Encyclopedia, Britannica).
