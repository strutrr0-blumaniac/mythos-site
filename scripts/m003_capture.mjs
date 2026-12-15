// Mission 003 evidence capture. Usage: node scripts/m003_capture.mjs <outDirName> [baseUrl]
// Captures the same viewports and states before and after so comparisons are like-for-like.
import { chromium } from 'playwright';
import fs from 'fs';
import path from 'path';

const outName = process.argv[2] || 'after';
const base = process.argv[3] || 'http://127.0.0.1:8765';
const only = process.argv[4] ? process.argv[4].split(',') : null;
const out = path.join(process.cwd(), '_audit/mission003', outName);
fs.mkdirSync(out, { recursive: true });

const widths = [320, 375, 390, 430, 768, 1024, 1440, 1920];
const heightFor = (w) => (w <= 430 ? 844 : w === 768 ? 1024 : w === 1024 ? 768 : w === 1440 ? 900 : 1080);
const pages = [
  ['home', '/'],
  ['article', '/articles/athena-and-the-olive.html'],
  ['explore', '/explore/index.html'],
  ['tradition', '/explore/greek.html'],
  ['search', '/search.html'],
  ['entity', '/entities/entity-maat.html'],
  ['legal', '/privacy.html'],
];
const want = (n) => !only || only.includes(n);
const browser = await chromium.launch();
const log = { overflow: [], console: [] };

async function settle(page) {
  // walk the page so lazy images and scroll reveals resolve before a full-page capture
  await page.evaluate(async () => {
    const step = window.innerHeight * 0.8;
    for (let y = 0; y < document.documentElement.scrollHeight; y += step) {
      window.scrollTo(0, y);
      await new Promise((r) => setTimeout(r, 60));
    }
    window.scrollTo(0, 0);
    await document.fonts.ready;
  });
  await page.waitForTimeout(250);
}

for (const w of widths) {
  const ctx = await browser.newContext({ viewport: { width: w, height: heightFor(w) }, deviceScaleFactor: w <= 430 ? 2 : 1 });
  const page = await ctx.newPage();
  page.on('console', (m) => { if (m.type() === 'error') log.console.push(`${w} ${m.text()}`); });
  for (const [name, url] of pages) {
    if (!want(name)) continue;
    await page.goto(base + url, { waitUntil: 'networkidle' });
    await page.evaluate(() => document.fonts.ready);
    await page.screenshot({ path: path.join(out, `${name}-${w}.png`) });
    const sw = await page.evaluate(() => document.documentElement.scrollWidth);
    if (sw > w) log.overflow.push({ page: name, width: w, scrollWidth: sw });
    if ([390, 768, 1440].includes(w) && ['home', 'article', 'tradition', 'explore'].includes(name)) {
      await settle(page);
      await page.screenshot({ path: path.join(out, `${name}-${w}-full.png`), fullPage: true });
    }
  }
  if ([390, 1440].includes(w)) {
    // article reading section + sources/connected
    if (want('article')) {
      await page.goto(base + '/articles/athena-and-the-olive.html', { waitUntil: 'networkidle' });
      const prose = page.locator('article.prose, .prose').first();
      const h2 = prose.locator('h2').first();
      await h2.evaluate((el) => window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - 220));
      await page.waitForTimeout(200);
      await page.screenshot({ path: path.join(out, `article-reading-${w}.png`) });
      await page.locator('.sources').first().evaluate((el) => window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - 60));
      await page.waitForTimeout(200);
      await page.screenshot({ path: path.join(out, `article-sources-${w}.png`) });
      const rel = page.locator('.related, .connected').first();
      await rel.evaluate((el) => window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - 60));
      await page.waitForTimeout(200);
      await page.screenshot({ path: path.join(out, `article-connected-${w}.png`) });
    }
    if (want('home')) {
      await page.goto(base + '/', { waitUntil: 'networkidle' });
      await page.locator('#object').evaluate((el) => window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - 20));
      await page.waitForTimeout(350);
      await page.screenshot({ path: path.join(out, `object-${w}.png`) });
      await page.locator('#challenge').evaluate((el) => window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - 20));
      await page.waitForTimeout(350);
      await page.screenshot({ path: path.join(out, `challenge-before-${w}.png`) });
      await page.locator('.challenge-choice[data-choice="a"]').click();
      await page.waitForTimeout(450);
      await page.screenshot({ path: path.join(out, `challenge-after-wrong-${w}.png`) });
      await page.reload({ waitUntil: 'networkidle' });
      await page.locator('#challenge').evaluate((el) => window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - 20));
      await page.locator('.challenge-choice[data-choice="b"]').click();
      await page.waitForTimeout(450);
      await page.screenshot({ path: path.join(out, `challenge-after-${w}.png`) });
    }
    if (want('search')) {
      await page.goto(base + '/search.html', { waitUntil: 'networkidle' });
      await page.screenshot({ path: path.join(out, `search-initial-${w}.png`) });
      await page.fill('#q', 'olive');
      await page.waitForTimeout(300);
      await page.screenshot({ path: path.join(out, `search-results-${w}.png`) });
      await page.fill('#q', 'zzz-nope');
      await page.waitForTimeout(300);
      await page.screenshot({ path: path.join(out, `search-empty-${w}.png`) });
    }
  }
  if (w <= 430 && want('nav')) {
    await page.goto(base + '/', { waitUntil: 'networkidle' });
    await page.click('.nav-toggle');
    await page.waitForTimeout(450);
    await page.screenshot({ path: path.join(out, `nav-open-${w}.png`) });
  }
  await ctx.close();
}
// landscape phone
if (want('home')) {
  const ctx = await browser.newContext({ viewport: { width: 844, height: 390 }, deviceScaleFactor: 2 });
  const page = await ctx.newPage();
  await page.goto(base + '/', { waitUntil: 'networkidle' });
  await page.screenshot({ path: path.join(out, 'home-landscape-844x390.png') });
  await page.goto(base + '/articles/athena-and-the-olive.html', { waitUntil: 'networkidle' });
  await page.screenshot({ path: path.join(out, 'article-landscape-844x390.png') });
  await ctx.close();
}
fs.writeFileSync(path.join(out, 'capture-log.json'), JSON.stringify(log, null, 2));
console.log(JSON.stringify(log, null, 2));
await browser.close();
