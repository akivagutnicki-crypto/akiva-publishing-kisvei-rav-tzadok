// Create Sefaria-style connections (citations found by Sefaria's Linker, each verified on its paragraph) for sefarim
// Sefaria itself has no links for. Usage: node scripts/accuracy/create-connections.mjs <site-library-dir> <out-dir> [slug ...]
import fs from 'node:fs';
import path from 'node:path';
const [LIB, OUT, ...ONLY] = process.argv.slice(2);
const API = 'https://www.sefaria.org';
fs.mkdirSync(path.join(OUT, 'connections'), { recursive: true });
const CACHE = path.join(OUT, '.cache'); fs.mkdirSync(CACHE, { recursive: true });
const sleep = ms => new Promise(r => setTimeout(r, ms));
async function get(url, tries = 9) {
  const f = path.join(CACHE, Buffer.from(url).toString('base64url').slice(0, 200) + '.json');
  if (fs.existsSync(f)) return JSON.parse(fs.readFileSync(f, 'utf8'));
  for (let i = 0; i < tries; i++) {
    try {
      const r = await fetch(url, { headers: { 'User-Agent': 'AkivaPublishing-connection-builder' } });
      if (r.status === 404 || r.status === 400) { fs.writeFileSync(f, 'null'); return null; }
      if (r.status === 429) { await sleep(1000 * (+r.headers.get('retry-after') || 20)); throw new Error('HTTP 429'); }
      if (!r.ok) throw new Error('HTTP ' + r.status);
      const j = await r.json(); fs.writeFileSync(f, JSON.stringify(j)); return j;
    } catch (e) { await sleep(Math.min(30000, 1500 * 2 ** i)); }
  }
  FAILED.push(url); return undefined;
}
const FAILED = [];
const strip = s => String(s || '').replace(/<[^>]*>/g, ' ').replace(/&[a-z]+;|&#\d+;/g, ' ');
const norm0 = s => strip(s).replace(/[־–—-]/g, ' ').replace(/[֑-ׇ]/g, '').replace(/[^א-ת ]+/g, ' ').replace(/[ךםןףץ]/g, c => 'כמנפצ'['ךםןףץ'.indexOf(c)]).split(/\s+/).filter(Boolean);
const DIV = { 'ה': 'השמ', 'יי': 'השמ', 'יהוה': 'השמ', 'ידוד': 'השמ', 'אלקימ': 'אלהימ', 'אלקי': 'אלהי', 'אלוקימ': 'אלהימ' };
const norm = s => norm0(s).map(w => DIV[w] || w);
const sk = w => w.replace(/[וי]/g, '') || w;
const PRE = ['ו', 'ה', 'ב', 'ל', 'מ', 'ש', 'כ', 'וה', 'וב', 'ול', 'ומ', 'וש', 'שה', 'בה', 'לה', 'מה', 'כש', 'שב', 'של', 'וכ'];
const base = w => { const out = [sk(w)]; for (const p of PRE) if (w.startsWith(p) && w.length - p.length >= 2) out.push(sk(w.slice(p.length))); return out; };
const STOP = new Set(['של', 'את', 'על', 'עמ', 'כ', 'אמ', 'לא', 'הא', 'זה', 'ז', 'הם', 'אשר', 'כל', 'גמ', 'רק', 'א', 'ב', 'ל', 'מה', 'מנ', 'אל', 'כמ', 'שה', 'נ', 'ה', 'ש', 'ד', 'ר', 'כ']);
// longest run of consecutive source words found in order in the paragraph (prefix- and ו/י-tolerant)
function bestRun(srcWords, para) {
  // in-order run of source words in the paragraph; a word added or left out here and there (up to 3) is allowed,
  // as when Rav Tzadok paraphrases a pasuk ("כל אשר הם עושים, הוא (יוסף) היה עושה")
  const P = para.map(base), S = srcWords.map(base);
  const eq = (i, j) => P[j].some(x => S[i].includes(x));
  let best = { len: 0, at: -1, content: 0 };
  for (let i = 0; i < S.length; i++) for (let j = 0; j < P.length; j++) {
    if (!eq(i, j)) continue;
    let ci = i, cj = j, content = STOP.has(sk(srcWords[i])) ? 0 : 1, skips = 0;
    for (;;) {
      const next = [[1, 1], [1, 2], [2, 1], [2, 2]].find(([di, dj]) => ci + di < S.length && cj + dj < P.length && (di + dj - 2) + skips <= 3 && eq(ci + di, cj + dj));
      if (!next) break;
      skips += next[0] + next[1] - 2; ci += next[0]; cj += next[1];
      if (!STOP.has(sk(srcWords[ci]))) content++;
    }
    if (content > best.content || (content === best.content && ci - i + 1 > best.len)) best = { len: ci - i + 1, at: i, content };
  }
  return best;
}
const GEM = { 'א': 1, 'ב': 2, 'ג': 3, 'ד': 4, 'ה': 5, 'ו': 6, 'ז': 7, 'ח': 8, 'ט': 9, 'י': 10, 'כ': 20, 'ל': 30, 'מ': 40, 'נ': 50, 'ס': 60, 'ע': 70, 'פ': 80, 'צ': 90, 'ק': 100, 'ר': 200, 'ש': 300, 'ת': 400 };
const gem = w => [...w].reduce((a, c) => a + (GEM[c] || 0), 0);
const GENERIC = new Set(['ספר', 'על', 'פרק', 'סימנ', 'סימן', 'סעיפ', 'דף', 'עמוד', 'פרשת', 'הלכות', 'משנה', 'תלמוד', 'ירושלמי', 'בבלי', 'רבה', 'מדרש', 'שולחנ', 'שלחנ', 'ערוכ']);
// "שולחן ערוך, אורח חיים א׳:א׳" -> title keys [ארח, חימ] and number 1; "ברכות ס״ב א" -> [ברכות], 62
function citeKey(heRef) {
  if (!heRef) return null;
  const parts = String(heRef).replace(/[\u0591-\u05C7]/g, '').split(/[\s,:]+/).filter(Boolean);
  const nums = parts.filter(w => /[׳״"']/.test(w) || (w.length <= 3 && !/[א-ת]{4}/.test(w) && gem(w.replace(/[^א-ת]/g, '')) > 0 && parts.indexOf(w) > 0));
  const firstNum = parts.findIndex(w => /[׳״"']/.test(w));
  const title = (firstNum > 0 ? parts.slice(0, firstNum) : parts).map(w => norm(w)[0]).filter(Boolean).map(sk).filter(w => w.length >= 2 && !GENERIC.has(w));
  const n = firstNum >= 0 ? gem(parts[firstNum].replace(/[^א-ת]/g, '')) : 0;
  return title.length && n ? { title: title.slice(-2), n } : null;
}
// the title (ו/י optional) then, within a few words, its number written as a citation: נ׳ · נ: · נ. · (דף|סימן|פרק) נ
function citedByName(key, raw) {
  if (!key || !raw) return false;
  for (const t of key.title) {
    const tre = [...t].map(c => ({ 'כ': '[כך]', 'מ': '[מם]', 'נ': '[נן]', 'פ': '[פף]', 'צ': '[צץ]' }[c] || c)).join('[וי]*');
    const re = new RegExp(`(?:^|[^א-ת])[א-ת]{0,2}${tre}(?:[^א-ת]+[א-ת]{1,6}){0,2}?[^א-ת]+(?:(?:דף|סימן|סי|פרק|פ)[^א-ת]+)?([א-ת]{1,4})(?=["'׳״]|,\\s*[א-ת]{1,4}["'׳״]?\\s*\\)|[.:][^א-ת]|[.:]?\\s*\\)|\\s+ע["״'׳]?[אב](?:[^א-ת]|$))`, 'g');
    for (const m of raw.matchAll(re)) if (gem(m[1].replace(/[ךםןףץ]/g, c => 'כמנפצ'['ךםןףץ'.indexOf(c)])) === key.n) return true;
    if (key.n === 1 && new RegExp(`(?:^|[^א-ת])[דב]?ריש[^א-ת]+[א-ת]{0,2}${tre}`).test(raw)) return true;   // "דריש ארח חיים": its beginning
  }
  return false;
}
const chapterOf = ref => ref.replace(/-.*$/, '').replace(/:\d+$/, '');
const segIndex = ref => { const m = ref.replace(/-.*$/, '').match(/:(\d+)$/); return m ? +m[1] : null; };
const rangeEnd = ref => { const m = ref.match(/-(?:.*:)?(\d+)$/); return m ? +m[1] : null; };
const flat = x => Array.isArray(x) ? x.map(y => Array.isArray(y) ? y.flat(Infinity).join(' ') : y) : [x];
const CH = new Map();
const verses = r => { const m = r.match(/(\d+):(\d+)-(\d+):(\d+)$/); return m ? (+m[3] - +m[1]) * 30 + (+m[4] - +m[2]) : 0; };
// the exact source passage (ranges included), never a slice of a chapter by position
async function sourceSegment(ref) {
  if (verses(ref) > 40) return { general: true };      // a whole parsha or a long stretch: a general link, not a quote
  if (!CH.has(ref)) CH.set(ref, get(`${API}/api/texts/${encodeURIComponent(ref)}?context=0&commentary=0&pad=0`));
  const d = await CH.get(ref);
  if (d === undefined) { CH.delete(ref); return undefined; }
  if (!d || d.error) return null;
  const he = flat(d.he || []), en = flat(d.text || []);
  const H = he.join(' '), Ee = strip(en.join(' ')).trim();
  return { he: H, en: Ee, heRef: d.heRef || '', hasEn: !!Ee };
}
// ---- Build Sefaria-style connections for sefarim Sefaria has no links for ----
// Citations: Sefaria's Linker (POST /api/find-refs, async) over each section's Hebrew, paragraph by paragraph.
// A citation is kept only if the cited source is quoted on that paragraph (an in-order run of >=3 content words),
// or, with no quote, if the Linker resolved it to exactly one precise ref (a verse, a daf amud, a siman/seif).
// Citations the edition's own notes already give (data-ref) are skipped; ranges over 40 verses are skipped.
// Writes <out>/created/<slug>.json {sectionRef: {n: [[ref, words, 'quoted'|'cited', category, heRef]]}}
// and <out>/created-needs-translation.json.
const catalog = JSON.parse(fs.readFileSync(path.join(LIB, 'data/catalog.json'), 'utf8'));
const LIBTITLES = catalog.map(b => b.title);
const isLib = r => LIBTITLES.some(t => r === t || r.startsWith(t + ' ') || r.startsWith(t + ','));
fs.mkdirSync(path.join(OUT, 'created'), { recursive: true });
function leaves(n, out = []) { if (Array.isArray(n)) n.forEach(x => leaves(x, out)); else if (n && typeof n === 'object') { if (n.ref && n.id != null && !Array.isArray(n.shape)) out.push(n); else if (n.ref && n.id != null) n.shape.forEach((_, c) => out.push({ ref: n.ref + ' ' + (c + 1), id: n.id + '-' + (c + 1), chapter: true })); for (const v of Object.values(n)) if (v && typeof v === 'object') leaves(v, out); } return out; }
async function findRefs(body) {
  const key = 'fr-' + Buffer.from(String(body.length) + body.slice(0, 120) + body.slice(-120)).toString('base64url').slice(0, 150);
  const f = path.join(CACHE, key + '.json');
  if (fs.existsSync(f)) return JSON.parse(fs.readFileSync(f, 'utf8'));
  for (let i = 0; i < 8; i++) {
    try {
      const r = await fetch(API + '/api/find-refs?with_text=0', { method: 'POST', headers: { 'Content-Type': 'application/json', 'User-Agent': 'AkivaPublishing-connection-builder' }, body: JSON.stringify({ text: { title: '', body } }) });
      if (r.status === 429) { await sleep(1000 * (+r.headers.get('retry-after') || 20)); continue; }
      if (!r.ok) throw new Error('HTTP ' + r.status);
      let j = await r.json();
      for (let k = 0; j.task_id && k < 90; k++) {
        await sleep(2000);
        const s = await (await fetch(API + '/api/async/' + j.task_id)).json();
        if (s.ready) { j = s.result; break; }
      }
      if (!j || !j.body) throw new Error('no result');
      fs.writeFileSync(f, JSON.stringify(j)); return j;
    } catch (e) { await sleep(Math.min(30000, 2000 * 2 ** i)); }
  }
  FAILED.push('find-refs ' + key); return undefined;
}
const FORMULA = new Set(['אמר', 'אמרו', 'ואמר', 'רב', 'רבי', 'תניא', 'דתניא', 'תנו', 'רבנ', 'אמרינ', 'דאמר', 'כדאמר', 'שנאמר', 'דכתיב', 'וכתיב', 'כתיב', 'הכי', 'נמי', 'היינו', 'דהא', 'אלא', 'מאי', 'טעמא', 'קמ', 'קא', 'הוה', 'הוי', 'הלא', 'דלא', 'בהו', 'ליה', 'להו', 'ביה', 'אית', 'לית', 'איכא', 'אי', 'מי', 'הוא', 'היא', 'כי', 'אבל', 'ודאי', 'לה', 'לו', 'בו', 'בה', 'אינ', 'יש', 'שמ', 'כמו', 'דבר', 'כנ', 'ואמרי', 'דפ', 'דף', 'פרק', 'פ', 'עמוד', 'קמא', 'בתרא', 'סימנ', 'סי', 'סעיפ', 'הלכה', 'הלכות', 'עיינ', 'ועיינ', 'שמ']);
// the real words of a matched run: no formula or function words, each counted once
const real = (sw, run) => [...new Set(sw.slice(run.at, run.at + run.len).filter(w => w.length > 2 && !base(w).some(b => FORMULA.has(b) || STOP.has(b))).map(sk))];
const strong = (sw, run) => { const words = real(sw, run); return words.length >= 3 || (words.length >= 2 && sw.length <= 4 && run.len === sw.length); };
const precise = r => !r.includes('-') && (/:\d+$/.test(r) || /\d+[ab]$/.test(r));
// the single segment (verse, line of Gemara, piece of midrash) of a cited ref that the paragraph actually quotes
const TX = new Map();
async function segments(ref) {
  if (!TX.has(ref)) TX.set(ref, get(`${API}/api/texts/${encodeURIComponent(ref)}?context=0&commentary=0&pad=0`));
  const d = await TX.get(ref); if (!d || d.error) return [];
  const last = a => (a && a.length ? a[a.length - 1] : 1);
  const depth2 = Array.isArray(d.sections) && d.sections.length >= (d.textDepth || 2);
  const out = [];
  // a segment may itself hold segments (a commentary: daf, dibbur, line)
  const push = (base, list, start) => (Array.isArray(list) ? list : [list]).forEach((h, j) => {
    if (typeof h === 'string') { if (h.trim()) out.push({ ref: `${base}:${start + j}`, he: h }); }
    else if (Array.isArray(h)) push(`${base}:${start + j}`, h, 1);
  });
  if (typeof d.he === 'string') return d.he.trim() ? [{ ref: d.ref, he: d.he, en: flat(d.text || []).join(' ') }] : [];
  if (d.isSpanning && Array.isArray(d.spanningRefs)) {
    d.spanningRefs.forEach((sr, i) => push(sr.replace(/:\d+(-\d+)?$/, ''), d.he[i], i === 0 && depth2 ? last(d.sections) : 1));
  } else push(d.sectionRef || ref.replace(/:\d+(-\d+)?$/, ''), d.he, depth2 ? last(d.sections) : 1);
  return out.slice(0, 400);
}
const report = { books: {} }, needs = new Map();
for (const book of catalog) {
  if (ONLY.length && !ONLY.includes(book.slug)) continue;
  const dir = path.join(LIB, 'data', book.slug);
  if (!fs.existsSync(path.join(dir, 'toc.json'))) continue;
  const toc = JSON.parse(fs.readFileSync(path.join(dir, 'toc.json'), 'utf8'));
  const all = leaves(toc.toc), plain = new Set(all.filter(n => !n.chapter).map(n => n.ref));
  // a chapter file only where no section of that name exists already (Pri Tzaddik keeps its Lublin Hebrew in chapter files too)
  const secs = [...new Map(all.filter(n => !n.chapter || !plain.has(n.ref)).map(n => [n.ref, n])).values()];
  // sections Sefaria already links (the audit found and checked them) are left to Sefaria
  const audf = path.join(OUT, 'aud', 'connections', book.slug + '.json');
  const aud = fs.existsSync(audf) ? JSON.parse(fs.readFileSync(audf, 'utf8')) : {};
  const sefariaHas = r => aud[r] && Object.keys(aud[r]).length > 0;
  const out = {}, st = { sections: 0, found: 0, quoted: 0, cited: 0, inNotes: 0, rejected: 0, internal: 0, failed: 0 };
  let next = 0;
  const worker = async () => { while (next < secs.length) await doSection(secs[next++]); };
  async function doSection(n) {
    if (sefariaHas(n.ref)) { st.onSefaria = (st.onSefaria || 0) + 1; return; }
    const f = path.join(dir, n.id + '.json'); if (!fs.existsSync(f)) return;
    let data; try { data = JSON.parse(fs.readFileSync(f, 'utf8')); } catch { return; }
    if (!Array.isArray(data)) return;
    const paras = data.filter(p => !(p && typeof p === 'object' && p.h != null && !p.p && !p.he)).map((p, k) => {
      const phrases = typeof p === 'string' ? [[p, '']] : Array.isArray(p.p) ? p.p : [[p.he || '', p.en || '']];
      const raw = phrases.map(x => Array.isArray(x) ? x.join(' ') : String(x)).join(' ');
      const he = strip(phrases.map(x => Array.isArray(x) ? x[0] : x).join(' ')).replace(/[֑-ׇ]/g, '').replace(/\s+/g, ' ').trim();
      return { n: p.n ?? k + 1, he, words: norm(he), cites: [...raw.matchAll(/data-ref="([^"]+)"/g)].map(m => m[1]) };
    });
    // one Linker call per section; paragraphs separated by a newline, located by character offset
    let body = '', at = [];
    for (const p of paras) { at.push(body.length); body += p.he + '\n'; }
    if (!body.trim()) return;
    const res = await findRefs(body.slice(0, 60000));
    if (res === undefined) { st.failed++; return; }
    st.sections++;
    const sec = {};
    for (const r of res.body.results || []) {
      if (r.linkFailed || !r.refs || !r.refs.length) continue;
      let pi = 0; while (pi + 1 < at.length && at[pi + 1] <= r.startChar) pi++;
      const p = paras[pi]; st.found++;
      const cands = r.refs.filter(x => !isLib(x));
      if (!cands.length) { st.internal++; continue; }
      if (cands.some(x => p.cites.some(c => c === x || chapterOf(c) === chapterOf(x) && (segIndex(c) == null || segIndex(x) == null || segIndex(c) === segIndex(x))))) { st.inNotes++; continue; }
      // the words around the citation itself (40 either side): a quote belongs next to its reference
      const ci = norm(p.he.slice(0, Math.max(0, r.startChar - at[pi]))).length;
      const near = p.words.slice(Math.max(0, ci - 40), ci + 40);
      let best = null;
      for (const cref of cands) {
        if (verses(cref) > 40) continue;
        for (const seg of await segments(cref)) {
          const sw = norm(seg.he); if (!sw.length) continue;
          let run = bestRun(sw, near);
          if (!strong(sw, run)) { const all = bestRun(sw, p.words); if (real(sw, all).length >= 5) run = all; }
          if (strong(sw, run) && (!best || run.content > best.run.content)) best = { ref: seg.ref, run, seg, cref };
        }
      }
      if (best) { const src = await sourceSegment(best.ref); if (!src || src.general || !src.he) best = null; else best.src = src; }
      let row = null;
      if (best) row = [best.ref, norm0(best.src.he).slice(best.run.at, best.run.at + best.run.len).join(' '), 'quoted'];
      else if (cands.length === 1 && precise(cands[0]) && ['Tanakh', 'Talmud', 'Mishnah', 'Halakhah'].includes(((res.body.refData || {})[cands[0]] || {}).primaryCategory)) { const src = await sourceSegment(cands[0]); if (src && !src.general && src.he) { best = { ref: cands[0], src }; row = [cands[0], '', 'cited']; } }
      if (!row) { st.rejected++; continue; }
      const rd = res.body.refData || {}; const cat = (rd[best.cref || row[0]] || rd[row[0]] || {}).primaryCategory || '';
      const list = (sec[p.n] ||= []);
      if (list.some(x => x[0] === row[0])) continue;
      list.push([...row, cat, best.src.heRef || '']);
      st[row[2]]++;
      if (!best.src.hasEn) needs.set(row[0], { ref: row[0], he: strip(best.src.he).trim(), heRef: best.src.heRef, book: book.slug });
    }
    if (Object.keys(sec).length) out[n.ref] = sec;
  }
  await Promise.all(Array.from({ length: +(process.env.AUDIT_POOL || 3) }, worker));
  fs.writeFileSync(path.join(OUT, 'created', book.slug + '.json'), JSON.stringify(out));
  report.books[book.slug] = st; console.log(book.slug, JSON.stringify(st));
  fs.writeFileSync(path.join(OUT, 'created-report.json'), JSON.stringify(report, null, 1));
}
fs.writeFileSync(path.join(OUT, 'created-needs-translation.json'), JSON.stringify([...needs.values()]));
console.log('needs translation', needs.size, 'failed', FAILED.length);
