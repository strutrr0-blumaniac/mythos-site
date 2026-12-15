// Mission 003 verification: accessibility, interactions, content protection, release gate.
// Usage: node scripts/m003_verify.mjs [baseUrl]   (expects scripts/serve.py running on the preview)
import { chromium } from 'playwright';
import AxeBuilder from '@axe-core/playwright';
import { execFileSync, spawnSync } from 'child_process';
import fs from 'fs';
import path from 'path';
import os from 'os';

const base = process.argv[2] || 'http://127.0.0.1:8765';
const outDir = path.join(process.cwd(), '_audit/mission003/after');
fs.mkdirSync(outDir, { recursive: true });
const report = { generated: new Date().toISOString(), base, checks: [], axe: {}, targets: {}, textResize: {}, pages: {} };
const check = (name, pass, detail = '') => { report.checks.push({ name, pass: !!pass, detail: String(detail) }); console.log(`${pass ? 'PASS' : 'FAIL'}  ${name}${detail ? '  — ' + detail : ''}`); };

const PAGES = [
  ['home', '/'], ['essay-portrait', '/articles/athena-and-the-olive.html'], ['essay-landscape', '/articles/weighing-of-the-heart.html'],
  ['essay-text', '/articles/thresholds-of-the-otherworld.html'], ['essays', '/articles/index.html'], ['hub', '/explore/index.html'],
  ['gallery', '/explore/greek.html'], ['record', '/entities/entity-maat.html'], ['search', '/search.html'], ['legal', '/privacy.html'], ['support', '/support.html'],
];
const browser = await chromium.launch();

// ---- axe on every page type, mobile and desktop ----
for (const [vpName, vp] of [['mobile', { width: 390, height: 844 }], ['desktop', { width: 1440, height: 900 }]]) {
  const ctx = await browser.newContext({ viewport: vp });
  const page = await ctx.newPage();
  for (const [name, url] of PAGES) {
    const resp = await page.goto(base + url, { waitUntil: 'networkidle' });
    if (vpName === 'mobile') report.pages[name] = { status: resp.status() };
    const r = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa', 'best-practice']).analyze();
    report.axe[`${name}@${vpName}`] = { violations: r.violations.map((v) => ({ id: v.id, impact: v.impact, nodes: v.nodes.length, help: v.help, sample: v.nodes[0]?.html?.slice(0, 160) })), passes: r.passes.length };
    if (vpName === 'mobile') {
      // touch targets: interactive elements smaller than 24x24 CSS px (WCAG 2.2 AA 2.5.8), inline text links exempt
      report.targets[name] = await page.evaluate(() => [...document.querySelectorAll('a, button, input, select, label:has(input)')].filter((el) => {
        const r = el.getBoundingClientRect();
        if (!r.width || !r.height || getComputedStyle(el).visibility === 'hidden') return false;
        const inline = el.tagName === 'A' && el.closest('p, li, dd, figcaption, sup');
        if (el.tagName === 'INPUT' && getComputedStyle(el).opacity === '0') return false;
        return !inline && (r.width < 24 || r.height < 24);
      }).map((el) => el.outerHTML.slice(0, 100)));
      // headings: exactly one h1, no skipped levels
      report.pages[name].headings = await page.evaluate(() => {
        const hs = [...document.querySelectorAll('h1,h2,h3,h4')].map((h) => +h.tagName[1]);
        let skip = false; for (let i = 1; i < hs.length; i++) if (hs[i] - hs[i - 1] > 1) skip = true;
        return { h1: hs.filter((n) => n === 1).length, skipped: skip };
      });
      report.pages[name].imgsWithoutAlt = await page.evaluate(() => [...document.querySelectorAll('img')].filter((i) => !i.hasAttribute('alt')).length);
      report.pages[name].overflow = await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth);
    }
  }
  await ctx.close();
}
const axeTotal = Object.values(report.axe).reduce((n, a) => n + a.violations.length, 0);
check('axe: 0 violations across 11 page types × 2 viewports (WCAG 2.0–2.2 A/AA + best-practice rules)', axeTotal === 0, `${axeTotal} violations`);
check('every page returns 200', Object.values(report.pages).every((p) => p.status === 200));
check('one h1 per page, no skipped heading levels', Object.values(report.pages).every((p) => p.headings.h1 === 1 && !p.headings.skipped), JSON.stringify(Object.fromEntries(Object.entries(report.pages).filter(([, p]) => p.headings.h1 !== 1 || p.headings.skipped).map(([k, p]) => [k, p.headings]))));
check('every image has an alt attribute', Object.values(report.pages).every((p) => p.imgsWithoutAlt === 0));
check('no horizontal overflow at 390px', Object.values(report.pages).every((p) => !p.overflow));
const small = Object.entries(report.targets).filter(([, v]) => v.length);
check('no standalone touch target under 24×24 CSS px at 390px', small.length === 0, small.map(([k, v]) => `${k}:${v.length}`).join(' '));

