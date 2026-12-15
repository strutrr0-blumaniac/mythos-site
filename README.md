# Mythos Learn

Editorial marketing and learning companion for the Mythos app (in development), served at https://mythoslearn.com via Porkbun Secure Static Hosting.

Static HTML/CSS/JS — no paid infrastructure. Pushes to `main` redeploy automatically.

## Local preview

```bash
python3 -m http.server 8080
```

Open http://127.0.0.1:8080

## Rebuild generated pages

After editing `content/articles.json`:

```bash
python3 scripts/build_site.py
```

## Branch policy (Mission 001)

Development for Mission 001 lives on `mission/001-extraordinary-foundation`. Do not merge to `main` until the Product Manager authorizes release.
