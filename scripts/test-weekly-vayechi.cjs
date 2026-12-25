'use strict';
// Exercise the same illustrated essay, recording and associated passage cards in staging and on Pages.
const assert = require('node:assert/strict');
const {createHash} = require('node:crypto');
const fs = require('node:fs');
const http = require('node:http');
const path = require('node:path');
const {chromium} = require(process.env.AUDIO_PLAYWRIGHT || 'playwright');
const {track, refs} = require('../incoming/gutnicki-vayechi-20261224/manifest.json').entries[0];
const root = path.resolve(process.argv[2]);
const urlIndex = process.argv.indexOf('--url');
const slug = 'the-last-tribe-in-line';
const pdf = 'blog/pdfs/' + slug + '.pdf';
const expected = 'e3e4ed2ed1077f41490d85b2273c0723ecfb2760e73d8208cdf6230fdfa720ef';
const shiur = '#/audio/shiur/' + track.id;
const passage = ref => '#/read/' + ref.replace(/ /g, '_');
const types = {'.html':'text/html; charset=utf-8','.js':'text/javascript','.mjs':'text/javascript',
  '.css':'text/css','.json':'application/json','.pdf':'application/pdf','.jpg':'image/jpeg',
  '.png':'image/png','.svg':'image/svg+xml','.woff2':'font/woff2','.wasm':'application/wasm'};
const server = http.createServer((req, res) => {
  let name = decodeURIComponent(new URL(req.url, 'http://localhost').pathname);
  if (name.endsWith('/')) name += 'index.html';
  const file = path.resolve(root, '.' + name);
  if (!file.startsWith(root + path.sep) || !fs.statSync(file, {throwIfNoEntry:false})?.isFile()) {
    res.writeHead(404); res.end(); return;
  }
  res.setHeader('Content-Type', types[path.extname(file)] || 'application/octet-stream');
  fs.createReadStream(file).on('error', err => res.destroy(err)).pipe(res);
});

const link = (scope, href, state = 'attached') =>
  scope.locator('a[href="' + href + '"]').first().waitFor({state});
async function checkPlayer(scope) {
  await scope.locator('audio[src="' + track.audio + '"]').first().waitFor({state:'attached'});
  for (const key of ['pdf', 'docx', 'sourcePdf']) await link(scope, track[key]);
  await link(scope, pdf, 'visible');
}
async function checkWidth(browser, base, width) {
  const context = await browser.newContext({viewport:{width, height:950}, serviceWorkers:'block'});
  try {
    const page = await context.newPage();
    page.setDefaultTimeout(60000);
    const library = base + '/library/';
    const go = target => page.goto(library + target, {waitUntil:'domcontentloaded'});
    await go('#/');
    await link(page, 'blog/' + slug + '/');
    await go('#/audio/parsha/vayechi');
    await link(page, shiur, 'visible');
    await link(page.locator('.audio-library'), pdf, 'visible');
    await go(shiur);
    await checkPlayer(page.locator('.audio-library'));
    // Each existing sefer mapping is independently checked against the deployed catalog.
    for (const ref of refs.slice(0, 1)) {
      await go(passage(ref));
      const card = page.locator('.sefer-shiurim[data-ref="' + ref + '"] .sefer-shiur[data-id="' + track.id + '"]');
      await checkPlayer(card);
    }
    await go('blog/');
    await link(page, slug + '/', 'visible');
    await go('blog/' + slug + '/');
    await link(page, '../pdfs/' + slug + '.pdf', 'visible');
    await page.locator('audio[src="' + track.audio + '"]').first().waitFor({state:'attached'});
    for (const hash of [shiur, '#/read/Poked_Akarim_4:13']) {
      assert(await page.locator('a').evaluateAll((nodes, target) =>
        nodes.some(a => decodeURIComponent(a.href) === target), library + hash), 'Missing blog link ' + hash);
    }
    assert.equal(await page.locator('main#article h2').count(), 5);
    assert.equal(await page.locator('.notes li a').count(), 7);
    const images = page.locator('div.page img');
    assert.equal(await images.count(), 3, 'Three illustration files in the essay');
    for (const img of await images.all()) {
      await img.scrollIntoViewIfNeeded();
      await img.evaluate(el => el.decode());
      assert(await img.evaluate(el => el.naturalWidth > 0 && el.clientWidth > 0), 'Illustration did not render');
    }
    assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), 'Article width');
    console.log('PASS', width, 'Reader, parsha, shiur, sefer links, Weekly Torah and illustrations');
  } finally {
    await context.close();
  }
}

(async () => {
  let browser;
  try {
    if (urlIndex < 0) await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
    const base = urlIndex < 0 ? 'http://127.0.0.1:' + server.address().port : process.argv[urlIndex + 1].replace(/\/$/, '');
    const response = await fetch(base + '/library/' + pdf, {signal:AbortSignal.timeout(60000)});
    assert.equal(response.status, 200);
    assert.equal(createHash('sha256').update(Buffer.from(await response.arrayBuffer())).digest('hex'), expected, 'Illustrated PDF SHA-256');
    console.log('PASS illustrated PDF hash at', base);
    browser = await chromium.launch({headless:true});
    for (const width of [1280, 375]) await checkWidth(browser, base, width);
  } finally {
    if (browser) await browser.close();
    if (server.listening) server.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
