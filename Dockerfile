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
# Only generated pages are web-accessible. Keep the handler outside /srv.
FROM python:3.12-slim
ENV PORT=8080
WORKDIR /srv
COPY --from=build /src/public/ /srv/
COPY --from=build /src/scripts/serve.py /opt/serve.py
RUN useradd --create-home --uid 10001 app
USER app
EXPOSE 8080
CMD ["python3", "/opt/serve.py", "--dir", "/srv", "--bind", "0.0.0.0"]
