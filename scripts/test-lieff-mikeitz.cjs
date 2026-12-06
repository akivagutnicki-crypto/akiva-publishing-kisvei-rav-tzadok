// Rabbi Lieff's three Mikeitz shiurim: recent list, routes, and each recording paired with its own transcript
// on the shiur page and on every Pri Tzaddik passage it is linked to.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const http = require('node:http');
const {chromium} = require(process.env.AUDIO_PLAYWRIGHT || 'playwright');
const root = path.resolve(process.argv[2]);
const liveIndex = process.argv.indexOf('--url');
const live = liveIndex >= 0 ? process.argv[liveIndex + 1].replace(/\/$/, '') : null;
const manifest = JSON.parse(fs.readFileSync(path.join(__dirname, '../incoming/lieff-mikeitz-20261206/manifest.json'), 'utf8'));
const entries = manifest.entries;
const server = http.createServer((req, res) => {
  let name = decodeURIComponent(req.url.split('?')[0]);
  if (name.endsWith('/')) name += 'index.html';
  const file = path.resolve(root, '.' + name);
  if (!file.startsWith(root + path.sep)) {res.writeHead(403); res.end(); return;}
  if (!fs.existsSync(file) || !fs.statSync(file).isFile()) {res.writeHead(404); res.end(); return;}
  res.setHeader('Content-Type', ({'.html':'text/html','.js':'application/javascript','.css':'text/css','.json':'application/json','.pdf':'application/pdf'})[path.extname(file)] || 'application/octet-stream');
  fs.createReadStream(file).pipe(res);
});
const route = ref => '#/read/' + ref.replace(/ /g, '_');
(async () => {
  await new Promise(r => server.listen(0, '127.0.0.1', r));
  const base = live || 'http://127.0.0.1:' + server.address().port;
  const browser = await chromium.launch({headless: true});
  try {
    for (const width of [1280, 375]) {
      const context = await browser.newContext({viewport: {width, height: 950}, serviceWorkers: 'block'});
      const page = await context.newPage(); const errors = [];
      page.on('pageerror', e => errors.push(e.message));
      await page.goto(base + '/library/#/audio/recent');
      await page.locator('#alRecent .al-row').first().waitFor();
      const recent = await page.locator('#alRecent .al-row').evaluateAll(as => as.map(a => a.getAttribute('href')));
      assert.deepEqual(recent.slice(0, 3), entries.map(e => '#/audio/shiur/' + e.track.id).reverse());
      for (const e of entries) assert(!recent.includes('#/audio/shiur/' + e.replaces), 'earlier name gone from the recent list');
      for (const [hash, ids] of [
        ['#/audio/parsha/mikeitz', entries.map(e => e.track.id)],
        ['#/audio/moed/chanukah', [entries[0].track.id]],
        ['#/audio/sefer/pri-tzaddik', entries.map(e => e.track.id)],
        ['#/audio/series/rabbi-moshe-tuvia-lieff-rav-tzadok-on-mikeitz', entries.map(e => e.track.id)]]) {
        await page.goto(base + '/library/' + hash);
        for (const id of ids) await page.locator('a.al-row[href="#/audio/shiur/' + id + '"]').first().waitFor();
      }
      for (const e of entries) {
        const t = e.track;
        await page.goto(base + '/library/#/audio/shiur/' + t.id);
        const audio = page.locator('.al-player audio'); await audio.waitFor();
        assert.equal(await audio.getAttribute('src'), t.audio);
        assert.equal((await page.locator('h1.al-title').innerText()).trim(), t.title, 'subject title shown');
        for (const [ext, label] of [['pdf','Transcript PDF'], ['docx','Word transcript']]) {
          const href = await page.getByRole('link', {name:label}).getAttribute('href');
          assert.equal(href, t[ext], 'shiur page pairs ' + t.id + ' with its own ' + ext);
          const response = await page.request.get(new URL(href, base + '/library/').href);
          assert.equal(response.status(), 200);
          const body = await response.body();
          assert.equal(body.length, t[ext + 'Bytes']);
        }
        await audio.evaluate(a => {a.muted = true; a.load();});
        await page.waitForFunction(() => document.querySelector('.al-player audio')?.readyState >= 1, null, {timeout:60000});
        assert(Math.abs(await audio.evaluate(a => a.duration) - e.seconds) < 2, 'recording length matches ' + t.id);
        for (const ref of e.refs) {
          await page.goto(base + '/library/' + route(ref));
          const card = page.locator('.sefer-shiur[data-id="' + t.id + '"]');
          await card.waitFor({timeout:60000});
          assert((await card.locator('h3').innerText()).includes(t.title.split(':')[0]), 'reader shows the subject title');
          assert.equal(await page.locator('.sefer-shiur[data-id="' + e.replaces + '"]').count(), 0);
          assert.equal(await card.locator('audio').getAttribute('src'), t.audio, 'reader pairs the recording at ' + ref);
          assert.equal(await card.locator('a', {hasText: 'Open or download PDF'}).getAttribute('href'), t.pdf, 'reader pairs the transcript at ' + ref);
          assert.equal(await card.locator('a', {hasText: 'Word'}).getAttribute('href'), t.docx);
        }
      }
      assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
      assert.deepEqual(errors, []);
      await context.close();
      console.log('PASS', width, 'recent list, Mikeitz/Chanukah/Pri Tzaddik/series routes, recording and transcript pairing on shiur pages and passages');
    }
  } finally {await browser.close(); server.close();}
})().catch(e => {console.error(e); server.close(); process.exitCode = 1;});
