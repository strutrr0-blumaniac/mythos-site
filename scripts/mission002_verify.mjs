import { chromium } from 'playwright';
import AxeBuilder from '@axe-core/playwright';
import fs from 'fs';
import path from 'path';
import { spawn } from 'child_process';

const base = 'http://127.0.0.1:8765';
const out = path.join(process.cwd(), '_audit/mission002/after');
fs.mkdirSync(out, { recursive: true });
const widths = [375, 390, 768, 1440, 1920];
const browser = await chromium.launch();
const report = { interactions: {}, screenshots: [], axe: {}, draftProtection: {} };

for (const w of widths) {
  const ctx = await browser.newContext({ viewport: { width: w, height: w < 800 ? 844 : 900 } });
  const page = await ctx.newPage();
  for (const [name, url] of [
    ['home', '/'],
    ['article', '/articles/athena-and-the-olive.html'],
    ['tradition', '/explore/greek.html'],
    ['search', '/search.html'],
    ['object', '/#object'],
  ]) {
    await page.goto(base + (url.startsWith('/#') ? '/' : url), { waitUntil: 'networkidle' });
    if (url.startsWith('/#')) await page.locator(url.slice(1)).scrollIntoViewIfNeeded();
    const file = `${name}-${w}.png`;
    await page.screenshot({ path: path.join(out, file), fullPage: false });
    report.screenshots.push(file);
  }
  if (w === 390) {
    await page.goto(base + '/', { waitUntil: 'networkidle' });
    await page.click('.nav-toggle');
    await page.screenshot({ path: path.join(out, 'nav-open-390.png') });
    await page.goto(base + '/', { waitUntil: 'networkidle' });
    await page.screenshot({ path: path.join(out, 'home-390-full.png'), fullPage: true });
  }
  if (w === 1440) {
    await page.goto(base + '/', { waitUntil: 'networkidle' });
    await page.screenshot({ path: path.join(out, 'home-1440-full.png'), fullPage: true });
  }
  await ctx.close();
}

// Interactions
{
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 900 } });
  const page = await ctx.newPage();
  await page.goto(base + '/', { waitUntil: 'networkidle' });
  // challenge before
  await page.locator('#challenge').scrollIntoViewIfNeeded();
  await page.screenshot({ path: path.join(out, 'challenge-before.png') });
  await page.locator('.challenge-choice[data-choice="b"]').click();
  await page.waitForTimeout(200);
  report.interactions.challengeStatus = await page.locator('#challenge-status').innerText();
  report.interactions.revealVisible = await page.locator('#challenge-reveal').isVisible();
  await page.screenshot({ path: path.join(out, 'challenge-after.png') });
  // discover
  await page.locator('#discover-btn').click();
  report.interactions.discoverHtml = await page.locator('#discover-result').innerHTML();
  await page.screenshot({ path: path.join(out, 'discover-result.png') });
  // object
  await page.locator('#object').scrollIntoViewIfNeeded();
  await page.screenshot({ path: path.join(out, 'object-of-day.png') });
  // search empty + results
  await page.goto(base + '/search.html', { waitUntil: 'networkidle' });
  await page.fill('#q', 'zzz-nope');
  await page.waitForTimeout(200);
  report.interactions.searchEmpty = await page.locator('#search-status').innerText();
  await page.screenshot({ path: path.join(out, 'search-empty.png') });
  await page.fill('#q', 'olive');
  await page.waitForTimeout(200);
  report.interactions.searchOlive = await page.locator('#search-status').innerText();
  await page.selectOption('#filter-tradition', 'Greek');
  await page.waitForTimeout(150);
  report.interactions.searchFiltered = await page.locator('#search-status').innerText();
  await page.screenshot({ path: path.join(out, 'search-olive.png') });
  // keyboard nav smoke
  await page.goto(base + '/', { waitUntil: 'networkidle' });
  await page.keyboard.press('Tab');
  report.interactions.skipOrFocus = await page.evaluate(() => document.activeElement?.className || document.activeElement?.tagName);
  // related why present
  await page.goto(base + '/articles/athena-and-the-olive.html', { waitUntil: 'networkidle' });
  report.interactions.relatedWhyCount = await page.locator('.related-list .why').count();
  report.interactions.footnotes = await page.locator('.footnotes li').count();
  // draft protection from browser
  report.draftProtection.draft = (await page.goto(base + '/articles/drafts/poseidon-of-the-shore.html')).status();
  report.draftProtection.editorial = (await page.goto(base + '/editorial/articles.json')).status();
  report.draftProtection.articlesJson = (await page.goto(base + '/content/articles.json')).status();
  await ctx.close();
}

// axe on key pages
for (const [name, url] of [['home','/'],['article','/articles/athena-and-the-olive.html'],['search','/search.html']]) {
  const ctx = await browser.newContext();
  const page = await ctx.newPage();
  await page.goto(base + url, { waitUntil: 'networkidle' });
  const results = await new AxeBuilder({ page }).withTags(['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']).analyze();
  report.axe[name] = {
    violations: results.violations.map(v => ({ id: v.id, impact: v.impact, nodes: v.nodes.length, help: v.help })),
    passes: results.passes.length,
  };
  await ctx.close();
}

fs.writeFileSync(path.join(out, 'verify-report.json'), JSON.stringify(report, null, 2));
console.log(JSON.stringify(report, null, 2));
await browser.close();
