// usage: node render.js jobs.json   (jobs: [{html, out, w, h, transparent}])
const { chromium } = require('playwright');
const fs = require('fs');
(async () => {
  const jobs = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ deviceScaleFactor: 1 });
  const page = await ctx.newPage();
  let n = 0;
  for (const j of jobs) {
    await page.setViewportSize({ width: j.w, height: j.h });
    if (j.html !== undefined) await page.setContent(j.html, { waitUntil: 'load' });
    else await page.goto('file://' + j.file, { waitUntil: 'load' });
    await page.evaluate(() => document.fonts.ready);
    await page.evaluate(() => {
      for (const el of document.querySelectorAll('.fit')) {
        let fs = parseFloat(getComputedStyle(el).fontSize);
        const mh = +(el.dataset.maxh || 140), mn = +(el.dataset.minfs || 34);
        while (el.offsetHeight > mh && fs > mn) { fs -= 1; el.style.fontSize = fs + 'px'; }
      }
    });
    await page.evaluate(() => {
      for (const el of document.querySelectorAll('.fitw')) {
        let fs = parseFloat(getComputedStyle(el).fontSize);
        const mw = +(el.dataset.maxw || 1030);
        const span = document.createElement('span'); span.innerHTML = el.innerHTML; span.style.whiteSpace = 'nowrap';
        el.innerHTML = ''; el.appendChild(span);
        while (span.offsetWidth > mw && fs > 40) { fs -= 2; el.style.fontSize = fs + 'px'; }
      }
    });
    await page.screenshot({ path: j.out, omitBackground: !!j.transparent, type: 'png' });
    n++;
    if (n % 25 === 0) console.log('rendered', n, '/', jobs.length);
  }
  await browser.close();
  console.log('done', n);
})();
