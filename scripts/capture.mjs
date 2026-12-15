import { chromium } from 'playwright';
import fs from 'fs';
import path from 'path';

const base = 'http://127.0.0.1:8765';
const outDir = path.join(process.cwd(), 'screenshots');
fs.mkdirSync(outDir, { recursive: true });
const widths = [375, 390, 768, 1440, 1920];
const pages = [
  { name: 'home', url: '/' },
  { name: 'article', url: '/articles/athena-and-the-olive.html' },
  { name: 'explore', url: '/explore/greek.html' },
  { name: 'search', url: '/search.html' },
];
const browser = await chromium.launch();
const report = { started: new Date().toISOString(), results: [], a11y: [], perf: [], search: null, mobileNav: null };

for (const w of widths) {
  const context = await browser.newContext({ viewport: { width: w, height: w < 800 ? 812 : 900 }, deviceScaleFactor: 1 });
  const page = await context.newPage();
  for (const p of pages) {
    const started = Date.now();
    const resp = await page.goto(base + p.url, { waitUntil: 'networkidle' });
    const file = `${p.name}-${w}.png`;
    await page.screenshot({ path: path.join(outDir, file), fullPage: false });
    report.results.push({ page: p.name, width: w, status: resp.status(), ms: Date.now() - started, file: `screenshots/${file}` });
  }
  await context.close();
}

{
  const context = await browser.newContext({ viewport: { width: 1280, height: 800 } });
  const page = await context.newPage();
  await page.goto(base + '/search.html', { waitUntil: 'networkidle' });
  await page.fill('#q', 'olive');
  await page.waitForTimeout(400);
  report.search = {
    query: 'olive',
    statusText: await page.locator('#search-status').innerText(),
    resultCount: await page.locator('#search-results li').count(),
  };
  await page.screenshot({ path: path.join(outDir, 'search-olive-1280.png') });
  await context.close();
}

{
  const context = await browser.newContext({ viewport: { width: 390, height: 844 } });
  const page = await context.newPage();
  await page.goto(base + '/', { waitUntil: 'networkidle' });
  const toggleVisible = await page.locator('.nav-toggle').isVisible();
  await page.click('.nav-toggle');
  report.mobileNav = {
    toggleVisible,
    navOpen: await page.locator('.primary-nav.is-open').isVisible(),
    links: await page.locator('.primary-nav.is-open a').count(),
  };
  await page.screenshot({ path: path.join(outDir, 'home-390-nav-open.png') });
  await context.close();
}

{
  const context = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  const page = await context.newPage();
  await page.goto(base + '/', { waitUntil: 'networkidle' });
  report.a11y.push({
    skipLink: await page.locator('.skip-link').count(),
    h1: await page.locator('h1').count(),
    main: await page.locator('main#main').count(),
    imagesMissingAltAttr: await page.locator('img:not([alt])').count(),
  });
  const perf = await page.evaluate(() => {
    const nav = performance.getEntriesByType('navigation')[0];
    const resources = performance.getEntriesByType('resource');
    const total = resources.reduce((s, r) => s + (r.transferSize || 0), 0);
    const largest = resources
      .map(r => ({ name: r.name.split('/').slice(-2).join('/'), transferSize: r.transferSize || 0 }))
      .sort((a, b) => b.transferSize - a.transferSize)
      .slice(0, 8);
    return {
      domContentLoaded: Math.round(nav.domContentLoadedEventEnd),
      loadEvent: Math.round(nav.loadEventEnd),
      transferTotalApprox: total,
      largest,
    };
  });
  report.perf.push({ page: 'home', ...perf });
  await context.close();
}

fs.writeFileSync(path.join(outDir, 'test-report.json'), JSON.stringify(report, null, 2));
console.log(JSON.stringify(report, null, 2));
await browser.close();
