# Mythos Learn

Editorial companion for the Mythos app (in development).

## Deployable artifact (Mission 002+)

The **public site** is built into `public/`.

```bash
python3 scripts/build_site.py
python3 scripts/serve_public.py
```

Open http://127.0.0.1:8765/

Editorial sources live in `editorial/` and are **not** copied into `public/`.

Local draft preview (not for production):

```bash
python3 scripts/preview_editorial.py
```

## Branches

- `mission/001-extraordinary-foundation` — Mission 001 milestone (draft PR #1)
- `mission/002-from-functional-to-exceptional` — Mission 002 improvements (depends on Mission 001)

Do not merge to `main` until Product Management authorizes release.

**Release note:** Production static hosting should serve the `public/` directory (or an equivalent sync of that tree only). Serving the entire repository root would expose editorial source files.

## Stack

Static HTML/CSS/JS. Python build for templates, validation, and catalog generation. No paid CMS/database.
