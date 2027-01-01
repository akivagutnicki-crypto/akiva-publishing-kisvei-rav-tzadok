// Rabbi Gutnicki on Shemos: recording, transcript, weekly essay and links in three sefarim.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const http = require('node:http');
const {chromium} = require(process.env.AUDIO_PLAYWRIGHT || 'playwright');
const root = path.resolve(process.argv[2]);
const liveIndex = process.argv.indexOf('--url');
const live = liveIndex >= 0 ? process.argv[liveIndex + 1].replace(/\/$/, '') : null;
const manifest = JSON.parse(fs.readFileSync(path.join(__dirname, '../incoming/gutnicki-shemos-20261231/manifest.json'), 'utf8'));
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
      await page.goto(base + '/library/#/audio/sefarim');
      await page.locator('.al-card[href="#/audio/sefer/kedushas-levi"]').waitFor();
      for (const hash of ['#/audio/parsha/shemos', '#/audio/sefer/pri-tzaddik', '#/audio/sefer/divrei-sofrim', '#/audio/sefer/kedushas-levi', '#/audio/series/rabbi-akiva-gutnicki-rav-tzadok-shiurim']) {
        await page.goto(base + '/library/' + hash); console.log('Checking', hash);
        for (const e of entries) await page.locator('a.al-row[href="#/audio/shiur/' + e.track.id + '"]').first().waitFor();
      }
      for (const e of entries) {
        const t = e.track;
        await page.goto(base + '/library/#/audio/shiur/' + t.id);
        const audio = page.locator('.al-player audio'); await audio.waitFor();
        assert.equal(await audio.getAttribute('src'), t.audio);
        assert.equal((await page.locator('h1.al-title').innerText()).trim(), t.title);
        for (const [ext, label] of [['pdf','Transcript PDF'], ['docx','Word transcript']]) {
          const href = await page.getByRole('link', {name:label}).getAttribute('href');
          assert.equal(href, t[ext], 'shiur page pairs its own ' + ext);
          const response = await page.request.get(new URL(href, base + '/library/').href);
          assert.equal(response.status(), 200);
          assert.equal((await response.body()).length, t[ext + 'Bytes']);
        }
        assert.equal(await page.locator('.al-passage-pdf').getAttribute('href'), t.pdf + '#page=7');
        await page.locator('.audio-library .illustrated-essay a[href="' + t.illustratedEssay.url + '"]').first().waitFor();
        const passages = t.readerSources.flatMap(group => group.refs);
        assert.equal(passages.length, 10);
        assert.deepEqual(await page.locator('.al-reader-sources a:not(.al-passage-pdf)').evaluateAll(links => links.map(a => a.getAttribute('href'))), passages.map(route));
        await audio.evaluate(a => {a.muted = true; a.load();});
        await page.waitForFunction(() => document.querySelector('.al-player audio')?.readyState >= 1, null, {timeout:60000});
        assert(Math.abs(await audio.evaluate(a => a.duration) - e.seconds) < 2, 'recording length matches');
        if (await audio.evaluate(a => a.canPlayType('audio/mp4; codecs="mp4a.40.2"') !== '')) {
          await audio.evaluate(a => a.play());
          await page.waitForFunction(() => document.querySelector('.al-player audio')?.currentTime > 0.1, null, {timeout:30000});
          await audio.evaluate(a => a.pause());
          console.log('Verified playback at', width);
        }
        for (const ref of e.refs) {
          const passage = passages.find(r => r.startsWith(ref + ':') || r.startsWith(ref + ' '));
          assert(passage, 'passage for ' + ref);
          await page.goto(base + '/library/' + route(passage));
          const card = page.locator('.sefer-shiurim[data-ref="' + ref + '"] .sefer-shiur[data-id="' + t.id + '"]');
          console.log('Verifying passage', passage);
          await card.waitFor({timeout:60000});
          assert((await card.locator('h3').innerText()).includes(t.title.split(':')[0]), 'reader shows the title at ' + ref);
          assert.equal(await card.locator('audio').getAttribute('src'), t.audio, 'reader pairs the recording at ' + ref);
          assert.equal(await card.locator('a', {hasText: 'Open or download PDF'}).getAttribute('href'), t.pdf, 'reader pairs the transcript at ' + ref);
          assert.equal(await card.locator('a', {hasText: 'Word'}).getAttribute('href'), t.docx);
          await card.locator('.illustrated-essay a[href="' + t.illustratedEssay.pdf + '"]').waitFor();
          console.log('Checked shiur on', ref);
        }
      }
      assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
      assert.deepEqual(errors, []);
      const post = manifest.posts[0], lib = base + '/library/';
      await page.goto(lib + '#/', {waitUntil:'domcontentloaded'});
      await page.locator('a[href="' + post.url + '"]').first().waitFor({state:'attached'});
      await page.goto(lib + 'blog/', {waitUntil:'domcontentloaded'});
      await page.locator('#shemos-feature-title a[href="' + post.slug + '/"]').waitFor();
      await page.goto(lib + post.url, {waitUntil:'domcontentloaded'});
      assert.equal(await page.locator('article h1').innerText(), post.title);
      assert.equal(await page.locator('article li[id^="note-"]').count(), 12);
      assert.equal(await page.locator('article audio').getAttribute('src'), post.audio);
      await page.locator('article a[href="../../' + post.shiur + '"]').first().waitFor();
      await page.locator('article a[href="../pdfs/' + post.slug + '.pdf"]').first().waitFor();
      const pics = page.locator('article figure img');
      assert.equal(await pics.count(), 2);
      for (const pic of await pics.all()) {
        await pic.evaluate(img => img.decode());
        assert.equal(await pic.evaluate(img => img.naturalWidth), 1774);
      }
      assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1));
      console.log('Checked both illustrated formats and all 12 notes.');
      await page.screenshot({path: 'gutnicki-shemos-' + (live ? 'live-' : 'preview-') + width + '.png', fullPage: true});
      await context.close();
      console.log('PASS', width, 'recent list, parsha, all three sefarim, speaker, recording and transcripts, four sections and ten passage links');
    }
  } finally {await browser.close(); server.close();}
})().catch(e => {console.error(e); server.close(); process.exitCode = 1;});
