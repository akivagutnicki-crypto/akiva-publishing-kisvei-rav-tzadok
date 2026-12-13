/* Check the newly supplied shiur at both user-requested destinations. */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const http = require('node:http');
const {chromium} = require(process.env.AUDIO_PLAYWRIGHT || 'playwright');
const manifest = JSON.parse(fs.readFileSync('incoming/haber-resisei56-part2/manifest.json'));
const t = manifest.entries[0].track;
const part1 = manifest.part1;
const root = path.resolve(process.argv[2]);
const at = process.argv.indexOf('--url');
const live = at >= 0;
const server = http.createServer((req, res) => {
  let name = decodeURIComponent(req.url.split('?')[0]);
  if (name.endsWith('/')) name += 'index.html';
  const file = path.resolve(root, '.' + name);
  if (!file.startsWith(root + path.sep) || !fs.existsSync(file) || !fs.statSync(file).isFile()) {
    res.writeHead(404); res.end(); return;
  }
  res.setHeader('Content-Type', ({'.html':'text/html', '.js':'application/javascript', '.mjs':'application/javascript', '.json':'application/json', '.css':'text/css', '.pdf':'application/pdf'})[path.extname(file)] || 'application/octet-stream');
  fs.createReadStream(file).pipe(res);
});
(async () => {
  await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
  const base = live ? process.argv[at + 1] : 'http://127.0.0.1:' + server.address().port;
  const browser = await chromium.launch({headless: true});
  const evidence = [];
  try {
    for (const width of [1280, 375]) {
      const context = await browser.newContext({viewport: {width, height: 950}, serviceWorkers: 'block'});
      const page = await context.newPage();
      await page.goto(base + '/library/#/audio/recent');
      const recent = page.locator('#alRecent .al-row').first();
      await recent.waitFor();
      assert.equal(await recent.getAttribute('href'), '#/audio/shiur/' + t.id);
      for (const route of ['series/rabbi-yaakov-haber-rav-tzadok-on-chanukah', 'sefer/resisei-laylah', 'moed/chanukah']) {
        await page.goto(base + '/library/#/audio/' + route);
        const expectedTitle = route.startsWith('series/') ? t.series : route.startsWith('sefer/') ? 'Resisei Laylah' : 'Chanukah';
        await page.waitForFunction(s => document.querySelector('.audio-library h1')?.textContent.trim() === s, expectedTitle);
        for (const id of [part1, t.id]) {
          const entry = page.locator('#alL a.al-row[href="#/audio/shiur/' + id + '"]');
          await entry.waitFor({timeout:45000});
          assert.equal(await entry.count(), 1);
          assert.match(await entry.innerText(), /Rabbi Yaakov Haber/);
        }
        console.log('PASS', width, route, 'both parts');
      }
      const row = page.locator(`a.al-row[href="#/audio/shiur/${t.id}"]`);
      await row.waitFor({timeout: 60000});
      assert.equal(await row.count(), 1);
      assert.match(await row.innerText(), /Rabbi Yaakov Haber/);
      await row.click();
      const audio = page.locator(`.al-player[data-audio-id="${t.id}"] audio`);
      await audio.waitFor();
      assert.equal(await audio.getAttribute('src'), t.audio);
      for (const ext of ['pdf', 'docx']) {
        assert.equal(await page.locator(`.audio-library-actions a[href="${t[ext]}"]`).count(), 1);
        const response = await page.request.get(base + '/library/' + t[ext]);
        assert.equal(response.status(), 200);
        const bytes = await response.body();
        assert.equal(require('node:crypto').createHash('sha256').update(bytes).digest('hex'), t[ext + 'Sha256']);
      }
      await page.locator('.al-player select').selectOption('1.5');
      await audio.evaluate(a => { a.muted = true; a.load(); });
      await page.waitForFunction(() => document.querySelector('.al-player audio').readyState >= 1, null, {timeout: 60000});
      assert(Math.abs(await audio.evaluate(a => a.duration) - manifest.entries[0].seconds) < 2);
      await audio.evaluate(async a => { a.currentTime = 120; await a.play(); });
      await page.waitForFunction(() => document.querySelector('.al-player audio').currentTime > 120.2);
      await audio.evaluate(a => a.pause());
      const saved = await page.evaluate(id => JSON.parse(localStorage.getItem('akiva.shiur.' + id)), t.id);
      assert(saved.position > 120 && saved.speed === 1.5);
      await page.locator('#alPdf canvas, #alPdf iframe').first().waitFor({timeout: 60000});
      await page.evaluate(() => { location.hash = '#/read/Resisei_Layla_56'; });
      const card = page.locator(`.sefer-shiur[data-id="${t.id}"]`);
      await card.waitFor({timeout: 60000});
      assert.equal(await card.count(), 1);
      assert.equal(await page.locator('.sefer-shiur[data-id="' + part1 + '"]').count(), 1);
      assert((await card.locator('h3').innerText()).includes('Part 2'));
      assert.match(await card.innerText(), /Rabbi Yaakov Haber/);
      assert.equal(await card.locator('audio').getAttribute('src'), t.audio);
      for (const ext of ['pdf', 'docx']) assert.equal(await card.locator(`a[href="${t[ext]}"]`).count(), 1);
      await card.locator('summary').click();
      await card.locator('canvas, iframe').first().waitFor({timeout: 60000});
      const passageAudio = card.locator('audio');
      await passageAudio.evaluate(a => { a.muted = true; });
      await card.locator('.sefer-shiur-resume').click();
      await page.waitForFunction(id => document.querySelector(`.sefer-shiur[data-id="${id}"] audio`).currentTime > 120.2, t.id, {timeout: 60000});
      assert.equal(await passageAudio.evaluate(a => a.playbackRate), 1.5);
      await passageAudio.evaluate(a => a.pause());
      assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), true);
      console.log('PASS', width, 'Part 2 audio, DOCX and PDF, Resisei Layla 56, seek, resume and speed');
      evidence.push({width, chanukahListed: true, passageListed: true, transcriptHashes: true, played: true, seeked: true, resumedAcrossDestinations: true, speed: 1.5, duration: manifest.entries[0].seconds});
      await context.close();
    }
  } finally { await browser.close(); server.close(); }
  fs.writeFileSync(`haber-resisei56-part2-playback-${live ? 'live' : 'preview'}.json`, JSON.stringify({verified: true, evidence}, null, 2) + '\n');
  console.log('PASS: Chanukah listing, Resisei Layla 56, matched transcripts, playback, seeking, speed and resume on desktop and mobile.');
})().catch(error => { console.error(error); server.close(); process.exitCode = 1; });
