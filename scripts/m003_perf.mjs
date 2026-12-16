// Lighthouse lab runs (mobile preset: simulated slow 4G, 4x CPU). Median of N runs per URL.
// Usage: node scripts/m003_perf.mjs <label> <baseUrl> [runs]
import { spawnSync } from 'child_process';
import { chromium } from 'playwright';
import fs from 'fs';
import path from 'path';
const [label, base, runsArg] = process.argv.slice(2);
const runs = +(runsArg || 3);
const out = path.join(process.cwd(), '_audit/mission003/perf');
fs.mkdirSync(out, { recursive: true });
const urls = { home: '/', essay: '/articles/athena-and-the-olive.html', gallery: '/explore/greek.html', search: '/search.html' };
const med = (a) => [...a].sort((x, y) => x - y)[Math.floor(a.length / 2)];
const result = { label, base, runs, conditions: 'Lighthouse mobile preset, simulated throttling (150 ms RTT, 1.6 Mbps, 4x CPU), headless Chromium, localhost, no compression (python http.server)', pages: {} };
for (const [name, u] of Object.entries(urls)) {
  const rows = [];
  for (let i = 0; i < runs; i++) {
    const tmp = path.join(out, `_${label}-${name}-${i}.json`);
    const r = spawnSync('node_modules/.bin/lighthouse', [base + u, '--quiet', '--only-categories=performance,accessibility,best-practices,seo', '--output=json', `--output-path=${tmp}`, '--chrome-flags=--headless=new --no-sandbox'], { encoding: 'utf8', env: { ...process.env, CHROME_PATH: chromium.executablePath() } });
    if (r.status !== 0 || !fs.existsSync(tmp)) { console.error('lighthouse failed', name, r.stderr.slice(0, 300)); continue; }
    const j = JSON.parse(fs.readFileSync(tmp, 'utf8'));
    const a = j.audits;
    rows.push({ perf: Math.round(j.categories.performance.score * 100), a11y: Math.round(j.categories.accessibility.score * 100), bp: Math.round(j.categories['best-practices'].score * 100), seo: Math.round(j.categories.seo.score * 100), lcp: Math.round(a['largest-contentful-paint'].numericValue), fcp: Math.round(a['first-contentful-paint'].numericValue), cls: +a['cumulative-layout-shift'].numericValue.toFixed(3), tbt: Math.round(a['total-blocking-time'].numericValue), si: Math.round(a['speed-index'].numericValue), bytes: a['total-byte-weight'].numericValue, requests: a['network-requests'].details.items.length, fontBytes: a['network-requests'].details.items.filter((x) => x.resourceType === 'Font').reduce((n, x) => n + x.transferSize, 0), imageBytes: a['network-requests'].details.items.filter((x) => x.resourceType === 'Image').reduce((n, x) => n + x.transferSize, 0), lcpElement: a['largest-contentful-paint-element']?.details?.items?.[0]?.items?.[0]?.node?.snippet?.slice(0, 90) });
    fs.unlinkSync(tmp);
  }
  if (!rows.length) continue;
  const m = {}; for (const k of Object.keys(rows[0])) m[k] = typeof rows[0][k] === 'number' ? med(rows.map((r) => r[k])) : rows[0][k];
  result.pages[name] = { median: m, lcpRuns: rows.map((r) => r.lcp) };
  console.log(label, name, JSON.stringify(m));
}
fs.writeFileSync(path.join(out, `${label}.json`), JSON.stringify(result, null, 2));
