const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const http = require('node:http');
const {chromium} = require(process.env.AUDIO_PLAYWRIGHT || 'playwright');
const root = path.resolve(process.argv[2]);
const liveIndex = process.argv.indexOf('--url');
const live = liveIndex >= 0 ? process.argv[liveIndex + 1].replace(/\/$/, '') : null;
const id = 'weinrib-chanukah-in-ishbitz-5787-you-can-change-your-destiny';
const server = http.createServer((req, res) => {
  let name = decodeURIComponent(req.url.split('?')[0]);
  if (name.endsWith('/')) name += 'index.html';
  const file = path.resolve(root, '.' + name);
  if (!file.startsWith(root + path.sep)) {res.writeHead(403); res.end(); return;}
  if (!fs.existsSync(file) || !fs.statSync(file).isFile()) {
    if (process.env.AUDIO_PROXY_BASE) {
      fetch(process.env.AUDIO_PROXY_BASE.replace(/\/$/, '') + req.url).then(async response => {
        res.writeHead(response.status, {'Content-Type':response.headers.get('content-type') || 'application/octet-stream'});
        res.end(Buffer.from(await response.arrayBuffer()));
      }).catch(() => {res.writeHead(502); res.end();});
    } else {res.writeHead(404); res.end();}
    return;
  }
  res.setHeader('Content-Type', ({'.html':'text/html','.js':'application/javascript','.css':'text/css','.json':'application/json','.pdf':'application/pdf'})[path.extname(file)] || 'application/octet-stream');
  fs.createReadStream(file).pipe(res);
});
(async () => {
  await new Promise(r => server.listen(0, '127.0.0.1', r));
  const base = live || 'http://127.0.0.1:' + server.address().port;
  const browser = await chromium.launch({headless: true});
  try {
    for (const width of [1280, 375]) {
      const context = await browser.newContext({viewport: {width, height: 950}, serviceWorkers: 'block'});
      const page = await context.newPage(); const errors = [];
      if (process.env.AUDIO_PREVIEW_SOURCE_URL) await page.route('**/' + id + '.mp3*', route => route.continue({url:process.env.AUDIO_PREVIEW_SOURCE_URL}));
      page.on('pageerror', e => errors.push(e.message));
      await page.goto(base + '/library/#/audio/recent');
      await page.locator('#alRecent .al-row').first().waitFor();
      assert.equal(await page.locator('#alRecent .al-row').count(), 30);
      assert.equal(await page.locator('#alRecent .al-row').first().getAttribute('href'), '#/audio/shiur/' + id);
      const rankChecks = await page.evaluate(() => {
        const recent = window.AkivaAudioLibrary.recentTracks;
        const tracks = Array.from({length: 35}, (_, i) => ({id: String(i), date: i ? '2010-01-01' : '2099-01-01'}));
        const order = tracks.map(t => t.id);
        const initial = recent(tracks, order).map(t => t.id);
        const added = recent([...tracks, {id: 'new', date: '1900-01-01'}], order).map(t => t.id);
        return {initial, added, duplicate: recent([...tracks, tracks[34]], order).map(t => t.id)};
      });
      assert.equal(rankChecks.initial.length, 30); assert.equal(rankChecks.initial[0], '34');
      assert.equal(rankChecks.added[0], 'new'); assert.equal(rankChecks.added.length, 30);
      assert(!rankChecks.added.includes('5')); assert.deepEqual(rankChecks.duplicate, rankChecks.initial);
      // A catalog-only addition appears on the next refresh without a code or list edit.
      await page.route('**/audio/catalog.json?*', async route => {
        const response = await route.fetch(); const catalog = await response.json();
        catalog.tracks.push({id:'test-new-shiur', title:'New catalog addition', speaker:'Test', series:'Test', duration:'1:00'});
        await route.fulfill({response, json:catalog});
      });
      await page.evaluate(async () => {const real = Date.now; Date.now = () => real() + 61000; try {await window.AkivaAudioLibrary.load();} finally {Date.now = real;}});
      assert.equal(await page.evaluate(async () => (await window.AkivaAudioLibrary.load()).recent[0].id), 'test-new-shiur');
      await page.unroute('**/audio/catalog.json?*');
      await page.goto(base + '/library/#/audio/moed/chanukah');
      await page.locator('a.al-row[href="#/audio/shiur/' + id + '"]').waitFor();
      await page.goto(base + '/library/#/audio/series/rabbi-binyomin-weinrib-shabbos-in-ishbitz');
      await page.locator('a.al-row[href="#/audio/shiur/' + id + '"]').waitFor();
      await page.goto(base + '/library/#/audio/sefer/sod-yesharim');
      await page.locator('a.al-row[href="#/audio/shiur/' + id + '"]').waitFor();
      await page.locator('a.al-row[href="#/audio/shiur/' + id + '"]').click();
      const audio = page.locator('.al-player audio'); await audio.waitFor();
      const src = await audio.getAttribute('src'); assert(src.endsWith(id + '.mp3'));
      assert.equal(await audio.getAttribute('preload'), 'none');
      for (const [ext, label] of [['pdf','Transcript PDF'], ['docx','Word transcript']]) {
        const href = await page.getByRole('link', {name:label}).getAttribute('href');
        const response = await page.request.get(new URL(href, base + '/library/').href);
        assert.equal(response.status(), 200);
        assert.equal((await response.body()).subarray(0, ext === 'pdf' ? 5 : 2).toString(), ext === 'pdf' ? '%PDF-' : 'PK');
      }
      await audio.evaluate(a => {a.muted = true; a.load();});
      await page.waitForFunction(() => document.querySelector('.al-player audio')?.readyState >= 1, null, {timeout:60000});
      assert(Math.abs(await audio.evaluate(a => a.duration) - 2659) < 2);
      await page.locator('.al-player select').selectOption('1.5');
      await audio.evaluate(async a => {a.currentTime = 120; await a.play();});
      await page.waitForFunction(() => document.querySelector('.al-player audio')?.currentTime > 120.1);
      await audio.evaluate(a => a.pause());
      assert.equal(await audio.evaluate(a => a.playbackRate), 1.5);
      assert((await page.evaluate(id => JSON.parse(localStorage.getItem('akiva.shiur.' + id)), id)).position > 120);
      assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
      await page.goto(base + '/library/#/read/Sod_Yesharim,_Vayeshev:7');
      await page.locator('.sefer-shiur[data-id="' + id + '"]').waitFor({timeout:60000});
      assert.deepEqual(errors, []);
      await context.close();
      console.log('PASS', width, 'recent 30, dynamic additions, speaker/Chanukah/sefer routes, original documents, playback/seek/speed, passage placement');
    }
  } finally {await browser.close(); server.close();}
})().catch(e => {console.error(e); server.close(); process.exitCode = 1;});