// ---- text resize: 200% root font size at 1280 (WCAG 1.4.4), and 320px reflow ----
{
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 800 } });
  const page = await ctx.newPage();
  for (const [name, url] of PAGES) {
    await page.goto(base + url, { waitUntil: 'networkidle' });
    await page.addStyleTag({ content: 'html{font-size:200% !important}' });
    await page.waitForTimeout(100);
    report.textResize[name] = await page.evaluate(() => ({ overflow: document.documentElement.scrollWidth - window.innerWidth }));
  }
  check('200% text size: no horizontal scrolling on any page type', Object.values(report.textResize).every((r) => r.overflow <= 0), JSON.stringify(Object.fromEntries(Object.entries(report.textResize).filter(([, r]) => r.overflow > 0))));
  await page.goto(base + '/', { waitUntil: 'networkidle' });
  await page.addStyleTag({ content: 'html{font-size:200% !important}' });
  await page.screenshot({ path: path.join(outDir, 'home-text-200pct-1280.png') });
  await ctx.close();
}

// ---- keyboard and menu (mobile) ----
{
  const ctx = await browser.newContext({ viewport: { width: 390, height: 844 } });
  const page = await ctx.newPage();
  await page.goto(base + '/', { waitUntil: 'networkidle' });
  await page.keyboard.press('Tab');
  check('first Tab reaches the skip link', await page.evaluate(() => document.activeElement.classList.contains('skip-link')));
  check('closed mobile menu is inert (links not focusable)', await page.evaluate(() => document.querySelector('#site-nav').hasAttribute('inert')));
  await page.locator('.nav-toggle').focus();
  await page.keyboard.press('Enter');
  await page.waitForTimeout(500);
  check('menu opens from keyboard; aria-expanded true; label reads Close', await page.evaluate(() => document.querySelector('.nav-toggle').getAttribute('aria-expanded') === 'true' && document.querySelector('.nav-toggle').textContent.trim() === 'Close'));
  check('focus moves to the first menu link', await page.evaluate(() => document.activeElement.textContent.trim() === 'Traditions'));
  check('page behind the menu is inert', await page.evaluate(() => document.querySelector('main').hasAttribute('inert')));
  const seen = new Set();
  for (let i = 0; i < 14; i++) { await page.keyboard.press('Tab'); seen.add(await page.evaluate(() => (document.activeElement.closest('#site-nav, .masthead') ? 'in' : 'out'))); }
  check('Tab stays inside the open menu (14 presses)', !seen.has('out'));
  await page.keyboard.press('Escape');
  await page.waitForTimeout(100);
  check('Escape closes the menu and returns focus to the toggle', await page.evaluate(() => document.activeElement.classList.contains('nav-toggle') && document.querySelector('.nav-toggle').getAttribute('aria-expanded') === 'false'));
  await page.goto(base + '/explore/greek.html', { waitUntil: 'networkidle' });
  await page.click('.nav-toggle');
  await page.waitForTimeout(450);
  check('menu marks the current location', (await page.locator('#site-nav a[aria-current="page"]').innerText()).includes('Traditions'));
  await ctx.close();
}

