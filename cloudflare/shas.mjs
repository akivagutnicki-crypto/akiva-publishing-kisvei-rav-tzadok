// The Shas & Halachah Library: an MCP (Model Context Protocol) server for Akiva Publishing's
// Shas and Halachah Library app (https://akivagutnicki-crypto.github.io/akiva-halachah-library/).
//
// Add https://<this worker>/shas-mcp to Claude as a custom connector. No sign-in; every tool is read-only.
// It reads the app's own published data (data/…), so it always matches what the app shows:
//   library_contents          the works, sections, simanim, masechtos, Rambam and Tosafos editions
//   halachah_get_text         a siman or se'if: Shulchan Aruch, Mishnah Berurah, Aruch HaShulchan,
//                             Shulchan Aruch HaRav, Kaf HaChaim, Aruch HaShulchan HeAtid (interlinear, notes)
//   halachah_connections      the same halachah in the other works; its sources; Be'er HaGolah
//   talmud_get_text           Bavli, Yerushalmi, Rambam (and Mishnah, Tanach): text, commentaries, links,
//                             and the halachah works that cite each line
//   find_source_in_halachah   where the halachah works cite a daf, Mishnah, Rambam, pasuk, Yerushalmi or se'if
//   tosafos_read              Akiva Publishing's bilingual Tosafos on Shas and the Ran on Nedarim
//   library_search            full-text search (Hebrew without nikkud, English) across all of the above

const SERVER_INFO = { name: 'shas-halachah-library', title: 'Shas & Halachah Library', version: '1.0.0' };
const MODERN = ['2026-07-28'];
const LEGACY = ['2025-11-25', '2025-06-18', '2025-03-26', '2024-11-05'];
const SUPPORTED = [...MODERN, ...LEGACY];
const META = 'io.modelcontextprotocol/';
const DEFAULT_ORIGIN = 'https://akivagutnicki-crypto.github.io/akiva-halachah-library';
let ORIGIN = DEFAULT_ORIGIN;
const APP = () => `${DEFAULT_ORIGIN}/#`;

const INSTRUCTIONS = `The Shas & Halachah Library: Akiva Publishing's app for halachah and the Gemara. It holds the Shulchan Aruch (interlinear, with Rema and a se'if-by-se'if digest), Mishnah Berurah (with Biur Halachah and Sha'ar HaTziyun), Aruch HaShulchan, Shulchan Aruch HaRav, Kaf HaChaim and Aruch HaShulchan HeAtid, each in Hebrew phrase by phrase with English and footnotes that quote their sources, plus Be'er HaGolah; the Talmud Bavli, Yerushalmi and the Rambam's Mishneh Torah with commentaries and links; and Akiva Publishing's bilingual Tosafos on Shas, the Ran on Nedarim, Rashi (Berachos, Shabbos, Eruvin, Pesachim, Kiddushin) and the Rashbam on Pesachim.
How to use: library_search finds words (Hebrew without nikkud, or English) and gives refs; halachah_get_text reads a siman or se'if ("Mishnah Berurah 1:4", "Shulchan Aruch OC 1:1", "Aruch HaShulchan YD 240:3", "Kaf HaChaim 1:5" = os 5); halachah_connections shows the same halachah in the other works and its sources; talmud_get_text reads a daf ("Berachos 2a", "Shabbos 31a:5", "Yerushalmi Berachos 1:1", "Rambam Hilchos Shabbos 1:1") with the halachah works that cite each line; find_source_in_halachah lists where the halachah works cite a daf, Mishnah, Rambam, pasuk or se'if; tosafos_read reads Tosafos or the Ran on an amud. Ashkenazi and Sefaria spellings both work.
Quote the text exactly as returned and give the ref and the app link. The English and the notes are the edition's own: cite the sefer itself.`;

// ---------------------------------------------------------------- data

