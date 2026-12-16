# syntax=docker/dockerfile:1

# ---- build ---------------------------------------------------------------
# Generates the release artifact. scripts/build_site.py refuses to write
# public/ unless every essay is pm_approved, so an unapproved tree fails here
# rather than shipping to production.
FROM python:3.12-slim AS build
WORKDIR /src
COPY . .
RUN python3 scripts/build_site.py --release \
    && test -f public/index.html \
    && test -f public/robots.txt \
    && test -f public/sitemap.xml

# ---- runtime -------------------------------------------------------------
# Only the generated artifact is copied: no editorial/, scripts/, content/,
# drafts or repository docs reach the container.
FROM python:3.12-slim
ENV PORT=8080
WORKDIR /srv
COPY --from=build /src/public/ /srv/
RUN useradd --create-home --uid 10001 app
USER app
EXPOSE 8080
# python:3.12-slim ships no /etc/mime.types, so http.server would label .webp
# and .woff2 as application/octet-stream. Register them before serving.
CMD ["python3", "-c", "import functools,http.server,mimetypes,os; [mimetypes.add_type(t,e) for e,t in {'.webp':'image/webp','.avif':'image/avif','.woff2':'font/woff2','.woff':'font/woff'}.items()]; http.server.ThreadingHTTPServer(('0.0.0.0',int(os.getenv('PORT','8080'))),functools.partial(http.server.SimpleHTTPRequestHandler,directory='/srv')).serve_forever()"]