// ---- challenge, discover ----
{
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 900 } });
  const page = await ctx.newPage();
  await page.goto(base + '/', { waitUntil: 'networkidle' });
  check('challenge: no answer is pre-selected or revealed', await page.evaluate(() => document.querySelector('#challenge-reveal').hidden && !document.querySelector('.challenge-choice.is-correct')));
  await page.locator('.challenge-choice[data-choice="a"]').focus();
  const y0 = await page.evaluate(() => window.scrollY);
  await page.keyboard.press('Enter');
  await page.waitForTimeout(500);
  const st = await page.evaluate(() => ({
    status: document.querySelector('#challenge-status').textContent,
    wrongFlag: document.querySelector('.challenge-choice[data-choice="a"] .choice-flag').textContent,
    rightFlag: document.querySelector('.challenge-choice[data-choice="b"] .choice-flag').textContent,
    pressed: document.querySelector('.challenge-choice[data-choice="a"]').getAttribute('aria-pressed'),
    disabled: [...document.querySelectorAll('.challenge-choice')].every((b) => b.disabled),
    reveal: !document.querySelector('#challenge-reveal').hidden,
    source: document.querySelector('#challenge-source').textContent,
    y: window.scrollY,
  }));
  report.challenge = st;
  check('challenge (keyboard, wrong answer): status announces result and names the right answer', /Not this time/.test(st.status) && /olive tree/.test(st.status), st.status);
  check('challenge: feedback uses text and symbols, not colour alone', /Your answer/.test(st.wrongFlag) && /Correct answer/.test(st.rightFlag), `${st.wrongFlag} | ${st.rightFlag}`);
  check('challenge: explanation and source revealed; choices locked', st.reveal && st.disabled && /Apollodorus/.test(st.source));
  check('challenge: answering does not jump the page', Math.abs(st.y - y0) < 4, `scroll ${y0} -> ${st.y}`);
  await page.reload({ waitUntil: 'networkidle' });
  await page.locator('.challenge-choice[data-choice="b"]').click();
  check('challenge (correct answer): status reads Correct', (await page.locator('#challenge-status').innerText()).startsWith('Correct'));
  await page.locator('#discover-btn').click();
  const d1 = await page.locator('#discover-result a').getAttribute('href');
  await page.locator('#discover-btn').click();
  const d2 = await page.locator('#discover-result a').getAttribute('href');
  check('discover: each press offers a different published essay', d1 && d2 && d1 !== d2, `${d1} then ${d2}`);
  check('discover: target resolves', (await page.request.get(base + '/' + d1)).status() === 200);
  await ctx.close();
}

// ---- search ----
{
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 900 } });
  const page = await ctx.newPage();
  await page.goto(base + '/search.html', { waitUntil: 'networkidle' });
  const s = {};
  s.initial = await page.locator('#search-status').innerText();
  s.suggestions = await page.locator('#search-suggest li').count();
  await page.fill('#q', 'olive'); await page.waitForTimeout(150);
  s.olive = await page.locator('#search-status').innerText();
  s.marks = await page.locator('#search-results mark').count();
  await page.fill('#q', 'Ma’at'); await page.waitForTimeout(150);
  s.alias = await page.locator('#search-results h3').first().innerText().catch(() => '');
  await page.fill('#q', 'ragnarok'); await page.waitForTimeout(150);
  s.diacritic = await page.locator('#search-results h3').first().innerText().catch(() => '');
  await page.fill('#q', ''); await page.locator('label:has(input[name="kind"][value="place"])').click(); await page.waitForTimeout(150);
  s.filterPlace = await page.locator('#search-status').innerText();
  s.placeFirst = await page.locator('#search-results h3').first().innerText().catch(() => '');
  await page.locator('label:has(input[name="tradition"][value="Norse"])').click(); await page.waitForTimeout(150);
  s.filterNone = await page.locator('#search-status').innerText();
  await page.click('#search-reset'); await page.waitForTimeout(150);
  s.afterReset = await page.locator('#search-status').innerText();
  await page.fill('#q', 'zzz-nope'); await page.waitForTimeout(150);
  s.empty = await page.locator('#search-status').innerText();
  s.emptySuggest = await page.locator('#search-suggest').isVisible();
  await page.focus('#q'); await page.keyboard.press('Escape'); await page.waitForTimeout(100);
  s.afterEscape = await page.inputValue('#q');
  // keyboard filter use
  await page.focus('input[name="tradition"][value=""]'); await page.keyboard.press('ArrowRight'); await page.waitForTimeout(150);
  s.arrowFilter = await page.locator('#search-status').innerText();
  await page.goto(base + '/search.html?q=torc', { waitUntil: 'networkidle' });
  s.deepLink = await page.locator('#search-results h3').first().innerText().catch(() => '');
  const cat = await (await page.request.get(base + '/content/catalog.json')).json();
  s.catalog = { items: cat.items.length, drafts: cat.items.filter((i) => i.status !== 'published').length };
  report.search = s;
  check('search initial state: count plus curated suggestions', /22 entries/.test(s.initial) && s.suggestions >= 3, `${s.initial} / ${s.suggestions} suggestions`);
  check('search results: query echoed and match highlighted', /1 result for .olive/.test(s.olive) && s.marks >= 1, s.olive);
  check('search matches aliases (Ma’at → Maat) and ignores diacritics (ragnarok → Ragnarök)', /Maat/.test(s.alias) && /Ragnar/.test(s.diacritic), `${s.alias} | ${s.diacritic}`);
  check('search filters: type filter works without a query', /1 result/.test(s.filterPlace) && /Eleusis/.test(s.placeFirst), s.filterPlace);
  check('search: empty filter combination explains itself; reset restores', /Nothing is filed/.test(s.filterNone) && /22 entries/.test(s.afterReset), s.filterNone);
  check('search no-results: message offers recovery and suggestions stay visible', /Nothing matches/.test(s.empty) && s.emptySuggest, s.empty);
  check('search: Escape clears the field; arrow keys move between filters', s.afterEscape === '' && /result/.test(s.arrowFilter), s.arrowFilter);
  check('search: ?q= deep link runs the query', /torc/i.test(s.deepLink), s.deepLink);
  check('search index holds no drafts', s.catalog.drafts === 0, JSON.stringify(s.catalog));
  await ctx.close();
}

