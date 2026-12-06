/* HaMafteach HaShalem search and shiur builder for the Rav Tzadok Library reader.
   #/mafteach?q=…      ask anything: a question, a word or topic, a pasuk, a daf, a midrash, a parsha
   #/mafteach?topic=ID one Mafteach heading with all its entries
   #/shiur?topic=ID    a source sheet on a topic, built from the Mafteach
   #/shiur?parsha=KEY  a source sheet on a parsha: Pri Tzaddik on the parsha, its pesukim in Rav Tzadok, its themes
   Data: ../mcp-data/mafteach/ (the same files the MCP server reads; scripts/build-mafteach-index.mjs) and
   mafteach/ (the reader panel's per-sefer files). Queries may be Hebrew, English or Ashkenazi/Sefardi transliteration.
   The matching logic is a port of cloudflare/mcp.mjs (mafteach_* tools); scripts/test-mafteach-search.mjs checks parity. */
(function (root, factory) {
  const api = factory();
  if (typeof module === 'object' && module.exports) module.exports = api;
  else root.AkivaMafteachSearch = api;
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  'use strict';
  const VERSION = '20261202-mafteach-faq-v13';
  let ASK_URL = 'https://akiva-publishing-kisvei-rav-tzadok.akivagutnicki.workers.dev/ask';
  let SEARCH_URL = 'https://akiva-publishing-kisvei-rav-tzadok.akivagutnicki.workers.dev/search';
  let BASE = '../mcp-data/mafteach/';
  let PANEL_BASE = 'mafteach/';
  let LINKS_BASE = 'mafteach-links/';
  const memo = new Map();
  let loader = async url => { const r = await fetch(url); if (!r.ok) throw new Error('HTTP ' + r.status + ' ' + url); return url.endsWith('.txt') ? r.text() : r.json(); };
  const load = url => { if (!memo.has(url)) { const p = loader(url); memo.set(url, p); p.catch(() => memo.delete(url)); } return memo.get(url); };
  const loadMaf = rel => load(BASE + rel);
  const loadShard = rel => loadMaf(rel).catch(() => []);
  function configure(o = {}) { if (o.base) BASE = o.base; if (o.panelBase) PANEL_BASE = o.panelBase; if (o.linksBase) LINKS_BASE = o.linksBase; if (o.askUrl !== undefined) ASK_URL = o.askUrl; if (o.searchUrl !== undefined) SEARCH_URL = o.searchUrl; ANS = null; if (o.loader) loader = o.loader; memo.clear(); M = null; }

  // ------------------------------------------------------------ normalization (as cloudflare/mcp.mjs)
  function table() {
    const t = new Array(65536);
    for (let c = 0; c < 65536; c++) t[c] = String.fromCharCode(c);
    for (let c = 0x41; c <= 0x5a; c++) t[c] = String.fromCharCode(c + 32);
    for (let c = 0xc0; c <= 0x24f; c++) t[c] = String.fromCharCode(c).normalize('NFKD').replace(/[̀-ͯ]/g, '').toLowerCase();
    for (let c = 0x300; c <= 0x36f; c++) t[c] = '';
    for (let c = 0x591; c <= 0x5c7; c++) t[c] = '';
    for (const c of [0x5be, 0x5c0, 0x5c3, 0x5c6]) t[c] = ' ';
    t[0x5da] = 'כ'; t[0x5dd] = 'מ'; t[0x5df] = 'נ'; t[0x5e3] = 'פ'; t[0x5e5] = 'צ';
    for (let c = 0xfb1d; c <= 0xfb4f; c++) t[c] = [...String.fromCharCode(c).normalize('NFKD')].map(x => t[x.charCodeAt(0)]).join('');
    for (const ch of '׳״\'"`´ʼ‘’‚‛“”„​‌‍‎‏­⁠﻿') t[ch.charCodeAt(0)] = '';
    for (const ch of ' \t\n\r\f\v              　.,;:!?()[]{}<>«»‹›–—―‐‑‒-…/\\|*~_=+•·§¶#@$%^&') t[ch.charCodeAt(0)] = ' ';
    return t;
  }
  let TABLE = null;
  function norm(s) {
    TABLE = TABLE || table();
    let out = ' ', sp = true;
    s = String(s || '');
    for (let i = 0; i < s.length; i++) {
      const r = TABLE[s.charCodeAt(i)];
      if (r === ' ') { if (!sp) { out += ' '; sp = true; } } else if (r) { out += r; sp = false; }
    }
    if (!sp) out += ' ';
    return out;
  }
  function skel(s) {
    return String(s).toLowerCase().normalize('NFKD').replace(/[̀-ͯ]/g, '')
      .split(/[^a-z]+/).map(w => w.replace(/([aeiou])h$/, '$1')).join('')
      .replace(/c(?!h)/g, 'k').replace(/kh/g, 'ch').replace(/s/g, 't').replace(/th/g, 't').replace(/ph/g, 'f')
      .replace(/[aeiouy]/g, '').replace(/(.)\1+/g, '$1');
  }
  const wordSkels = s => String(s).split(/[^A-Za-zÀ-ɏ']+/).filter(Boolean).map(skel).filter(Boolean);
  function wordsIn(needle, hay) {
    const h = wordSkels(hay);
    for (let i = 0; i + needle.length <= h.length; i++) if (needle.every((w, j) => h[i + j] === w)) return true;
    return false;
  }
  const heKey = s => norm(String(s || '')).replace(/[^א-ת]/g, '');
  function refKey(s) { return String(s).split(/(\d+)/).map((part, i) => (i % 2 ? String(+part) : skel(part))).filter(Boolean).join('|'); }
  const fileKey = s => String(s).toLowerCase().normalize('NFKD').replace(/[̀-ͯ]/g, '').replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '');
  const MAF_STOP = new Set(['the', 'of', 'a', 'an', 'and', 'in', 'on', 'to', 'rav', 'tzadok', 'r']);
  const latinKeys = s => {
    const words = String(s).toLowerCase().split(/[^a-z']+/).filter(Boolean);
    const all = skel(words.join(' ')), core = skel(words.filter(w => !MAF_STOP.has(w)).join(' '));
    return [...new Set([all, core].filter(Boolean))];
  };
  function translitKey(s) {
    return String(s).toLowerCase().normalize('NFKD').replace(/[̀-ͯ]/g, '')
      .split(/[^a-z']+/).filter(w => w && !MAF_STOP.has(w)).map(w => w.replace(/'/g, '')
        .replace(/kh/g, 'ch').replace(/ck/g, 'k').replace(/c(?!h)/g, 'k').replace(/ph/g, 'f').replace(/ts/g, 'tz')
        .replace(/th/g, 't').replace(/(?<=.)s(?!h)/g, 't').replace(/(ei|ai|ay|ey)/g, 'e').replace(/oi|oy/g, 'o')
        .replace(/o/g, 'a').replace(/y(?=[^aeiou]|$)/g, 'i').replace(/([aeiou])h$/, '$1').replace(/h$/, '')
        .replace(/(.)\1+/g, '$1')).join('');
  }
  const GEM = { א: 1, ב: 2, ג: 3, ד: 4, ה: 5, ו: 6, ז: 7, ח: 8, ט: 9, י: 10, כ: 20, ך: 20, ל: 30, מ: 40, ם: 40, נ: 50, ן: 50, ס: 60, ע: 70, פ: 80, ף: 80, צ: 90, ץ: 90, ק: 100, ר: 200, ש: 300, ת: 400 };
  const gematria = s => [...String(s).replace(/[^א-ת]/g, '')].reduce((n, c) => n + (GEM[c] || 0), 0);
  const RABBAH_EN = {
    'Bereshit Rabbah': ['Bereishis Rabbah', 'Genesis Rabbah', 'Breishis Rabba', 'בראשית רבה'], 'Shemot Rabbah': ['Shemos Rabbah', 'Exodus Rabbah', 'שמות רבה'],
    'Vayikra Rabbah': ['Leviticus Rabbah', 'ויקרא רבה'], 'Bamidbar Rabbah': ['Numbers Rabbah', 'במדבר רבה'], 'Devarim Rabbah': ['Deuteronomy Rabbah', 'דברים רבה'],
    'Shir HaShirim Rabbah': ['Song of Songs Rabbah', 'Shir Hashirim Rabba', 'שיר השירים רבה'], 'Ruth Rabbah': ['Rus Rabbah', 'רות רבה'],
    'Eichah Rabbah': ['Lamentations Rabbah', 'Eicha Rabba', 'איכה רבה'], 'Kohelet Rabbah': ['Koheles Rabbah', 'Ecclesiastes Rabbah', 'קהלת רבה'],
    'Esther Rabbah': ['Esther Rabba', 'אסתר רבה'],
  };

  // ------------------------------------------------------------ index (as mcp.mjs mafteach())
  let M = null;
// Sound keys: any Latin spelling of a Hebrew word (Ashkenazi, Sefardi, yeshivish, modern Israeli, academic) and the
// Hebrew itself reduce to the same consonant classes. ב/v/b/w; ג; ד; ז and צ/tz/ts/z; ח, כ, ק/ch/kh/k/c/q (and h in
// modern spelling); ט/ת t; ס, ש s/sh, and ת as Ashkenazi s; ל מ נ פ ר; vowels, א ה ע י and y dropped; ו as v or a vowel.
// "Vayeishev", "Vayeshev", "Vayeshiv" and וישב all give BSB; "Shabbos", "Shabbat", שבת give SBS / SBT.
const PHON_HE = { ב: 'B', ג: 'G', ד: 'D', ז: 'Z', צ: 'Z', ץ: 'Z', ח: 'K', כ: 'K', ך: 'K', ק: 'K', ט: 'T', ל: 'L', מ: 'M', ם: 'M', נ: 'N', ן: 'N', ס: 'S', ש: 'S', פ: 'P', ף: 'P', ר: 'R' };
function phonHe(s) {
  const words = String(s || '').replace(/[֑-ׇ]/g, '').replace(/(^|[^א-ת])ה['׳](?![א-ת])/g, '$1השם').replace(/[׳״'"`]/g, '').split(/[^א-ת]+/).filter(Boolean);
  if (!words.length) return [];
  const out = new Map();                        // key -> weight: ו read as a vowel first, as v (Vayeishev) a little lower
  for (const sav of ['S', 'T']) for (const vav of [false, true]) {
    const key = (words.map(w => [...w].map((c, i) => i === 0 && /[אע]/.test(c) ? 'A' : i === 0 && c === 'י' ? 'Y' : i === 0 && c === 'ה' ? 'H' : c === 'ת' ? (i === 0 ? 'T' : sav)
      : c === 'ו' ? (vav && i > 0 && i < w.length - 1 && w[i - 1] !== 'ו' && w[i + 1] !== 'ו' ? 'B' : (vav && i === 0 ? 'B' : ''))
      : PHON_HE[c] || '').join('').replace(/(.)\1+/g, '$1')).filter(Boolean).join(' '));
    if (key.replace(/ /g, '').length >= 2 && !out.has(key)) out.set(key, vav ? 0.8 : 1);
  }
  return [...out];
}
function phonLatin(s) {
  const words = String(s || '').toLowerCase().normalize('NFKD').replace(/[̀-ͯ]/g, '').replace(/['’`ʼ-]/g, '').split(/[^a-z]+/).filter(Boolean);
  if (!words.length) return [];
  const one = (w, h) => w.replace(/tch/g, 'ch').replace(/sch/g, 'sh').replace(/sh/g, 'S').replace(/zh/g, 'Z').replace(/t[sz]/g, 'Z')
    .replace(/[ck]h/g, 'K').replace(/ph/g, 'P').replace(/th/g, 'T').replace(/ck/g, 'K').replace(/x/g, 'KS')
    .replace(/h/g, h).replace(/[bvw]/g, 'B').replace(/g/g, 'G').replace(/d/g, 'D').replace(/z/g, 'Z').replace(/[ckq]/g, 'K')
    .replace(/t/g, 'T').replace(/s/g, 'S').replace(/[fp]/g, 'P').replace(/l/g, 'L').replace(/m/g, 'M').replace(/n/g, 'N').replace(/r/g, 'R')
    .replace(/[a-z]/g, '').replace(/(.)\1+/g, '$1');
  // the start of a word keeps a trace of its letter: a vowel (א/ע), y or i (י), h (ה), so Avrohom stays apart from Yehoram
  const head = (w, iy) => /^[aeou]/.test(w) ? 'A' + w : /^i/.test(w) ? (iy ? 'Y' : 'A') + w : /^y/.test(w) ? 'Y' + w.slice(1) : w;
  const out = new Map();
  const put = (k, w) => { if (k.replace(/ /g, '').length >= 2 && !(out.get(k) >= w)) out.set(k, w); };
  for (const iy of [false, true]) {
    put(words.map(w => { const x = head(w, iy); return /^h(?!h)/.test(x) && !/^(ch|sh|kh|th|ph)/.test(x) ? 'H' + one(x.slice(1), '') : x[0] === 'A' || x[0] === 'Y' ? x[0] + one(x.slice(1), '') : one(x, ''); }).filter(Boolean).join(' '), 1);
    put(words.map(w => { const x = head(w.replace(/h$/, ''), iy); return x[0] === 'A' || x[0] === 'Y' ? x[0] + one(x.slice(1), 'K') : one(x, 'K'); }).filter(Boolean).join(' '), 0.5);
  }
  return [...out];
}

  function buildIndex(g) {
    const keys = new Map();
    const add = (k, t, w) => {
      if (!k || k.length < 2) return;
      const l = keys.get(k) || [];
      const prev = l.find(x => x.t === t);
      if (prev) prev.w = Math.max(prev.w, w); else l.push({ t, w });
      keys.set(k, l);
    };
    const addAlias = (a, t, w, english = false) => {
      if (!a) return;
      if (/[א-ת]/.test(a)) {
        add('h:' + heKey(a), t, w);
        for (const [k, kw] of phonHe(a)) { add('p:' + k, t, w * kw); if (k.includes(' ')) for (const pw of k.split(' ')) if (pw.length >= 3) add('pw:' + pw, t, w * kw); }
        return;
      }
      for (const k of latinKeys(a)) add('l:' + k, t, w);
      add((english ? 'e:' : 'v:') + translitKey(a), t, w);
      add('x:' + String(a).toLowerCase().replace(/[^a-z0-9]+/g, ' ').trim(), t, w);
    };
    for (const t of g.terms) {
      addAlias(t.he, t, 3); for (const h of t.he_raw || []) addAlias(h, t, 1);
      addAlias(t.en, t, 3, true);
      for (const a of [...(t.ashk || []), ...(t.sef || [])]) addAlias(a, t, 2.5);
      for (const a of t.en_alt || []) addAlias(a, t, 2, true);
    }
    const sourceNames = new Map(), sourceAliases = new Map();
    const addSource = (a, v) => {
      const al = sourceAliases.get(v.title) || new Set(); al.add(/[א-ת]/.test(a) ? 'h:' + heKey(a) : 'v:' + translitKey(a)); sourceAliases.set(v.title, al); const k = /[א-ת]/.test(a) ? 'h:' + heKey(a) : 'l:' + skel(a); if (k.length > 3 && !sourceNames.has(k)) sourceNames.set(k, v); };
    for (const b of g.books) for (const a of [b.en, b.he, ...(b.he_alt || []), ...(b.variants || [])]) addSource(a, { title: b.en, kind: b.kind });
    for (const [en, alts] of Object.entries(RABBAH_EN)) for (const a of [en, ...alts]) addSource(a, { title: en, kind: 'rabbah' });
    for (const t of g.terms.filter(t => t.kind === 'source_book')) for (const a of [t.he, ...(t.he_raw || []), t.en, ...(t.en_alt || []), ...(t.ashk || []), ...(t.sef || [])]) {
      if (!a) continue;
      for (const v of [a, ...String(a).split(/\s*\/\s*/), String(a).replace(/^(midrash|sefer|the)\s+/i, '')]) if (v) addSource(v, { title: t.he, kind: 'named', term: t });
    }
    return { raw: g, keys, sourceNames, sourceAliases, byId: new Map(g.terms.map(t => [t.id, t])) };
  }
  async function index() { if (!M) M = buildIndex(await loadMaf('glossary.json')); return M; }

  function findTerms(M, query, kinds = ['topic']) {
    const q = String(query).trim();
    const scores = new Map();
    const bump = (t, s) => { if (kinds.includes(t.kind)) scores.set(t, Math.max(scores.get(t) || 0, s)); };
    if (!q) return [];
    if (/[א-ת]/.test(q)) {
      const k = heKey(q);
      const variants = [k, k.replace(/^[והבלמש]/, ''), k.replace(/^ה/, '')].filter(x => x.length >= 2);
      for (const v of variants) for (const { t, w } of M.keys.get('h:' + v) || []) bump(t, 100 + w * 10 - (v === k ? 0 : 5));
      if (k.length >= 2) for (const [key, l] of M.keys) {
        if (!key.startsWith('h:')) continue;
        const hk = key.slice(2);
        if (hk.includes(k) || (k.length >= 4 && k.includes(hk) && hk.length >= 3)) for (const { t, w } of l) bump(t, (hk.startsWith(k) ? 60 : 40) + w);
      }
    } else {
      const qk = latinKeys(q), qwords = wordSkels(q).filter((w, i) => w && !MAF_STOP.has(q.toLowerCase().split(/[^a-z']+/).filter(Boolean)[i]));
      for (const { t, w } of M.keys.get('x:' + q.toLowerCase().replace(/[^a-z0-9]+/g, ' ').trim()) || []) bump(t, 175 + w * 10);
      for (const { t, w } of M.keys.get('v:' + translitKey(q)) || []) bump(t, 160 + w * 10); for (const { t, w } of M.keys.get('e:' + translitKey(q)) || []) bump(t, 100 + w * 10);
      // Sound keys: any Ashkenazi, Sefardi, yeshivish or modern spelling of the Hebrew heading itself
      for (const [k, kw] of phonLatin(q)) {
        const short = k.replace(/[ AYH]/g, '').length < 2;     // one consonant (Eliyahu, Ohel) is too little to go on
        for (const { t, w } of M.keys.get('p:' + k) || []) bump(t, short ? 40 * kw : (115 + w * 10) * kw);
        if (!k.includes(' ') && k.length >= 3) for (const { t, w } of M.keys.get('pw:' + k) || []) bump(t, (80 + w * 5) * kw);
      }
      for (const k of qk) for (const { t, w } of M.keys.get('l:' + k) || []) bump(t, (k.length <= 3 ? 60 : 100) + w * 10);   // a 3-letter skeleton (htm) is too loose to rank high
      for (const t of M.raw.terms) {
        if (!kinds.includes(t.kind)) continue;
        for (const a of [t.en, ...(t.en_alt || []), ...(t.ashk || []), ...(t.sef || [])]) {
          if (!a) continue;
          if (qwords.length && wordsIn(qwords, a)) { bump(t, qwords.length === wordSkels(a).length ? 90 : 55); continue; }
          const ak = skel(a);
          for (const k of qk) if (k.length >= 4 && ak.includes(k)) bump(t, 35);
        }
      }
    }
    // A Latin query that only grazes a heading (a shared fragment of letters) is no answer: say so instead of guessing.
    const ranked = [...scores].sort((a, b) => b[1] - a[1] || (b[0].np ?? b[0].n) - (a[0].np ?? a[0].n)).map(([t, s]) => ({ t, s }));
    return /[א-ת]/.test(q) ? ranked : ranked.filter(x => x.s >= 45);
  }

  // The Zohar by volume and daf, as the corrected part ז keys it: "Zohar I 128b", "Zohar 2 52b", "זהר ח"ג רנו ב", "זוהר חלק א קכח."
  const ZOHAR_RE = /^(?:zohar|zohar hakadosh|זהר|זוהר)\s*(?:vol(?:ume)?\.?\s*|part\s*|חלק\s*|ח['׳"״]?)?\s*(III|II|I|3|2|1|[אבג])['׳"״]?(?=\s|$|,)\s*,?\s*(.*)$/i;
  function zoharVolume(s) {
    const m = String(s).trim().match(ZOHAR_RE);
    if (!m) return null;
    const v = { I: 1, II: 2, III: 3, 1: 1, 2: 2, 3: 3, 'א': 1, 'ב': 2, 'ג': 3 }[m[1].toUpperCase()] || { 'א': 1, 'ב': 2, 'ג': 3 }[m[1]];
    return v ? { title: `Zohar ${'I'.repeat(v)}`, rest: m[2].trim() } : null;
  }

  // An address after a source name: digits "2:7", "88b", "6", or Hebrew numerals "ב ז", "פח ב"; '' for none, null if not an address.
  function parseAddr(rest, kind) {
    if (!rest) return '';
    const d = rest.match(/^(\d+)\s*([ab]|[:.]\s*(\d+))?\s*$/i);
    if (d) return d[3] ? `${d[1]}:${d[3]}` : d[2] && /[ab]/i.test(d[2]) ? `${d[1]}${d[2].toLowerCase()}` : d[1];
    if (!/^[א-ת"'׳״\s:.,]+$/.test(rest)) return null;
    const tok = rest.replace(/[:.,]/g, ' ').split(/\s+/).filter(Boolean);
    const a = gematria(tok[0]);
    if (kind === 'shas' && tok[1] && /^(ע"?[אב]|[אב]|עמוד [אב])$/.test(tok.slice(1).join(' ').replace(/['׳״]/g, '"'))) return `${a}${/ב/.test(tok.slice(1).join(' ')) ? 'b' : 'a'}`;
    if (kind === 'shas' && !tok[1] && /[.:]\s*$/.test(rest)) return `${a}${/:\s*$/.test(rest) ? 'b' : 'a'}`;
    return tok[1] ? `${a}:${gematria(tok[1])}` : String(a);
  }

  function parseSource(M, input) {
    let s = String(input).trim().replace(/\s+/g, ' ').replace(/^(the\s+)?(book of\s+)?/i, '');
    let jt = false;
    if (/^(yerushalmi|jerusalem talmud|talmud yerushalmi|ירושלמי)\s+/i.test(s)) { jt = true; s = s.replace(/^(yerushalmi|jerusalem talmud|talmud yerushalmi|ירושלמי)\s+/i, ''); }
    s = s.replace(/^(bavli|talmud bavli|tb|בבלי|מסכת|masechta|masechet|tractate)\s+/i, '');
    const zv = zoharVolume(s);
    if (zv) {
      const a = parseAddr(zv.rest, 'shas');
      if (a != null) return { title: zv.title, kind: 'shas', addr: a };
    }
    const words = s.split(' ');
    for (let n = Math.min(words.length, 5); n >= 1; n--) {
      const name = words.slice(0, n).join(' '), rest = words.slice(n).join(' ').trim();
      if (/\d/.test(name)) continue;
      const key = /[א-ת]/.test(name) ? 'h:' + heKey(name) : 'l:' + skel(name);
      const hit = M.sourceNames.get(key);
      if (!hit) continue;
      const addr = parseAddr(rest, hit.kind);
      if (addr == null) continue;
      let title = hit.title;
      if (hit.kind === 'shas' && jt) title = `Jerusalem Talmud ${title}`;
      return { ...hit, title, addr };
    }
    const best = findTerms(M, s, ['source_book'])[0];
    if (best && best.s >= 100) return { title: best.t.he, kind: 'named', term: best.t, addr: '' };
    return null;
  }

  // ------------------------------------------------------------ parshiyos (Hebrew chapter:verse numbering, as Sefaria)
  const PARSHIYOS = [
    ['Bereshit', 'בראשית', 'Bereishis', 'Genesis', '1:1', '6:8'], ['Noach', 'נח', 'Noach', 'Genesis', '6:9', '11:32'],
    ['Lech Lecha', 'לך לך', 'Lech Lecha', 'Genesis', '12:1', '17:27'], ['Vayera', 'וירא', 'Vayeira', 'Genesis', '18:1', '22:24'],
    ['Chayei Sara', 'חיי שרה', 'Chayei Sarah', 'Genesis', '23:1', '25:18'], ['Toldot', 'תולדות', 'Toldos', 'Genesis', '25:19', '28:9'],
    ['Vayetzei', 'ויצא', 'Vayeitzei', 'Genesis', '28:10', '32:3'], ['Vayishlach', 'וישלח', 'Vayishlach', 'Genesis', '32:4', '36:43'],
    ['Vayeshev', 'וישב', 'Vayeishev', 'Genesis', '37:1', '40:23'], ['Miketz', 'מקץ', 'Mikeitz', 'Genesis', '41:1', '44:17'],
    ['Vayigash', 'ויגש', 'Vayigash', 'Genesis', '44:18', '47:27'], ['Vayechi', 'ויחי', 'Vayechi', 'Genesis', '47:28', '50:26'],
    ['Shemot', 'שמות', 'Shemos', 'Exodus', '1:1', '6:1'], ['Vaera', 'וארא', "Va'eira", 'Exodus', '6:2', '9:35'],
    ['Bo', 'בא', 'Bo', 'Exodus', '10:1', '13:16'], ['Beshalach', 'בשלח', 'Beshalach', 'Exodus', '13:17', '17:16'],
    ['Yitro', 'יתרו', 'Yisro', 'Exodus', '18:1', '20:23'], ['Mishpatim', 'משפטים', 'Mishpatim', 'Exodus', '21:1', '24:18'],
    ['Terumah', 'תרומה', 'Terumah', 'Exodus', '25:1', '27:19'], ['Tetzaveh', 'תצוה', 'Tetzaveh', 'Exodus', '27:20', '30:10'],
    ['Ki Tisa', 'כי תשא', 'Ki Sisa', 'Exodus', '30:11', '34:35'], ['Vayakhel', 'ויקהל', 'Vayakhel', 'Exodus', '35:1', '38:20'],
    ['Pekudei', 'פקודי', 'Pekudei', 'Exodus', '38:21', '40:38'], ['Vayikra', 'ויקרא', 'Vayikra', 'Leviticus', '1:1', '5:26'],
    ['Tzav', 'צו', 'Tzav', 'Leviticus', '6:1', '8:36'], ['Shmini', 'שמיני', 'Shemini', 'Leviticus', '9:1', '11:47'],
    ['Tazria', 'תזריע', 'Tazria', 'Leviticus', '12:1', '13:59'], ['Metzora', 'מצורע', 'Metzora', 'Leviticus', '14:1', '15:33'],
    ['Achrei Mot', 'אחרי מות', 'Acharei Mos', 'Leviticus', '16:1', '18:30'], ['Kedoshim', 'קדושים', 'Kedoshim', 'Leviticus', '19:1', '20:27'],
    ['Emor', 'אמור', 'Emor', 'Leviticus', '21:1', '24:23'], ['Behar', 'בהר', 'Behar', 'Leviticus', '25:1', '26:2'],
    ['Bechukotai', 'בחוקותי', 'Bechukosai', 'Leviticus', '26:3', '27:34'], ['Bamidbar', 'במדבר', 'Bamidbar', 'Numbers', '1:1', '4:20'],
    ['Nasso', 'נשא', 'Naso', 'Numbers', '4:21', '7:89'], ["Beha'alotcha", 'בהעלותך', "Beha'aloscha", 'Numbers', '8:1', '12:16'],
    ["Sh'lach", 'שלח', 'Shelach', 'Numbers', '13:1', '15:41'], ['Korach', 'קרח', 'Korach', 'Numbers', '16:1', '18:32'],
    ['Chukat', 'חקת', 'Chukas', 'Numbers', '19:1', '22:1'], ['Balak', 'בלק', 'Balak', 'Numbers', '22:2', '25:9'],
    ['Pinchas', 'פינחס', 'Pinchas', 'Numbers', '25:10', '30:1'], ['Matot', 'מטות', 'Mattos', 'Numbers', '30:2', '32:42'],
    ['Masei', 'מסעי', 'Masei', 'Numbers', '33:1', '36:13'], ['Devarim', 'דברים', 'Devarim', 'Deuteronomy', '1:1', '3:22'],
    ['Vaetchanan', 'ואתחנן', "Va'eschanan", 'Deuteronomy', '3:23', '7:11'], ['Eikev', 'עקב', 'Eikev', 'Deuteronomy', '7:12', '11:25'],
    ["Re'eh", 'ראה', "Re'eh", 'Deuteronomy', '11:26', '16:17'], ['Shoftim', 'שופטים', 'Shoftim', 'Deuteronomy', '16:18', '21:9'],
    ['Ki Teitzei', 'כי תצא', 'Ki Seitzei', 'Deuteronomy', '21:10', '25:19'], ['Ki Tavo', 'כי תבוא', 'Ki Savo', 'Deuteronomy', '26:1', '29:8'],
    ['Nitzavim', 'נצבים', 'Nitzavim', 'Deuteronomy', '29:9', '30:20'], ['Vayeilech', 'וילך', 'Vayeilech', 'Deuteronomy', '31:1', '31:30'],
    ["Ha'Azinu", 'האזינו', 'Haazinu', 'Deuteronomy', '32:1', '32:52'], ["V'Zot HaBerachah", 'וזאת הברכה', "V'zos HaBerachah", 'Deuteronomy', '33:1', '34:12'],
  ].map(([key, he, ashk, book, from, to]) => ({ key, he, ashk, book, from: from.split(':').map(Number), to: to.split(':').map(Number) }));
  const PARSHA_EXTRA = { Shmini: ['Shemini', 'Shmini'], Nasso: ['Naso', 'Nasso'], "Sh'lach": ['Shelach', 'Shlach', 'Shelach Lecha', "Sh'lach Lecha"], Achrei: [],
    "V'Zot HaBerachah": ['Vezos Habracha', 'Zos Habracha', 'VeZot HaBracha'], Chukat: ['Chukas', 'Chukat', 'Hukkat'], Vayera: ['Vayeira', 'Vayera'],
    "Ha'Azinu": ['Haazinu', 'Haazinu'], Bereshit: ['Bereishis', 'Bereshit', 'Breishis', 'Bereishit'], Toldot: ['Toldos', 'Toldot', 'Toledot'] };
  function parshaNames(p) { return [p.key, p.ashk, ...(PARSHA_EXTRA[p.key] || [])]; }
  // A parsha named in the query: the whole query ("Vayeishev", "פרשת וישב"), or after "parshas/parashat/פרשת" in a question.
  function findParsha(q) {
    const s = String(q || '').trim();
    const named = s.match(/(?:^|\s)(?:parshas|parashas|parshat|parashat|parsha|parasha|parshat|sidra|sedra|פרשת|פרשה|פ')\s+(.+)$/i);
    if (!named && /\d/.test(s)) return null;
    const cands = named ? [named[1], ...named[1].split(/\s+/).slice(0, 2).map((w, i, a) => a.slice(0, i + 1).join(' '))] : [s.replace(/[?!.]+$/, '')];
    for (const c of cands) {
      const isHe = /[א-ת]/.test(c);
      for (const p of PARSHIYOS) {
        if (isHe ? heKey(c) === heKey(p.he) : parshaNames(p).some(n => translitKey(n) === translitKey(c) && translitKey(c).length >= 2)) return { ...p, span: c };
      }
    }
    // a parsha named anywhere in a question: "themes in Chayei Sarah", "what does Pri Tzaddik say on parshas Vayeishev"
    const words = (named ? named[1] : s).replace(/[?!.,;:()"“”]+/g, ' ').split(/\s+/).filter(Boolean);
    for (let n = 3; n >= 1; n--) for (let i = 0; i + n <= words.length; i++) {
      const c = words.slice(i, i + n).join(' ');
      const isHe = /[א-ת]/.test(c);
      if (!named && (n === 1 ? (isHe ? heKey(c).length < 3 : c.length < 4) : false)) continue;   // a lone short word needs "parshas"
      const p = PARSHIYOS.find(p => isHe ? heKey(c) === heKey(p.he) && (named || n > 1 || heKey(p.he).length >= 4) : parshaNames(p).some(x => translitKey(x) === translitKey(c)));
      if (p && (named || n > 1 || p.he.includes(' ') === false)) return { ...p, span: c };
    }
    return null;
  }
  const verseCmp = (a, b) => a[0] - b[0] || a[1] - b[1];
  const inParsha = (p, ch, vs) => verseCmp([ch, vs], p.from) >= 0 && verseCmp([ch, vs], p.to) <= 0;

  // ------------------------------------------------------------ understanding a query
  const EN_STOP = new Set(('a an the of in on to and or for with by from at as is are was were be been being do does did what why how when where who whom which whose ' +
    'that this these those there here it its he his him she her they them their we our us i me my you your can could should would will shall may might must ' +
    'about according say says said saying mean means meaning teach teaches taught explain explains explanation idea ideas concept view views opinion ' +
    'relationship connection between rav tzadok tzaddok tzadik hakohen r reb rebbe pri peri tzaddik sefer seforim sefarim book books write writes wrote ' +
    'discuss discusses discussed talk talks speak speaks find show tell me please source sources mafteach also other some any all more most very much many ' +
    'not no yes than then so if but because into over under up down out just only even like').split(' '));
  const HE_STOP = new Set('מה למה מדוע איך היכן איפה מי מתי האם של על את אל עם כי לא הוא היא הם הן זה זו זאת יש אין גם רק כל או אם בין לבין מן לפי עוד אצל ענין עניין רבי צדוק הכהן ר צדקת פרי צדיק בספר ספר'.split(' '));
  function tokens(q) {
    const isHe = /[א-ת]/.test(q);
    const raw = String(q).replace(/[?!.,;:()"“”]+/g, ' ').split(/\s+/).filter(Boolean);
    return raw.map(w => ({ w, keep: isHe || /[א-ת]/.test(w) ? !HE_STOP.has(heKey(w)) && heKey(w).length >= 2 : !EN_STOP.has(w.toLowerCase().replace(/'s$/, '')) && w.length >= 2 }));
  }
  // English/transliteration: an alias spelled exactly so, or the same word in another transliteration, counts;
  // a bare consonant skeleton (emunah ~ moon, called ~ cloud, faith ~ feast) counts only inside a longer phrase.
  function gateLatin(found, phrase, n) {
    const pl = phrase.toLowerCase().replace(/'s$/, '').trim(), pk = translitKey(phrase);
    return found.map(x => {
      const al = [x.t.en, ...(x.t.en_alt || []), ...(x.t.ashk || []), ...(x.t.sef || [])].filter(Boolean);
      const exact = al.some(a => a.toLowerCase() === pl || a.toLowerCase() === pl + 's' || a.toLowerCase() + 's' === pl);
      const tr = pk.length >= 3 && al.some(a => translitKey(a) === pk || (n === 1 && a.split(/\s+/).length <= 3 && !/\s(and|v'|u'|ve|u|vs\.?|versus)\s/i.test(a) && translitKey(a.split(/\s+/)[0]) === pk));   // a pair ("Yishmael and Esav") is not a name
      return { ...x, s: x.s + (exact ? 60 : tr ? 40 : 0), ok: exact || tr || (n > 1 && x.s >= 100) };
    }).filter(x => x.ok).sort((a, b) => b.s - a.s);
  }
  // Misspellings: "Ishamel", "dYishamel" -> Ishmael. Compares the transliteration key of the word with each heading's
  // names (and their first word: "Avraham" in "Avraham Avinu"), allowing about one slip per four letters.
  function dist(a, b, max) {
    if (Math.abs(a.length - b.length) > max) return max + 1;
    const d = Array.from({ length: a.length + 1 }, (_, i) => [i, ...Array(b.length).fill(0)]);
    for (let j = 1; j <= b.length; j++) d[0][j] = j;
    for (let i = 1; i <= a.length; i++) for (let j = 1; j <= b.length; j++) {
      d[i][j] = Math.min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1));
      if (i > 1 && j > 1 && a[i - 1] === b[j - 2] && a[i - 2] === b[j - 1]) d[i][j] = Math.min(d[i][j], d[i - 2][j - 2] + 1);
    }
    return d[a.length][b.length];
  }
  function fuzzyTerms(M, phrase) {
    const k = translitKey(phrase);
    if (k.length < 4) return [];
    const max = Math.max(1, Math.floor(k.length / 4));
    const out = [];
    for (const t of M.raw.terms) {
      if (t.kind !== 'topic' || !t.n) continue;
      let best = 99;
      for (const a of [t.en, ...(t.en_alt || []), ...(t.ashk || []), ...(t.sef || [])]) {
        if (!a) continue;
        const words = a.split(/\s+/);
        for (const c of words.length <= 3 ? [a, words[0]] : [a]) { const ck = translitKey(c); if (ck.length >= 3) best = Math.min(best, dist(k, ck, max)); }
      }
      if (best <= max) out.push({ t, s: 150 - 20 * best });
    }
    return out.sort((a, b) => b.s - a.s || b.t.n - a.t.n).slice(0, 6);
  }
  // Find topics for a whole question: each phrase of 1-3 content words is matched to headings; topics that match more of the
  // question rank first. Returns [{t, score, words:Set}] best first.
  function questionTopics(M, q, { fuzzy = true } = {}) {
    const tok = tokens(q);
    const out = new Map();
    const note = (t, s, from, to) => {
      const cur = out.get(t) || { t, score: 0, words: new Set(), best: 0 };
      for (let i = from; i < to; i++) cur.words.add(i);
      cur.best = Math.max(cur.best, s); out.set(t, cur);
    };
    for (let i = 0; i < tok.length; i++) {
      if (!tok[i].keep) continue;
      for (let n = 3; n >= 1; n--) {
        if (i + n > tok.length) continue;
        const span = tok.slice(i, i + n);
        if (!span[n - 1].keep) continue;
        const phrase = span.map(x => x.w).join(' ');
        const isHe = /[א-ת]/.test(phrase);
        let found = findTerms(M, phrase, ['topic']).filter(x => x.t.n > 0);
        if (!isHe) found = gateLatin(found, phrase, n);
        if (!isHe && !found.length && n === 1 && fuzzy) found = fuzzyTerms(M, phrase);
        const top = found.length ? found[0].s : 0;
        const min = isHe ? 100 : 90;
        for (const { t, s } of found.slice(0, 6)) if (s >= min && s >= top - 35) note(t, s + 15 * (n - 1), i, i + n);
      }
    }
    for (const v of out.values()) v.score = v.best + 40 * (v.words.size - 1) + Math.log2(1 + (v.t.np ?? v.t.n)) * 3;   // ranked by the printed index's own weight, not the concordance's counts
    return [...out.values()].sort((a, b) => b.score - a.score);
  }
  // A pasuk/daf/midrash anywhere in the query: "what does Rav Tzadok say on Bereishis 2:7?"
  function findSourceIn(M, q) {
    const bare = q.replace(/[?!]+$/, '').trim();
    const whole = parseSource(M, bare);
    const named = ps => {                              // "Ishmael" must not become Shmuel, nor "Moshe" Amos
      const k = /[א-ת]/.test(bare) ? 'h:' + heKey(bare) : 'v:' + translitKey(bare.replace(/^(the\s+)?(book of\s+)?/i, ''));
      if (ps.kind === 'named') return [ps.term.he, ...(ps.term.he_raw || []), ps.term.en, ...(ps.term.en_alt || []), ...(ps.term.ashk || []), ...(ps.term.sef || [])].filter(Boolean)
        .some(a => (/[א-ת]/.test(a) ? 'h:' + heKey(a) : 'v:' + translitKey(a)) === k);
      return (M.sourceAliases.get(ps.title) || new Set()).has(k);
    };
    if (whole && (whole.addr || named(whole))) return { ...whole, span: q };
    const words = q.replace(/[?!,;()"“”]+/g, ' ').split(/\s+/).filter(Boolean);
    for (let i = 0; i < words.length; i++) for (let j = Math.min(words.length, i + 6); j > i; j--) {
      const span = words.slice(i, j).join(' ');
      if (!/\d/.test(words[j - 1]) && !(j < words.length && false)) continue;
      const ps = parseSource(M, span);
      if (ps && ps.addr) return { ...ps, span };
    }
    // Hebrew address in a Hebrew question: "בראשית ב ז"
    if (/[א-ת]/.test(q)) for (let i = 0; i < words.length; i++) for (let j = Math.min(words.length, i + 5); j > i + 1; j--) {
      const span = words.slice(i, j).join(' ');
      const ps = parseSource(M, span);
      if (ps && ps.addr && ps.kind !== 'named') return { ...ps, span };
    }
    return null;
  }
  async function analyze(q) {
    const M = await index();
    const query = String(q || '').trim();
    const source = findSourceIn(M, query);
    const parsha = findParsha(query);
    let rest = source && source.addr ? query.replace(source.span, ' ').replace(/\s+/g, ' ').trim() : query;
    // a parsha in a question: its name is not a topic ("Chayei Sarah" is not Living or Barley); the rest of the question is
    if (parsha && parsha.span && !(parsha.span === query && parsha.he.includes(' ') === false && /^[A-Za-z]+$/.test(query) && false)) {
      const r2 = rest.replace(parsha.span, ' ').replace(/(^|\s)(parshas|parashas|parshat|parashat|parsha|parasha|sidra|sedra|פרשת|פרשה)(?=\s|$)/gi, ' ')
        .replace(/(^|\s)(themes?|ideas?|topics?|in|of|on|the|for|about|what|are|is)(?=\s|$)/gi, ' ').replace(/\s+/g, ' ').trim();
      if (r2 !== rest.trim() && parsha.span !== query.trim()) rest = r2;
    }
    let whole = rest ? findTerms(M, rest, ['topic']).filter(x => x.t.n > 0) : [];
    const weakAll = whole;
    if (rest && !/[א-ת]/.test(rest)) whole = gateLatin(whole, rest, tokens(rest).filter(x => x.keep).length);
    let topics = rest ? questionTopics(M, rest, { fuzzy: !source && !parsha }) : [];
    // whole-query matches first when strong (an exact heading), then the question's topics
    const strongWhole = whole.filter(x => x.s >= 90).map(x => ({ t: x.t, score: x.s + 100, words: new Set(), best: x.s }));
    const seen = new Set(); const merged = [];
    for (const x of [...strongWhole, ...topics]) if (!seen.has(x.t.id)) { seen.add(x.t.id); merged.push(x); }
    topics = merged;
    const weak = (topics.length ? whole : weakAll).filter(x => !seen.has(x.t.id)).slice(0, 12).map(x => x.t);
    return { query, source, parsha, topics, weak, hebrew: /[א-ת]/.test(query) };
  }

  // ------------------------------------------------------------ answering a question: where to look
  // Every index line that links to a passage (mafteach/answer.json: [English, topic, refs, at length, Hebrew, source]) is
  // scored against the question's words (English by stem, Hebrew with or without prefixes) and the headings the question
  // names; the scores add up per passage, and each passage keeps the lines that earned it.
  let ANS = null;
  const stem = w => { w = w.toLowerCase().replace(/'s$/, ''); if (w.length > 5 && w.endsWith('ies')) return w.slice(0, -3) + 'y'; if (w.length > 5 && /(ing|ness|ment)$/.test(w)) return w.replace(/(ing|ness|ment)$/, ''); if (w.length > 4 && w.endsWith('ed')) return w.slice(0, -2); if (w.length > 3 && w.endsWith('s') && !w.endsWith('ss')) return w.slice(0, -1); return w; };
  const enStems = s => String(s || '').toLowerCase().split(/[^a-z']+/).filter(w => w.length > 2 && !EN_STOP.has(w)).map(stem);
  const heStems = s => { const out = []; for (const w of norm(s).split(' ')) { if (w.length < 2 || HE_STOP.has(w)) continue; out.push(w); if (w.length > 3 && /^[והבלמשכ]/.test(w)) out.push(w.slice(1)); } return out; };
  async function answerIndex() {
    if (ANS) return ANS;
    const rows = await loadMaf('answer.json');
    const df = new Map(), docs = rows.map(r => {
      const en = new Set(enStems(r[0])), he = new Set(heStems(r[4]));
      for (const w of en) df.set('e' + w, (df.get('e' + w) || 0) + 1);
      for (const w of he) df.set('h' + w, (df.get('h' + w) || 0) + 1);
      return { r, en, he };
    });
    return (ANS = { rows, docs, df, N: rows.length });
  }
  // One word, its other names: Shabbos = Shabbat = Sabbath = שבת, teshuvah = repentance = תשובה (the Mafteach's name lists)
  let ALIAS = null;
  function aliases(M) {
    if (ALIAS) return ALIAS;
    ALIAS = new Map();
    for (const t of M.raw.terms) {
      const latin = [t.en, ...(t.en_alt || []), ...(t.ashk || []), ...(t.sef || [])].filter(a => a && !/\s/.test(a.trim()));
      const he = [t.he, ...(t.he_raw || [])].filter(a => a && heKey(a).length >= 2 && !/\s/.test(a.replace(/\([^)]*\)/g, '').trim()));
      if (!latin.length && !he.length) continue;
      // the same word in other spellings and in Hebrew; not English synonyms ("gift" must not become "present")
      const same = [t.en, ...(t.ashk || []), ...(t.sef || [])].filter(a => a && !/\s/.test(a.trim()));
      const group = new Set([...same.flatMap(a => enStems(a).map(x => 'e' + x)), ...he.flatMap(a => heStems(a.replace(/\([^)]*\)/g, '')).slice(0, 1).map(x => 'h' + x))]);
      for (const a of latin) { const k = 'v' + translitKey(a); ALIAS.set(k, new Set([...(ALIAS.get(k) || []), ...group])); }
      for (const a of he) { const k = 'h' + heKey(a.replace(/\([^)]*\)/g, '')); ALIAS.set(k, new Set([...(ALIAS.get(k) || []), ...group])); }
    }
    return ALIAS;
  }
  const Q_FILLER = new Set(('call called calls named name reason reasons mean meaning explain explained say said teach taught learn ' +
    'person people someone thing things way ways matter idea really important significance נקרא נקראת נקראים נקראו אומר אמר כתוב ענין').split(' '));
  async function whereToLook(q, analysis, { limit = 8 } = {}) {
    const A = await answerIndex(), M = await index();
    const idf = k => Math.log(1 + A.N / (1 + (A.df.get(k) || 0)));
    const AL = aliases(M);
    // each word of the question is a group of equivalent terms; a line matching any of them matches the word
    const groups = [];
    for (const x of tokens(q).filter(x => x.keep && !Q_FILLER.has(x.w.toLowerCase()) && !Q_FILLER.has(heKey(x.w)))) {
      const isHe = /[א-ת]/.test(x.w);
      const g = new Set(isHe ? heStems(x.w).map(w => 'h' + w) : enStems(x.w).map(w => 'e' + w));
      for (const k of AL.get(isHe ? 'h' + heKey(x.w) : 'v' + translitKey(x.w)) || []) if (g.size < 12) g.add(k);
      if (g.size) groups.push([...g]);
    }
    const qEn = [], qHe = [];
    const topicW = new Map();
    (analysis?.topics || []).slice(0, 5).forEach((x, i) => topicW.set(x.t.id, i === 0 ? 1 : 0.6));
    const extra = new Map();                         // the English names of the headings the question names
    for (const [id, w] of topicW) for (const t of enStems(M.byId.get(id)?.en || '')) if (!qEn.includes(t)) extra.set(t, Math.max(extra.get(t) || 0, 0.5 * w));
    for (const g of groups) for (const k of g) extra.delete(k.slice(1));
    const terms = [...[...extra].map(([t, w]) => ['e' + t, w])];
    if (!groups.length && !terms.length && !topicW.size) return [];
    const gIdf = groups.map(g => Math.max(...g.map(idf)));
    const byRef = new Map();
    A.docs.forEach((d, i) => {
      let sc = 0, hit = 0;
      groups.forEach((g, gi) => { if (g.some(k => (k[0] === 'e' ? d.en : d.he).has(k.slice(1)))) { sc += gIdf[gi]; hit++; } });
      for (const [k, w] of terms) if ((k[0] === 'e' ? d.en : d.he).has(k.slice(1))) sc += idf(k) * w;
      const tw = topicW.get(d.r[1]) || 0;
      if (tw && (hit || groups.length <= 1)) sc += (groups.length > 1 ? 2 : 4) * tw;
      if (!sc) return;
      if (hit > 1) sc *= 1 + 0.6 * (hit - 1);
      if (groups.length > 1 && hit === groups.length) sc *= 1.5;          // every word of the question
      if (d.r[3]) sc *= 1.3;
      const share = sc / Math.sqrt(d.r[2].length);
      for (const ref of d.r[2]) { const b = byRef.get(ref) || []; b.push([share, i]); byRef.set(ref, b); }
    });
    return [...byRef].map(([ref, ev]) => { ev.sort((a, b) => b[0] - a[0]); return { ref, score: ev.slice(0, 3).reduce((a, x) => a + x[0], 0), ev: ev.slice(0, 3).map(([, i]) => A.rows[i]) }; })
      .sort((a, b) => b.score - a.score).slice(0, limit);
  }
  // The Worker's /search: paragraphs by meaning + HaMafteach lines by meaning + the headings the question names, fused per
  // passage. Rows come back in the shape answerCardHTML and writeAnswer use; null when the server does not answer in time.
  async function fusedLook(q, { limit = 8 } = {}) {
    if (!SEARCH_URL || typeof fetch !== 'function') return null;
    const ctl = typeof AbortController !== 'undefined' ? new AbortController() : null;
    const timer = ctl && setTimeout(() => ctl.abort(), 9000);
    try {
      const r = await fetch(SEARCH_URL, { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ q: String(q).slice(0, 300), k: limit }), signal: ctl?.signal });
      if (!r.ok) return null;
      const j = await r.json();
      const list = (j.results || []).filter(x => x && x.ref).map(x => ({ ref: x.ref, fused: true, ev: (x.why || []).length ? x.why.map(w => [String(w), -1, [], 0, '']) : [['', -1, [], 0, '']] }));
      return list.length ? list : null;
    } catch { return null; } finally { if (timer) clearTimeout(timer); }
  }
  const isQuestion = q => /\?|^(what|why|how|where|when|who|which|is|are|does|do|can|should|מה|למה|מדוע|איך|היכן|מי|האם)\b/i.test(String(q).trim()) || tokens(q).filter(x => x.keep).length >= 3;
  function answerCardHTML(M, q, list) {
    if (!list.length) return '';
    const items = list.map(({ ref, ev }, i) => {
      const T = ev[0][1] >= 0 ? M.byId.get(ev[0][1]) : null;
      return `<li><a class="maf-xref" href="${readLink(ref)}">${E(ref)}</a>${T ? ` <a class="maf-tag" style="text-transform:none;letter-spacing:0" href="${mafHash({ topic: T.id })}">${E(T.en)}</a>` : ''}${ev.some(r => r[3]) ? '<span class="maf-tag">treated at length</span>' : ''}
        ${ev.slice(0, 2).filter(r => r[0] || r[4]).map(r => `<div class="maf-why">${r[0] ? E(r[0]) : ''} <span class="maf-he" lang="he" style="opacity:.75">${E(r[4])}</span></div>`).join('')}</li>`;
    }).join('');
    return `<div class="maf-card maf-answer" data-answer><h2>Where to look</h2>
      <div class="maf-ai" data-ai hidden></div>
      <ol class="maf-list maf-answer-list">${items}</ol>
      <p class="maf-meta">${list[0].fused ? 'Ranked by combining HaMafteach HaShalem with a search by meaning over every paragraph of the library; under each passage, the index line that points to it. Open a passage to read it.' : 'Ranked from HaMafteach HaShalem: the index lines that match your question, added up per passage. Open a passage to read it.'}</p></div>`;
  }
  // A short written answer from these passages only (the worker's /ask, an AI model); every [Ref] becomes a link.
  async function writeAnswer(card, q, list) {
    const box = card.querySelector('[data-ai]'); if (!box || !ASK_URL) return;
    box.hidden = false; box.innerHTML = '<div class="loading">Writing a short answer from these passages…</div>';
    try {
      const passages = await Promise.all(list.slice(0, 6).map(async ({ ref, ev }) => {
        let text = '';
        try { const d = API.fetchText && await API.fetchText(ref); const x = excerpt(d, ref, 140); if (x) text = (x.en ? x.en + ' ' : '') + x.he; } catch {}
        return { ref, lines: ev.slice(0, 3).map(r => [r[0], r[4]].filter(Boolean).join(' — ')), text: text.slice(0, 1400) };
      }));
      const r = await fetch(ASK_URL, { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ q: String(q).slice(0, 300), passages }) });
      if (!r.ok) throw new Error('HTTP ' + r.status);
      const j = await r.json();
      if (!j.answer) throw new Error('no answer');
      const refs = new Set(list.map(x => x.ref));
      const html = E(j.answer).replace(/\[([^\]]{3,80})\]/g, (m, ref) => refs.has(ref) ? `<a href="${readLink(ref)}">${E(ref)}</a>` : '').replace(/\n+/g, '<br>');
      box.innerHTML = `<div class="maf-ai-text">${html}</div><p class="maf-meta" style="margin:6px 0 0">Written by AI from the passages below; read them before relying on it.</p>`;
    } catch { box.hidden = true; }
  }

  // ------------------------------------------------------------ entries
  const FLAG = /^[*?~]+$/;
  function refInfo(r) {
    const [label, ref, bookEn, flags = ''] = r.length === 3 && FLAG.test(r[2] || '') ? [r[0], r[1], null, r[2]] : r;
    const loc = String(label || '').replace(/^[א-ת]{2}-/, '');
    const text = ref || (bookEn ? `${bookEn} ${loc}` : label);
    return { ref: ref || null, text, long: String(flags).includes('*'), unsure: String(flags).includes('?') };
  }
  async function topicEntries(id) { return loadShard(`topic/${id}.json`); }
  async function sourceEntries(ps) {
    if (ps.kind === 'named') return loadShard(`source/b-${ps.term.id}.json`);
    if (!ps.addr) return null;
    const chapter = ps.addr.match(/^\d+/)[0];
    const shard = await loadShard(`source/${fileKey(`${ps.title} ${chapter}`)}.json`);
    const exact = ps.addr.includes(':') || /[ab]$/.test(ps.addr);
    if (exact) return shard.filter(e => e.k === `${ps.title} ${ps.addr}`);
    const re = new RegExp(`^${ps.title.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')} ${chapter}(?:[ab]|:|$)`);
    return shard.filter(e => re.test(e.k || ''));
  }
  const corpusFilter = (list, corpus) => (corpus === 'pt' || corpus === 'rt') ? list.filter(e => e.c === corpus) : list;
  const sndKey = w => skel(w).replace(/v/g, 'b').replace(/w/g, 'b');   // by sound: Lavan = Laban, Efron = Ephron
  // Full-text search inside entry texts (Hebrew words), loading the parts on demand.
  // q's words must all occur (Hebrew as written, English also by sound: Efron = Ephron). A word no entry contains is
  // dropped ("Mearas Machpeilah": the English says "Cave of Machpelah"). alt: Hebrew phrases that match on their own
  // (the Hebrew of the heading the query found, e.g. המכפלה).
  async function searchEntries(M, q, corpus, limit = 200, { alt = [] } = {}) {
    let terms = [...q.matchAll(/"([^"]+)"|(\S+)/g)].map(m => norm(m[1] || m[2]).trim()).filter(Boolean)
      .filter(t => /[א-ת]/.test(t) ? !HE_STOP.has(t.replace(/ /g, '')) : t.length >= 3 && !EN_STOP.has(t));
    const alts = alt.map(a => norm(a).trim()).filter(a => a.replace(/ /g, '').length >= 3);
    if (!terms.length && !alts.length) return { total: 0, hits: [] };
    const parts = corpus === 'rt' ? ['1-2', '3'] : corpus === 'pt' ? ['4', '5', '7'] : M.raw.parts;
    const texts = [];
    for (const p of parts) { try { texts.push(await loadMaf(`text/${p}.txt`)); } catch {} }
    const run = (terms, count) => {
      const skels = terms.map(t => !/[א-ת]/.test(t) && !t.includes(' ') ? (k => k.length >= 3 ? k : null)(sndKey(t)) : null);
      const seen = terms.map(() => 0), hits = []; let total = 0;
      for (const text of texts) for (const line of text.split('\n')) {
        const tab = line.indexOf('\t');
        const hay = line.slice(0, tab);
        let sk = null;
        const has = (t, i) => hay.includes(t) || (skels[i] && (sk = sk || new Set((hay.match(/[a-z]{3,}/g) || []).map(sndKey))).has(skels[i]));
        let all = terms.length > 0;
        terms.forEach((t, i) => { if (has(t, i)) seen[i]++; else all = false; });
        if (all || alts.some(a => hay.includes(' ' + a + ' ') || hay.includes(a))) { total++; if (hits.length < limit) hits.push(JSON.parse(line.slice(tab + 1))); }
      }
      return { total, hits, seen };
    };
    let r = run(terms);
    if (!r.total && terms.length > 1 && r.seen.some(n => n > 0)) r = run(terms.filter((t, i) => r.seen[i] > 0));
    return { total: r.total, hits: r.hits };
  }
  const appUrl = key => (sefariaUrl(key) ? '#/read/' + API.toHash(String(key)) : null);   // sources open in the app's reader
  // Ishbitz-Radzin and Chassidus / Kabbalah / Machshava / Mussar passages for a topic or a source (scripts/ml-parallels/mafteach_links.py)
  async function topicLinks(id) { try { return (await load(LINKS_BASE + `topics-${String(Math.floor(id / 100)).padStart(2, '0')}.json`))[id] || null; } catch { return null; } }
  async function sourceLinks(key) {
    const m = String(key).match(/^(.*?)\s+(\d+)[ab]?(?::\d+)?$/);
    try { return (await load(LINKS_BASE + `sources-${fileKey(m ? `${m[1]} ${m[2]}` : key)}.json`))[key] || null; } catch { return null; }
  }
  const TIER = { strong: 'Strong', likely: 'Likely', possible: 'Possible' };
  const GENRE_HE = { Chassidus: 'חסידות', Kabbalah: 'קבלה', Machshava: 'מחשבה', Mussar: 'מוסר' };
  const viaHTML = via => via.slice(0, 2).map(r => `<a href="${readLink(r)}">${E(r)}</a>`).join(' and ');
  const speaks = what => what.he ? `its own text speaks of <span class="maf-he" lang="he">${E(what.he)}</span>` : `it quotes ${E(what.key)} too`;
  const keepIsh = list => (list || []).filter(x => x[6] || x[1] !== 'possible');
  const keepOut = list => (list || []).filter(x => x[7] || x[3] !== 'possible');
  function ishHTML(list, what, show = 6) {
    if (!list.length) return '<p class="maf-meta">No strong links found.</p>';
    return '<ul class="maf-list">' + list.map((x, i) => {
      const [ref, tier, , via, cites, , rel] = x;
      const parts = [via.length && `reached through Rav Tzadok's ${viaHTML(via)}`, cites.length && `both cite ${cites.slice(0, 2).map(c => appUrl(c) ? `<a href="${appUrl(c)}">${E(c)}</a>` : E(c)).join(' and ')}`, rel && speaks(what)].filter(Boolean);
      return `<li${i >= show ? ' hidden data-more' : ''}><span class="maf-tier maf-${tier}">${TIER[tier]}</span> <a class="maf-xref" href="${readLink(ref)}">${E(ref)}</a><div class="maf-why"><span class="maf-why-label">Why</span> ${parts.join('; ')}.</div></li>`;
    }).join('') + '</ul>' + (list.length > show ? `<button class="maf-more" data-show-more>Show all ${list.length}</button>` : '');
  }
  function outHTML(list, what) {
    if (!list.length) return '<p class="maf-meta">No strong links found.</p>';
    return ['Chassidus', 'Kabbalah', 'Machshava', 'Mussar'].map(g => {
      const l = list.filter(x => x[2] === g); if (!l.length) return '';
      return `<h4 class="maf-genre-h">${g} · <span class="maf-he" lang="he">${GENRE_HE[g]}</span></h4><ul class="maf-list">${l.map(([ref, title, , tier, , via, words, rel]) => {
        const parts = [via.length && `reached through Rav Tzadok's ${viaHTML(via)}`, rel && speaks(what), !rel && words.length && `shared words <span class="maf-he" lang="he">${E(words.slice(0, 3).join(' · '))}</span>`].filter(Boolean);
        return `<li><span class="maf-tier maf-${tier}">${TIER[tier]}</span> <a class="maf-xref" href="${readLink(ref)}">${E(ref)}</a>${title && /[א-ת]/.test(title) ? ` <span class="maf-he" lang="he" style="color:var(--muted)">${E(title)}</span>` : ''}<div class="maf-why"><span class="maf-why-label">Why</span> ${parts.join('; ')}.</div></li>`;
      }).join('')}</ul>`;
    }).join('');
  }
  function schoolsHTML(ish, out, what) {
    return `<section class="maf-sec" data-s="ish"><h3>In the Ishbitz–Radzin works <span class="maf-count">${ish.length}</span></h3><p class="maf-meta">Mei HaShiloach, Beis Yaakov, Sod Yesharim, Tiferes Yosef, Sha'ar HaEmunah, Naos Deshe, Tiferes HaChanochi, Ein HaTecheiles, Pesil Techeiles, Sefunei Temunei Chol, Orchos Chaim — found by the machine-learned parallels of the Rav Tzadok passages here; Strong ones first.</p>${ishHTML(ish, what)}</section>
      <section class="maf-sec" data-s="out"><h3>In Chassidus, Kabbalah, Machshava and Mussar <span class="maf-count">${out.length}</span></h3>${outHTML(out, what)}</section>`;
  }
  function sefariaUrl(key) {
    const m = String(key || '').match(/^(.*?)\s+(\d+[ab]?)(?::(\d+))?$/);
    return m ? 'https://www.sefaria.org/' + m[1].replace(/ /g, '_') + '.' + m[2] + (m[3] ? '.' + m[3] : '') : null;
  }

  // ------------------------------------------------------------ shiur builder (pure: data in, outline out)
  // Topic: the sub-topics with most entries become the sections; in each, the entries the Mafteach marks as treated at
  // length come first, then those with library links, spread across sefarim.
  function planTopicShiur(M, topic, entries, { sections = 6, perSection = 3 } = {}) {
    const linked = entries.filter(e => e.r.some(r => refInfo(r).ref));
    const groups = new Map();
    for (const e of linked) {
      const k = e.U != null ? 'u' + e.U : e.Uh ? 'h' + e.Uh : '_';
      if (!groups.has(k)) groups.set(k, { key: k, sub: e.U != null ? M.byId.get(e.U) : null, subHe: e.Uh || null, entries: [] });
      groups.get(k).entries.push(e);
    }
    let list = [...groups.values()].sort((a, b) => b.entries.length - a.entries.length);
    const general = list.find(g => g.key === '_');
    list = list.filter(g => g.key !== '_' && g.entries.length >= 2).slice(0, general ? sections - 1 : sections);
    if (general) list.unshift(general);
    if (!list.length && linked.length) list = [{ key: '_', sub: null, entries: linked }];
    if (list.length === 1) perSection = Math.max(perSection, 8);          // a heading without sub-headings: one longer section
    else if (list.length <= 3) perSection = Math.max(perSection, 5);
    const usedBooks = new Map(), usedRefs = new Set();
    const bookOf = ref => String(ref).replace(/\s+\d+(:\d+)?$/, '').replace(/^(Peri Tzadik),.*$/, '$1');
    const out = [];
    for (const g of list) {
      const scored = g.entries.map(e => {
        const refs = e.r.map(refInfo).filter(x => x.ref);
        const primary = refs.find(x => x.long) || refs[0];
        const len = e.t.length;
        const score = (primary.long ? 4 : 0) + Math.min(refs.length, 4) * 0.6 + (len > 18 && len < 140 ? 1 : 0) - (usedBooks.get(bookOf(primary.ref)) || 0) * 0.8 - (usedRefs.has(primary.ref) ? 5 : 0);
        return { e, refs, primary, score };
      }).sort((a, b) => b.score - a.score);
      const picks = [];
      for (const x of scored) {
        if (picks.length >= perSection) break;
        if (usedRefs.has(x.primary.ref)) continue;
        picks.push(x); usedRefs.add(x.primary.ref);
        usedBooks.set(bookOf(x.primary.ref), (usedBooks.get(bookOf(x.primary.ref)) || 0) + 1);
      }
      if (picks.length) out.push({ heading: g.sub ? { he: g.sub.he, en: g.sub.en } : g.subHe ? { he: g.subHe, en: '' } : { he: topic.he, en: topic.en, general: true },
        total: g.entries.length, items: picks.map(x => ({ caption: x.e.t, en: x.e.e || '', ref: x.primary.ref, long: x.primary.long, also: x.refs.filter(r => r.ref !== x.primary.ref).map(r => r.ref) })) });
    }
    const books = new Set(entries.flatMap(e => e.r.map(r => refInfo(r)).map(x => x.ref ? bookOf(x.ref) : x.text.replace(/\s+\S+$/, ''))));
    return { kind: 'topic', title: { he: topic.he, en: topic.en }, entries: entries.length, linked: linked.length, books: books.size, sections: out };
  }
  // Parsha: Pri Tzaddik's maamarim on the parsha with their themes; the parsha's pesukim in order with what Rav Tzadok
  // draws from each; the themes that recur.
  function planParshaShiur(p, ptPassages, sourceEntriesList, { perPasuk = 4 } = {}) {
    const maamarim = Object.entries(ptPassages || {}).map(([ref, e]) => ({ ref, topics: (e.t || []).slice(0, 5), sources: (e.s || []).filter(s => /\d/.test(s[0])).slice(0, 4).map(s => s[0]) }))
      .sort((a, b) => (+a.ref.match(/(\d+)$/)?.[1] || 0) - (+b.ref.match(/(\d+)$/)?.[1] || 0));
    const byVerse = new Map();
    for (const e of sourceEntriesList) {
      const m = String(e.k || '').match(/^(\w+) (\d+):(\d+)$/);
      if (!m || m[1] !== p.book || !inParsha(p, +m[2], +m[3])) continue;
      if (!byVerse.has(e.k)) byVerse.set(e.k, { key: e.k, ch: +m[2], vs: +m[3], entries: [] });
      byVerse.get(e.k).entries.push(e);
    }
    const pesukim = [...byVerse.values()].sort((a, b) => a.ch - b.ch || a.vs - b.vs).map(v => {
      const ranked = v.entries.map(e => ({ e, refs: e.r.map(refInfo) })).sort((a, b) => (b.refs.some(r => r.ref) - a.refs.some(r => r.ref)) || b.refs.length - a.refs.length);
      const caps = v.entries.map(e => e.t).filter(t => t.replace(/[^א-ת]/g, '').length > 5).sort((a, b) => a.length - b.length);
      // every source of the pasuk, each passage once (one passage can sit under several of the index's lines)
      const seen = new Set();
      const items = ranked.map(x => ({ caption: x.e.t, refs: x.refs.filter(r => { const k = r.ref || r.text; if (seen.has(k)) return false; seen.add(k); return true; }) })).filter(it => it.refs.length);
      const quote = caps[0] || (/[א-ת]/.test(ranked[0].e.t) ? ranked[0].e.t : '');
      return { key: v.key, quote: quote === v.key ? '' : quote, total: items.length, shown: perPasuk, items };
    });
    const themeCount = new Map();
    for (const m of maamarim) for (const [he, en] of m.topics) { const k = he; const c = themeCount.get(k) || { he, en, n: 0 }; c.n++; themeCount.set(k, c); }
    const themes = [...themeCount.values()].filter(t => t.n >= 2).sort((a, b) => b.n - a.n).slice(0, 14);
    return { kind: 'parsha', title: { he: 'פרשת ' + p.he, en: 'Parshas ' + p.ashk }, parsha: p, maamarim, pesukim, themes,
      range: `${p.book} ${p.from.join(':')}–${p.to.join(':')}` };
  }
  async function ptSectionPassages(p) {
    let ix;
    try { ix = await load(PANEL_BASE + 'index.json'); } catch { return {}; }
    const name = Object.keys(ix.books || {}).find(k => k === 'Peri Tzadik, ' + p.key)
      || Object.keys(ix.books || {}).find(k => k.startsWith('Peri Tzadik, ') && parshaNames(p).some(n => translitKey(k.slice(13)) === translitKey(n)));
    if (!name) return {};
    try { return (await load(PANEL_BASE + ix.books[name].file)).passages || {}; } catch { return {}; }
  }
  async function parshaSources(p) {
    const chapters = []; for (let c = p.from[0]; c <= p.to[0]; c++) chapters.push(c);
    const lists = await Promise.all(chapters.map(c => loadShard(`source/${fileKey(`${p.book} ${c}`)}.json`)));
    return lists.flat();
  }

  // ------------------------------------------------------------ the parsha / Yom Tov builder (mcp-data/mafteach/parsha/, scripts/mafteach-parsha.mjs):
  // every sefer's sections on it, the threads across the schools, and the Akiva shiurim on it
  const lettersKey = s => String(s || '').toLowerCase().normalize('NFKD').replace(/[̀-ͯ]/g, '').replace(/[^a-z]/g, '');
  let DAYS = null, DAYS_LIST = null;
  async function builderIndex() { if (!DAYS) DAYS = loadMaf('parsha/index.json').then(l => (DAYS_LIST = l)).catch(() => { DAYS = null; return []; }); return DAYS; }
  async function builderFor(names) {
    const ks = names.map(lettersKey), list = await builderIndex();
    const x = list.find(p => p.key === names[0] || p.names.some(n => ks.includes(lettersKey(n))));
    return x ? loadMaf(`parsha/${x.key}.json`).catch(() => null) : null;
  }
  function dayButton(t) {
    const ks = [t.en, ...(t.en_alt || []), ...(t.ashk || [])].map(lettersKey).filter(k => k.length >= 3), h = heKey(t.he || '');
    const d = Array.isArray(DAYS_LIST) && DAYS_LIST.find(x => x.kind === 'moed' && (x.names.some(n => ks.includes(lettersKey(n))) || heKey(x.he) === h));
    return d ? `<a class="maf-btn ghost" href="${shiurHash({ day: d.key })}">${E(d.en)} in every sefer</a>` : '';
  }
  function builderPlan(d, shape) {
    if (!d) return [];
    const top = d.themes[0], lab = id => d.terms[id] ? d.terms[id][0] + (d.terms[id][1] ? ` (${d.terms[id][1]})` : '') : '';
    const pick = re => { for (const b of d.sefarim) if (re.test(b.book)) { const p = b.passages.find(p => top && (p.concepts.some(c => c[0] === top.T) || p.topics.includes(top.T))) || b.passages[0]; if (p) return p.ref; } return ''; };
    const theme = top ? lab(top.T) : '', core = pick(/^Peri Tzadik/) || pick(/^(Tzidkat|Resisei|Divrei|Kometz|Likkutei|Dover)/);
    const par = top ? Object.entries(top.schools).filter(([sc]) => !/Tzadok/.test(sc)).map(([sc, r]) => `${r[0]} (${sc.split(' (')[0]})`) : [];
    const sh = d.shiurim.slice(0, 2).map(x => `${x.speaker}, "${x.title}"`).join('; ');
    if (shape === 'newsletter') return [`Rav Tzadok dvar Torah (about two pages): ${core || 'a Pri Tzaddik passage'}${theme ? ` — on ${theme}` : ''}, with a true story from history`, `Beis Yaakov (one page): ${pick(/^Beit Yaakov/) || 'a Beis Yaakov passage'}`, `Imrei Emes / Toras Emes (one page): ${pick(/^Imrei Emet/) || pick(/^Torat Emet/) || 'R. Leibele Eiger on the parsha'}`, 'Halacha: from Otzar HaMelech or Tiferes Tzvi, and from a Radziner rebbe', `Stories: the Akiva biographies, and the shiurim${sh ? ` (${sh})` : ''}`];
    if (shape === 'blog') return [`One idea: ${theme || 'one thread from the list'}`, `Open with a true story or a human moment${sh ? ` (see ${sh})` : ''}`, `Rav Tzadok in his own words: ${core || 'a Pri Tzaddik passage'}`, `Widen it: ${par.slice(0, 2).join('; ') || 'a passage from another school'}`, 'Close with something the reader can carry (1,200–1,800 words, sources as footnotes)'];
    return [`The question${theme ? ` (the thread: ${theme})` : ''}`, `Core passage: ${core || 'a Pri Tzaddik passage'}`, `Across the schools: ${par.join('; ') || 'the passages listed'}`, sh ? `From the shiurim: ${sh}` : 'Sources he builds on, each checked in the original', 'A true story, the takeaway, and a mareh mekomos'];
  }
  function builderText(d, shape) {
    const L = [`${d.kind === 'parsha' ? 'Parshas ' : ''}${d.en} (${d.he}) — ${shape} outline`, ''];
    builderPlan(d, shape).forEach((l, i) => L.push(`${i + 1}. ${l}`));
    L.push('', 'Across the sefarim:');
    for (const b of d.sefarim) L.push(`   ${b.book}: ${b.passages.map(p => p.ref.split(/,\s*/).pop()).join(', ')}`);
    if (d.shiurim.length) { L.push('', 'Shiurim:'); for (const x of d.shiurim) L.push(`   • ${x.speaker}, "${x.title}"`); }
    return L.join('\n');
  }
  function builderHTML(d) {
    if (!d) return '';
    const lab = id => d.terms[id] ? `<span class="maf-he" lang="he">${E(d.terms[id][0])}</span>${d.terms[id][1] ? ` ${E(d.terms[id][1])}` : ''}` : '';
    let school = '', html = `<h2 class="sec">Across the sefarim</h2><p class="maf-meta">Every sefer in the library on ${d.kind === 'parsha' ? 'the parsha' : 'this day'}: ${d.sefarim.reduce((a, b) => a + b.passages.length, 0)} passages in ${d.sefarim.length} sefarim, with each passage's opening words and leading concepts (Akiva Publishing's concordance — open each passage to read it).</p>`;
    for (const b of d.sefarim) {
      if (b.school !== school) { school = b.school; html += `<h3>${E(school)}</h3>`; }
      html += `<details class="maf-card maf-build"><summary><b>${E(b.book)}</b> <span class="maf-meta">${b.passages.length} passage${b.passages.length === 1 ? '' : 's'}</span></summary><ul class="maf-list">${b.passages.map(p => `<li><a href="${readLink(p.ref)}">${E(p.ref)}</a>${p.title ? ` <span class="maf-meta">${E(p.title)}</span>` : ''}${p.open ? `<div class="maf-he" lang="he" style="font-size:.95rem">${E(p.open)}…</div>` : ''}${p.concepts.length || p.topics.length ? `<div class="maf-en">${[...new Set([...p.topics.slice(0, 3), ...p.concepts.map(c => c[0])])].slice(0, 5).map(lab).filter(Boolean).join(' · ')}</div>` : ''}${p.shiurim.length ? `<div class="maf-en">🎧 ${p.shiurim.length} shiur${p.shiurim.length > 1 ? 'im' : ''} on this passage</div>` : ''}</li>`).join('')}</ul></details>`;
    }
    if (d.themes.length) html += `<h2 class="sec">Threads through the schools</h2><p class="maf-meta">Concepts that several schools take up on ${d.kind === 'parsha' ? 'this parsha' : 'this day'} — a natural spine for a shiur or a newsletter.</p><ul class="maf-list">${d.themes.slice(0, 10).map(t => `<li><a href="${mafHash({ topic: t.T })}"><span class="maf-he" lang="he">${E(t.he || '')}</span>${t.en ? ` · ${E(t.en)}` : ''}</a><div class="maf-refs">${Object.entries(t.schools).map(([sc, r]) => `<span>${E(sc.split(' (')[0])}:</span>${r.slice(0, 2).map(x => `<a href="${readLink(x)}">${E(x)}</a>`).join('')}`).join('')}</div></li>`).join('')}</ul>`;
    if (d.shiurim.length) html += `<h2 class="sec">Shiurim on ${d.kind === 'parsha' ? 'the parsha' : 'this day'}</h2><ul class="maf-list">${d.shiurim.map((x, i) => `<li${i >= 12 ? ' hidden data-more' : ''}>${E(x.title)} <span class="maf-meta">— ${E(x.speaker)}</span><div class="maf-refs"><a href="${E(x.pdf)}" target="_blank" rel="noopener">Transcript</a>${x.audio ? `<a href="#/audio/shiur/${encodeURIComponent(x.id)}">Listen</a>` : ''}${x.refs.slice(0, 3).map(r => `<a href="${readLink(r)}">${E(r)}</a>`).join('')}</div></li>`).join('')}</ul>${d.shiurim.length > 12 ? `<button class="maf-more" data-show-more>Show all ${d.shiurim.length}</button>` : ''}`;
    html += `<h2 class="sec maf-noprint">Build from it</h2><div class="maf-actions maf-noprint">${['shiur', 'blog', 'newsletter'].map(x => `<button class="maf-btn ghost" data-act="outline" data-shape="${x}">Copy ${x === 'newsletter' ? 'Weekly Torah' : x} outline</button>`).join('')}</div><ol class="maf-build-plan maf-noprint">${builderPlan(d, 'shiur').map(l => `<li>${E(l)}</li>`).join('')}</ol>`;
    return html;
  }
  function shiurText(plan) {
    const L = [];
    if (plan.kind === 'topic') {
      L.push(`${plan.title.en} — ${plan.title.he}`, `Rav Tzadok HaKohen on this topic. Built from HaMafteach HaShalem (${plan.entries} entries in ${plan.books} sefarim).`, '');
      plan.sections.forEach((s, i) => {
        L.push(`${i + 1}. ${s.heading.general ? 'General' : `${s.heading.en || ''}${s.heading.en ? ' — ' : ''}${s.heading.he}`}`);
        for (const it of s.items) L.push(`   • ${it.en ? it.en + ' — ' : ''}${it.caption.replace(/(^|\s)-(?=\s|$)/g, '$1' + plan.title.he)} — ${it.ref}${it.long ? ' (at length)' : ''}${it.also.length ? `; see also ${it.also.join(', ')}` : ''}`);
        L.push('');
      });
    } else {
      L.push(`${plan.title.en} — ${plan.title.he}`, `Rav Tzadok HaKohen on the parsha (${plan.range}). Built from HaMafteach HaShalem and the Pri Tzaddik.`, '');
      if (plan.maamarim.length) {
        L.push('Pri Tzaddik on the parsha:');
        for (const m of plan.maamarim) L.push(`   • ${m.ref}: ${m.topics.map(t => t[1] || t[0]).join(', ')}`);
        L.push('');
      }
      if (plan.pesukim.length) {
        L.push('Pesukim of the parsha in Rav Tzadok\'s writings:');
        for (const v of plan.pesukim) {
          L.push(`   ${v.key} — ${v.quote}`);
          for (const it of v.items) L.push(`      • ${it.refs.map(r => r.text).join('; ')}`);
        }
        L.push('');
      }
      if (plan.themes.length) L.push('Recurring themes: ' + plan.themes.map(t => `${t.en || t.he} (${t.he})`).join(', '));
    }
    if (plan.kind === 'day') L.push(`${plan.title.en} — ${plan.title.he}`);
    if (plan.builder) L.push('', builderText(plan.builder, 'shiur'));
    if (plan.ish?.length) { L.push('', 'In the Ishbitz–Radzin works:'); for (const x of plan.ish) L.push(`   • ${x[0]} (${x[1]}) — through ${x[3].slice(0, 2).join(', ')}`); }
    if (plan.out?.length) { L.push('', 'In Chassidus, Kabbalah, Machshava and Mussar:'); for (const x of plan.out) L.push(`   • ${x[0]} (${x[2]}, ${x[3]})`); }
    return L.join('\n');
  }

  // ------------------------------------------------------------ UI
  const CSS = `
.maf-page{max-width:980px;margin:0 auto;padding:22px 18px 60px}
.maf-page h1{font:500 1.7rem var(--en,Georgia,serif);margin:0 0 4px}
.maf-page .maf-sub{color:var(--muted);margin:0 0 16px;font:400 .92rem var(--ui,system-ui)}
.maf-form{display:flex;gap:8px;flex-wrap:wrap;margin:0 0 10px}
.maf-form input[type=search]{flex:1 1 320px;min-width:0;height:44px;border:1px solid var(--line);border-radius:8px;background:var(--bg);color:var(--ink);padding:0 14px;font:400 1rem var(--ui,system-ui)}
.maf-form input[type=search]:focus{outline:2px solid var(--brass);border-color:transparent}
.maf-form select{height:44px;border:1px solid var(--line);border-radius:8px;background:var(--bg);color:var(--ink);padding:0 10px;font:500 .85rem var(--ui,system-ui)}
.maf-form button,.maf-btn{height:44px;padding:0 16px;border-radius:8px;border:1px solid var(--forest,#2f4a3a);background:var(--forest,#2f4a3a);color:#fff;font:600 .88rem var(--ui,system-ui);cursor:pointer;display:inline-flex;align-items:center;gap:6px;text-decoration:none}
.maf-btn.ghost{background:transparent;color:var(--forest,#2f4a3a)}
.maf-examples{font:400 .84rem var(--ui,system-ui);color:var(--muted);margin:0 0 22px}
.maf-examples a{color:var(--forest,#2f4a3a);margin:0 4px;white-space:nowrap}
.maf-card{border:1px solid var(--line);border-radius:10px;padding:16px 18px;margin:0 0 16px;background:var(--paper,transparent)}
.maf-card h2{font:600 1.08rem var(--ui,system-ui);margin:0 0 4px;display:flex;flex-wrap:wrap;gap:8px;align-items:baseline}
.maf-card h3{font:600 .95rem var(--ui,system-ui);margin:16px 0 6px;color:var(--forest,#2f4a3a)}
.maf-card .maf-meta{font:400 .82rem var(--ui,system-ui);color:var(--muted);margin:0 0 10px}
.maf-he{font-family:"Frank Ruhl Libre","Taamey Frank CLM","SBL Hebrew",serif;font-size:1.08em;direction:rtl;unicode-bidi:isolate}
.maf-list{list-style:none;margin:0;padding:0}
.maf-list li{padding:7px 0;border-top:1px solid var(--line);line-height:1.55}
.maf-list li:first-child{border-top:0}
.maf-refs{font:500 .84rem var(--ui,system-ui);margin-top:2px;display:flex;flex-wrap:wrap;gap:4px 12px}
.maf-refs a{color:var(--forest,#2f4a3a)}
.maf-refs span{color:var(--muted)}
.maf-en{font:400 .9rem/1.45 var(--en,Georgia,serif);color:var(--muted);margin-top:1px}
.maf-answer{border-color:var(--brass,#8a6d2f)}.maf-answer h2{font-size:1.15rem}.maf-ai{margin:4px 0 12px;padding:10px 14px;border-radius:8px;background:var(--soft,rgba(0,0,0,.03));line-height:1.65}.maf-ai a{font-weight:600;color:var(--forest,#2f4a3a)}
.maf-answer-list li{padding:9px 0}
.maf-tabs{display:flex;flex-wrap:wrap;gap:6px;margin:0 0 14px}.maf-tabs button{border:1px solid var(--line);background:var(--bg);color:var(--ink);border-radius:999px;padding:7px 13px;font:600 .82rem var(--ui,system-ui);cursor:pointer}
.maf-tabs button[aria-pressed=true]{background:var(--forest,#2f4a3a);border-color:var(--forest,#2f4a3a);color:#fff}
[data-school=rt] .maf-sec:not([data-s=rt]),[data-school=ish] .maf-sec:not([data-s=ish]),[data-school=out] .maf-sec:not([data-s=out]){display:none}
.maf-counts{display:flex;flex-wrap:wrap;gap:6px;margin:4px 0 12px}.maf-counts button{border:1px solid var(--line);background:var(--soft,transparent);border-radius:8px;padding:6px 10px;font:500 .8rem var(--ui,system-ui);cursor:pointer;color:var(--ink)}
.maf-counts b{font-weight:700}.maf-count{font:600 .75rem var(--ui,system-ui);color:var(--muted);margin-inline-start:6px}
.maf-sec{margin-top:6px}.maf-genre-h{font:600 .85rem var(--ui,system-ui);margin:12px 0 2px}
.maf-tier{font:700 .66rem var(--ui,system-ui);border-radius:4px;padding:1px 5px;border:1px solid currentColor;vertical-align:1px}.maf-strong{color:#2e7d32}.maf-likely{color:#1565c0}.maf-possible{color:#8d6e63}
.maf-why{font-size:.88rem;color:var(--muted);margin-top:2px}.maf-why a{color:var(--forest,#2f4a3a)}.maf-why-label{font:700 .68rem var(--ui,system-ui);letter-spacing:.05em;text-transform:uppercase;color:var(--brass,#8a6d2f);margin-inline-end:4px}.maf-xref{font-weight:600}
.maf-key{background:var(--soft,rgba(0,0,0,.03));border-radius:8px;padding:8px 12px;margin:0 0 6px}
.maf-dash{color:var(--muted);font-weight:600}
.maf-tag{font:600 .66rem var(--ui,system-ui);text-transform:uppercase;letter-spacing:.04em;color:var(--brass,#8a6d2f);margin-inline-start:4px}
.maf-chips{display:flex;flex-wrap:wrap;gap:6px}
.maf-chips a{border:1px solid var(--line);border-radius:999px;padding:5px 11px;font:500 .82rem var(--ui,system-ui);color:var(--ink);text-decoration:none}
.maf-chips a:hover{border-color:var(--forest,#2f4a3a)}
.maf-actions{display:flex;flex-wrap:wrap;gap:8px;margin:10px 0 0}
.maf-more{background:none;border:0;color:var(--forest,#2f4a3a);font:600 .85rem var(--ui,system-ui);cursor:pointer;padding:8px 0}
.maf-refs[hidden]{display:none}
.maf-src-more{display:block;padding:4px 0;text-decoration:underline;text-underline-offset:2px}
.maf-note{font:400 .8rem var(--ui,system-ui);color:var(--muted);margin-top:18px}
.maf-shiur h2.sec{font:600 1.12rem var(--ui,system-ui);margin:26px 0 8px;padding-top:12px;border-top:2px solid var(--line)}
.maf-src{margin:0 0 16px}
.maf-src .cap{line-height:1.6}
.maf-src .txt{margin:6px 0 0;padding:10px 14px;border-inline-start:3px solid var(--brass,#8a6d2f);background:var(--soft,rgba(0,0,0,.03));border-radius:4px;line-height:1.9;font-size:1.05rem}
.maf-src .txt .en{direction:ltr;font:400 .92rem/1.6 var(--en,Georgia,serif);color:var(--muted);margin-top:6px}
.maf-src .src-ref{font:600 .86rem var(--ui,system-ui)}
.maf-home{border:1px solid var(--line);border-radius:12px;padding:16px 18px;margin:0 0 18px;display:flex;gap:12px;flex-wrap:wrap;align-items:center;justify-content:space-between}
.maf-home b{font:600 1rem var(--ui,system-ui)}.maf-home p{margin:2px 0 0;color:var(--muted);font:400 .86rem var(--ui,system-ui)}
.maf-home form{display:flex;gap:8px;flex:1 1 340px}.maf-home input{flex:1;min-width:0;height:40px;border:1px solid var(--line);border-radius:8px;padding:0 12px;background:var(--bg);color:var(--ink);font:400 .95rem var(--ui,system-ui)}
.maf-suggest-head{padding:6px 12px 2px;font:700 .66rem var(--ui,system-ui);letter-spacing:.06em;text-transform:uppercase;color:var(--faint,#999);border-top:1px solid var(--line)}
@media print{.maf-refs[data-src-more]{display:flex!important}.top,.maf-actions,.maf-form,.maf-examples,.maf-more,.offline-pill,.toast,.maf-noprint{display:none!important}.maf-page{padding:0}.maf-card{border:0;padding:0}.maf-src{break-inside:avoid}a{color:inherit;text-decoration:none}}
@media(max-width:600px){.maf-page{padding:16px 12px 50px}.maf-page h1{font-size:1.35rem}.maf-card{padding:13px 12px}}`;
  function injectCss() {
    if (typeof document === 'undefined' || document.getElementById('maf-search-css')) return;
    const st = document.createElement('style'); st.id = 'maf-search-css'; st.textContent = CSS; document.head.appendChild(st);
  }
  const escD = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const toHashD = ref => encodeURIComponent(ref).replace(/%20/g, '_').replace(/%2C/g, ',').replace(/%3A/g, ':');
  let API = { esc: escD, toHash: toHashD, fetchText: null };
  const E = s => API.esc(s);
  const readLink = ref => '#/read/' + API.toHash(ref);
  const qs = o => Object.entries(o).filter(([, v]) => v != null && v !== '' && v !== 'all').map(([k, v]) => k + '=' + encodeURIComponent(v)).join('&');
  const mafHash = o => '#/mafteach?' + qs(o);
  const shiurHash = o => '#/shiur?' + qs(o);

  // The Mafteach writes "-" for the heading word; show the word itself (muted) when the heading is short.
  function capHTML(text, headHe) {
    const t = String(text || '');
    if (!headHe || headHe.split(/\s+/).length > 3) return `<span class="maf-he" lang="he">${E(t)}</span>`;
    const parts = t.split(/(^|\s)-(?=\s|$)/);
    return `<span class="maf-he" lang="he">${parts.map((x, i) => i % 2 ? E(x) + `<span class="maf-dash" title="the heading word">${E(headHe)}</span>` : E(x)).join('')}</span>`;
  }
  const headOf = e => (e && e.T != null && M ? M.byId.get(e.T)?.he : null) || e?.Th || null;
  function refsHTML(e) {
    const refs = e.r.map(refInfo);
    if (!refs.length) return '<span>(no reference legible in the printed index)</span>';
    return refs.map(x => x.ref
      ? `<a href="${readLink(x.ref)}">${E(x.ref)}</a>${x.long ? '<span class="maf-tag">at length</span>' : ''}`
      : `<span>${E(x.text)}${x.unsure ? ' ?' : ''}</span>`).join('');
  }
  function entryHTML(M, e, { topic = false } = {}) {
    let head = '';
    if (topic) {
      const T = e.T != null ? M.byId.get(e.T) : null;
      if (T) head = `<a href="${mafHash({ topic: T.id })}" class="maf-tag" style="text-transform:none;letter-spacing:0">${E(T.en || T.he)}</a> `;
    }
    if (e.x === 's' && e.k) head += `<a class="maf-tag" style="text-transform:none;letter-spacing:0" href="${appUrl(e.k) || '#'}">${E(e.k)}</a> `;
    return `<li>${head}${e.x === 't' ? capHTML(e.t, headOf(e)) : `<span class="maf-he" lang="he">${E(e.t)}</span>`}${e.e ? `<div class="maf-en">${E(e.e)}</div>` : ''}${e.ax ? `<div class="maf-en"><span class="maf-tag">${e.hd ? 'heading of the sefer' : e.nt ? 'concordance' + (e.n > 1 ? ` (${e.n}×)` : '') : 'opening words'} · not in the printed index</span></div>` : ''}${e.sh ? `<div class="maf-en">${e.story ? 'Story · ' : ''}Shiur transcript: ${E(e.sh.title)} — ${E(e.sh.speaker)} · <a href="${E(e.sh.pdf)}" target="_blank" rel="noopener">Transcript</a>${e.sh.audio ? ` · <a href="#/audio/shiur/${encodeURIComponent(e.sh.id)}">Listen</a>` : ''} <span class="maf-tag">not in the printed index</span></div>` : ''}<div class="maf-refs">${refsHTML(e)}</div></li>`;
  }
  function entryListHTML(M, entries, { show = 25, grouped = false, topic = false } = {}) {
    let html = '', sub;
    const row = (e, i) => {
      let h = '';
      if (grouped && e.U !== sub) { sub = e.U; const S = sub != null ? M.byId.get(sub) : null; if (S) h += `</ul><h3><span class="maf-he" lang="he">${E(S.he)}</span>${S.en ? ` — ${E(S.en)}` : ''}</h3><ul class="maf-list">`; }
      return h + (i >= show ? entryHTML(M, e, { topic }).replace('<li>', '<li hidden data-more>') : entryHTML(M, e, { topic }));
    };
    html = '<ul class="maf-list">' + entries.map(row).join('') + '</ul>';
    if (entries.length > show) html += `<button class="maf-more" data-show-more>Show all ${entries.length}</button>`;
    return html.replace(/<ul class="maf-list"><\/ul>/g, '');
  }
  function corpusSelect(corpus) {
    return `<select name="corpus" aria-label="Which sefarim"><option value="all"${corpus === 'all' ? ' selected' : ''}>All Rav Tzadok</option><option value="rt"${corpus === 'rt' ? ' selected' : ''}>His sefarim (not Pri Tzaddik)</option><option value="pt"${corpus === 'pt' ? ' selected' : ''}>Pri Tzaddik</option></select>`;
  }
  function header(q, corpus) {
    return `<h1>Search HaMafteach HaShalem</h1>
      <p class="maf-sub">Ask anything — a question, a word or idea, a person, a pasuk, a daf, a midrash or a parsha — in English, Hebrew, or Ashkenazi or Sefardi transliteration. The Mafteach (R' Chaim Hirsch's complete index to Rav Tzadok) shows where Rav Tzadok discusses it.</p>
      <form class="maf-form" data-maf-form><input type="search" name="q" value="${E(q || '')}" placeholder="e.g. emunah · Bereishis 2:7 · Berachos 6b · why is Shabbos a gift?" aria-label="Ask the Mafteach" autocomplete="off">${corpusSelect(corpus)}<button type="submit">Search</button></form>
      <p class="maf-examples">Try: <a href="${mafHash({ q: 'emunah' })}">emunah</a><a href="${mafHash({ q: 'Avrohom Avinu' })}">Avrohom Avinu</a><a href="${mafHash({ q: 'Bereishis 2:7' })}">Bereishis 2:7</a><a href="${mafHash({ q: 'Berachos 6b' })}">Berachos 6b</a><a href="${mafHash({ q: 'teshuvah and simcha' })}">teshuvah and simcha</a><a href="${mafHash({ q: 'Parshas Vayeishev' })}">Parshas Vayeishev</a><a href="${mafHash({ q: 'חנוכה' })}">חנוכה</a></p>`;
  }
  function wire(el) {
    el.querySelectorAll('[data-maf-form]').forEach(f => f.addEventListener('submit', ev => {
      ev.preventDefault();
      const q = f.q.value.trim(); if (!q) return;
      location.hash = mafHash({ q, corpus: f.corpus ? f.corpus.value : '' });
    }));
    el.addEventListener('click', ev => {
      const b = ev.target.closest('[data-show-more]');
      if (b) { b.parentElement.querySelectorAll('[data-more]').forEach(x => { x.hidden = false; }); b.remove(); }
    });
  }

  // ------------------------------------------------------------ FAQ (sources/mafteach/faq.json, researched answers)
  let FAQ = null;
  async function faqList() { if (!FAQ) FAQ = loadMaf('faq.json').catch(() => { FAQ = null; return []; }); return FAQ; }
  const faqWords = t => String(t).toLowerCase().replace(/[\u0591-\u05c7]/g, '').split(/[^a-z\u05d0-\u05ea']+/).filter(w => w.length > 2 && !Q_FILLER.has(w));
  function faqMatch(list, q, n = 3) {
    const qw = [...new Set(faqWords(q))]; if (!qw.length) return [];
    const df = new Map(); for (const f of list) for (const w of new Set(faqWords(f.q + ' ' + f.theme))) df.set(w, (df.get(w) || 0) + 1);
    return list.map(f => { const fw = new Set(faqWords(f.q + ' ' + f.theme)); const a = new Set(faqWords(f.answer));
      let sc = 0; for (const w of qw) { const idf = Math.log(1 + list.length / (1 + (df.get(w) || 0))); if (fw.has(w)) sc += 2 * idf; else if (a.has(w)) sc += 0.4 * idf; }
      return { f, sc: sc / Math.sqrt(qw.length) }; }).filter(x => x.sc >= 2.2).sort((a, b) => b.sc - a.sc).slice(0, n).map(x => x.f);
  }
  function faqAnswerHTML(f) {
    const refLink = r => `<a class="maf-xref" href="${readLink(r)}">${E(r)}</a>`;
    const inline = t => E(t).replace(/\*\*(.+?)\*\*/g, '<b>$1</b>').replace(/\[([^\]\[]{3,120})\]/g, (m, r) => { const raw = r.replace(/&#39;/g, "'").replace(/&quot;/g, '"').replace(/&amp;/g, '&'); return (f.refs || []).includes(raw) ? refLink(raw) : E(raw); });
    const body = String(f.answer).split(/\n{2,}/).map(par => /^> /.test(par) ? `<blockquote class="maf-he" lang="he" style="margin:6px 0;border-inline-start:3px solid var(--line);padding-inline-start:10px">${inline(par.replace(/^> /, ''))}</blockquote>` : `<p style="margin:0 0 10px">${inline(par)}</p>`).join('');
    const sh = (f.shiurim || []).length ? `<p class="maf-meta" style="margin:8px 0 0"><b>Shiurim on this:</b> ${f.shiurim.map(x => `<a href="${E(x.url)}" target="_blank" rel="noopener">${E(x.title)}</a>${x.speaker ? ' (' + E(x.speaker) + ')' : ''}`).join(' · ')}</p>` : '';
    const rd = (f.refs || []).length ? `<p class="maf-meta" style="margin:6px 0 0"><b>Read:</b> ${f.refs.map(refLink).join(' · ')}</p>` : '';
    return body + rd + sh;
  }
  function faqCardHTML(list, title) {
    return `<div class="maf-card maf-faq"><h2>${E(title)}</h2>${list.map(f => `<details style="border-top:1px solid var(--line);padding:8px 0"><summary style="cursor:pointer;font-weight:600">${E(f.q)}</summary><div style="margin-top:8px">${faqAnswerHTML(f)}</div></details>`).join('')}<p class="maf-meta">Researched answers from the sefarim, HaMafteach and the shiur transcripts; every quote checked against the library. Open the passages to read them inside.</p></div>`;
  }
  async function faqBrowseHTML() {
    const list = await faqList(); if (!list.length) return '';
    const themes = [...new Set(list.map(f => f.theme))];
    return `<div class="maf-card maf-faq"><h2>Questions people ask</h2><p class="maf-meta">${list.length} questions on Rav Tzadok and the Izhbitz–Radzin sefarim, answered from the texts.</p>${themes.map(t => `<details style="border-top:1px solid var(--line);padding:8px 0"><summary style="cursor:pointer;font-weight:600">${E(t)} <span style="color:var(--muted);font-weight:400">${list.filter(f => f.theme === t).length}</span></summary>${list.filter(f => f.theme === t).map(f => `<details style="margin:6px 0 0 14px"><summary style="cursor:pointer">${E(f.q)}</summary><div style="margin:8px 0 0">${faqAnswerHTML(f)}</div></details>`).join('')}</details>`).join('')}</div>`;
  }

  async function renderSearch(app, params) {
    await builderIndex().catch(() => {});
    const q = params.get('q') || '', corpus = params.get('corpus') || 'all', topicId = params.get('topic');
    document.title = (q ? q + ' · ' : '') + 'HaMafteach HaShalem · Rav Tzadok Library';
    app.innerHTML = `<div class="page maf-page">${header(q, corpus)}<div data-maf-results><div class="loading">Searching the Mafteach…</div></div></div>`;
    wire(app);
    const out = app.querySelector('[data-maf-results]');
    let M;
    try { M = await index(); } catch (e) { out.innerHTML = '<div class="maf-card">The Mafteach could not be loaded. Check your connection and try again.</div>'; return; }
    if (topicId != null && topicId !== '') {
      const t = M.byId.get(+topicId);
      if (!t) { out.innerHTML = '<div class="maf-card">That heading was not found.</div>'; return; }
      out.innerHTML = await topicCard(M, t, corpus, { show: 60 });
      return;
    }
    if (!q) { out.innerHTML = await faqBrowseHTML().catch(() => ''); return; }
    const a = await analyze(q);
    const cards = [];
    let answerList = [], answerCard = '';
    if (isQuestion(q) || !(a.topics.length || a.source || a.parsha)) {
      answerList = (await fusedLook(q)) || [];
      if (!answerList.length) try { answerList = await whereToLook(q, a); } catch {}
      if (answerList.length) answerCard = answerCardHTML(M, q, answerList);
    }
    if (a.source) cards.push(await sourceCard(M, a.source, corpus));
    if (a.parsha) cards.push(parshaCard(a.parsha));
    const top = a.topics.slice(0, 1);
    for (const x of top) cards.push(await topicCard(M, x.t, corpus, { show: 20 }));
    // a question touching two or more topics: passages the Mafteach lists under both
    const distinct = [];
    for (const x of a.topics) if (distinct.length < 3 && x.words.size && !distinct.some(d => [...x.words].every(w => d.words.has(w)))) distinct.push(x);
    if (distinct.length >= 2) { const both = await bothCard(M, distinct, corpus); if (both) cards.splice(a.source || a.parsha ? 1 : 0, 0, both); }
    const others = a.topics.slice(1, 16).map(x => x.t).concat(a.weak).filter((t, i, arr) => arr.findIndex(u => u.id === t.id) === i).slice(0, 18);
    if (others.length) cards.push(`<div class="maf-card"><h2>${top.length ? 'Other headings that match' : 'Headings that match'}</h2><div class="maf-chips">${others.map(t => `<a href="${mafHash({ topic: t.id, corpus })}"><span class="maf-he" lang="he">${E(t.he)}</span> · ${E(t.en)} <span style="color:var(--muted)">${t.n}</span></a>`).join('')}</div></div>`);
    if (a.hebrew || tokens(q).filter(x => x.keep).length) {
      const topE = top.length ? corpusFilter(await topicEntries(top[0].t.id), corpus).length : 0;
      const auto = !cards.length || (top.length && topE < 10);
      cards.push(`<div class="maf-card maf-sec" data-s="rt" data-fulltext><h2>Inside the entries</h2><p class="maf-meta">Every Mafteach entry whose Hebrew or English includes ${a.hebrew ? `“<span class="maf-he" lang="he">${E(q)}</span>”` : `the words “${E(tokens(q).filter(x => x.keep).map(x => x.w).join(' '))}”${top.length ? ` or “<span class="maf-he" lang="he">${E(top[0].t.he)}</span>”` : ''}`}.</p>${auto ? '<div class="loading">Searching…</div>' : '<button class="maf-btn ghost" data-run-fulltext>Search inside all entries</button>'}</div>`);
    }
    if (!cards.length && !answerCard) cards.push(`<div class="maf-card"><h2>Nothing in the Mafteach matched</h2><p class="maf-meta">Try one key word, the Hebrew term, another spelling (Shabbos / Shabbat), or a pasuk or daf with its number (Bereishis 2:7, Shabbos 88b).</p></div>`);
    if (answerCard) cards.unshift(answerCard);             // the answer always comes first
    try { const fq = faqMatch(await faqList(), q); if (fq.length) cards.splice(answerCard ? 1 : 0, 0, faqCardHTML(fq, 'From the Mafteach FAQ')); } catch {}
    const tabs = `<div class="maf-tabs" role="toolbar" aria-label="Show results from"><button data-s="all" aria-pressed="true">Everything</button><button data-s="rt" aria-pressed="false">Rav Tzadok</button><button data-s="ish" aria-pressed="false">Ishbitz–Radzin</button><button data-s="out" aria-pressed="false">Chassidus · Kabbalah · Machshava · Mussar</button></div>`;
    out.innerHTML = (cards.some(c => c.includes('maf-sec')) ? tabs : '') + cards.join('');
    const ans = out.querySelector('[data-answer]');
    if (ans && isQuestion(q)) writeAnswer(ans, q, answerList);
    const setSchool = sc => { out.dataset.school = sc; out.querySelectorAll('.maf-tabs button').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.s === sc))); };
    out.addEventListener('click', ev => {
      const b = ev.target.closest('.maf-tabs button, [data-go]'); if (!b) return;
      setSchool(b.dataset.s || b.dataset.go);
      if (b.dataset.go) out.querySelector(`.maf-sec[data-s="${b.dataset.go}"]`)?.scrollIntoView({ behavior: 'smooth', block: 'start' });
    });
    const ft = out.querySelector('[data-fulltext]');
    const runFull = async () => {
      ft.querySelector('[data-run-fulltext]')?.remove();
      if (!ft.querySelector('.loading')) ft.insertAdjacentHTML('beforeend', '<div class="loading">Searching…</div>');
      const { total, hits } = await searchEntries(M, q, corpus, 200, { alt: !a.hebrew && top.length ? [top[0].t.he] : [] });
      ft.querySelector('.loading')?.remove();
      ft.insertAdjacentHTML('beforeend', total ? `<p class="maf-meta">${total} entr${total === 1 ? 'y' : 'ies'}${total > hits.length ? `; showing the first ${hits.length}` : ''}.</p>${entryListHTML(M, hits, { topic: true, show: 25 })}` : '<p class="maf-meta">No entry contains these words.</p>');
    };
    if (ft) { if (ft.querySelector('.loading')) runFull(); else ft.querySelector('[data-run-fulltext]').addEventListener('click', runFull); }
  }
  // "ראה: חברון" — a heading that only points to others ("see Hebron"); the targets as headings.
  function seeAlso(M, entries) {
    const out = [];
    for (const e of entries) {
      const m = String(e.t).match(/^\s*ראה\s*(?:מפתח\s+\S+\s*)?[:\-]?\s*(.+)$/);
      if (!m) continue;
      for (const part of m[1].split(/[,;]/)) {
        const name = part.replace(/[.\-–]+\s*$/, '').trim();
        if (heKey(name).length < 2) continue;
        let hit = findTerms(M, name, ['topic']).find(x => x.s >= 100 && x.t.n > 0);
        if (!hit && heKey(name).length >= 4) {             // OCR slips in the printed index: חברוו for חברון
          const k = heKey(name).replace(/ו$/, 'נ');
          const bare = t => heKey(String(t.he).replace(/\([^)]*\)/g, ''));          // "חברון (העיר)" is חברון
          hit = findTerms(M, k, ['topic']).find(x => x.s >= 100 && x.t.n > 0);
          const t = hit ? null : M.raw.terms.filter(t => t.kind === 'topic' && t.n > 0 && bare(t) === k)[0]
            || M.raw.terms.filter(t => t.kind === 'topic' && t.n > 0 && dist(bare(t), k, 1) <= 1).sort((a, b) => b.n - a.n)[0];
          if (t) hit = { t };
        }
        if (hit && !out.some(t => t.id === hit.t.id)) out.push(hit.t);
      }
    }
    return out;
  }
  // the concordance's passages under a heading, by school: the parallels across the sefarim at a glance
  const SCHOOLS = [
    ['R. Tzadok HaKohen', /^(Peri Tzadik|Tzidkat|Resisei|Divrei|Et HaOchel|Kometz|Meshiv|Ohr Zarua|Otzar HaMelekh|Poked|Sefer HaZikhronot|Takanat|Tiferet Tzvi|Toldos HaKohen|Dover|Likkutei|Machshavot|Sichat|Yisrael Kedoshim)/],
    ['Izhbitz · Mei HaShiloach', /^Mei HaShiloach/],
    ['Radzin · Beis Yaakov, R. Gershon Henoch, Tiferes Yosef', /^(Beit Yaakov|Sha'ar HaEmunah|Tiferet HaChanokhi|Ein HaTekhelet|Ptil|Sefunei|Orchot Chaim|Sidrei Taharot|Sod Yesharim|Tiferet Yosef)/],
    ["Biskovitz · Ne'os Deshe", /^Ne'ot Deshe/],
    ['R. Leibele Eiger · Toras Emes, Imrei Emes', /^(Torat Emet|Imrei Emet)/],
  ];
  function acrossHTML(entries) {
    const by = new Map();
    for (const e of entries) if (e.ax && e.r && e.r[0]) { const s = (SCHOOLS.find(([, re]) => re.test(e.r[0][0])) || ['Other'])[0]; by.set(s, (by.get(s) || 0) + 1); }
    if (!by.size) return '';
    return `<p class="maf-meta">Across the sefarim (concordance): ${[...SCHOOLS.map(([s]) => s), 'Other'].filter(s => by.has(s)).map(s => `${E(s)} <b>${by.get(s)}</b>`).join(' · ')}</p>`;
  }
  async function topicCard(M, t, corpus, { show }) {
    const [all, links] = await Promise.all([topicEntries(t.id), topicLinks(t.id)]);
    const entries = corpusFilter(all, corpus);
    const also = [...new Set([...(t.ashk || []), ...(t.sef || []), ...(t.en_alt || [])])].slice(0, 6);
    const see = seeAlso(M, entries);
    const linked = entries.filter(e => e.r.some(r => refInfo(r).ref)).length;
    let follow = '';
    if (see.length && linked < 5) {                     // the heading only points elsewhere: show where it points
      const T = see[0], te = corpusFilter(await topicEntries(T.id), corpus);
      follow = `<h3>See: <a href="${mafHash({ topic: T.id, corpus })}"><span class="maf-he" lang="he">${E(T.he)}</span> · ${E(T.en)}</a> (${te.length})</h3>${entryListHTML(M, te, { show: 15, grouped: true })}`;
    }
    const seeChips = see.length ? `<div class="maf-chips" style="margin:6px 0 10px"><span class="maf-meta" style="margin:0 4px 0 0;align-self:center">See also:</span>${see.map(T => `<a href="${mafHash({ topic: T.id, corpus })}"><span class="maf-he" lang="he">${E(T.he)}</span> · ${E(T.en)} <span style="color:var(--muted)">${T.n}</span></a>`).join('')}</div>` : '';
    const ish = keepIsh(links?.ish), out = keepOut(links?.out);
    // key passages: the ones the Mafteach marks as treated at length
    const keySeen = new Set(), key = [];
    for (const e of entries) for (const r of e.r.map(refInfo)) if (r.ref && r.long && !keySeen.has(r.ref) && key.length < 6) { keySeen.add(r.ref); key.push({ e, ref: r.ref }); }
    const what = { he: String(t.he).replace(/\([^)]*\)/g, '').trim() };
    return `<div class="maf-card"><h2><span class="maf-he" lang="he">${E(t.he)}</span><span>${E(t.en)}</span></h2>
      <p class="maf-meta">${also.length ? `Also: ${E(also.join(', '))}. ` : ''}In an entry, “-” stands for the heading word.</p>
      <div class="maf-counts"><button data-go="rt"><b>${entries.length}</b> Rav Tzadok entries</button><button data-go="ish"><b>${ish.length}</b> Ishbitz–Radzin</button><button data-go="out"><b>${out.length}</b> Chassidus · Kabbalah · Machshava · Mussar</button></div>
      ${acrossHTML(entries)}
      <div class="maf-actions" style="margin:0 0 10px"><a class="maf-btn" href="${shiurHash({ topic: t.id, corpus })}">Build a shiur on this topic</a>${dayButton(t)}${show < 60 ? `<a class="maf-btn ghost" href="${mafHash({ topic: t.id, corpus })}">Open this heading</a>` : ''}</div>
      ${seeChips}
      ${key.length ? `<section class="maf-sec" data-s="rt"><h3>Key passages · treated at length</h3>${key.map(({ e, ref }) => `<div class="maf-key"><a class="maf-xref" href="${readLink(ref)}">${E(ref)}</a> ${capHTML(e.t, headOf(e))}${e.e ? `<div class="maf-en">${E(e.e)}</div>` : ''}</div>`).join('')}</section>` : ''}
      ${schoolsHTML(ish, out, what)}
      <section class="maf-sec" data-s="rt"><h3>All entries in HaMafteach HaShalem <span class="maf-count">${entries.length}</span></h3>
      ${entries.length ? entryListHTML(M, entries, { show, grouped: true }) : '<p class="maf-meta">No entries in these sefarim; choose “All Rav Tzadok”.</p>'}${follow}</section></div>`;
  }
  async function sourceCard(M, ps, corpus) {
    const label = ps.kind === 'named' ? ps.title : `${ps.title}${ps.addr ? ' ' + ps.addr : ''}`;
    if (ps.kind !== 'named' && !ps.addr) {
      const info = M.raw.source_titles[ps.title];
      return `<div class="maf-card"><h2>${E(ps.title)}</h2><p class="maf-meta">${info ? `${info.n} entries. Add a chapter or daf, e.g. ` + info.chapters.slice(0, 8).map(c => `<a href="${mafHash({ q: ps.title + ' ' + c, corpus })}">${E(ps.title)} ${c}</a>`).join(', ') : 'The Mafteach has no entries for it.'}</p></div>`;
    }
    const entries = corpusFilter(await sourceEntries(ps) || [], corpus);
    const url = ps.kind !== 'named' && appUrl(label);
    const links = ps.kind !== 'named' && /[:ab]/.test(ps.addr) ? await sourceLinks(label) : null;
    return `<div class="maf-card"><h2><span>${E(label)}</span>${url ? `<a href="${url}" style="font:500 .8rem var(--ui,system-ui)">Read it ›</a>` : ''}</h2>
      <p class="maf-meta">${entries.length ? `Where Rav Tzadok draws on it: ${entries.length} entr${entries.length === 1 ? 'y' : 'ies'}. Each shows the words he quotes, then the passages.` : 'HaMafteach HaShalem lists no entries for it.'}</p>
      ${links ? `<div class="maf-counts"><button data-go="rt"><b>${entries.length}</b> Rav Tzadok</button><button data-go="ish"><b>${keepIsh(links.ish).length}</b> Ishbitz–Radzin</button><button data-go="out"><b>${keepOut(links.out).length}</b> Chassidus · Kabbalah · Machshava · Mussar</button></div>` : ''}
      <section class="maf-sec" data-s="rt">${entries.length ? entryListHTML(M, entries, { show: 25 }) : ''}</section>
      ${links ? schoolsHTML(keepIsh(links.ish), keepOut(links.out), { key: label }) : ''}</div>`;
  }
  function parshaCard(p) {
    return `<div class="maf-card"><h2><span class="maf-he" lang="he">פרשת ${E(p.he)}</span><span>Parshas ${E(p.ashk)}</span></h2>
      <p class="maf-meta">${E(p.book)} ${p.from.join(':')}–${p.to.join(':')}. A source sheet with the Pri Tzaddik on the parsha, its pesukim as Rav Tzadok uses them, and its recurring themes.</p>
      <div class="maf-actions"><a class="maf-btn" href="${shiurHash({ parsha: p.key })}">Build a shiur on Parshas ${E(p.ashk)}</a></div></div>`;
  }
  async function bothCard(M, topics, corpus) {
    const lists = await Promise.all(topics.map(x => topicEntries(x.t.id).then(l => corpusFilter(l, corpus))));
    const refSets = lists.map(l => { const m = new Map(); for (const e of l) for (const r of e.r) { const i = refInfo(r); if (i.ref) { if (!m.has(i.ref)) m.set(i.ref, []); m.get(i.ref).push(e); } } return m; });
    const counts = new Map();
    refSets.forEach((m, k) => { for (const ref of m.keys()) { const c = counts.get(ref) || new Set(); c.add(k); counts.set(ref, c); } });
    const shared = [...counts].filter(([, s]) => s.size >= 2).sort((a, b) => b[1].size - a[1].size).slice(0, 30);
    if (!shared.length) return null;
    const names = topics.map(x => `${E(x.t.en)} · <span class="maf-he" lang="he">${E(x.t.he)}</span>`).join(' + ');
    return `<div class="maf-card maf-sec" data-s="rt"><h2>Passages on ${names.replace(/ \+ /g, ' and ')}</h2><p class="maf-meta">${shared.length} passage${shared.length === 1 ? '' : 's'} the Mafteach lists under more than one of these headings — the likeliest places Rav Tzadok connects them.</p>
      <ul class="maf-list">${shared.map(([ref, s]) => `<li><a href="${readLink(ref)}" style="font-weight:600">${E(ref)}</a>${[...s].map(k => { const e = refSets[k].get(ref)[0]; return `<div><span class="maf-tag" style="text-transform:none;letter-spacing:0">${E(topics[k].t.en)}</span> ${capHTML(e.t, topics[k].t.he)}${e.e ? `<div class="maf-en">${E(e.e)}</div>` : ''}</div>`; }).join('')}</li>`).join('')}</ul></div>`;
  }

  // ------------------------------------------------------------ shiur page
  function excerpt(d, ref, words = 90) {
    if (!d) return null;
    const flat = x => Array.isArray(x) ? x.flatMap(flat) : x == null ? [] : [String(x)];
    let he = flat(d.he), en = flat(d.en);
    const para = String(ref).match(/[: ](\d+)$/) && d.sectionRef && ref !== d.sectionRef && ref.startsWith(d.sectionRef) ? +ref.slice(d.sectionRef.length + 1) : null;
    if (para && he.length >= para) { he = [he[para - 1]]; en = en.length >= para ? [en[para - 1]] : []; }
    const clean = s => s.replace(/<sup[^>]*>.*?<\/sup>|<i class="footnote">.*?<\/i>/g, '').replace(/<[^>]+>/g, '').replace(/&nbsp;/g, ' ').replace(/\s+/g, ' ').trim();
    const cut = (s, n) => { const w = clean(s).split(' '); return w.length > n ? w.slice(0, n).join(' ') + ' …' : w.join(' '); };
    const H = he.map(clean).filter(Boolean).join(' '), N = en.map(clean).filter(Boolean).join(' ');
    if (!H && !N) return null;
    return { he: H ? cut(H, words) : '', en: N ? cut(N, Math.round(words * 1.4)) : '', more: H.split(' ').length > words };
  }
  async function fillTexts(el) {
    if (!API.fetchText) return;
    const slots = [...el.querySelectorAll('[data-text-ref]')];
    let i = 0;
    const worker = async () => {
      while (i < slots.length) {
        const s = slots[i++];
        try {
          const d = await API.fetchText(s.dataset.textRef);
          const x = excerpt(d, s.dataset.textRef, +(s.dataset.words || 90));
          s.innerHTML = x ? `${x.he ? `<div class="maf-he" lang="he">${E(x.he)}</div>` : ''}${x.en ? `<div class="en">${E(x.en)}</div>` : ''}` : '';
          if (!x) s.remove();
        } catch { s.remove(); }
      }
    };
    await Promise.all([worker(), worker(), worker(), worker()]);
  }
  // the words of a pasuk the index gives no quote for (the opening words, without nikkud or te'amim)
  async function fillPesukim(el) {
    if (!API.fetchText) return;
    const slots = [...el.querySelectorAll('[data-pasuk-ref]')];
    let i = 0;
    const worker = async () => {
      while (i < slots.length) {
        const s = slots[i++];
        try {
          const d = await API.fetchText(s.dataset.pasukRef);
          const he = Array.isArray(d?.he) ? d.he.flat(Infinity).join(' ') : String(d?.he || '');
          const words = he.replace(/<[^>]*>/g, ' ').replace(/&[a-z#0-9]+;/gi, ' ').replace(/\{[^}]*\}/g, ' ').replace(/\u05BE/g, ' ').replace(/[\u0591-\u05C7]/g, '').replace(/[()\[\]]/g, ' ').split(/\s+/).filter(w => /[א-ת]/.test(w));
          s.textContent = words.length ? words.slice(0, 10).join(' ') + (words.length > 10 ? ' …' : '') : '';
        } catch { s.remove(); }
      }
    };
    await Promise.all([worker(), worker(), worker(), worker()]);
  }
  async function renderShiur(app, params) {
    const corpus = params.get('corpus') || 'all';
    app.innerHTML = '<div class="page maf-page maf-shiur"><div class="loading">Building the shiur from the Mafteach…</div></div>';
    const page = app.firstElementChild;
    let M;
    try { M = await index(); } catch { page.innerHTML = '<div class="maf-card">The Mafteach could not be loaded. Check your connection and try again.</div>'; return; }
    let plan;
    if (params.get('day')) {
      const d = await builderFor([params.get('day')]);
      if (!d) { page.innerHTML = '<div class="maf-card">That Yom Tov was not recognized.</div>'; return; }
      plan = { kind: 'day', title: { he: d.he, en: d.en }, builder: d };
    } else if (params.get('parsha')) {
      const p = PARSHIYOS.find(x => x.key === params.get('parsha')) || findParsha(params.get('parsha'));
      if (!p) { page.innerHTML = '<div class="maf-card">That parsha was not recognized.</div>'; return; }
      const [pt, src] = await Promise.all([ptSectionPassages(p), parshaSources(p)]);
      plan = planParshaShiur(p, pt, src);
      plan.builder = await builderFor([p.ashk, p.key, ...parshaNames(p)]).catch(() => null);
      // the parsha's pesukim lead to the same places in Ishbitz-Radzin and the other sefarim: add them up
      const agg = new Map(), aggOut = new Map();
      for (const v of plan.pesukim) {
        const l = await sourceLinks(v.key); if (!l) continue;
        for (const x of keepIsh(l.ish)) { const c = agg.get(x[0]); if (c) { c[2] += x[2]; c[3] = [...new Set([...c[3], ...x[3]])]; c[6] = c[6] || x[6]; c.onKeys.push(v.key); } else agg.set(x[0], Object.assign([...x], { onKeys: [v.key] })); }
        for (const x of keepOut(l.out)) { const c = aggOut.get(x[0]); if (c) { c[4] += x[4]; c[7] = c[7] || x[7]; } else aggOut.set(x[0], [...x]); }
      }
      plan.ish = [...agg.values()].sort((a, b) => (b[6] - a[6]) || b[2] - a[2]).slice(0, 6);
      plan.out = [...aggOut.values()].sort((a, b) => (b[7] - a[7]) || b[4] - a[4]).slice(0, 6);
    } else {
      const t = M.byId.get(+params.get('topic'));
      if (!t) { page.innerHTML = '<div class="maf-card">That topic was not found.</div>'; return; }
      let entries = corpusFilter(await topicEntries(t.id), corpus);
      if (entries.filter(e => e.r.some(r => refInfo(r).ref)).length < 5)      // "see Hebron": build from the headings it points to
        for (const T of seeAlso(M, entries).slice(0, 3)) entries = entries.concat(corpusFilter(await topicEntries(T.id), corpus));
      plan = planTopicShiur(M, t, entries);
      const links = await topicLinks(t.id);
      const ish = keepIsh(links?.ish), out = keepOut(links?.out);
      plan.ish = [...ish.filter(x => x[6]), ...ish.filter(x => !x[6])].slice(0, 5);
      plan.out = [...out.filter(x => x[7]), ...out.filter(x => !x[7])].slice(0, 5);
    }
    document.title = `Shiur: ${plan.title.en} · Rav Tzadok Library`;
    page.innerHTML = shiurHTML(plan, corpus);
    page.addEventListener('click', async ev => {
      const b = ev.target.closest('[data-act]'); if (!b) return;
      if (b.dataset.act === 'print') window.print();
      if (b.dataset.act === 'outline' && plan.builder) { try { await navigator.clipboard.writeText(builderText(plan.builder, b.dataset.shape) + '\n\n' + location.href); b.textContent = 'Copied ✓'; } catch { b.textContent = 'Copy failed'; } }
      if (b.dataset.act === 'copy') { try { await navigator.clipboard.writeText(shiurText(plan) + '\n\n' + location.href); b.textContent = 'Copied ✓'; } catch { b.textContent = 'Copy failed'; } }
      if (b.dataset.act === 'share') {
        const data = { title: `Shiur: ${plan.title.en}`, url: location.href };
        if (navigator.share) navigator.share(data).catch(() => {}); else { try { await navigator.clipboard.writeText(location.href); b.textContent = 'Link copied ✓'; } catch {} }
      }
    });
    page.addEventListener('click', ev => { const b = ev.target.closest('[data-show-more]'); if (b) { b.parentElement.querySelectorAll('[data-more]').forEach(x => { x.hidden = false; }); b.remove(); } });
    // "+N more" under a pasuk: open (and close again) the rest of its sources
    page.addEventListener('click', ev => {
      const b = ev.target.closest('[data-show-src]'); if (!b) return;
      const open = b.getAttribute('aria-expanded') !== 'true';
      b.parentElement.querySelectorAll('[data-src-more]').forEach(x => { x.hidden = !open; });
      b.setAttribute('aria-expanded', String(open));
      if (!b.dataset.label) b.dataset.label = b.textContent;
      b.textContent = open ? 'Show fewer' : b.dataset.label;
    });
    fillTexts(page);
    fillPesukim(page);
  }
  function shiurSchoolsHTML(plan) {
    const what = plan.kind === 'topic' ? { he: String(plan.title.he).replace(/\([^)]*\)/g, '').trim() } : { key: 'the parsha' };
    const ish = (plan.ish || []).map(x => {
      const [ref, tier, , via, cites, , rel] = x;
      const why = [via.length && `reached through Rav Tzadok's ${viaHTML(via)}`, x.onKeys && `on ${x.onKeys.slice(0, 2).map(E).join(' and ')}`, cites.length && `both cite ${cites.slice(0, 2).map(E).join(' and ')}`, rel && plan.kind === 'topic' && speaks(what)].filter(Boolean).join('; ');
      return `<div class="maf-src"><div class="cap"><span class="maf-tier maf-${tier}">${TIER[tier]}</span> <span class="src-ref"><a href="${readLink(ref)}">${E(ref)}</a></span><div class="maf-why"><span class="maf-why-label">Why</span> ${why}.</div></div>
        <div class="txt" data-text-ref="${E(ref)}" data-words="60"><span class="maf-noprint" style="color:var(--muted);font-size:.85rem">Loading the text…</span></div></div>`;
    }).join('');
    const out = (plan.out || []).map(([ref, title, g, tier, , via, , rel]) => `<li><span class="maf-tier maf-${tier}">${TIER[tier]}</span> <a href="${readLink(ref)}">${E(ref)}</a> <span class="maf-meta">(${g})</span>${via.length ? `<div class="maf-why"><span class="maf-why-label">Why</span> reached through Rav Tzadok's ${viaHTML(via)}${rel && plan.kind === 'topic' ? '; ' + speaks(what) : ''}.</div>` : ''}</li>`).join('');
    return (ish ? `<h2 class="sec">In the Ishbitz–Radzin works</h2><p class="maf-meta">Suggested by machine learning from the Rav Tzadok passages above; check each before using it.</p>${ish}` : '')
      + (out ? `<h2 class="sec">In Chassidus, Kabbalah, Machshava and Mussar</h2><ul class="maf-list">${out}</ul>` : '');
  }
  function shiurHTML(plan, corpus) {
    const actions = `<div class="maf-actions maf-noprint"><button class="maf-btn" data-act="print">Print / save as PDF</button><button class="maf-btn ghost" data-act="copy">Copy as text</button><button class="maf-btn ghost" data-act="share">Share link</button><a class="maf-btn ghost" href="${plan.kind === 'topic' || plan.kind === 'day' ? mafHash({ q: plan.title.en, corpus }) : mafHash({ q: 'Parshas ' + plan.parsha.ashk })}">Back to search</a></div>`;
    if (plan.kind === 'topic') {
      if (!plan.sections.length) return `<h1>${E(plan.title.en)}</h1><div class="maf-card">The Mafteach's entries on this heading are not linked to passages in the library, so a source sheet can't be built. <a href="${mafHash({ q: plan.title.he })}">See the entries</a>.</div>`;
      let n = 0;
      return `<h1>${E(plan.title.en)} · <span class="maf-he" lang="he">${E(plan.title.he)}</span></h1>
        <p class="maf-sub">A shiur in Rav Tzadok HaKohen's words, arranged from HaMafteach HaShalem: ${plan.entries} entries in ${plan.books} sefarim on this topic; these ${plan.sections.reduce((a, s) => a + s.items.length, 0)} sources are the ones the Mafteach marks as treated at length or that best represent each aspect.</p>${actions}
        ${plan.sections.map((s, si) => `<h2 class="sec">${si + 1}. ${s.heading.general ? `${E(plan.title.en)} — in general` : `<span class="maf-he" lang="he">${E(s.heading.he)}</span>${s.heading.en ? ` · ${E(s.heading.en)}` : ''}`}</h2>
          ${s.items.map(it => `<div class="maf-src"><div class="cap"><span class="src-ref">${++n}. <a href="${readLink(it.ref)}">${E(it.ref)}</a></span>${it.long ? '<span class="maf-tag">treated at length</span>' : ''} — ${capHTML(it.caption, plan.title.he)}${it.en ? `<div class="maf-en">${E(it.en)}</div>` : ''}</div>
            <div class="txt" data-text-ref="${E(it.ref)}"><span class="maf-noprint" style="color:var(--muted);font-size:.85rem">Loading the text…</span></div>
            ${it.also.length ? `<div class="maf-refs" style="margin-top:6px"><span>See also:</span>${it.also.slice(0, 4).map(r => `<a href="${readLink(r)}">${E(r)}</a>`).join('')}</div>` : ''}</div>`).join('')}
          ${s.total > s.items.length ? `<p class="maf-meta maf-noprint"><a href="${mafHash({ q: plan.title.he, corpus })}">${s.total - s.items.length} more in the Mafteach under this heading</a></p>` : ''}`).join('')}
        ${shiurSchoolsHTML(plan)}
        <p class="maf-note">Captions are the Mafteach's own summary lines (OCR'd from the printed index); texts are excerpts from the library — open each passage to read it whole. <a href="${mafHash({ q: plan.title.he, corpus })}" class="maf-noprint">All entries on this topic</a></p>`;
    }
    if (plan.kind === 'day') return `<h1>${E(plan.title.en)} · <span class="maf-he" lang="he">${E(plan.title.he)}</span></h1><p class="maf-sub">Material for a shiur, a blog post or the Weekly Torah on ${E(plan.title.en)}, from every sefer in the library.</p>${actions.replace(/<a class="maf-btn ghost" href="[^"]*">Back to search<\/a>/, `<a class="maf-btn ghost" href="${mafHash({ q: plan.title.en })}">Back to search</a>`)}${builderHTML(plan.builder)}`;
    const p = plan.parsha;
    return `<h1>Parshas ${E(p.ashk)} · <span class="maf-he" lang="he">${E(plan.title.he)}</span></h1>
      <p class="maf-sub">Rav Tzadok HaKohen on the parsha (${E(plan.range)}), arranged from HaMafteach HaShalem and the Pri Tzaddik: ${plan.maamarim.length} maamarim in Pri Tzaddik and ${plan.pesukim.length} pesukim of the parsha that his sefarim draw on.</p>${actions}
      ${plan.themes.length ? `<h2 class="sec">Themes of the parsha in Pri Tzaddik</h2><div class="maf-chips">${plan.themes.map(t => `<a href="${mafHash({ q: t.he })}"><span class="maf-he" lang="he">${E(t.he)}</span>${t.en ? ` · ${E(t.en)}` : ''} <span style="color:var(--muted)">${t.n}</span></a>`).join('')}</div>` : ''}
      ${plan.maamarim.length ? `<h2 class="sec">Pri Tzaddik on Parshas ${E(p.ashk)}</h2>
        ${plan.maamarim.map((m, i) => `<div class="maf-src"><div class="cap"><span class="src-ref"><a href="${readLink(m.ref)}">${E(m.ref.replace(/^Peri Tzadik, /, 'Pri Tzaddik, '))}</a></span>${m.topics.length ? ` — ${m.topics.map(t => `${t[1] ? E(t[1]) + ' ' : ''}<span class="maf-he" lang="he">${E(t[0])}</span>`).join(' · ')}` : ''}</div>
          ${i < 12 ? `<div class="txt" data-text-ref="${E(m.ref)}" data-words="70"><span class="maf-noprint" style="color:var(--muted);font-size:.85rem">Loading the text…</span></div>` : ''}
          ${m.sources.length ? `<div class="maf-refs" style="margin-top:6px"><span>Draws on:</span>${m.sources.map(s => `<a href="${appUrl(s) || '#'}">${E(s)}</a>`).join('')}</div>` : ''}</div>`).join('')}` : ''}
      ${plan.pesukim.length ? `<h2 class="sec">The pesukim of the parsha in Rav Tzadok's sefarim</h2><p class="maf-meta">In order, each pasuk with the passages where Rav Tzadok draws on it (Mafteach part 3 and part 7).</p>
        <ul class="maf-list">${plan.pesukim.map((v, i) => { const show = v.shown || v.items.length, rest = v.items.slice(show).reduce((n, it) => n + it.refs.length, 0);
          return `<li${i >= 30 ? ' hidden data-more' : ''}><a class="src-ref" href="${appUrl(v.key)}">${E(v.key)}</a>${v.quote ? ` <span class="maf-he" lang="he">${E(v.quote)}</span>` : ` <span class="maf-he" lang="he" data-pasuk-ref="${E(v.key)}"></span>`}
          ${v.items.map((it, j) => `<div class="maf-refs"${j >= show ? ' hidden data-src-more' : ''}>${it.refs.map(r => r.ref ? `<a href="${readLink(r.ref)}">${E(r.ref)}</a>` : `<span>${E(r.text)}</span>`).join('')}</div>`).join('')}${rest ? `<button type="button" class="maf-more maf-src-more" data-show-src aria-expanded="false">+${rest} more</button>` : ''}</li>`; }).join('')}</ul>
        ${plan.pesukim.length > 30 ? '<button class="maf-more" data-show-more>Show all ' + plan.pesukim.length + ' pesukim</button>' : ''}` : ''}
      ${!plan.maamarim.length && !plan.pesukim.length ? '<div class="maf-card">The Mafteach has no entries for this parsha yet.</div>' : ''}
      ${builderHTML(plan.builder)}
      ${shiurSchoolsHTML(plan)}
      <p class="maf-note">Built from HaMafteach HaShalem (OCR'd from the printed index) and the library's Pri Tzaddik. Open each passage to read it whole.</p>`;
  }

  // ------------------------------------------------------------ header search suggestions and home card
  function suggestRows(M, q) {
    const s = String(q || '').trim();
    if (s.length < 2) return [];
    const rows = [];
    const ps = findSourceIn(M, s);
    if (ps && (ps.addr || ps.kind === 'named')) rows.push({ href: mafHash({ q: s }), label: `${ps.kind === 'named' ? ps.title : ps.title + ' ' + ps.addr} — where Rav Tzadok uses it`, kind: 'Mafteach' });
    const p = findParsha(s);
    if (p) rows.push({ href: shiurHash({ parsha: p.key }), label: `Build a shiur on Parshas ${p.ashk}`, kind: 'Shiur' });
    else if (Array.isArray(DAYS_LIST)) { const k = lettersKey(s); const d = k.length >= 4 && DAYS_LIST.find(x => x.kind === 'moed' && x.names.some(n => lettersKey(n).startsWith(k) || k.startsWith(lettersKey(n)))); if (d) rows.push({ href: shiurHash({ day: d.key }), label: `Build a shiur on ${d.en}`, kind: 'Shiur' }); }
    const topics = questionTopics(M, s).slice(0, 3);
    for (const x of topics) rows.push({ href: mafHash({ topic: x.t.id }), label: `${x.t.he} — ${x.t.en} (${x.t.n})`, kind: 'Mafteach' });
    rows.push({ href: mafHash({ q: s }), label: `Ask the Mafteach: “${s}”`, kind: 'Mafteach' });
    return rows;
  }
  function attach(api = {}) {
    API = { ...API, ...api };
    injectCss();
    if (typeof document === 'undefined') return;
    const q = document.getElementById('q'), sug = document.getElementById('suggest'), form = document.getElementById('searchForm');
    if (q && sug && !sug.dataset.mafAttached) {
      sug.dataset.mafAttached = '1';
      let loading = false;
      const add = () => {
        if (sug.hidden || sug.querySelector('[data-maf-row]') || !q.value.trim()) return;
        if (!M) { if (!loading) { loading = true; index().then(() => { loading = false; add(); }).catch(() => { loading = false; }); } return; }
        const rows = suggestRows(M, q.value);
        if (!rows.length) return;
        sug.insertAdjacentHTML('beforeend', `<div class="maf-suggest-head" data-maf-row>HaMafteach HaShalem</div>` + rows.map(r => `<a href="${E(r.href)}" data-maf-row><span>${E(r.label)}</span><span class="kind">${E(r.kind)}</span></a>`).join(''));
      };
      new MutationObserver(add).observe(sug, { childList: true, attributes: true, attributeFilter: ['hidden'] });
      q.addEventListener('focus', () => { index().catch(() => {}); builderIndex(); }, { once: true });
      if (form) form.addEventListener('submit', ev => {          // no text matched: send the query to the Mafteach
        if (sug.querySelector('.note') && q.value.trim()) { ev.preventDefault(); ev.stopImmediatePropagation(); location.hash = mafHash({ q: q.value.trim() }); q.value = ''; q.blur(); sug.hidden = true; }
      }, true);
    }
    const app = document.getElementById('app');
    if (app && !app.dataset.mafHome) {
      app.dataset.mafHome = '1';
      const home = () => {
        if (location.hash.replace(/^#\/?/, '') || app.querySelector('.maf-home')) return;
        const pg = app.querySelector('.page.home-grid') || app.querySelector('.page');
        if (!pg || pg.querySelector('.loading')) return;
        pg.insertAdjacentHTML('afterbegin', `<div class="maf-home" style="grid-column:1/-1"><div><b>Search HaMafteach HaShalem</b><p>A question, a topic, a pasuk or daf — or build a shiur on a topic or parsha.</p></div><form data-maf-form><input name="q" type="search" placeholder="e.g. emunah, Bereishis 2:7, Parshas Vayeishev" aria-label="Ask the Mafteach"><button class="maf-btn" type="submit">Search</button></form></div>`);
        wire(pg.querySelector('.maf-home'));
      };
      new MutationObserver(home).observe(app, { childList: true });
      home();
    }
  }
  function render(app, kind, params, api = {}) {
    API = { ...API, ...api };
    injectCss();
    const p = params instanceof URLSearchParams ? params : new URLSearchParams(params || '');
    if (kind === 'shiur') return renderShiur(app, p);
    return renderSearch(app, p);
  }

  return { VERSION, whereToLook, isQuestion, answerIndex, topicLinks, sourceLinks, configure, index, buildIndex, findTerms, parseSource, findParsha, findSourceIn, questionTopics, analyze, refInfo, topicEntries, sourceEntries,
    searchEntries, seeAlso, planTopicShiur, planParshaShiur, ptSectionPassages, parshaSources, shiurText, suggestRows, excerpt, render, attach, PARSHIYOS, translitKey, heKey, norm };
});
// Attach to the reader's header search and home page as soon as the page is ready.
if (typeof document !== 'undefined' && typeof window !== 'undefined' && window.AkivaMafteachSearch) {
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', () => window.AkivaMafteachSearch.attach());
  else window.AkivaMafteachSearch.attach();
}
