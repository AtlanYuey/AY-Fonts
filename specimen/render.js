// Usage: node render.js page.html out.png [width] [scale]
const { chromium } = require('playwright');
const path = require('path');
(async () => {
  const [page_, out, width = '1200', scale = '1'] = process.argv.slice(2);
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: +width, height: 400 }, deviceScaleFactor: +scale });
  await p.goto('file://' + path.resolve(page_));
  await p.evaluate(() => document.fonts.ready);
  await p.waitForTimeout(500);
  const failed = await p.evaluate(() => [...document.fonts].filter(f => f.status !== 'loaded').map(f => f.family));
  if (failed.length) console.error('fonts not loaded:', failed);
  await p.screenshot({ path: out, fullPage: true });
  await b.close();
})();