// ---- essay: footnotes, progress, connected discoveries ----
{
  const ctx = await browser.newContext({ viewport: { width: 390, height: 844 } });
  const page = await ctx.newPage();
  await page.goto(base + '/articles/athena-and-the-olive.html', { waitUntil: 'networkidle' });
  const e = {};
  e.refs = await page.locator('.prose sup.fn a').count();
  e.notes = await page.locator('.notes ol li').count();
  await page.locator('#fnref2').click(); await page.waitForTimeout(200);
  e.atNote = await page.evaluate(() => location.hash === '#fn2' && document.querySelector('#fn2').getBoundingClientRect().top < innerHeight);
  await page.locator('#fn2 .fn-back').click(); await page.waitForTimeout(200);
  e.back = await page.evaluate(() => location.hash === '#fnref2' && document.querySelector('#fnref2').getBoundingClientRect().top < innerHeight && document.querySelector('#fnref2').getBoundingClientRect().top > 0);
  await page.evaluate(() => window.scrollTo(0, 0)); await page.waitForTimeout(100);
  const p0 = +(await page.locator('.progress').getAttribute('aria-valuenow'));
  await page.evaluate(() => window.scrollTo(0, document.querySelector('.notes').offsetTop)); await page.waitForTimeout(200);
  const p1 = +(await page.locator('.progress').getAttribute('aria-valuenow'));
  e.progress = [p0, p1];
  e.doors = await page.locator('.door').count();
  e.doorWhy = await page.locator('.door .door-why').count();
  e.doorLabels = await page.locator('.door .label').allInnerTexts();
  e.firstViewportHasText = await page.evaluate(() => { window.scrollTo(0, 0); const h = document.querySelector('h1').getBoundingClientRect(); const l = document.querySelector('.essay-head .lede').getBoundingClientRect(); return h.top < innerHeight && l.bottom < innerHeight; });
  const links = await page.locator('.door a').evaluateAll((as) => as.map((a) => a.href));
  e.doorStatus = [];
  for (const l of links) e.doorStatus.push((await page.request.get(l)).status());
  report.essay = e;
  check('essay: every inline note has a matching source (3 and 3)', e.refs === 3 && e.notes === 3, `${e.refs} refs / ${e.notes} notes`);
  check('essay: note link jumps to the source; return link comes back to the sentence', e.atNote && e.back);
  check('essay: reading progress advances from 0 to 100', e.progress[0] === 0 && e.progress[1] === 100, e.progress.join(' -> '));
  check('essay: connected discoveries each state what they are and why (3 doors, 3 reasons)', e.doors === 3 && e.doorWhy === 3, e.doorLabels.join(' | ').replace(/\n/g, ' '));
  check('essay: all connected links resolve', e.doorStatus.every((s) => s === 200));
  check('essay (390px): headline and introduction visible in the first viewport', e.firstViewportHasText);
  await ctx.close();
}

