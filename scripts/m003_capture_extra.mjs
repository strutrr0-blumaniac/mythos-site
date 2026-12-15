import { chromium } from 'playwright';
const out = process.argv[2];
const b = await chromium.launch();
const shots = [['essay-landscape', '/articles/weighing-of-the-heart.html'], ['essay-text', '/articles/thresholds-of-the-otherworld.html'], ['essay-portrait2', '/articles/persephone-and-the-return.html'], ['essays', '/articles/index.html'], ['notfound', '/nope.html'], ['support', '/support.html'], ['gallery-celtic', '/explore/celtic.html']];
for (const [w, h, s] of [[1440, 900, 1], [390, 844, 2]]) {
  const p = await (await b.newContext({ viewport: { width: w, height: h }, deviceScaleFactor: s })).newPage();
  for (const [n, u] of shots) { await p.goto('http://127.0.0.1:8765' + u, { waitUntil: 'networkidle' }); await p.evaluate(() => document.fonts.ready); await p.screenshot({ path: `_audit/mission003/${out}/${n}-${w}.png` }); }
  // focus + hover states
  await p.goto('http://127.0.0.1:8765/', { waitUntil: 'networkidle' });
  if (w === 1440) {
    await p.keyboard.press('Tab'); await p.keyboard.press('Tab'); await p.keyboard.press('Tab');
    await p.screenshot({ path: `_audit/mission003/${out}/state-focus-nav-${w}.png`, clip: { x: 0, y: 0, width: 1440, height: 220 } });
    await p.locator('.galleries li').nth(1).scrollIntoViewIfNeeded();
    await p.locator('.galleries li a').nth(1).hover(); await p.waitForTimeout(500);
    await p.screenshot({ path: `_audit/mission003/${out}/state-hover-gallery-${w}.png` });
    await p.locator('.challenge-choice').nth(2).scrollIntoViewIfNeeded();
    await p.locator('.challenge-choice').nth(2).focus();
    await p.locator('.challenge-choice').nth(1).hover(); await p.waitForTimeout(300);
    await p.screenshot({ path: `_audit/mission003/${out}/state-challenge-hover-focus-${w}.png` });
  }
}
await b.close();
