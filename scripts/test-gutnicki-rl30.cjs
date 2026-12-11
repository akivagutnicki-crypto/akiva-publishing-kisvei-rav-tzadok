// Rabbi Gutnicki's shiur on Resisei Layla 30 and Pri Tzaddik, Kedushas Shabbos 7: recent list, routes, the recording
// paired with its own transcript on the shiur page and on both passages, and the listen section on the Mikeitz blog post.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const http = require('node:http');
const {chromium} = require(process.env.AUDIO_PLAYWRIGHT || 'playwright');
const root = path.resolve(process.argv[2]);
const liveIndex = process.argv.indexOf('--url');
const live = liveIndex >= 0 ? process.argv[liveIndex + 1].replace(/\/$/, '') : null;
const manifest = JSON.parse(fs.readFileSync(path.join(__dirname, '../incoming/gutnicki-rl30-ks7-20261211/manifest.json'), 'utf8'));
const entries = manifest.entries;
const blogUrl = '/library/' + manifest.blog.path.replace(/index\.html$/, '');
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
      for (const hash of ['#/audio/sefer/resisei-laylah', '#/audio/series/rabbi-akiva-gutnicki-rav-tzadok-shiurim']) {
        await page.goto(base + '/library/' + hash);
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
        await audio.evaluate(a => {a.muted = true; a.load();});
        await page.waitForFunction(() => document.querySelector('.al-player audio')?.readyState >= 1, null, {timeout:60000});
        assert(Math.abs(await audio.evaluate(a => a.duration) - e.seconds) < 2, 'recording length matches');
        for (const ref of e.refs) {
          await page.goto(base + '/library/' + route(ref));
          const card = page.locator('.sefer-shiur[data-id="' + t.id + '"]');
          await card.waitFor({timeout:60000});
          assert((await card.locator('h3').innerText()).includes(t.title.split(':')[0]), 'reader shows the title at ' + ref);
          assert.equal(await card.locator('audio').getAttribute('src'), t.audio, 'reader pairs the recording at ' + ref);
          assert.equal(await card.locator('a', {hasText: 'Open or download PDF'}).getAttribute('href'), t.pdf, 'reader pairs the transcript at ' + ref);
          assert.equal(await card.locator('a', {hasText: 'Word'}).getAttribute('href'), t.docx);
        }
      }
      assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
      // The blog post: essay intact, listen section with the recording, transcripts and both passages.
      await page.goto(base + blogUrl);
      const section = page.locator('section.listen'); await section.waitFor();
      assert.equal(await page.locator('section.listen').count(), 1);
      for (const e of entries) {
        const t = e.track;
        assert.equal(await section.locator('audio').getAttribute('src'), t.audio);
        for (const ext of ['pdf', 'docx']) {
          const link = section.locator('a[href="../../' + t[ext] + '"]');
          assert.equal(await link.count(), 1);
          const response = await page.request.get(new URL('../../' + t[ext], page.url()).href);
          assert.equal(response.status(), 200);
          assert.equal((await response.body()).length, t[ext + 'Bytes']);
        }
        for (const ref of e.refs) assert.equal(await section.locator('a[href="../../' + route(ref) + '"]').count(), 1, 'blog links ' + ref);
      }
      assert.equal(await page.locator('header a[href="#listen-title"]').count(), 1);
      assert((await page.locator('#article').innerText()).includes('It was almost eleven on a Motzei Shabbos'));
      assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), 'blog fits at ' + width);
      await page.locator('section.listen a[href^="../../#/read/Peri_Tzadik"]').click();
      await page.locator('.sefer-shiur[data-id="' + entries[0].track.id + '"]').waitFor({timeout:60000});
      assert.deepEqual(errors, []);
      await context.close();
      console.log('PASS', width, 'recent list, sefer and series routes, pairing on shiur page and both passages, blog listen section');
    }
  } finally {await browser.close(); server.close();}
})().catch(e => {console.error(e); server.close(); process.exitCode = 1;});