// ---- reduced motion, no JavaScript ----
{
  const ctx = await browser.newContext({ viewport: { width: 390, height: 844 }, reducedMotion: 'reduce' });
  const page = await ctx.newPage();
  await page.goto(base + '/', { waitUntil: 'networkidle' });
  await page.click('.nav-toggle'); await page.waitForTimeout(60);
  check('reduced motion: menu is fully visible at once', await page.evaluate(() => getComputedStyle(document.querySelector('#site-nav')).opacity === '1'));
  await ctx.close();
  const ctx2 = await browser.newContext({ viewport: { width: 1280, height: 900 }, javaScriptEnabled: false });
  const p2 = await ctx2.newPage();
  await p2.goto(base + '/', { waitUntil: 'networkidle' });
  const hidden = await p2.evaluate(() => [...document.querySelectorAll('main section, main li, main h2, main p')].filter((el) => getComputedStyle(el).opacity === '0').length);
  check('without JavaScript: no content is hidden (baseline hid sections until a scroll observer fired)', hidden === 0, `${hidden} hidden elements`);
  await p2.goto(base + '/search.html', { waitUntil: 'networkidle' });
  check('without JavaScript: search page offers browse links', await p2.locator('noscript').count() > 0 && await p2.locator('#search-suggest a').count() > 3);
  await ctx2.close();
}

