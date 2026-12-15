# Mythos Learn — design system

Mission 003. A journal published by a museum.

## Principles

1. Lead with one question and one authentic object. The headline is the intellectual hook; the image is the emotional one.
2. Text sits on paper, never on a photograph.
3. Rules, not boxes. No cards, no shadows, no rounded corners (the app icon excepted).
4. One dark field per page, for the object.
5. Every image states what it is, where it is held and its licence. If no honest image exists, set the page in type.
6. The interface does not explain itself.

## Tokens (`css/tokens.css`)

| Group | Values |
|---|---|
| Paper | `--paper #f3eee6`, `--paper-2 #e9e1d3` |
| Ink | `--ink #191613`, `--ink-2 #3a342c`, `--muted #5d5448`, `--rule #cfc5b4` |
| Accent | `--accent #8a2f1f` (oxide): numerals, note markers, progress |
| Night | `--night #14110f`, `--night-ink #f1eadf`, `--night-muted #bdb2a1` |
| Gallery tints | Greek `#a4471c` terracotta, Roman `#7a2836` porphyry, Norse `#3f5350` slate, Egyptian `#1f6a5c` faience, Celtic `#6b5a1e` old gold. Set by `data-tradition`; used for a label, a rule and a hover, never as a background |
| Spacing | `--s-1` to `--s-9`: 4, 8, 12, 16, 24, 32, 48, 64, 96 px. `--gutter`, `--section` are fluid |
| Layout | `--page 86rem`, `--measure 39rem`, `--tap 2.75rem` |
| Motion | `--fast 160ms`, `--slow 420ms`, one easing curve |

## Type

| Role | Face | Setting |
|---|---|---|
| Wordmark | Fraunces 400, "Learn" in italic 360 | 32–54px, tracking −0.03em |
| Lead headline | Fraunces 350 | `--t-hero` 38–84px, line-height 0.98, one italic word |
| Page titles | Fraunces 350 | `--t-giant` 48–128px for galleries and indexes; `--t-h1` for essays |
| Small headings | Fraunces 430–460 | weight compensates for the single optical size |
| Introductions | Source Serif 4 | `--t-lede` 19–22px, line-height 1.45 |
| Body | Source Serif 4 | 18–20px, line-height 1.68, 39rem measure, old-style figures |
| Pull quotes | Fraunces italic 360 | 26–40px, outdented at wide widths |
| Labels | IBM Plex Sans 500 | 11px capitals, tracking 0.14em, lining figures |
| Metadata, captions | IBM Plex Sans 400 | 13px |

Fonts are SIL OFL 1.1, self-hosted in `assets/fonts`, built by `scripts/build_fonts.py`. Core and extended subsets are split by `unicode-range`. Do not add a family.

## Components (`css/components.css`)

- **Masthead**: strapline, ink rule, wordmark and four links, hairline. Not sticky.
- **Mobile menu**: full-screen overlay; numbered display-type links; current page in italic with "You are here".
- **`.go`**: the action style. Sans 15px on a rule with an arrow that moves 4px on hover. `.btn` exists for a single solid action and is not used on the homepage.
- **`.sec-head`**: heading left, link or note right, on an ink rule.
- **`.entry`**: ruled row with optional square thumbnail, label, title, summary, minutes.
- **`.door`**: connected discovery. Label (type and tradition), title, the reason, then an object image for essays or the kind set in italic for records.
- **`.tombstone`**: museum label as ruled label/value rows. Order: object, date, culture, medium, size, collection, image rights.
- **`.cap`**: caption on the text column with the credit as its own quieter line.
- **`.invite`**: the app invitation, ruled, with text links.

## States

| State | Treatment |
|---|---|
| Hover | Underline draws in on titles; arrow travels; images scale by 2–5% |
| Focus | 2px `--focus` outline with 3px offset on everything interactive |
| Active | Opacity or 1px shift |
| Current | Underline and weight in the navigation; italic in the mobile menu |
| Selected filter | Ink colour, weight 500, underline |
| Disabled (answered) | Muted text; the correct row keeps ink, an inset bar and "✓ Correct answer"; a wrong pick is struck through with "✕ Your answer" |
| Loading / error | Search status line in words |
| Reduced motion | All transitions and animations cut to an instant |

## Page compositions (`css/pages.css`)

- **Home**: lead split 5/7 (image first and full-bleed on phones) → one feature with four entries in type → night object band with label → tinted challenge → galleries as a large type list → invitation.
- **Essay**: opening chosen by the image: portrait beside the title, landscape beneath it, or text-led with a 128px title. Drop cap, pull quote, notes, doors.
- **Gallery**: name at 128px beside the lead object, method note on a tinted rule, entry points only for categories with content.
- **Search**: the field is the page headline; filters are text; results reuse `.entry`.

## Imagery

Register every image in `editorial/images.json` (alt, object, date, culture, credit, licence, source). Masters live in `media/masters`; `scripts/build_images.py` writes variants to `assets/img`. Lead images are tight detail crops; record and essay views show the whole object. Give phones their own crop where the desktop one fails.

## Do not

Add card grids, badges, gradients over photographs, sticky bars, pop-ups, streaks, counters, invented statistics, or a fourth typeface.
