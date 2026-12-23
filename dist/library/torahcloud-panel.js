/* TorahCloud panel: when a footnote cites a meforash on a pasuk, show that passage (Hebrew + TorahCloud's English)
   inside our own source panel, with TorahCloud's credit, license and link.
   One file for both apps: the Rav Tzadok reader (inside its own script) and the Shas & Halachah Library (after tos.js).

   STATUS: LIVE since 22 Dec 2026, by Akiva's decision. With MODE 'off' this file changes nothing in either app.
   - 'sample' works only on this computer (localhost), with ?torahcloud=sample in the address. Its text is our own
     placeholder, not TorahCloud's.
   - 'live' asks TorahCloud's pilot API (v1) for one passage at a time, straight from the reader's browser. No key is
     used here: the key TorahCloud issued is for our connector's server only and must never appear in this file.
   Terms agreed by email with TorahCloud (Natanel), 21-22 Dec 2026: free, ad-free libraries only; "Powered by
   TorahCloud" linking to the passage, CC BY-NC-SA 4.0 and the passage's source/license in each panel; no bulk copy of
   the text in our repos. The browser keeps a passage for up to 24 hours, as TorahCloud's reply allows. */
(() => {
  'use strict';
  const MODE = 'live';           // 'off' | 'live'
  const ENDPOINT = 'https://torahcloud.org/api/v1/passage';   // pilot v1, 22 Dec 2026; allows our two addresses only
  const PILOT = new Set(['ramban', 'ohr-hachaim', 'kli-yakar', 'rabbeinu-bahya', 'alshich', 'malbim', 'meshekh-chokhmah', 'metzudatdavid', 'radak', 'rashbam', 'haktav-vehakabalah']);
  const SITE = 'https://torahcloud.org/', LICENSE = 'CC BY-NC-SA 4.0', LICENSE_URL = 'https://creativecommons.org/licenses/by-nc-sa/4.0/';
  const TIMEOUT = 8000, MAX_VERSES = 5;

  /* ---------- which passage does a citation mean? ---------- */
  const BOOKS = { Genesis: 'bereshit', Exodus: 'shemot', Leviticus: 'vayikra', Numbers: 'bamidbar', Deuteronomy: 'devarim', Joshua: 'yehoshua', Judges: 'shoftim',
    'I Samuel': 'shmuel-1', 'II Samuel': 'shmuel-2', 'I Kings': 'melakhim-1', 'II Kings': 'melakhim-2', Isaiah: 'yeshayahu', Jeremiah: 'yirmeyahu', Ezekiel: 'yechezkel',
    Hosea: 'hoshea', Joel: 'yoel', Amos: 'amos', Obadiah: 'ovadyah', Jonah: 'yonah', Micah: 'mikhah', Nahum: 'nachum', Habakkuk: 'chavakuk', Zephaniah: 'tzefanyah',
    Haggai: 'chaggai', Zechariah: 'zekharyah', Malachi: 'malakhi', Psalms: 'tehillim', Proverbs: 'mishlei', Job: 'iyov', 'Song of Songs': 'shir-hashirim', Ruth: 'ruth',
    Lamentations: 'eicha', Ecclesiastes: 'kohelet', Esther: 'esther', Daniel: 'daniel', Ezra: 'ezra', Nehemiah: 'nechemiah', 'I Chronicles': 'divrei-hayamim-1', 'II Chronicles': 'divrei-hayamim-2', Bereshit: 'bereshit', Shemot: 'shemot', Vayikra: 'vayikra', Bamidbar: 'bamidbar', Devarim: 'devarim' };
  const TORAH = new Set(['bereshit', 'shemot', 'vayikra', 'bamidbar', 'devarim']);
  // TorahCloud's key: [the name we show, the spellings our footnotes use]
  const WORKS_TC = {
    rashi: ['Rashi', 'Rashi'], rashbam: ['Rashbam', 'Rashbam'], ramban: ['Ramban', 'Ramban'], ibnezra: ['Ibn Ezra', 'Ibn Ezra'], radak: ['Radak', 'Radak'], sforno: ['Sforno', 'Sforno'],
    'rabbeinu-bahya': ['Rabbeinu Bachya', 'Rabbeinu Bahya', 'Rabbeinu Bachya'], abarbanel: ['Abarbanel', 'Abarbanel', 'Abravanel'], alshich: ['Alshich', 'Alshich', 'Alshekh', 'Alshikh'],
    'kli-yakar': ['Kli Yakar', 'Kli Yakar'], 'ohr-hachaim': ['Ohr HaChaim', 'Or HaChaim', 'Ohr HaChaim'], metzudatdavid: ['Metzudas David', 'Metzudat David'], metzudatzion: ['Metzudas Tzion', 'Metzudat Zion'],
    malbim: ['Malbim', 'Malbim'], 'haktav-vehakabalah': ['HaKsav VehaKabbalah', 'HaKtav VeHaKabalah', 'HaKtav VeHaKabbalah', 'HaKetav VeHaKabbalah'],
    'meshekh-chokhmah': ['Meshech Chochmah', 'Meshech Hochma', 'Meshekh Chokhmah', 'Meshech Chochmah'], 'haamek-davar': ['Haamek Davar', 'Haamek Davar'], 'torah-temimah': ['Torah Temimah', 'Torah Temimah'],
    chizkuni: ['Chizkuni', 'Chizkuni'], 'daat-zekenim': ['Daas Zekeinim', "Da'at Zekenim", 'Daat Zkenim', 'Daat Zekenim'], 'hadar-zekenim': ['Hadar Zekeinim', 'Hadar Zekenim'], 'tzror-hamor': ['Tzror HaMor', 'Tzror HaMor'],
    'toledot-yitzchak': ['Toldos Yitzchak', 'Toledot Yitzchak'], ralbag: ['Ralbag', 'Ralbag'], 'bekhor-shor': ['Bechor Shor', 'Bekhor Shor'], 'rabbeinu-chananel': ['Rabbeinu Chananel', 'Rabbeinu Chananel'],
    rosh: ['Rosh', 'Rosh'], meiri: ['Meiri', 'Meiri'], shadal: ['Shadal', 'Shadal'], 'siftei-chakhamim': ['Sifsei Chachamim', 'Siftei Chakhamim'], 'gur-aryeh': ['Gur Aryeh', 'Gur Aryeh'],
    mizrachi: ['Mizrachi', 'Mizrachi'], bartenura: ['Bartenura', 'Bartenura'], 'divrei-david': ['Divrei David', 'Divrei David'], riva: ['Riva', 'Riva'], onkelos: ['Onkelos', 'Onkelos'] };
  const NAME_OF = new Map(); for (const [k, [, ...names]] of Object.entries(WORKS_TC)) for (const n of names) NAME_OF.set(n.toLowerCase(), k);
  const BOOK_RX = Object.keys(BOOKS).sort((a, b) => b.length - a.length).join('|');
  const REF = new RegExp(`^(.+?)(?: on Torah,? | on |, | )(${BOOK_RX})[ .](\\d+)[:.](\\d+)(?:[:.]\\d+)?(?:-(\\d+)(?:[:.](\\d+))?)?$`);
  // null for anything TorahCloud does not have: Rashi on the Gemara, a whole perek, a pasuk alone, another sefer
  function locate(value) {
    const ref = String(value || '').replace(/_/g, ' ').replace(/[’`]/g, "'").replace(/[–—]/g, '-').replace(/\s+/g, ' ').trim();
    const m = ref.match(REF); if (!m) return null;
    const book = BOOKS[m[2]], name = m[1].toLowerCase();
    // "Targum Jonathan" is Targum Yonasan ben Uziel on the Neviim and the so-called Yonasan on the Torah
    const key = name === 'targum jonathan' ? (TORAH.has(book) ? 'targum-pseudo-jonathan' : 'targumjonathan') : NAME_OF.get(name);
    if (!key || (mode !== 'sample' && !PILOT.has(key))) return null;
    const verse = +m[4], hasComment = /[:.]\d+[:.]\d+[:.]\d+/.test(ref);
    // "1:3-5" is a run of pesukim; "1:3:1-2" is comments on one pasuk; "1:30-2:3" runs into the next perek
    let end = verse; if (m[5] && !m[6] && !hasComment && +m[5] > verse) end = Math.min(+m[5], verse + MAX_VERSES - 1);
    return { key, name: key.startsWith('targum') ? 'Targum Yonasan' : WORKS_TC[key][0], book, bookName: m[2], chapter: +m[3], verse, end };
  }
  const pageUrl = (loc, verse = loc.verse) => `${SITE}${loc.book}/${loc.chapter}#v${verse}-${loc.key}`;

  /* ---------- the passage ---------- */
  const mode = (() => {
    if (/^(localhost|127\.0\.0\.1|\[::1\])$/.test(location.hostname)) { const q = new URLSearchParams(location.search).get('torahcloud'); if (q === 'sample') return 'sample'; if (q === 'off') return 'off'; if (q === 'live') return 'live'; }
    return MODE === 'live' && /^https:\/\//.test(ENDPOINT) ? 'live' : 'off';
  })();
  const request = (loc, verse) => { const u = new URL(ENDPOINT); u.searchParams.set('book', loc.book); u.searchParams.set('chapter', loc.chapter); u.searchParams.set('verse', verse); u.searchParams.set('commentator', loc.key); return u.href; };
  // The reply must name the passage we asked for: a neighbouring or default meforash is never shown under this name.
  function normalize(d, loc, verse) {
    if (!d || typeof d !== 'object') throw Error('unreadable reply');
    const q = d.query || {};
    if (q.book !== loc.book || +q.chapter !== loc.chapter || +q.verse !== verse || q.commentator !== loc.key || (d.commentator && d.commentator.key !== loc.key)) throw Error('the reply is for a different passage');
    if (d.found === false) return [];
    const site = x => String(x || '').replace(/\s*\(https?:[^)]*\)/g, '');
    return (Array.isArray(d.comments) ? d.comments : []).filter(x => x && (x.hebrew || x.english)).sort((a, b) => (a.index || 0) - (b.index || 0)).map(x => {
      const lic = x.license || d.license || {}, by = x.attribution || {}, own = lic.english === LICENSE;
      return { heTitle: x.hebrewTitle || '', enTitle: /[א-ת]/.test(x.englishTitle || '') ? '' : x.englishTitle || '', he: x.hebrew || '', en: x.english || '', license: lic.english || lic.compiled || '', licenseUrl: own ? LICENSE_URL : /^CC BY 4\.0$/.test(lic.english || '') ? 'https://creativecommons.org/licenses/by/4.0/' : lic.url || '', translator: site(by.englishTranslator), source: site(by.hebrewSource) };
    });
  }
  const memory = new Map();      // this visit only
  function passage(loc, verse) {
    const id = [loc.book, loc.chapter, verse, loc.key].join('/');
    if (!memory.has(id)) memory.set(id, (async () => {
      let reply;
      if (mode === 'sample') { await new Promise(r => setTimeout(r, 150)); reply = window.TORAHCLOUD_SAMPLE ? window.TORAHCLOUD_SAMPLE(id, loc, verse) : null; }
      else {
        const stop = new AbortController(), t = setTimeout(() => stop.abort(), TIMEOUT);
        try { const r = await fetch(request(loc, verse), { signal: stop.signal, credentials: 'omit', referrerPolicy: 'strict-origin' }); if (!r.ok && r.status !== 404) throw Error('HTTP ' + r.status); reply = await r.json(); if (r.status === 404 && reply.error !== 'commentary_not_found') throw Error('HTTP 404'); }
        finally { clearTimeout(t); }
      }
      return normalize(reply, loc, verse);
    })().catch(e => { memory.delete(id); throw e; }));
    return memory.get(id);
  }

  /* ---------- the card ---------- */
  const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  // text from another site: only plain emphasis survives, everything else is shown as text
  const clean = s => esc(s).replace(/&lt;(\/?)(b|strong|i|em|p)&gt;/gi, '<$1$2>').replace(/&lt;br\s*\/?&gt;|\r?\n/gi, '<br>').replace(/&amp;(quot|amp|#39|nbsp);/g, '&$1;');
  const safeUrl = u => { try { const x = new URL(u); return x.protocol === 'https:' ? x.href : ''; } catch { return ''; } };
  function credit(loc, verse, items) {
    const uniq = k => [...new Set(items.map(x => x[k]).filter(Boolean))];
    const lics = [...new Map(items.map(x => [x.license || LICENSE, safeUrl(x.licenseUrl) || (!x.license || x.license === LICENSE ? LICENSE_URL : '')])).entries()];
    const extra = [...uniq('translator').map(t => 'Translation: ' + t), ...uniq('source').map(s => 'Hebrew: ' + s)];
    return `<div class="tc-credit"><a class="tc-by" href="${esc(pageUrl(loc, verse))}" target="_blank" rel="noopener">Powered by TorahCloud ↗</a><span>${lics.map(([l, u]) => u ? `<a href="${esc(u)}" target="_blank" rel="noopener license">${esc(l)}</a>` : esc(l)).join(', ')}</span>${extra.map(x => `<span>${esc(x)}</span>`).join('')}</div>`;
  }
  const shownTitle = loc => `${loc.name} on ${loc.bookName} ${loc.chapter}:${loc.verse}${loc.end > loc.verse ? '–' + loc.end : ''}`;
  // fills host; resolves true when it shows the passage itself
  async function fill(host, loc, alive) {
    host.className = 'tc-card'; host.setAttribute('aria-live', 'polite');
    const title = shownTitle(loc);
    host.innerHTML = `<div class="tc-wait">Opening ${esc(title)}…</div>`;
    const verses = []; for (let v = loc.verse; v <= loc.end; v++) verses.push(v);
    let got; try { got = await Promise.all(verses.map(v => passage(loc, v))); } catch (e) { got = null; }
    if (!alive()) return false;
    if (!got) { host.className = 'tc-card tc-small'; host.innerHTML = `TorahCloud’s translation could not be opened just now. <a href="${esc(pageUrl(loc))}" target="_blank" rel="noopener">View it on TorahCloud ↗</a>`; return false; }
    if (!got.some(x => x.length)) { host.className = 'tc-card tc-small'; host.textContent = `TorahCloud has no ${loc.name} on this pasuk.`; return false; }
    host.innerHTML = (mode === 'sample' ? '<div class="tc-sample">Private preview · placeholder text, not TorahCloud’s</div>' : '') + `<div class="tc-title">${esc(title)}</div>` +
      got.map((items, i) => !items.length ? '' : `${verses.length > 1 ? `<div class="tc-verse">${esc(loc.bookName)} ${loc.chapter}:${verses[i]}</div>` : ''}` +
        items.map(x => `<div class="tc-row">${x.he ? `<div class="tc-he" lang="he" dir="rtl">${x.heTitle ? `<b>${clean(x.heTitle)}</b> ` : ''}${clean(x.he)}</div>` : ''}${x.en ? `<div class="tc-en" lang="en" dir="ltr">${x.enTitle ? `<b>${clean(x.enTitle)}</b> ` : ''}${clean(x.en)}</div>` : ''}</div>`).join('') + credit(loc, verses[i], items)).join('');
    return true;
  }
  const api = { mode, locate, pageUrl, normalize, clean };
  window.AkivaTorahCloud = api;
  if (mode === 'off') return;

  const css = document.createElement('style');
  css.textContent = `.tc-card{border:1px solid var(--line);border-top:3px solid var(--tc);border-radius:8px;padding:16px 18px 12px;margin:0 0 18px;background:var(--tc-bg)}
.tc-card.tc-small,.tc-wait{font:14px/1.5 var(--tc-ui);color:var(--muted)}.tc-card.tc-small{border-top-width:1px;padding:10px 14px}.tc-small a{color:inherit}
.tc-title{font:600 13px/1.4 var(--tc-ui);color:var(--tc);margin-bottom:10px}.tc-verse{font:600 12px var(--tc-ui);color:var(--muted);margin:14px 0 4px}
.tc-sample{font:600 12px/1.4 var(--tc-ui);background:#7a3b12;color:#fff;border-radius:4px;padding:5px 9px;margin-bottom:12px}
.tc-row{padding:0 0 12px}.tc-row+.tc-row{border-top:1px solid var(--line);padding-top:12px}
.tc-he{font-family:var(--he);font-size:21px;line-height:1.75;text-align:right}.tc-en{font-family:var(--tc-serif);font-size:18px;line-height:1.6;margin-top:6px}.tc-he p,.tc-en p{margin:0 0 .6em}
.tc-credit{display:flex;flex-wrap:wrap;gap:4px 14px;border-top:1px solid var(--line);padding-top:10px;font:12.5px/1.5 var(--tc-ui);color:var(--muted)}.tc-credit a{color:inherit;text-decoration:underline;text-underline-offset:2px}.tc-credit .tc-by{font-weight:600;color:var(--tc)}
.tc-sefaria{display:inline-block;margin-top:6px;font:12.5px/1.5 var(--tc-ui);color:var(--muted)}
.tc-also>summary{cursor:pointer;font:600 13.5px var(--tc-ui);color:var(--muted);padding:6px 0 12px}
:root{--tc:var(--forest,var(--green));--tc-bg:var(--bg);--tc-ui:var(--ui,var(--sans));--tc-serif:var(--en,var(--serif))}
#panel.mode-he .tc-en,#panel.mode-en .tc-he{display:none}
#tcHost:has(~ #pContent[data-source-lang="he"]) .tc-en,#tcHost:has(~ #pContent[data-source-lang="en"]) .tc-he{display:none}`;
  document.head.appendChild(css);
  let turn = 0;

  /* ---------- the Rav Tzadok reader ---------- */
  if (typeof openSourceStudy === 'function' && typeof showTab === 'function') {
    const baseStudy = openSourceStudy, baseTab = showTab;
    openSourceStudy = function (ref, context, url) {
      const done = baseStudy(ref, context, url), loc = locate(ref), my = ++turn, content = document.getElementById('pContent');
      if (loc && content) {
        const host = document.createElement('div'); host.id = 'tcHost'; content.before(host);     // beside the reader's own source view, which stays as it is
        fill(host, loc, () => my === turn && host.isConnected);
      }
      return done;
    };
    showTab = function (...a) { turn++; document.getElementById('tcHost')?.remove(); return baseTab(...a); };
    if (typeof renderConnections === 'function') { const baseConn = renderConnections; renderConnections = function (...a) { turn++; document.getElementById('tcHost')?.remove(); return baseConn(...a); }; }
    return;
  }
  /* ---------- the Shas & Halachah Library ---------- */
  if (typeof openSource === 'function' && typeof closePanel === 'function') {
    const baseSource = openSource;
    openSource = async function (ref, opts) {
      const loc = locate(ref), my = ++turn;
      if (!loc) return baseSource(ref, opts);
      const body = document.getElementById('panelBody'), host = document.createElement('div');
      const alive = () => my === turn && !document.getElementById('panel').hidden && [ref, shownTitle(loc)].includes(document.getElementById('panelTitle').textContent);
      const shown = fill(host, loc, alive);
      const base = baseSource(ref, opts); body.prepend(host);                                   // shown at once, before Sefaria answers
      const both = Promise.all([base, shown]);
      shown.then(() => { if (alive() && !host.isConnected) body.prepend(host); });
      const [, ok] = await both; if (!alive()) return;
      if (ok) { const also = document.createElement('details'); also.className = 'tc-also'; also.innerHTML = '<summary>The same source from Sefaria</summary>';
        for (const n of [...body.childNodes]) if (n !== host) also.append(n); body.append(also); }
      if (ok) {                                                                                  // TorahCloud leads; Sefaria stays as the Hebrew's own source
        document.getElementById('panelTitle').textContent = shownTitle(loc);
        const top = document.querySelector('#panelTools a[href*="sefaria.org"]');
        if (top) { const a = document.createElement('a'); a.className = 'tc-sefaria'; a.href = top.href; a.target = '_blank'; a.rel = 'noopener'; a.textContent = 'Hebrew source on Sefaria ↗'; host.append(a); top.href = pageUrl(loc); top.textContent = 'Open on TorahCloud ↗'; }
      }
      if (!host.isConnected) body.prepend(host); body.scrollTop = 0;
    };
  }
})();