// ---- content protection, SEO, preview isolation ----
{
  const ctx = await browser.newContext();
  const req = ctx.request;
  const get = async (u) => (await req.get(base + u)).status();
  const prot = { draft: await get('/articles/poseidon-of-the-shore.html'), draftsDir: await get('/articles/drafts/poseidon-of-the-shore.html'), editorial: await get('/editorial/articles.json'), daily: await get('/editorial/daily.json'), masters: await get('/media/masters/athena-amphora.jpg'), register: await get('/editorial/approval-register.json') };
  report.protection = prot;
  check('drafts and editorial sources are not in the artifact (all 404)', Object.values(prot).every((s) => s === 404), JSON.stringify(prot));
  const page = await ctx.newPage();
  await page.goto(base + '/articles/athena-and-the-olive.html', { waitUntil: 'networkidle' });
  const seo = await page.evaluate(() => ({ title: document.title, desc: document.querySelector('meta[name=description]')?.content, canon: document.querySelector('link[rel=canonical]')?.href, og: document.querySelector('meta[property="og:image"]')?.content, ogType: document.querySelector('meta[property="og:type"]')?.content, robots: document.querySelector('meta[name=robots]')?.content || null, lang: document.documentElement.lang }));
  report.seo = seo;
  check('SEO metadata present (title, description, canonical, og:image, og:type article, lang)', seo.title && seo.desc && /mythoslearn\.com\/articles\/athena/.test(seo.canon) && /assets\/img\/.+\.jpg$/.test(seo.og) && seo.ogType === 'article' && seo.lang === 'en', seo.canon);
  check('og:image file exists', (await req.get(base + seo.og.replace('https://mythoslearn.com', ''))).status() === 200);
  check('preview pages are noindex and preview robots.txt disallows crawling', /noindex/.test(seo.robots || '') && /Disallow: \//.test(await (await req.get(base + '/robots.txt')).text()));
  const sm = await (await req.get(base + '/sitemap.xml')).text();
  const locs = [...sm.matchAll(/<loc>(.*?)<\/loc>/g)].map((m) => m[1].replace('https://mythoslearn.com', ''));
  let bad = 0; for (const l of locs) if ((await req.get(base + (l || '/'))).status() !== 200) bad++;
  check(`sitemap: all ${locs.length} URLs resolve`, bad === 0 && locs.length >= 30, `${bad} broken`);
  await page.goto(base + '/articles/athena-and-the-olive.html');
  const figs = await page.evaluate(() => [...document.querySelectorAll('figure')].map((f) => f.querySelector('.credit')?.textContent || ''));
  check('image attribution: every figure carries a credit and licence', figs.length > 0 && figs.every((t) => /Public domain|CC BY/.test(t)), figs.join(' | '));
  // crawl internal links from every sitemap page
  const broken = new Set(); const seen = new Set();
  for (const l of locs) {
    await page.goto(base + (l || '/'), { waitUntil: 'domcontentloaded' });
    for (const h of await page.evaluate(() => [...document.querySelectorAll('a[href]')].map((a) => a.href))) {
      if (!h.startsWith(base) || seen.has(h.split('#')[0])) continue;
      seen.add(h.split('#')[0]);
      if ((await req.get(h.split('#')[0])).status() !== 200) broken.add(h);
    }
  }
  check(`internal links: ${seen.size} distinct targets resolve`, broken.size === 0, [...broken].join(' '));
  check('missing pages return the designed 404 page with status 404', (await req.get(base + '/nope.html')).status() === 404 && /Nothing is shelved here/.test(await (await req.get(base + '/nope.html')).text()));
  for (const l of ['/privacy.html', '/terms.html', '/support.html', '/delete-account.html']) check(`legal page ${l} keeps its text`, /<h1>/.test(await (await req.get(base + l)).text()));
  await ctx.close();
}

// ---- release gate ----
{
  const r = spawnSync('python3', ['scripts/build_site.py', '--release'], { encoding: 'utf8' });
  check('release build refuses to publish essays awaiting PM sign-off (exit 1, nothing written)', r.status === 1 && /RELEASE BLOCKED/.test(r.stderr) && !fs.existsSync('public'), r.stderr.split('\n')[1]);
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'mythos-release-test-'));
  const r2 = spawnSync('python3', ['scripts/build_site.py', '--release', '--assume-approved', '--out', tmp], { encoding: 'utf8' });
  const files = r2.status === 0 ? execFileSync('find', [tmp, '-type', 'f'], { encoding: 'utf8' }).split('\n').filter(Boolean) : [];
  const html = files.filter((f) => f.endsWith('.html'));
  const noindex = html.filter((f) => /noindex/.test(fs.readFileSync(f, 'utf8')) && !f.endsWith('404.html')).length;
  const leak = files.filter((f) => /editorial|drafts|masters/.test(f.replace(tmp, ''))).length;
  const draftRef = html.concat(files.filter((f) => f.endsWith('.json'))).filter((f) => /poseidon-of-the-shore|aeneas-and-pietas|freyja-and-desire|hathor-of-joy|brigid-of-fire/.test(fs.readFileSync(f, 'utf8'))).length;
  const robots = r2.status === 0 ? fs.readFileSync(path.join(tmp, 'robots.txt'), 'utf8') : '';
  report.releaseDryRun = { exit: r2.status, files: files.length, html: html.length, noindex, leak, draftRef, bytes: files.reduce((n, f) => n + fs.statSync(f).size, 0) };
  check('release pipeline (dry run in a temp dir, as if approved): builds, indexable, no preview banner', r2.status === 0 && noindex === 0 && /Allow: \//.test(robots) && !/preview-flag"/.test(fs.readFileSync(path.join(tmp, 'index.html'), 'utf8')), JSON.stringify(report.releaseDryRun));
  check('release dry run: no editorial sources, masters or draft references in the artifact', leak === 0 && draftRef === 0);
  fs.rmSync(tmp, { recursive: true, force: true });
}

await browser.close();
report.summary = { passed: report.checks.filter((c) => c.pass).length, failed: report.checks.filter((c) => !c.pass).length };
fs.writeFileSync(path.join(outDir, 'verify-report.json'), JSON.stringify(report, null, 2));
console.log(JSON.stringify(report.summary));
for (const [k, v] of Object.entries(report.axe)) if (v.violations.length) console.log('AXE', k, JSON.stringify(v.violations));
for (const [k, v] of Object.entries(report.targets)) if (v.length) console.log('TARGET', k, v);
process.exit(report.summary.failed ? 1 : 0);