class ToolError extends Error {}
const cache = new Map();
const CACHE_MAX = 400;
async function getData(path, { big = false } = {}) {
  if (cache.has(path)) { const v = cache.get(path); cache.delete(path); cache.set(path, v); return v; }
  const p = (async () => {
    let r;
    for (let i = 0; i < 4; i++) {            // GitHub Pages answers 429/5xx now and then; wait and retry
      r = await fetch(`${ORIGIN}/${path}`, { cf: { cacheEverything: true, cacheTtlByStatus: { '200-299': 3600, 404: 60, '500-599': 0 } }, ...(i ? { cache: 'no-store' } : {}) });
      if (r.status !== 429 && r.status < 500) break;
      await new Promise(ok => setTimeout(ok, 400 * (i + 1)));
    }
    if (r.status === 404) return null;
    if (!r.ok) throw new Error(`${r.status} for ${path}`);
    let bytes = new Uint8Array(await r.arrayBuffer());
    if (bytes[0] === 0x1f && bytes[1] === 0x8b) {
      bytes = new Uint8Array(await new Response(new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer());
    }
    return JSON.parse(new TextDecoder().decode(bytes));
  })();
  if (!big) {
    cache.set(path, p);
    p.catch(() => cache.delete(path));
    while (cache.size > CACHE_MAX) cache.delete(cache.keys().next().value);
  }
  return p;
}
const catalog = () => getData('data/catalog.json');
const toc = () => getData('data/toc.json');
const tosIndex = () => getData('data/tos/index.json');
const mfIndex = () => getData('data/mafteach/index.json');

// ---------------------------------------------------------------- names

const WORKS = {
  sa: { name: 'Shulchan Aruch', he: 'שולחן ערוך' },
  mb: { name: 'Mishnah Berurah', he: 'משנה ברורה' },
  ah: { name: 'Aruch HaShulchan', he: 'ערוך השולחן' },
  harav: { name: 'Shulchan Aruch HaRav', he: 'שולחן ערוך הרב' },
  kh: { name: 'Kaf HaChaim', he: 'כף החיים' },
  heatid: { name: 'Aruch HaShulchan HeAtid', he: 'ערוך השולחן העתיד' },
  bh: { name: "Be'er HaGolah", he: 'באר הגולה' },
};
const SECTIONS = { oc: 'Orach Chaim', yd: "Yoreh De'ah", eh: 'Even HaEzer', cm: 'Choshen Mishpat', zeraim: 'Zeraim', kodashim: 'Kodashim', taharot: 'Taharos', shonot: 'Hilchos Shonos' };
const SECTION_WORKS = { oc: ['sa', 'mb', 'ah', 'harav', 'kh', 'bh'], yd: ['sa', 'ah', 'harav', 'kh', 'bh'], eh: ['sa', 'ah', 'bh'], cm: ['sa', 'ah', 'harav', 'bh'],
  zeraim: ['heatid'], kodashim: ['heatid'], taharot: ['heatid'], shonot: ['heatid'] };

const norm = s => String(s ?? '').toLowerCase().normalize('NFKD').replace(/[\u0300-\u036f]/g, '').replace(/[’‘`´]/g, "'");
const WORK_ALIASES = [
  ['heatid', ['aruch hashulchan heatid', 'arukh hashulchan heatid', 'aruch hashulchan he\'atid', 'heatid', 'he\'atid', 'ערוך השולחן העתיד', 'העתיד']],
  ['harav', ['shulchan aruch harav', 'shulchan arukh harav', 'shulchan aruch ha-rav', 'sa harav', 'harav', 'alter rebbe', 'שולחן ערוך הרב', 'שוע הרב', 'שו"ע הרב']],
  ['mb', ['mishnah berurah', 'mishna berura', 'mishnah berura', 'mishna berurah', 'm.b.', 'mb', 'משנה ברורה', 'מ"ב']],
  ['kh', ['kaf hachaim', 'kaf hachayim', 'kaf ha-chaim', 'kaf ha chaim', 'kh', 'כף החיים']],
  ['ah', ['aruch hashulchan', 'arukh hashulchan', 'aruch ha-shulchan', 'aruch hashulhan', 'ah', 'ערוך השולחן']],
  ['bh', ["be'er hagolah", 'beer hagolah', 'beer ha-golah', 'באר הגולה']],
  ['sa', ['shulchan aruch', 'shulchan arukh', 'shulhan arukh', 'mechaber', 's.a.', 'sa', 'שולחן ערוך', 'שו"ע', 'שוע']],
];
const SEC_ALIASES = [
  ['oc', ['orach chaim', 'orach chayim', 'orach hayyim', 'orah hayim', 'oc', 'o.c.', 'אורח חיים', 'או"ח', 'אוח']],
  ['yd', ["yoreh de'ah", 'yoreh deah', 'yoreh dea', 'yd', 'y.d.', 'יורה דעה', 'יו"ד', 'יוד']],
  ['eh', ['even haezer', 'even ha-ezer', 'even haeizer', 'eh', 'e.h.', 'אבן העזר', 'אה"ע', 'אהע']],
  ['cm', ['choshen mishpat', 'chosen mishpat', 'hoshen mishpat', 'cm', 'c.m.', 'חושן משפט', 'חו"מ', 'חומ']],
  ['zeraim', ['zeraim', 'zera\'im', 'זרעים']], ['kodashim', ['kodashim', 'kodshim', 'קדשים']],
  ['taharot', ['taharot', 'taharos', 'tohoros', 'טהרות']], ['shonot', ['shonot', 'shonos', 'hilchos shonos', 'שונות']],
];
function eatAlias(s, list) {
  const t = norm(s).trim();
  for (const [key, names] of list) for (const n of names) {
    if (t === n || t.startsWith(n + ' ') || t.startsWith(n + ',') || t.startsWith(n + ':')) return [key, t.slice(n.length).replace(/^[\s,]+/, '')];
  }
  return [null, t];
}
const pickWork = w => { if (!w) return null; const [k] = eatAlias(w, WORK_ALIASES); if (k) return k; if (WORKS[norm(w)]) return norm(w); throw new ToolError(`Unknown work "${w}". Works: ${Object.values(WORKS).map(x => x.name).join(', ')}.`); };
const pickSec = s => { if (!s) return null; const [k] = eatAlias(s, SEC_ALIASES); if (k) return k; if (SECTIONS[norm(s)]) return norm(s); throw new ToolError(`Unknown section "${s}". Sections: ${Object.entries(SECTIONS).map(([k, v]) => `${v} (${k})`).join(', ')}.`); };

const HEB_NUM = { א: 1, ב: 2, ג: 3, ד: 4, ה: 5, ו: 6, ז: 7, ח: 8, ט: 9, י: 10, כ: 20, ל: 30, מ: 40, נ: 50, ס: 60, ע: 70, פ: 80, צ: 90, ק: 100, ר: 200, ש: 300, ת: 400, ך: 20, ם: 40, ן: 50, ף: 80, ץ: 90 };
function num(s) {
  s = String(s ?? '').trim().replace(/["'׳״]/g, '');
  if (/^\d+$/.test(s)) return s;
  if (/^[א-ת]+$/.test(s)) return String([...s].reduce((a, c) => a + (HEB_NUM[c] || 0), 0));
  return s;
}

// "Mishnah Berurah 1:4", "SA OC 1:1", "Aruch HaShulchan YD 240:3", "Kaf HaChaim 1:5", "Shulchan Aruch HaRav OC 1"
function parseHalachahRef(ref) {
  let [w, rest] = eatAlias(ref, WORK_ALIASES);
  if (!w) throw new ToolError(`Could not read the work in "${ref}". Start with the work: Shulchan Aruch, Mishnah Berurah, Aruch HaShulchan, Shulchan Aruch HaRav, Kaf HaChaim, Aruch HaShulchan HeAtid.`);
  rest = rest.replace(/^(on|,)\s*/, '');
  let [sec, rest2] = eatAlias(rest, SEC_ALIASES);
  if (!sec && (w === 'mb' || w === 'kh')) sec = 'oc';
  const m = rest2.replace(/\b(siman|simon|סימן)\b/g, '').replace(/\b(se'?if katan|seif katan|s\.?k\.?|sk|se'?if|seif|os|ot|halachah|halacha|סעיף קטן|סעיף|ס"ק|אות)\b/g, ':').trim()
    .match(/^([a-z]*\d+|[א-ת"'׳״]+)\s*(?:[:.,\s]\s*:?\s*([a-z]?\d+|[א-ת"'׳״]+))?/i);
  if (!m) throw new ToolError(`Could not read the siman in "${ref}". Example: "Mishnah Berurah 1:4" or "Shulchan Aruch OC 1:1".`);
  return { w, sec, siman: /^[a-z]/i.test(m[1]) ? m[1].toLowerCase() : num(m[1]), sub: m[2] ? (/^[a-z]/i.test(m[2]) ? m[2].toLowerCase() : num(m[2])) : null };
}
function anchorFor(w, sub, kind) {
  if (sub == null || sub === '') return null;
  if (/^[a-z]/.test(sub)) return sub;
  if (kind === 'seif') return 's' + sub;
  if (kind === 'seif_katan' || (!kind && w === 'mb')) return 'k' + sub;
  if (kind === 'os' || (!kind && w === 'kh')) return 'o' + sub;
  return 's' + sub;
}
async function sectionFor(w, siman, sec) {
  if (sec) return sec;
  const c = await catalog();
  const secs = SECTION_WORKS_FOR(w).filter(s => c.sections[s]?.simanim[siman]?.w?.includes(w));
  if (secs.length === 1) return secs[0];
  throw new ToolError(`Say which section: ${WORKS[w].name} ${siman} is in ${secs.length ? secs.map(s => SECTIONS[s]).join(', ') : 'no section'}. Example: "${WORKS[w].name} OC ${siman}".`);
}
const SECTION_WORKS_FOR = w => Object.keys(SECTION_WORKS).filter(s => SECTION_WORKS[s].includes(w));

async function simanLabel(sec, siman) {
  const m = (await catalog()).sections[sec]?.simanim[siman];
  if (m?.lab) return m.lab;
  return /^h\d+$/.test(siman) ? `Section ${siman.slice(1)}` : /^x\d+$/.test(siman) ? 'Siman (unnumbered)' : `Siman ${siman}`;
}
async function anchorLabel(w, a, sec, siman) {
  if (!a) return '';
  const n = a.slice(1);
  const m = w === 'harav' && (await catalog()).sections[sec]?.simanim[siman];
  if (m && m.al) return m.al === 'Section' ? ((m.an && m.an[a]) || `Section ${n}`) : `${m.al === 'Se’if' ? "Se'if" : m.al} ${n}`;
  if (a[0] === 'k') return `Se'if Katan ${n}`;
  if (a[0] === 'o') return `Os ${n}`;
  return `Se'if ${n}`;
}
const readLink = (sec, w, siman, a) => `${APP()}/read/${sec}/${w}/${encodeURIComponent(siman)}${a ? '/' + a : ''}`;
async function halachahRef(w, sec, siman, a) {
  const secName = ['zeraim', 'kodashim', 'taharot', 'shonot'].includes(sec) ? ` (${SECTIONS[sec]})` : `, ${SECTIONS[sec]}`;
  return `${WORKS[w].name}${secName} ${(await simanLabel(sec, siman)).replace(/^Siman /, '')}${a ? ', ' + await anchorLabel(w, a, sec, siman) : ''}`;
}

// ---------------------------------------------------------------- text helpers

const ENT = { amp: '&', lt: '<', gt: '>', quot: '"', apos: "'", nbsp: ' ', '#39': "'" };
const unent = s => s.replace(/&(#x?[0-9a-f]+|\w+);/gi, (m, e) => e[0] === '#' ? String.fromCodePoint(e[1] === 'x' || e[1] === 'X' ? parseInt(e.slice(2), 16) : parseInt(e.slice(1), 10)) : (ENT[e] ?? m));
const stripTags = s => unent(String(s ?? '').replace(/<a class="s"[^>]*data-r="([^"]*)"[^>]*>(.*?)<\/a>/gs, (m, r, t) => {
  const label = t.replace(/<[^>]+>/g, '').trim();
  return label && unent(r) !== unent(label) ? `${label} [${r}]` : `[${r}]`;
}).replace(/<sup class="n"[^>]*>(.*?)<\/sup>/gs, '[$1]').replace(/<br\s*\/?>/g, '\n').replace(/<[^>]+>/g, '')).replace(/[ \t]+/g, ' ').replace(/ \[(\d+)\]/g, '[$1]').trim();

const NIKKUD = /[\u0591-\u05BD\u05BF-\u05C7]/g;
const FINALS = { ך: 'כ', ם: 'מ', ן: 'נ', ף: 'פ', ץ: 'צ' };
const heKey = (s, loose) => { let t = String(s ?? '').replace(NIKKUD, '').replace(/\u05BE/g, ' ').replace(/[ךםןףץ]/g, c => FINALS[c]).replace(/["'׳״]/g, ''); if (loose) t = t.replace(/[וי]/g, ''); return t; };
const enKey = s => norm(s);

// A block of the app's reader: phrase pairs "he — en"
function blockText(b, format) {
  const cls = (b.match(/^<p class="([^"]+)"/) || [])[1] || '';
  const spans = [...b.replace(/<sup class="n"[^>]*>(.*?)<\/sup>/gs, '[$1]').matchAll(/<span class="(he|en)">(.*?)<\/span>(?=<span class="sep">|<\/p>|$)/gs)].map(m => [m[1], stripTags(m[2])]);
  if (!spans.length) return { cls, text: stripTags(b) };
  if (format === 'hebrew') return { cls, text: spans.filter(s => s[0] === 'he').map(s => s[1]).join(' ') };
  if (format === 'english') return { cls, text: spans.filter(s => s[0] === 'en').map(s => s[1]).join(' ') };
  const out = []; let pend = null;
  for (const [k, v] of spans) {
    if (k === 'he') { if (pend != null) out.push(pend); pend = v; }
    else { out.push(pend != null ? `${pend} — ${v}` : v); pend = null; }
  }
  if (pend != null) out.push(pend);
  return { cls, text: out.join(' · ') };
}
function clip(text, max, more) {
  if (text.length <= max) return text;
  const cut = text.lastIndexOf('\n', max);
  return text.slice(0, cut > max * 0.6 ? cut : max) + `\n\n[… cut at ${max} characters of ${text.length}. ${more}]`;
}

// ---------------------------------------------------------------- tools

async function contents(a) {
  const c = await catalog();
  const out = [];
  const q = a.query ? norm(a.query) : '';
  const kind = a.kind || (a.work || a.section ? 'halachah' : null);
  if (!kind) {
    out.push('# The Shas & Halachah Library', '', 'Halachah (read with halachah_get_text):');
    for (const s of c.order.concat(Object.keys(c.sections).filter(k => !c.order.includes(k)))) {
      const sm = c.sections[s].simanim; const n = Object.keys(sm).length;
      out.push(`- ${SECTIONS[s] || c.sections[s].name} (${s}): ${n} simanim; ${SECTION_WORKS[s].map(w => WORKS[w].name).join(', ')}`);
    }
    const t = await toc(); const k = {}; for (const b of t) k[b.k] = (k[b.k] || 0) + 1;
    const ti = await tosIndex();
    out.push('', 'Talmud and Rambam (read with talmud_get_text):', `- Talmud Bavli: ${k.bavli} masechtos`, `- Talmud Yerushalmi: ${k.yerushalmi} masechtos`, `- Rambam, Mishneh Torah: ${k.rambam} hilchos`, '- Mishnah and Tanach (as sources)',
      '', `Tosafos and the Ran (read with tosafos_read): ${ti.editions.length} editions, ${ti.editions.reduce((x, e) => x + e.dhs, 0).toLocaleString('en-US')} dibburim.`,
      '', 'List a section\'s simanim with {"section": "oc"} (add "query" to filter by title); masechtos with {"kind": "bavli"}, hilchos with {"kind": "rambam"}, Tosafos with {"kind": "tosafos"}.', `App: ${APP()}/`);
    return out.join('\n');
  }
  if (kind === 'halachah') {
    const sec = pickSec(a.section) || (a.work ? null : 'oc');
    const w = a.work ? pickWork(a.work) : null;
    const secs = sec ? [sec] : SECTION_WORKS_FOR(w);
    for (const s of secs) {
      const sm = c.sections[s].simanim;
      const rows = Object.entries(sm).filter(([n, x]) => (!w || x.w.includes(w)) && (!q || norm(`${n} ${x.t} ${x.heT || ''} ${x.lab || ''}`).includes(q)));
      out.push(`# ${SECTIONS[s]}${w ? ' · ' + WORKS[w].name : ''}: ${rows.length} simanim${q ? ` matching "${a.query}"` : ''}`);
      const from = a.offset || 0, lim = a.limit || 150;
      for (const [n, x] of rows.slice(from, from + lim)) out.push(`- ${x.lab || n}: ${x.t || ''}${x.heT ? ' · ' + x.heT.replace(NIKKUD, '') : ''} [${x.w.filter(k => k !== 'bh').join(', ')}]`);
      if (rows.length > from + lim) out.push(`… ${rows.length - from - lim} more: pass "offset": ${from + lim}.`);
    }
    out.push('', 'Work codes: sa Shulchan Aruch, mb Mishnah Berurah, ah Aruch HaShulchan, harav Shulchan Aruch HaRav, kh Kaf HaChaim, heatid Aruch HaShulchan HeAtid.');
    return out.join('\n');
  }
  if (kind === 'tosafos') {
    const ti = await tosIndex();
    out.push(`# Tosafos and the Ran: ${ti.editions.length} editions (${ti.version || ''})`);
    for (const e of ti.editions) out.push(`- ${KN(e)} on ${e.n} (${e.he}): ${e.dhs} dibburim on ${e.amudim.length} amudim, ${e.amudim[0][0]}–${e.amudim.at(-1)[0]} · edition "${e.e}"`);
    return out.join('\n');
  }
  const t = (await toc()).filter(b => b.k === kind && (!q || norm(`${b.t} ${b.n} ${b.he} ${b.g}`).includes(q)));
  if (!t.length) throw new ToolError(`Nothing listed for kind "${kind}". Kinds: halachah, bavli, yerushalmi, rambam, tosafos.`);
  out.push(`# ${{ bavli: 'Talmud Bavli', yerushalmi: 'Talmud Yerushalmi', rambam: 'Rambam, Mishneh Torah' }[kind] || kind}: ${t.length}`);
  let g = '';
  for (const b of t) {
    if (b.g !== g) { g = b.g; out.push('', `## ${g}`); }
    out.push(`- ${b.n} (${b.he}) · ref name "${b.t}" · ${b.ch.length} ${kind === 'bavli' ? 'amudim' : kind === 'yerushalmi' ? 'halachos' : 'perakim'}, ${b.ch[0]}–${b.ch.at(-1)}`);
  }
  return out.join('\n');
}

async function resolveHalachah(a) {
  let w, sec, siman, sub = null;
  if (a.ref) ({ w, sec, siman, sub } = parseHalachahRef(a.ref));
  w = a.work ? pickWork(a.work) : w;
  sec = a.section ? pickSec(a.section) : sec;
  siman = a.siman != null ? (/^[a-z]/i.test(String(a.siman)) ? String(a.siman).toLowerCase() : num(a.siman)) : siman;
  if (!w) w = 'sa';
  if (!siman) throw new ToolError('Give a siman: "ref": "Mishnah Berurah 1:4", or "work", "section" and "siman".');
  sec = await sectionFor(w, siman, sec);
  let anchor = null;
  if (a.seif != null) anchor = anchorFor(w, String(a.seif), 'seif');
  else if (a.seif_katan != null) anchor = anchorFor(w, String(a.seif_katan), 'seif_katan');
  else if (a.os != null) anchor = anchorFor(w, String(a.os), 'os');
  else if (sub) anchor = anchorFor(w, sub);
  return { w, sec, siman, anchor };
}

async function halachahGet(a) {
  const { w, sec, siman, anchor } = await resolveHalachah(a);
  if (w === 'bh') return beerHagolah(sec, siman);
  const d = await getData(`data/pages/${w}-${sec}-${siman}.json.gz`);
  if (!d) {
    const m = (await catalog()).sections[sec]?.simanim[siman];
    throw new ToolError(m ? `${WORKS[w].name} has no ${SECTIONS[sec]} ${siman} in the library; it has ${m.w.filter(k => k !== 'bh').map(k => WORKS[k].name).join(', ')}.` : `${SECTIONS[sec]} has no siman ${siman}.`);
  }
  const format = a.format || 'interlinear';
  const out = [`# ${await halachahRef(w, sec, siman, anchor)}`, d.title ? `${d.title}` : '', `App: ${readLink(sec, w, siman, anchor)}`, ''];
  let cur = null, on = !anchor, found = !anchor;
  const anchors = [];
  const used = new Set();
  for (const b of d.blocks) {
    const am = b.match(/data-a="([^"]+)"/);
    if (am) { cur = am[1]; if (!anchors.includes(cur)) anchors.push(cur); if (anchor) { on = cur === anchor; if (on) found = true; } }
    if (!on) continue;
    const { cls, text } = blockText(b, format);
    if (!text) continue;
    for (const n of b.matchAll(/<sup class="n" data-n="(\d+)"/g)) used.add(n[1]);
    out.push(cls === 'h1' || cls === 'h2' ? `\n## ${text}` : cls === 'em' ? `> ${text}` : text);
  }
  if (!found) throw new ToolError(`${await halachahRef(w, sec, siman)} has no ${await anchorLabel(w, anchor, sec, siman)}. It has: ${(await Promise.all(anchors.slice(0, 80).map(x => anchorLabel(w, x, sec, siman)))).join(', ')}.`);
  if (a.include_notes !== false && used.size) {
    out.push('', '## Notes');
    for (const n of used) if (d.notes[n]) out.push(`[${n}] ${stripTags(d.notes[n])}`);
  }
  return clip(out.join('\n'), a.max_chars || 30000, anchor ? 'Pass "include_notes": false for the text alone.' : 'Ask for one se\'if ("seif", "seif_katan" or "os"), or pass "include_notes": false.');
}

async function beerHagolah(sec, siman) {
  const d = await getData(`data/bh/${sec}-${siman}.json.gz`);
  if (!d) throw new ToolError(`No Be'er HaGolah for ${SECTIONS[sec]} ${siman}.`);
  const out = [`# Be'er HaGolah on ${SECTIONS[sec]} ${siman}`, `App: ${readLink(sec, 'bh', siman)}`, ''];
  for (const x of d.notes) out.push(`(${x.n}) se'if ${x.seif}: ${x.he}${x.links?.length ? ' → ' + x.links.join('; ') : ''}`);
  return out.join('\n');
}

async function connections(a) {
  const { w, sec, siman, anchor } = await resolveHalachah({ ...a, work: a.work || (a.ref ? undefined : 'sa') });
  const [conn, srcs, bh, sa] = await Promise.all([
    getData(`data/conn/${sec}-${siman}.json.gz`), getData(`data/srcs/${sec}-${siman}.json.gz`),
    getData(`data/bh/${sec}-${siman}.json.gz`), getData(`data/pages/sa-${sec}-${siman}.json.gz`)]);
  if (!conn && !srcs && !bh) throw new ToolError(`No connections are recorded for ${SECTIONS[sec]} ${siman}.`);
  const groups = conn?.groups || {};
  // the Shulchan Aruch se'if (group key) that the asked-for paragraph belongs to
  let keys = Object.keys(groups);
  if (anchor) keys = keys.filter(k => (w === 'sa' ? k === anchor : (groups[k][w] || []).includes(anchor)));
  const out = [`# Connections: ${await halachahRef(w, sec, siman, anchor)}`, `App: ${readLink(sec, w, siman, anchor)}`, ''];
  const em = {};
  if (sa) { let cur = null; for (const b of sa.blocks) { const m = b.match(/data-a="([^"]+)"/); if (m) cur = m[1]; if (b.includes('class="em"')) (em[cur] = em[cur] || []).push(stripTags(b)); } }
  for (const k of (keys.length ? keys : (anchor ? [] : Object.keys(em)))) {
    const g = groups[k] || {};
    out.push(`## Shulchan Aruch ${SECTIONS[sec]} ${siman}, ${await anchorLabel('sa', k, sec, siman)}`);
    for (const ow of ['sa', 'mb', 'ah', 'harav', 'kh', 'heatid']) {
      if (!g[ow]?.length) continue;
      const labs = await Promise.all(g[ow].map(x => anchorLabel(ow, x, sec, siman)));
      out.push(`- ${WORKS[ow].name}: ${labs.join(', ')} → ${readLink(sec, ow, siman, g[ow][0])}`);
    }
    for (const xr of g.xr || []) { const [w2, s2, n2, a2] = xr.split('|'); out.push(`- Also: ${await halachahRef(w2, s2, n2, a2)} → ${readLink(s2, w2, n2, a2)}`); }
    if (em[k]) for (const e of em[k]) out.push(`- ${e}`);
    const sk = [k, ...(g.mb || []).filter(x => x[0] === 'k')];
    const sr = sk.flatMap(x => (srcs?.[x] || []).map(r => `${r}${x !== k ? ` (MB ${x.slice(1)})` : ''}`));
    if (sr.length) out.push(`- Sources cited: ${[...new Set(sr)].join('; ')}`);
    const b = (bh?.notes || []).filter(x => 's' + x.seif === k);
    if (b.length) out.push(`- Be'er HaGolah: ${b.map(x => `(${x.n}) ${x.he}${x.links?.length ? ' [' + x.links.join('; ') + ']' : ''}`).join(' · ')}`);
    out.push('');
  }
  if (out.length < 4) out.push('No se\'if-level connections recorded for this paragraph.');
  return clip(out.join('\n'), a.max_chars || 30000, 'Ask for one se\'if.');
}

// ---- Talmud, Rambam, Mishnah, Tanach

const skel = s => norm(s).replace(/kh/g, 'ch').replace(/[^a-z]/g, '').replace(/t/g, 's').replace(/[aeiouy]/g, '').replace(/h$/, '');
const TANAKH = { bereishis: 'genesis', bereshit: 'genesis', shemos: 'exodus', shemot: 'exodus', vayikra: 'leviticus', bamidbar: 'numbers', devarim: 'deuteronomy', yeshayahu: 'isaiah', yirmiyahu: 'jeremiah', yechezkel: 'ezekiel', tehillim: 'psalms', mishlei: 'proverbs', iyov: 'job', koheles: 'ecclesiastes', kohelet: 'ecclesiastes', shir: 'song-of-songs', eichah: 'lamentations', eicha: 'lamentations', yehoshua: 'joshua', shoftim: 'judges', shmuel: 'samuel', melachim: 'kings', divrei: 'chronicles', hoshea: 'hosea', ovadiah: 'obadiah', yonah: 'jonah', michah: 'micah', tzefaniah: 'zephaniah', chaggai: 'haggai', zechariah: 'zechariah', malachi: 'malachi', nechemiah: 'nehemiah', esther: 'esther', rus: 'ruth', ruth: 'ruth', daniel: 'daniel', ezra: 'ezra' };
const slug = s => norm(s).replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
async function parseTalmudRef(ref) {
  const t = await toc();
  let s = norm(ref).trim().replace(/\s+/g, ' ');
  let kind = null;
  const pre = [[/^(yerushalmi|jerusalem talmud|talmud yerushalmi|y\.)\s+/, 'yerushalmi'], [/^(rambam|mishneh torah,?|mishne torah,?)\s+/, 'rambam'], [/^(bavli|talmud bavli|b\.)\s+/, 'bavli'], [/^(mishnah|mishna|m\.)\s+/, 'mishnah']];
  for (const [re, k] of pre) if (re.test(s)) { kind = k; s = s.replace(re, ''); break; }
  if (kind === 'rambam' || /^(hilchos|hilchot|hilkhot|laws of)\s/.test(s)) { kind = 'rambam'; s = s.replace(/^(hilchos|hilchot|hilkhot|laws of)\s+/, ''); }
  const m = s.match(/^(.+?)\s+(\d+[ab]?)(?:[:.\-\s](\d+))?(?:[:.\-](\d+))?\s*$/);
  if (!m) throw new ToolError(`Could not read "${ref}". Examples: "Berachos 2a", "Shabbos 31a:5", "Yerushalmi Berachos 1:1", "Rambam Hilchos Shabbos 1:1", "Mishnah Berachos 1:1", "Genesis 1:1".`);
  const [, name, c1, c2, c3] = m;
  const key = skel(name);
  if (kind === 'mishnah') {
    const b = t.find(x => x.k === 'bavli' && (skel(x.t) === key || skel(x.n) === key));
    const p = 'mishnah-' + (b ? b.p : slug(name));
    return { kind, pack: p, chunk: c1, seg: c2 ? +c2 : null, title: `Mishnah ${b ? b.n : name}`, sefaria: `Mishnah ${b ? b.t : name}` };
  }
  const c = await catalog();
  const cand = t.filter(x => !kind || x.k === kind);
  const hit = cand.find(x => skel(x.t.replace(/^(Mishneh Torah, |Jerusalem Talmud )/, '')) === key || skel(x.n.replace(/^Hilchos /, '')) === key || x.he.replace(/["'׳״]/g, '') === name.replace(/["'׳״]/g, '') || (x.k === 'rambam' && skel(c.mt[x.t.replace(/^Mishneh Torah, /, '')] || '') === key))
    || cand.find(x => x.k === (kind || 'bavli') && skel(x.n.replace(/^Hilchos /, '')).startsWith(key) && key.length > 2);
  if (hit) {
    if (hit.k === 'yerushalmi') return { kind: 'yerushalmi', pack: hit.p, chunk: `${c1}-${c2 || 1}`, seg: c3 ? +c3 : null, title: `Yerushalmi ${hit.n}`, sefaria: hit.t, b: hit, mfKey: `${c1}:${c2 || 1}` };
    if (hit.k === 'rambam') return { kind: 'rambam', pack: hit.p, chunk: c1, seg: c2 ? +c2 : null, title: `Rambam, ${hit.n}`, sefaria: hit.t, b: hit };
    return { kind: 'bavli', pack: hit.p, chunk: c1, seg: c2 ? +c2 : null, title: hit.n, sefaria: hit.t, b: hit };
  }
  const first = norm(name).split(/[\s-]/)[0];
  const tk = TANAKH[first] ? (/^(i|ii|1|2)\s/.test(norm(name)) ? null : TANAKH[first]) : slug(name);
  if (tk) return { kind: 'tanakh', pack: tk, chunk: c1, seg: c2 ? +c2 : null, title: name.replace(/\b\w/g, x => x.toUpperCase()), sefaria: tk.replace(/-/g, ' ').replace(/\b\w/g, x => x.toUpperCase()) };
  throw new ToolError(`"${name}" is not a masechta, Rambam hilchos or sefer in the library. List them with library_contents ({"kind": "bavli"} or {"kind": "rambam"}).`);
}

async function talmudGet(a) {
  const R = await parseTalmudRef(a.ref);
  const d = await getData(`data/texts/${R.pack}/${R.chunk}.json.gz`);
  if (!d) throw new ToolError(`${R.title} ${R.chunk.replace('-', ':')} is not in the library${R.b ? ` (it has ${R.b.ch[0]}–${R.b.ch.at(-1)})` : ''}.`);
  const inc = new Set(a.include || ['halachah', 'rashi_tosafos']);
  const x = (inc.has('commentaries') || inc.has('links') || inc.has('halachah')) ? await getData(`data/x/${R.pack}/${R.chunk}.json.gz`) : null;
  const segs = d.s.map((s, i) => [i + 1, s]).filter(([i]) => !R.seg || i === R.seg);
  if (!segs.length) throw new ToolError(`${R.title} ${R.chunk} has ${d.s.length} segments.`);
  const disp = R.kind === 'yerushalmi' ? R.chunk.replace('-', ':') : R.chunk;
  const out = [`# ${R.title} ${disp}${R.seg ? ':' + R.seg : ''}`, `App: ${APP()}/t/${R.pack}/${R.chunk}${R.seg ? '/' + R.seg : ''}`, d.l ? `Text: ${d.l}` : '', ''];
  const hBySeg = {};
  for (const h of x?.h || []) (hBySeg[h[0]] = hBySeg[h[0]] || []).push(h);
  // Akiva Publishing's Rashi, Tosafos and Ran on this amud, by Gemara line
  const cBySeg = {};
  if (R.kind === 'bavli' && inc.has('rashi_tosafos')) {
    const ti = await tosIndex();
    const eds = ti.editions.filter(e => e.p === R.pack && e.amudim.some(z => z[0] === R.chunk)).sort((p, q) => (SECT(q) === 'rashi') - (SECT(p) === 'rashi'));
    for (const e of eds) {
      const f = await getData(`data/tos/${e.e}/${R.chunk}.json.gz`);
      (f?.d || []).forEach((d, i) => { if (d.l) (cBySeg[d.l] = cBySeg[d.l] || []).push([e, i, d]); });
    }
  }
  for (const [i, s] of segs) {
    const [he, en] = Array.isArray(s) ? s : [s, ''];
    out.push(`[${i}] ${a.format === 'english' ? '' : stripTags(he)}`);
    if (en && a.format !== 'hebrew') out.push(`    ${stripTags(en)}`);
    for (const [e, k, d] of cBySeg[i] || []) out.push(`    ↳ ${KN(e)}, dibbur ${k + 1}: ${stripTags(d.h)} — ${stripTags(d.e)} [${d.r}] → ${APP()}/${SECT(e)}/${e.e}/${R.chunk}/${k + 1} (read it with tosafos_read "${e.k === 'tos' ? '' : KN(e) + ' '}${R.title} ${R.chunk}:${k + 1}")`);
    if (inc.has('halachah') && hBySeg[i]) {
      const seen = new Set();
      for (const h of hBySeg[i]) {
        const k = h.slice(3, 7).join('|'); if (seen.has(k)) continue; seen.add(k);
        out.push(`    ↳ cited in ${await halachahRef(h[3], h[4], String(h[5]), h[6])}${h[9] === '1' || h[11] === 'n' ? ' (in a note)' : ''} → ${readLink(h[4], h[3], String(h[5]), h[6])}`);
      }
    }
    if (inc.has('commentaries') && x?.c?.[i]) for (const [name, ref, texts] of x.c[i]) out.push(`    • ${name} [${ref}]: ${stripTags((texts || []).join(' '))}`);
    if (inc.has('links') && x?.l?.[i]) out.push(`    links: ${x.l[i].map(l => `${l[1]} (${l[0]})`).join('; ')}`);
  }
  return clip(out.join('\n'), a.max_chars || 30000, 'Ask for one line ("Berachos 2a:5"), or leave out "commentaries".');
}

// ---- where the halachah works cite a source

async function findSource(a) {
  const ref = String(a.ref || '').trim();
  const ix = await mfIndex();
  let cat, book, key;
  try {
    const h = parseHalachahRef(ref);
    if (h.w === 'sa' || h.w === 'ah') {
      const sec = h.sec || 'oc';
      cat = h.w === 'sa' ? 'sa' : 'meforshim';
      const nm = h.w === 'sa' ? `Shulchan Arukh, ${{ oc: 'Orach Chayim', yd: "Yoreh De'ah", eh: 'Even HaEzer', cm: 'Choshen Mishpat' }[sec]}` : `Arukh HaShulchan, ${{ oc: 'Orach Chaim', yd: "Yoreh De'ah", eh: 'Even HaEzer', cm: 'Choshen Mishpat' }[sec]}`;
      book = Object.entries(ix[cat]).find(([k]) => k === nm);
      key = h.sub ? `${h.siman}:${h.sub}` : h.siman;
    }
  } catch { /* not a halachah ref */ }
  const cm = !book && ref.match(/^(tosafos|tosafot|tosfos|rashbam|rashi|ran)\s+(?:on\s+)?(.+)$/i);
  if (cm) {             // a commentary on the Gemara: "Rashi on Berachos 24a", "Tosafos Shabbos 2a"
    const R = await parseTalmudRef(cm[2]);
    const pre = { rashi: 'Rashi', ran: 'Ran', rashbam: 'Rashbam' }[cm[1].toLowerCase()] || 'Tosafot';
    cat = 'meforshim'; book = Object.entries(ix.meforshim).find(([k]) => k === `${pre} on ${R.sefaria}`); key = R.chunk;
  }
  if (!book) {
    const R = await parseTalmudRef(ref);
    cat = R.kind;
    const want = R.kind === 'tanakh' ? R.sefaria : R.kind === 'mishnah' ? R.sefaria : R.sefaria;
    book = Object.entries(ix[cat] || {}).find(([k]) => skel(k) === skel(want)) || Object.entries(ix[cat] || {}).find(([k, v]) => skel(v.d) === skel(want));
    key = R.kind === 'bavli' ? R.chunk : R.kind === 'yerushalmi' ? R.mfKey : `${R.chunk}${R.seg ? ':' + R.seg : ''}`;
  }
  if (!book) throw new ToolError(`The Mafteach has no entries for "${ref}".`);
  const [title, info] = book;
  const d = await getData(`data/mafteach/${cat}/${info.f}.json.gz`);
  const keys = Object.keys(d).filter(k => k === key || (!key.includes(':') && k.startsWith(key + ':')));
  const locs = keys.flatMap(k => d[k].map(l => [k, ...l]));
  const out = [`# Where the halachah works cite ${info.d || title} ${key}`, `App: ${APP()}/mafteach/${cat}/${encodeURIComponent(title)}`, ''];
  if (!locs.length) { out.push(`No citations recorded. ${info.d || title} has entries at: ${Object.keys(d).sort((x, y) => x.localeCompare(y, 'en', { numeric: true })).slice(0, 60).join(', ')}${Object.keys(d).length > 60 ? ' …' : ''}.`); return out.join('\n'); }
  const by = {};
  for (const [k, w, sec, siman, an, note] of locs) (by[w] = by[w] || []).push([k, sec, siman, an, note]);
  for (const w of ['sa', 'mb', 'ah', 'harav', 'kh', 'heatid']) {
    if (!by[w]) continue;
    out.push(`## ${WORKS[w].name} (${by[w].length})`);
    for (const [k, sec, siman, an, note] of by[w].slice(0, a.limit || 60)) out.push(`- ${await halachahRef(w, sec, siman, an)}${note ? ' (in a note)' : ''}${keys.length > 1 ? ` — cites ${k}` : ''} → ${readLink(sec, w, siman, an)}`);
    if (by[w].length > (a.limit || 60)) out.push(`  … ${by[w].length - (a.limit || 60)} more (raise "limit").`);
  }
  return out.join('\n');
}

// ---- Tosafos, the Ran and Rashi

const KN = e => e.k === 'ran' ? 'Ran' : e.k === 'rashi' ? 'Rashi' : e.k === 'rashbam' ? 'Rashbam' : 'Tosafos';
const SECT = e => e && (e.k === 'rashi' || e.k === 'rashbam') ? 'rashi' : 'tosafos';

async function tosafosRead(a) {
  const ti = await tosIndex();
  let s = norm(a.ref || '').trim();
  const kind = /^ran\b/.test(s) ? 'ran' : /^rashbam\b/.test(s) ? 'rashbam' : /^rashi\b/.test(s) ? 'rashi' : 'tos';
  s = s.replace(/^(tosafos|tosafot|tosfos|tos\.|ran|rashbam|rashi)\s+(on\s+)?/, '');
  const m = s.match(/^(.+?)\s+(\d+[ab])(?:[:.](\d+))?/);
  if (!m) throw new ToolError('Give an amud: "Shabbos 2a", "Tosafos Bava Basra 2a:3" (the third dibbur), "Ran Nedarim 2a".');
  const t = await toc();
  const b = t.find(x => x.k === 'bavli' && (skel(x.t) === skel(m[1]) || skel(x.n) === skel(m[1])));
  const eds = ti.editions.filter(e => (b ? e.p === b.p || skel(e.n) === skel(b.n) : skel(e.n) === skel(m[1])) && (kind === 'tos' ? !['rashi', 'rashbam'].includes(e.k) : e.k === kind));
  const e = eds.find(x => x.k === kind) || eds[0];
  if (!e) throw new ToolError(`No Tosafos edition for "${m[1]}". List them with library_contents {"kind": "tosafos"}.`);
  const d = await getData(`data/tos/${e.e}/${m[2]}.json.gz`);
  if (!d) throw new ToolError(`${KN(e)} on ${e.n} has nothing on ${m[2]}.`);
  const only = m[3] ? +m[3] : null;
  const out = [`# ${KN(e)} on ${e.n} ${m[2]}${only ? ' — dibbur ' + only : ''} (${d.d.length} dibburim)`, `App: ${APP()}/${SECT(e)}/${e.e}/${m[2]}${only ? '/' + only : ''}`, ''];
  for (const [i, x] of d.d.entries()) {
    if (only && i + 1 !== only) continue;
    out.push(`## ${i + 1}. ${stripTags(x.h)} — ${stripTags(x.e)}`, `Ref: ${x.r}${x.l ? ` · on Gemara line ${x.l}` : ''}`);
    if (a.summary_only) { const sm = (x.s || []).find(z => /summary/i.test(z[0])); if (sm) out.push(`${sm[0]}: ${stripTags(sm[1])}`); out.push(''); continue; }
    const fns = new Set();
    for (const [type, note, phrases] of x.s || []) {
      if (type || note) out.push(`${type ? `**${type}**` : ''}${note ? (type ? ': ' : '') + stripTags(note) : ''}`);
      if (phrases?.length) out.push(phrases.map(p => { (p[2] || []).forEach(f => fns.add(f)); return `${stripTags(p[0])} — ${stripTags(p[1])}${p[2]?.length ? `[${p[2].join(',')}]` : ''}`; }).join(' · '));
    }
    if (a.include_notes !== false) {
      const ids = [...fns, ...(x.m || [])];
      if (ids.length) { out.push('Notes:'); for (const f of [...new Set(ids)]) if (d.notes?.[f]) out.push(`[${f}] ${stripTags(d.notes[f])}`); }
    }
    out.push('');
  }
  return clip(out.join('\n'), a.max_chars || 30000, 'Ask for one dibbur ("Shabbos 2a:3"), "summary_only": true, or "include_notes": false.');
}

// ---- search

let searchIx = null;
async function shardList() {
  if (!searchIx) { searchIx = getData('data/search/index.json'); searchIx.catch(() => { searchIx = null; }); }
  const ix = await searchIx;
  if (!ix) throw new ToolError('The search index is not published yet; try again after the app\'s next release.');
  return ix.shards;
}
const shardCache = new Map();
async function shard(f) {
  if (shardCache.has(f)) return shardCache.get(f);
  const p = getData(`data/search/${f}`, { big: true });
  shardCache.set(f, p); p.catch(() => shardCache.delete(f));
  while (shardCache.size > 3) shardCache.delete(shardCache.keys().next().value);
  return p;
}

function parseQuery(q, loose) {
  const phrases = [], words = [];
  String(q).replace(/"([^"]+)"|(\S+)/g, (m, ph, w) => { (ph ? phrases : words).push(ph || w); return ''; });
  const terms = [...phrases, ...words].filter(Boolean);
  if (!terms.length) throw new ToolError('Give words to search for.');
  return terms.map(t => /[\u05D0-\u05EA]/.test(t) ? { he: true, k: heKey(t, loose).trim() } : { he: false, k: enKey(t).trim() }).filter(t => t.k);
}

async function search(a) {
  const terms = parseQuery(a.query, a.loose !== false);
  const kinds = new Set(a.kinds?.length ? a.kinds : ['halachah', 'talmud', 'tosafos']);
  const works = a.works?.length ? new Set(a.works.map(pickWork)) : null;
  const secs = a.sections?.length ? new Set(a.sections.map(pickSec)) : null;
  let packs = null;
  if (a.masechta) {
    const t = await toc(); const k = skel(a.masechta.replace(/^(tosafos|ran)\s+(on\s+)?/i, ''));
    const b = t.filter(x => skel(x.t.replace(/^(Mishneh Torah, |Jerusalem Talmud )/, '')) === k || skel(x.n.replace(/^Hilchos /, '')) === k);
    if (!b.length) throw new ToolError(`Unknown masechta "${a.masechta}".`);
    packs = new Set(b.map(x => x.p));
  }
  const all = await shardList();
  const ti = packs ? await tosIndex() : null;
  const use = all.filter(s => kinds.has(s.k) && (s.k !== 'halachah' || ((!works || works.has(s.w)) && (!secs || secs.has(s.sec))))
    && (s.k !== 'talmud' || !packs || packs.has(s.sec)) && (s.k !== 'tosafos' || !packs || ti.editions.some(e => e.e === s.w && packs.has(e.p))));
  if (!use.length) throw new ToolError('Nothing to search with these filters.');
  const KO = ['halachah', 'talmud', 'tosafos'], WO = ['sa', 'mb', 'ah', 'harav', 'kh', 'heatid'], SO = Object.keys(SECTIONS);
  const rank = x => KO.indexOf(x.k) * 1e6 + (x.k === 'halachah' ? WO.indexOf(x.w) * 1e4 + SO.indexOf(x.sec) * 100 : 0);
  use.sort((x, y) => rank(x) - rank(y) || all.indexOf(x) - all.indexOf(y));
  const field = a.field || 'both';
  const lim = Math.min(a.limit || 20, 100), off = a.offset || 0;
  const exact = [], rest = [];
  let total = 0, n = 0;
  const loose = a.loose !== false;
  const test = (he, en) => {
    let hk = null, ek = null, all = true, full = true;
    for (const t of terms) {
      if (t.he) { if (field === 'english') return 0; hk = hk ?? heKey(he, loose); if (!hk.includes(t.k)) { all = false; break; } }
      else { if (field === 'hebrew') return 0; ek = ek ?? enKey(en); if (!ek.includes(t.k)) { all = false; break; } }
    }
    if (!all) return 0;
    if (terms.length > 1) { const q = terms.map(t => t.k).join(' '); full = (hk && hk.includes(q)) || (ek && ek.includes(q)); }
    return full ? 2 : 1;
  };
  for (const s of use) {
    const d = await shard(s.f);
    for (const r of d.rows) {
      let he, en;
      if (d.k === 'halachah') [, , , , he, en] = r;
      else if (d.k === 'talmud') [, , , he, en] = r;
      else { he = `${r[4]} ${r[7] || ''}`; en = `${r[5]} ${r[6]}`; }
      const sc = test(he, en);
      if (!sc) continue;
      total++;
      const bin = sc === 2 ? exact : rest;
      if (bin.length < off + lim) bin.push([d.k, r]);
    }
    n++;
    if (exact.length >= off + lim && total > 400) break;
  }
  const hits = [...exact, ...rest].slice(off, off + lim);
  const out = [`# Search: ${a.query}`, `${total}${n < use.length ? '+' : ''} matches${n < use.length ? ` (stopped after ${n} of ${use.length} parts; narrow with "works", "sections", "kinds" or "masechta")` : ''}; showing ${hits.length ? off + 1 : 0}–${off + hits.length}. Exact phrase matches first.`, ''];
  const snip = (text, isHe) => {
    text = String(text || '');
    const t0 = terms.find(t => t.he === isHe);
    let i = -1, len = 0;
    if (t0 && isHe) {                       // find the term in the folded text and map it back to the original letters
      const keep = [];
      let key = '';
      for (let j = 0; j < text.length; j++) { const k = heKey(text[j], loose); if (k) { key += k; for (let q = 0; q < k.length; q++) keep.push(j); } }
      const at = key.indexOf(t0.k);
      if (at >= 0) { i = keep[at]; len = (keep[at + t0.k.length - 1] ?? i) - i + 1; }
    } else if (t0) { i = enKey(text).indexOf(t0.k); len = t0.k.length; }
    if (i < 0) return text.slice(0, 160) + (text.length > 160 ? '…' : '');
    const st = Math.max(0, i - 70), en = Math.min(text.length, i + len + 90);
    return (st ? '…' : '') + text.slice(st, en) + (en < text.length ? '…' : '');
  };
  const tIx = hits.some(h => h[0] === 'tosafos') ? await tosIndex() : null;
  const tc = hits.some(h => h[0] === 'talmud') ? await toc() : null;
  for (const [k, r] of hits) {
    if (k === 'halachah') {
      const [w, sec, siman, an, he, en] = r;
      out.push(`- ${await halachahRef(w, sec, siman, an)} → ${readLink(sec, w, siman, an)}`);
      const heHit = terms.some(t => t.he), enHit = terms.some(t => !t.he);
      if (heHit) out.push(`  ${snip(he, true)}`); if (enHit || !heHit) out.push(`  ${snip(en, false)}`);
    } else if (k === 'talmud') {
      const [p, ch, i, he, en] = r;
      const b = tc.find(x => x.p === p);
      const title = b ? (b.k === 'yerushalmi' ? `Yerushalmi ${b.n} ${ch.replace('-', ':')}` : b.k === 'rambam' ? `Rambam, ${b.n} ${ch}` : `${b.n} ${ch}`) : `${p} ${ch}`;
      out.push(`- ${title}:${i} → ${APP()}/t/${p}/${ch}/${i}`);
      if (terms.some(t => t.he)) out.push(`  ${snip(he, true)}`); if (terms.some(t => !t.he)) out.push(`  ${snip(en, false)}`);
    } else {
      const [ed, amud, i, ref, he, en] = r;
      const e = tIx.editions.find(x => x.e === ed);
      out.push(`- ${KN(e || {})} on ${e?.n || ed} ${amud}, dibbur ${i + 1}: ${he} — ${en.slice(0, 120)} [${ref}] → ${APP()}/${SECT(e)}/${ed}/${amud}/${i + 1}`);
      const th = terms.find(t => t.he), te = terms.find(t => !t.he);
      if (th && !heKey(he, loose).includes(th.k)) out.push(`  ${snip(r[7], true)}`);
      if (te && !enKey(en).includes(te.k)) out.push(`  ${snip(r[6], false)}`);
    }
  }
  if (total > off + hits.length) out.push('', `More: pass "offset": ${off + hits.length}.`);
  out.push('', 'Read a result with halachah_get_text, talmud_get_text or tosafos_read.');
  return out.join('\n');
}

// ---------------------------------------------------------------- tool list

const S = (type, description, extra = {}) => ({ type, description, ...extra });
const TOOLS = [
  { name: 'library_contents', title: 'What is in the library',
    description: 'What the Shas & Halachah Library holds: the halachah sections (Orach Chaim, Yoreh De\'ah, Even HaEzer, Choshen Mishpat, and HeAtid\'s Zeraim, Kodashim, Taharos, Shonos) with their simanim and which works cover each; the masechtos of the Bavli and Yerushalmi; the Rambam\'s hilchos; and the Tosafos editions. With no arguments, an overview.',
    inputSchema: { type: 'object', properties: {
      kind: S('string', 'What to list.', { enum: ['halachah', 'bavli', 'yerushalmi', 'rambam', 'tosafos'] }),
      section: S('string', 'A halachah section: oc, yd, eh, cm, zeraim, kodashim, taharot, shonot (or its name).'),
      work: S('string', 'Only simanim this work covers: Shulchan Aruch, Mishnah Berurah, Aruch HaShulchan, Shulchan Aruch HaRav, Kaf HaChaim, Aruch HaShulchan HeAtid.'),
      query: S('string', 'Filter by words in the title (e.g. "tefillin", "netilas yadayim", "Shabbos").'),
      limit: S('integer', 'Most simanim to list (default 150).'), offset: S('integer', 'Skip this many.') } } },
  { name: 'halachah_get_text', title: 'Read a siman or se\'if',
    description: 'Read a siman, or one se\'if / se\'if katan / os, in the Shulchan Aruch, Mishnah Berurah, Aruch HaShulchan, Shulchan Aruch HaRav, Kaf HaChaim, Aruch HaShulchan HeAtid or Be\'er HaGolah: the Hebrew phrase by phrase with English ("hebrew — english · …"), headings, the Ein Mishpat lines, and the footnotes that quote the sources, with their Sefaria refs in [brackets], plus the app link. Examples: {"ref": "Mishnah Berurah 1:4"} (se\'if katan 4), {"ref": "Shulchan Aruch OC 1:1"}, {"ref": "Aruch HaShulchan YD 240:3"}, {"ref": "Kaf HaChaim 1:5"} (os 5), {"work": "harav", "section": "oc", "siman": "1"}.',
    inputSchema: { type: 'object', properties: {
      ref: S('string', 'Work, section and siman, then : and the se\'if (se\'if katan in the Mishnah Berurah, os in the Kaf HaChaim).'),
      work: S('string', 'Instead of ref: the work (name or code sa, mb, ah, harav, kh, heatid, bh).'),
      section: S('string', 'oc, yd, eh, cm, zeraim, kodashim, taharot, shonot. The Mishnah Berurah and Kaf HaChaim default to oc.'),
      siman: S('string', 'The siman (number or Hebrew letters; HaRav sections as listed by library_contents, e.g. "h14").'),
      seif: S('string', 'A se\'if.'), seif_katan: S('string', 'A se\'if katan (Mishnah Berurah).'), os: S('string', 'An os (Kaf HaChaim).'),
      format: S('string', 'interlinear (default), hebrew or english.', { enum: ['interlinear', 'hebrew', 'english'] }),
      include_notes: S('boolean', 'Include the footnotes (default true).'),
      max_chars: S('integer', 'Most characters to return (default 30000).') } } },
  { name: 'halachah_connections', title: 'The same halachah across the works',
    description: 'For a se\'if (or a whole siman): the matching paragraphs in the Shulchan Aruch, Mishnah Berurah, Aruch HaShulchan, Shulchan Aruch HaRav and Kaf HaChaim, with app links; the Ein Mishpat sources (Bavli, Rambam, Tur); the sources the edition\'s notes cite; and the Be\'er HaGolah. Examples: {"ref": "Shulchan Aruch OC 1:1"}, {"ref": "Mishnah Berurah 1:4"}, {"section": "yd", "siman": "240"}.',
    inputSchema: { type: 'object', properties: {
      ref: S('string', 'As in halachah_get_text.'), work: S('string', 'Work.'), section: S('string', 'Section.'), siman: S('string', 'Siman.'),
      seif: S('string', 'Se\'if.'), seif_katan: S('string', 'Se\'if katan.'), os: S('string', 'Os.'), max_chars: S('integer', 'Most characters (default 30000).') } } },
  { name: 'talmud_get_text', title: 'Read the Gemara, Yerushalmi or Rambam',
    description: 'Read an amud of the Bavli, a halachah of the Yerushalmi, a perek of the Rambam (or a Mishnah or Tanach chapter): numbered lines, Hebrew/Aramaic with English, and under each line Akiva Publishing\'s interlinear Rashi, Tosafos and Ran on it and the halachah works in the library that cite it (with app links). Optionally the commentaries on each line (Rashi, Tosafos, Rashba, Ritva, Penei Yehoshua, Maharsha, Steinsaltz…) and the links (halachah, midrash, parallels). Examples: {"ref": "Berachos 2a"}, {"ref": "Shabbos 31a:5", "include": ["halachah", "commentaries"]}, {"ref": "Yerushalmi Berachos 1:1"}, {"ref": "Rambam Hilchos Shabbos 1:1"}.',
    inputSchema: { type: 'object', required: ['ref'], properties: {
      ref: S('string', 'Masechta and amud (":line" for one line); "Yerushalmi X perek:halachah"; "Rambam Hilchos X perek:halachah"; "Mishnah X perek:mishnah"; a Tanach chapter.'),
      include: S('array', 'Extras per line: "halachah" and "rashi_tosafos" (default: Akiva Publishing\'s interlinear Rashi, Tosafos and Ran on the line), "commentaries" (Sefaria\'s), "links".', { items: { type: 'string', enum: ['halachah', 'rashi_tosafos', 'commentaries', 'links'] } }),
      format: S('string', 'both (default), hebrew or english.', { enum: ['both', 'hebrew', 'english'] }),
      max_chars: S('integer', 'Most characters (default 30000).') } } },
  { name: 'find_source_in_halachah', title: 'Where the halachah works cite a source',
    description: 'The Mafteach: every place the Shulchan Aruch, Mishnah Berurah, Aruch HaShulchan, Shulchan Aruch HaRav, Kaf HaChaim and HeAtid in the library cite a daf, Rashi or Tosafos on a daf ("Rashi on Berachos 24a", "Tosafos Shabbos 2a"), a Yerushalmi, a Mishnah, a Rambam, a pasuk, a se\'if of the Shulchan Aruch or the Aruch HaShulchan; "(in a note)" marks a citation in the edition\'s footnotes. Examples: {"ref": "Berachos 2a"}, {"ref": "Rambam Hilchos Shabbos 1:1"}, {"ref": "Mishnah Berachos 1:1"}, {"ref": "Genesis 1:1"}, {"ref": "Shulchan Aruch OC 1:1"}.',
    inputSchema: { type: 'object', required: ['ref'], properties: { ref: S('string', 'The source.'), limit: S('integer', 'Most places per work (default 60).') } } },
  { name: 'tosafos_read', title: 'Read Tosafos, the Ran or Rashi',
    description: 'Akiva Publishing\'s bilingual Tosafos on Shas (36 masechtos), the Ran on Nedarim, Rashi and the Rashbam (Pesachim perek 10), as in the app (start the ref with "Rashi" for Rashi: its Gemara Background, Elucidation and words phrase by phrase): each dibbur hamaschil in Hebrew and English, its Gemara line, its Gemara Intro, Summary and labelled steps (Kasha, Teirutz…) phrase by phrase with footnotes, and the meforshim. Examples: {"ref": "Shabbos 2a"}, {"ref": "Bava Basra 2a:3"} (the third dibbur), {"ref": "Ran Nedarim 2a"}, {"ref": "Kiddushin 2a", "summary_only": true}.',
    inputSchema: { type: 'object', required: ['ref'], properties: {
      ref: S('string', 'Masechta and amud, ":n" for the n-th dibbur; start with "Ran" for the Ran on Nedarim, "Rashi" for Rashi, "Rashbam" for the Rashbam.'),
      summary_only: S('boolean', 'Only each dibbur\'s heading and Summary.'), include_notes: S('boolean', 'Include the footnotes and meforshim (default true).'),
      max_chars: S('integer', 'Most characters (default 30000).') } } },
  { name: 'library_search', title: 'Search the library',
    description: 'Full-text search across the halachah works (Hebrew without nikkud and English), the Bavli, Yerushalmi and Rambam, and the Tosafos edition. All words must appear; put a phrase in "double quotes". Hebrew matches without nikkud, final-letter forms or geresh marks, and ignores ו and י (the editions spell without them: מקצה = מוקצה); pass "loose": false for exact spelling. Results in library order, exact-phrase matches first, with refs and app links. Examples: {"query": "יתגבר כארי"}, {"query": "\\"netilas yadayim\\" morning", "works": ["mb"]}, {"query": "מוקצה", "sections": ["oc"], "kinds": ["halachah"]}, {"query": "פשט בעל הבית", "kinds": ["tosafos"]}.',
    inputSchema: { type: 'object', required: ['query'], properties: {
      query: S('string', 'Words or "a phrase", Hebrew or English.'),
      kinds: S('array', 'What to search: halachah, talmud, tosafos (default all).', { items: { type: 'string', enum: ['halachah', 'talmud', 'tosafos'] } }),
      works: S('array', 'Only these halachah works (sa, mb, ah, harav, kh, heatid or names).', { items: { type: 'string' } }),
      sections: S('array', 'Only these sections (oc, yd, eh, cm, zeraim, kodashim, taharot, shonot).', { items: { type: 'string' } }),
      masechta: S('string', 'Only this masechta (Bavli, Yerushalmi and its Tosafos) or Rambam hilchos.'),
      field: S('string', 'both (default), hebrew or english.', { enum: ['both', 'hebrew', 'english'] }),
      loose: S('boolean', 'Ignore ו/י spelling differences in Hebrew (default true).'),
      limit: S('integer', 'Results to show (default 20, at most 100).'), offset: S('integer', 'Skip this many results.') } } },
];
for (const t of TOOLS) t.annotations = { readOnlyHint: true, openWorldHint: false, title: t.title };
const HANDLERS = { library_contents: contents, halachah_get_text: halachahGet, halachah_connections: connections, talmud_get_text: talmudGet,
  find_source_in_halachah: findSource, tosafos_read: tosafosRead, library_search: search };

function checkArgs(tool, args) {
  if (args != null && (typeof args !== 'object' || Array.isArray(args))) throw new ToolError('arguments must be an object');
  const a = { ...(args || {}) };
  for (const r of tool.inputSchema.required || []) if (a[r] == null || a[r] === '') throw new ToolError(`"${r}" is required.`);
  for (const [k, v] of Object.entries(a)) {
    const p = tool.inputSchema.properties[k];
    if (!p) throw new ToolError(`Unknown argument "${k}". Arguments: ${Object.keys(tool.inputSchema.properties).join(', ')}.`);
    if (p.type === 'integer') { const n = Number(v); if (!Number.isInteger(n) || n < 0) throw new ToolError(`"${k}" must be a whole number.`); a[k] = n; }
    if (p.type === 'boolean' && typeof v !== 'boolean') a[k] = v === 'true' || v === 1;
    if (p.type === 'string' && typeof v === 'number') a[k] = String(v);
    if (p.type === 'array' && !Array.isArray(v)) a[k] = [v];
  }
  return a;
}

export async function callTool(params) {
  const tool = TOOLS.find(t => t.name === params?.name);
  if (!tool) return { error: { code: -32602, message: `Unknown tool: ${params?.name}. Tools: ${TOOLS.map(t => t.name).join(', ')}.` } };
  try {
    const text = await HANDLERS[tool.name](checkArgs(tool, params.arguments));
    return { result: { content: [{ type: 'text', text }], isError: false } };
  } catch (e) {
    const msg = e instanceof ToolError ? e.message : `the library could not answer (${e.message}). Try again in a moment.`;
    if (!(e instanceof ToolError)) console.error(tool.name, e);
    return { result: { content: [{ type: 'text', text: `Error: ${msg}` }], isError: true } };
  }
}
export { TOOLS };

// ---------------------------------------------------------------- protocol (as in mcp.mjs)

const CORS = {
  'Access-Control-Allow-Origin': '*',
  'Access-Control-Allow-Methods': 'POST, GET, DELETE, OPTIONS',
  'Access-Control-Allow-Headers': 'Content-Type, Accept, Authorization, MCP-Protocol-Version, Mcp-Method, Mcp-Name, Mcp-Session-Id, Last-Event-ID',
  'Access-Control-Expose-Headers': 'MCP-Protocol-Version',
  'Access-Control-Max-Age': '86400',
};
const reply = (status, body) => new Response(body == null ? null : JSON.stringify(body), {
  status, headers: { ...CORS, ...(body == null ? {} : { 'Content-Type': 'application/json' }), 'Cache-Control': 'no-store' },
});
const rpcError = (id, code, message, data) => ({ jsonrpc: '2.0', id: id ?? null, error: { code, message, ...(data !== undefined ? { data } : {}) } });
function headerValue(v) {
  const m = v && v.match(/^=\?base64\?([A-Za-z0-9+/=]*)\?=$/);
  if (!m) return v;
  try { return new TextDecoder().decode(Uint8Array.from(atob(m[1]), c => c.charCodeAt(0))); } catch { return null; }
}
async function modern(req, msg) {
  const { id, method } = msg;
  const params = msg.params || {};
  const meta = params._meta || {};
  const version = meta[`${META}protocolVersion`];
  const serverMeta = { [`${META}serverInfo`]: SERVER_INFO };
  if (!MODERN.includes(version)) return reply(400, rpcError(id, -32022, 'Unsupported protocol version', { supported: SUPPORTED, requested: version }));
  if (meta[`${META}clientCapabilities`] == null) return reply(400, rpcError(id, -32602, `Invalid params: _meta["${META}clientCapabilities"] is required`));
  const hVersion = req.headers.get('mcp-protocol-version');
  const hMethod = req.headers.get('mcp-method');
  if (hVersion !== version) return reply(400, rpcError(id, -32020, hVersion ? `Header mismatch: MCP-Protocol-Version ${hVersion} does not match ${version}` : 'Header mismatch: MCP-Protocol-Version header is missing'));
  if (hMethod !== method) return reply(400, rpcError(id, -32020, hMethod ? `Header mismatch: Mcp-Method ${hMethod} does not match ${method}` : 'Header mismatch: Mcp-Method header is missing'));
  if (['tools/call', 'resources/read', 'prompts/get'].includes(method)) {
    const want = method === 'resources/read' ? params.uri : params.name;
    const raw = req.headers.get('mcp-name');
    if (headerValue(raw) !== want) return reply(400, rpcError(id, -32020, raw ? `Header mismatch: Mcp-Name ${raw} does not match ${want}` : 'Header mismatch: Mcp-Name header is missing'));
  }
  const done = result => reply(200, { jsonrpc: '2.0', id, result: { resultType: 'complete', ...result, _meta: serverMeta } });
  switch (method) {
    case 'server/discover': return done({ supportedVersions: SUPPORTED, capabilities: { tools: {} }, instructions: INSTRUCTIONS, ttlMs: 3600000, cacheScope: 'public' });
    case 'tools/list': return done({ tools: TOOLS, ttlMs: 3600000, cacheScope: 'public' });
    case 'tools/call': { const r = await callTool(params); return r.error ? reply(200, { jsonrpc: '2.0', id, error: r.error }) : done(r.result); }
    case 'ping': return done({});
    default: return reply(404, rpcError(id, -32601, `Method not found: ${method}`));
  }
}
async function legacy(msg) {
  const { id, method } = msg;
  const params = msg.params || {};
  if (id === undefined || id === null) return null;
  const ok = result => ({ jsonrpc: '2.0', id, result });
  switch (method) {
    case 'initialize': { const asked = params.protocolVersion; return ok({ protocolVersion: LEGACY.includes(asked) ? asked : LEGACY[0], capabilities: { tools: { listChanged: false } }, serverInfo: SERVER_INFO, instructions: INSTRUCTIONS }); }
    case 'ping': return ok({});
    case 'tools/list': return ok({ tools: TOOLS });
    case 'tools/call': { const r = await callTool(params); return r.error ? { jsonrpc: '2.0', id, error: r.error } : ok(r.result); }
    case 'resources/list': return ok({ resources: [] });
    case 'resources/templates/list': return ok({ resourceTemplates: [] });
    case 'prompts/list': return ok({ prompts: [] });
    default: return rpcError(id, -32601, `Method not found: ${method}`);
  }
}
const isModern = msg => !!msg?.params?._meta?.[`${META}protocolVersion`] && msg.method !== 'initialize';

export default async function shasMcp(req, env = {}) {
  ORIGIN = String(env.SHAS_SITE_ORIGIN || DEFAULT_ORIGIN).replace(/\/+$/, '');
  if (req.method === 'OPTIONS') return new Response(null, { status: 204, headers: CORS });
  if (req.method !== 'POST') {
    return new Response('Shas & Halachah Library MCP server. Add this URL to Claude as a custom connector (no sign-in needed).\n',
      { status: 405, headers: { ...CORS, Allow: 'POST, OPTIONS', 'Content-Type': 'text/plain; charset=utf-8' } });
  }
  let msg;
  try { msg = await req.json(); } catch { return reply(400, rpcError(null, -32700, 'Parse error: the body must be JSON-RPC')); }
  const headerVersion = req.headers.get('mcp-protocol-version');
  if (headerVersion && !SUPPORTED.includes(headerVersion) && !(Array.isArray(msg) || isModern(msg))) {
    return reply(400, rpcError(Array.isArray(msg) ? null : msg?.id, -32022, 'Unsupported protocol version', { supported: SUPPORTED, requested: headerVersion }));
  }
  if (Array.isArray(msg)) {
    if (!msg.length) return reply(400, rpcError(null, -32600, 'Invalid request: empty batch'));
    const out = [];
    for (const m of msg) {
      if (!m || typeof m !== 'object' || typeof m.method !== 'string') { out.push(rpcError(m?.id, -32600, 'Invalid request')); continue; }
      const r = await legacy(m); if (r) out.push(r);
    }
    return out.length ? reply(200, out) : reply(202, null);
  }
  if (!msg || typeof msg !== 'object' || msg.jsonrpc !== '2.0' || typeof msg.method !== 'string') return reply(400, rpcError(msg?.id, -32600, 'Invalid request: expected a JSON-RPC 2.0 request or notification'));
  if (msg.id === undefined || msg.id === null) return reply(202, null);
  if (isModern(msg)) return modern(req, msg);
  if (MODERN.includes(headerVersion)) return reply(400, rpcError(msg.id, -32602, `Invalid params: _meta["${META}protocolVersion"] is required for protocol ${headerVersion}`));
  return reply(200, await legacy(msg));
}
