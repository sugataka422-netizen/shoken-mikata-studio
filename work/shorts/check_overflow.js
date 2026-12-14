// usage: node check_overflow.js html/jobs.json  -> prints slides whose card content leaves the card area
const { chromium } = require('playwright');
const fs = require('fs');
(async () => {
  const jobs = JSON.parse(fs.readFileSync(process.argv[2], 'utf8')).filter(j => j.out.includes('slides_raw'));
  const browser = await chromium.launch();
  const page = await (await browser.newContext({ deviceScaleFactor: 1 })).newPage();
  await page.setViewportSize({ width: 1080, height: 1920 });
  let bad = 0;
  for (const j of jobs) {
    await page.setContent(j.html, { waitUntil: 'load' });
    await page.evaluate(() => document.fonts.ready);
    const r = await page.evaluate(() => {
      const card = document.querySelector('.card');
      const cr = card.getBoundingClientRect();
      let top = 1e9, bot = -1e9, left = 1e9, right = -1e9;
      for (const el of card.querySelectorAll('*')) {
        if (getComputedStyle(el).visibility !== 'visible') continue;
        if (el.classList.contains('qarea') || el.parentElement.classList.contains('qarea')) continue;
        const b = el.getBoundingClientRect();
        if (b.width === 0 || b.height === 0) continue;
        top = Math.min(top, b.top); bot = Math.max(bot, b.bottom); left = Math.min(left, b.left); right = Math.max(right, b.right);
      }
      return { ct: cr.top, cb: cr.bottom, top, bot, left, right };
    });
    if (r.top < r.ct - 2 || r.bot > r.cb + 2 || r.left < 30 || r.right > 1050) {
      console.log(j.out, JSON.stringify(r)); bad++;
    }
  }
  console.log('checked', jobs.length, 'bad', bad);
  await browser.close();
})();
