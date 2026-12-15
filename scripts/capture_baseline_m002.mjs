import { chromium } from 'playwright';
import fs from 'fs';
import path from 'path';
const base = 'http://127.0.0.1:8765';
const out = path.join(process.cwd(), '_audit/mission002/baseline');
fs.mkdirSync(out, { recursive: true });
const widths = [375, 390, 768, 1440, 1920];
const browser = await chromium.launch();
for (const w of widths) {
  const ctx = await browser.newContext({ viewport: { width: w, height: w < 800 ? 844 : 900 } });
  const page = await ctx.newPage();
  for (const [name, url] of [['home','/'],['article','/articles/athena-and-the-olive.html'],['tradition','/explore/greek.html'],['search','/search.html']]) {
    await page.goto(base + url, { waitUntil: 'networkidle' });
    await page.screenshot({ path: path.join(out, `${name}-${w}.png`), fullPage: false });
  }
  if (w === 390 || w === 1440) {
    await page.goto(base + '/', { waitUntil: 'networkidle' });
    await page.screenshot({ path: path.join(out, `home-${w}-full.png`), fullPage: true });
  }
  if (w === 390) {
    await page.goto(base + '/', { waitUntil: 'networkidle' });
    await page.click('.nav-toggle');
    await page.screenshot({ path: path.join(out, 'nav-open-390.png') });
  }
  await ctx.close();
}
const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 } });
const page = await ctx.newPage();
const notes = {};
await page.goto(base + '/', { waitUntil: 'networkidle' });
notes.homeH1 = await page.locator('h1').innerText();
notes.sections = await page.locator('main section').count();
notes.hasTodayWonder = (await page.getByText("Today's Wonder").count()) > 0;
notes.hasQuiz = (await page.getByText('Challenge').count()) > 0;
notes.hasObjectOfDay = (await page.getByText('Object of the Day').count()) > 0;
notes.mailtoCount = await page.locator('a[href^="mailto:"]').count();
await page.goto(base + '/articles/athena-and-the-olive.html', { waitUntil: 'networkidle' });
notes.articleImgMaxH = await page.locator('.article-figure img').evaluate(el => getComputedStyle(el).maxHeight);
notes.relatedCount = await page.locator('.related-list li').count();
notes.hasFootnotes = await page.locator('a[href^="#fn"], .footnotes, sup').count();
await page.goto(base + '/search.html', { waitUntil: 'networkidle' });
await page.fill('#q', 'zzzz-no-match');
await page.waitForTimeout(250);
notes.emptyState = await page.locator('#search-status').innerText();
notes.draftHttp = (await page.goto(base + '/articles/drafts/poseidon-of-the-shore.html')).status();
notes.articlesJsonHttp = (await page.goto(base + '/content/articles.json')).status();
notes.catalogHasDraft = JSON.parse(await page.goto(base + '/content/catalog.json').then(r => r.text())).items.some(i => i.status === 'draft');
fs.writeFileSync(path.join(out, 'audit-notes.json'), JSON.stringify(notes, null, 2));
console.log(JSON.stringify(notes, null, 2));
await browser.close();
