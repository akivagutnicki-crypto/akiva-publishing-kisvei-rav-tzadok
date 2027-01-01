// Verify the new Shabbos in Ishbitz audio with its transcripts and Reader passages.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const http = require('node:http');
const {chromium} = require(process.env.AUDIO_PLAYWRIGHT || 'playwright');
const root = path.resolve(process.argv[2]);
const liveIndex = process.argv.indexOf('--url');
const live = liveIndex >= 0 ? process.argv[liveIndex + 1].replace(/\/$/, '') : null;
const manifest = JSON.parse(fs.readFileSync(path.join(__dirname, '../incoming/weinrib-shemos-20261231/manifest.json'), 'utf8'));
const entries = manifest.entries;
const server = http.createServer((req, res) => {
  let name = decodeURIComponent(req.url.split('?')[0]);
  if (name.endsWith('/')) name += 'index.html';
  const file = path.resolve(root, '.' + name);
  if (!file.startsWith(root + path.sep)) {res.writeHead(403); res.end(); return;}
  if (!fs.existsSync(file) || !fs.statSync(file).isFile()) {res.writeHead(404); res.end(); return;}
  res.setHeader('Content-Type', ({'.html':'text/html','.js':'application/javascript','.css':'text/css','.json':'application/json','.pdf':'application/pdf','.jpg':'image/jpeg'})[path.extname(file)] || 'application/octet-stream');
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
      assert.deepEqual(recent.slice(0, entries.length), entries.map(e => '#/audio/shiur/' + e.track.id).reverse(), 'newest in Recently Added');
      for (const hash of ['#/audio/parsha/shemos', '#/audio/sefer/beis-yaakov', '#/audio/sefer/mei-hashiloach', '#/audio/sefer/divrei-sofrim', '#/audio/sefer/ohr-zarua-latzadik', '#/audio/series/rabbi-binyomin-weinrib-shabbos-in-ishbitz']) {
        await page.goto(base + '/library/' + hash);
        for (const e of entries.slice(0, 1)) await page.locator('a.al-row[href="#/audio/shiur/' + e.track.id + '"]').first().waitFor();
      }
      for (const hash of ['#/audio/sefer/tzidkas-hatzaddik', '#/audio/series/rabbi-yaakov-haber-tzidkas-hatzaddik']) {
        await page.goto(base + '/library/' + hash);
        for (const e of entries.slice(1)) await page.locator('a.al-row[href="#/audio/shiur/' + e.track.id + '"]').first().waitFor();
      }
      for (const e of entries) {
        console.log('Checking shiur',e.track.id);
        const t = e.track;
        await page.goto(base + '/library/#/audio/shiur/' + t.id);
        const audio = page.locator('.al-player audio'); await audio.waitFor();
        assert.equal(await audio.getAttribute('src'), t.audio);
        // The Reader decorates Haber headings with the short title and a separate os label.
        const heading = page.locator('h1.al-title[data-sl]');
        await heading.waitFor();
        assert.equal((await heading.innerText()).trim(), t.about || t.title);
        if (t.num) {
          const label = await page.locator('h1.al-title + .al-row-meta').innerText();
          assert(label.includes('Tzidkat HaTzadik') && label.includes('Os '), 'missing os label for ' + t.id);
          assert.equal(t.sourceRef, e.refs[0] + ':1');
          console.log('Haber heading and os', t.about, label, t.sourceRef);
        }
        for (const [ext, label] of [['pdf','Transcript PDF'], ['docx','Word transcript']]) {
          const href = await page.getByRole('link', {name:label}).getAttribute('href');
          assert.equal(href, t[ext], 'shiur page pairs its own ' + ext);
          const response = await page.request.get(new URL(href, base + '/library/').href);
          assert.equal(response.status(), 200);
          assert.equal((await response.body()).length, t[ext + 'Bytes']);
        }
        const passages = t.readerSources.flatMap(group => group.refs);
        assert.equal(passages.length, t.num ? 1 : 7);
        if (!t.num) assert((await page.locator('.al-reader-sources').innerText()).includes('chapter 38'));
        assert.deepEqual(await page.locator('.al-reader-sources a').evaluateAll(links => links.map(a => a.getAttribute('href'))), passages.map(route));
        await audio.evaluate(a => {a.muted = true; a.load();});
        await page.waitForFunction(() => document.querySelector('.al-player audio')?.readyState >= 1, null, {timeout:60000});
        assert(Math.abs(await audio.evaluate(a => a.duration) - e.seconds) < 2, 'recording length matches');
        {
          await audio.evaluate(a => a.play());
          await page.waitForFunction(() => document.querySelector('.al-player audio')?.currentTime > 0.1, null, {timeout:30000});
          await audio.evaluate(a => {a.currentTime = 1200;});
          await page.waitForFunction(() => {const a = document.querySelector('.al-player audio'); return a && !a.seeking && a.currentTime > 1200.1;}, null, {timeout:30000});
          await audio.evaluate(a => a.pause());
          console.log('Verified playback at', width);
        }
        for (const ref of e.refs) {
          const passage = passages.find(r => r.startsWith(ref + ':') || r.startsWith(ref + ' '));
          assert(passage, 'passage for ' + ref);
          await page.goto(base + '/library/' + route(passage));
          const card = page.locator('.sefer-shiurim[data-ref="' + ref + '"] .sefer-shiur[data-id="' + t.id + '"]');
          console.log('Checking source', ref);
          await card.waitFor({timeout:60000});
          assert((await card.locator('h3').innerText()).includes(t.about || t.title.split(':')[0]), 'reader shows the title at ' + ref);
          assert.equal(await card.locator('audio').getAttribute('src'), t.audio, 'reader pairs the recording at ' + ref);
          assert.equal(await card.locator('a', {hasText: 'Open or download PDF'}).getAttribute('href'), t.pdf, 'reader pairs the transcript at ' + ref);
          assert.equal(await card.locator('a', {hasText: 'Word'}).getAttribute('href'), t.docx);
        }
      }
      await page.goto(base + '/library/#/audio/shiur/gutnicki-shemos-leaders-speech-three-signs');
      await page.locator('.audio-library .illustrated-essay a[href="blog/the-sentence-that-changed-the-terms/"]').first().waitFor();
      assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
      assert.deepEqual(errors, []);
      await page.screenshot({path: 'weinrib-shemos-' + (live ? 'live-' : 'preview-') + width + '.png', fullPage: true});
      await context.close();
      console.log('PASS', width, 'recent list, parsha, both speakers, all three recordings, six transcripts, six sections and nine passage links');
    }
  } finally {await browser.close(); server.close();}
})().catch(e => {console.error(e); server.close(); process.exitCode = 1;});


