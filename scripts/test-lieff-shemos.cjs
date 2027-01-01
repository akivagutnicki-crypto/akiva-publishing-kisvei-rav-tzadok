// Verify Rabbi Lieff's two Shemos recordings, their transcripts, audio routes and Pri Tzaddik Shemos 6 and 12.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const http = require('node:http');
const {chromium} = require(process.env.AUDIO_PLAYWRIGHT || 'playwright');
const root = path.resolve(process.argv[2]);
const liveIndex = process.argv.indexOf('--url');
const live = liveIndex >= 0 ? process.argv[liveIndex + 1].replace(/\/$/, '') : null;
const manifest = JSON.parse(fs.readFileSync(path.join(__dirname, '../incoming/lieff-shemos-20270101/manifest.json'), 'utf8'));
const entries = manifest.entries;
const server = http.createServer((req, res) => {
  let name = decodeURIComponent(req.url.split('?')[0]);
  if (name.endsWith('/')) name += 'index.html';
  const file = path.resolve(root, '.' + name);
  if (!file.startsWith(root + path.sep)) {res.writeHead(403); res.end(); return;}
  if (!fs.existsSync(file) || !fs.statSync(file).isFile()) {res.writeHead(404); res.end(); return;}
  res.setHeader('Content-Type', ({'.html':'text/html','.js':'application/javascript','.mjs':'application/javascript','.css':'text/css','.json':'application/json','.pdf':'application/pdf'})[path.extname(file)] || 'application/octet-stream');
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
      assert.deepEqual(recent.slice(0, entries.length), entries.map(e => '#/audio/shiur/' + e.track.id).reverse());
      const idsFor = re => entries.filter(e => re.test(e.track.title)).map(e => e.track.id);
      const routes = [
        ['#/audio/parsha/shemos', idsFor(/Shemos/)],
        ['#/audio/sefer/pri-tzaddik', entries.filter(e => e.refs.length).map(e => e.track.id)]
      ];
      for (const series of new Set(entries.map(e => e.track.series))) {
        const slug = series.toLowerCase().replace(/[^a-z0-9]+/g, '-');
        routes.push(['#/audio/series/rabbi-moshe-tuvia-lieff-' + slug, entries.filter(e => e.track.series === series).map(e => e.track.id)]);
      }
      for (const [hash, ids] of routes) {
        assert(ids.length);
        await page.goto(base + '/library/' + hash);
        await page.waitForFunction(h => location.hash === h, hash);
        await page.waitForFunction(expected => expected.every(id => document.querySelector('a.al-row[href="#/audio/shiur/' + id + '"]')), ids);
        await page.locator('a.al-row[href="#/audio/shiur/' + ids[0] + '"]').first().waitFor();
        const rows = await page.locator('a.al-row').evaluateAll(as => as.map(a => a.getAttribute('href')));
        for (const id of ids) assert(rows.includes('#/audio/shiur/' + id), hash + ' missing ' + id);
      }
      for (const e of entries) {
        const t = e.track;
        console.log('Checking shiur', t.id);
        await page.goto(base + '/library/#/audio/shiur/' + t.id);
        const audio = page.locator('.al-player[data-audio-id="' + t.id + '"] audio'); await audio.waitFor();
        assert.equal(await audio.getAttribute('src'), t.audio);
        await page.locator('h1.al-title[data-sl]').waitFor();
        const os = t.sourceRef.endsWith(' 6') ? 'Vav' : 'Yud-Beis';
        assert((await page.locator('h1.al-title + .al-row-meta').innerText()).includes('Pri Tzaddik, Shemot · Os ' + os), t.sourceRef);
        assert.equal((await page.locator('h1.al-title').innerText()).trim(), t.title, 'subject title shown');
        assert.equal(await page.locator('.al-reader-sources a').getAttribute('href'), route(t.sourceRef));
        assert(t.docx && t.pdf);
        assert.equal(e.refs.length, 1);
        assert.equal(t.sourceRef, e.refs[0]);
        for (const [ext, label] of [['pdf','Transcript PDF'], ['docx','Word transcript']].filter(([ext]) => t[ext])) {
          const href = await page.getByRole('link', {name:label}).getAttribute('href');
          assert.equal(href, t[ext], 'shiur page pairs ' + t.id + ' with its own ' + ext);
          const response = await page.request.get(new URL(href, base + '/library/').href);
          assert.equal(response.status(), 200);
          const body = await response.body();
          assert.equal(body.length, t[ext + 'Bytes']);
          assert.equal(require('node:crypto').createHash('sha256').update(body).digest('hex'), t[ext + 'Sha256']);
        }
        await audio.evaluate(a => {a.muted = true; a.preload = 'auto'; a.load();});
        await page.waitForFunction(() => document.querySelector('.al-player audio')?.readyState >= 1, null, {timeout:60000});
        assert(Math.abs(await audio.evaluate(a => a.duration) - e.seconds) < 2, 'recording length matches ' + t.id);
        await audio.evaluate(async a => { await a.play(); a.currentTime = 900; });
        await page.waitForFunction(() => {const a = document.querySelector('.al-player audio'); return a && !a.seeking && a.currentTime > 900.1;}, null, {timeout:30000});
        await audio.evaluate(a => a.pause());
        await page.locator('#alPdf canvas, #alPdf iframe').first().waitFor({timeout:45000});
        console.log('PASS', width, 'playback, seek, PDF preview, Word', t.id);
        for (const ref of e.refs) {
          await page.goto(base + '/library/' + route(ref));
          const card = page.locator('.sefer-shiurim[data-ref="' + ref + '"] .sefer-shiur[data-id="' + t.id + '"]');
          console.log('Checking source', ref);
          await card.waitFor({timeout:60000});
          assert((await card.locator('h3').innerText()).includes(t.title.split(':')[0]), 'reader shows the subject title');
          assert.equal(await card.locator('audio').getAttribute('src'), t.audio, 'reader pairs the recording at ' + ref);
          assert.equal(await card.locator('a', {hasText: 'Open or download PDF'}).getAttribute('href'), t.pdf, 'reader pairs the transcript at ' + ref);
          if (t.docx) assert.equal(await card.locator('a', {hasText: 'Word'}).getAttribute('href'), t.docx);
          else assert.equal(await card.locator('a', {hasText: 'Word'}).count(), 0, 'no Word button without a Word file');
        }
      }
      assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
      assert.deepEqual(errors.filter(m => !/Rendering cancelled|Worker was destroyed|Transport destroyed|Loading aborted/i.test(m)), []);
      await context.close();
      console.log('PASS', width, 'recent list, parsha, sefer and speaker routes, recording and transcript pairing on shiur pages and passages');
    }
  } finally {await browser.close(); server.close();}
})().catch(e => {console.error(e); server.close(); process.exitCode = 1;});
