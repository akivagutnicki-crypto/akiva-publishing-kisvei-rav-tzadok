'use strict';
// Recently Played tab: In progress and Finished lists, Remove, legacy saved places and play tracking.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const http = require('node:http');
const path = require('node:path');
const {chromium} = require(process.env.AUDIO_PLAYWRIGHT || 'playwright');
const root = path.resolve(process.argv[2]);
const urlIndex = process.argv.indexOf('--url');
const types = {'.html':'text/html; charset=utf-8','.js':'text/javascript','.mjs':'text/javascript',
  '.css':'text/css','.json':'application/json','.pdf':'application/pdf','.svg':'image/svg+xml','.woff2':'font/woff2'};
const server = http.createServer((req, res) => {
  let name = decodeURIComponent(new URL(req.url, 'http://localhost').pathname);
  if (name.endsWith('/')) name += 'index.html';
  const file = path.resolve(root, '.' + name);
  if (!file.startsWith(root + path.sep) || !fs.statSync(file, {throwIfNoEntry:false})?.isFile()) { res.writeHead(404); res.end(); return; }
  res.setHeader('Content-Type', types[path.extname(file)] || 'application/octet-stream');
  fs.createReadStream(file).on('error', err => res.destroy(err)).pipe(res);
});

async function run(browser, base, width) {
  const context = await browser.newContext({viewport:{width, height:900}, serviceWorkers:'block'});
  try {
    const page = await context.newPage();
    page.setDefaultTimeout(60000);
    const library = base + '/library/';
    const go = async hash => { await page.goto('about:blank'); await page.goto(library + hash, {waitUntil:'domcontentloaded'}); await page.locator('.audio-library.al').first().waitFor(); };
    // The default tab is still Recently Added, with Recently Played right after it.
    await go('#/audio');
    const tabs = await page.locator('.al-tab').allTextContents();
    assert.deepEqual(tabs.slice(0, 2), ['Recently Added Shiurim', 'Recently Played']);
    assert.equal(await page.locator('.al-tab[aria-selected="true"]').textContent(), 'Recently Added Shiurim');
    assert((await page.locator('#alRecent .al-row').count()) > 0, 'Recently Added list still shows');
    // Empty state.
    await go('#/audio/played');
    assert.equal(await page.locator('.al-tab[aria-selected="true"]').textContent(), 'Recently Played');
    await page.locator('.al-played-empty').first().waitFor();
    // Seed: one in progress, one finished, one place saved before the list existed.
    const ids = await page.evaluate(async () => (await window.AkivaAudioLibrary.load()).tracks.slice(0, 4).map(t => t.id));
    await page.evaluate(([a, b, c]) => {
      const now = Date.now();
      localStorage.setItem('akiva.played', JSON.stringify({[a]: {at: now - 1000, pos: 760, dur: 2710}, [b]: {at: now - 5000, done: now - 86400000, pos: 0, dur: 1800}}));
      localStorage.setItem('akiva.shiur.' + c, JSON.stringify({position: 125, speed: 1}));
    }, ids);
    await go('#/audio/played');
    const going = page.locator('#alInProgress + .al-list .al-played-item');
    const done = page.locator('#alFinished + .al-list .al-played-item');
    assert.equal(await going.count(), 2); assert.equal(await done.count(), 1);
    assert.equal(await going.nth(0).getAttribute('data-id'), ids[0], 'Most recently played first');
    assert.equal(await going.nth(1).getAttribute('data-id'), ids[2], 'Older saved place listed');
    assert.equal((await going.nth(0).locator('.al-played-status').textContent()).trim(), 'Resume from 12:40 of 45:10');
    assert.match(await done.nth(0).locator('.al-played-status').textContent(), /^Finished /);
    assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), 'Played tab width at ' + width);
    // Remove takes it off and it stays off.
    await going.nth(1).locator('.al-played-remove').click();
    assert.equal(await going.count(), 1);
    await go('#/audio/played');
    assert.equal(await going.count(), 1);
    // Search still works on this tab and clearing it brings the list back.
    await page.fill('#alSearch', 'zzzz-no-such-shiur');
    await page.locator('.al-count').waitFor();
    await page.fill('#alSearch', '');
    assert.equal(await going.count(), 1);
    // Opening an in-progress shiur asks the shiur page to resume.
    await going.nth(0).locator('a.al-row').click();
    await page.waitForFunction(id => location.hash === '#/audio/shiur/' + id, ids[0]);
    await page.locator('h1.al-title').waitFor();
    assert.equal(await page.evaluate(() => sessionStorage.getItem('akiva.played.resume')), null, 'Resume request consumed');
    // Play tracking: start, finish, and play again past 30 seconds.
    const states = await page.evaluate(id => {
      const a = new EventTarget(); Object.assign(a, {duration: 600, currentTime: 0, paused: false, ended: false});
      const fire = n => a.dispatchEvent(new Event(n));
      const read = () => JSON.parse(localStorage.getItem('akiva.played'))[id];
      const out = [];
      const stop = window.AkivaAudioLibrary.trackPlay(a, id);
      fire('play'); for (let s = 1; s <= 100; s++) { a.currentTime = s; fire('timeupdate'); }
      a.paused = true; fire('pause'); out.push(read());
      a.paused = false; fire('play'); a.currentTime = 575; fire('timeupdate'); a.paused = true; fire('pause'); out.push(read());
      a.currentTime = 0; a.paused = false; fire('play'); for (let s = 1; s <= 10; s++) { a.currentTime = s; fire('timeupdate'); } a.paused = true; fire('pause'); out.push(read());
      a.paused = false; fire('play'); for (let s = 11; s <= 45; s++) { a.currentTime = s; fire('timeupdate'); } a.paused = true; fire('pause'); out.push(read());
      stop(); return out;
    }, ids[3]);
    assert.equal(states[0].pos, 100); assert(!states[0].done, 'Not finished at 100 of 600');
    assert(states[1].done && states[1].pos === 0, 'Finished in the last minute');
    assert(states[2].done, 'A short replay keeps it finished');
    assert(!states[3].done && states[3].pos === 45, 'Playing again past 30 seconds moves it back to In progress');
    await go('#/audio/played');
    assert.equal(await page.locator('#alInProgress + .al-list .al-played-item').count(), 2);
    // A removed shiur comes back once it is played again.
    console.log('PASS', width, 'Recently Played tab');
  } finally {
    await context.close();
  }
}

(async () => {
  let base = urlIndex > 0 ? process.argv[urlIndex + 1].replace(/\/$/, '') : '';
  if (!base) { await new Promise(r => server.listen(0, '127.0.0.1', r)); base = 'http://127.0.0.1:' + server.address().port; }
  const browser = await chromium.launch();
  try { for (const width of [1280, 390]) await run(browser, base, width); }
  finally { await browser.close(); server.close(); }
})().catch(e => { console.error(e); process.exit(1); });
