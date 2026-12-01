// Check every Sefaria connection the reader shows against the words on the page.
// Usage: node scripts/accuracy/connections-audit.mjs <site-library-dir> <out-dir> [slug ...]
// For each section of each interlinear sefer: Sefaria's links for the section; each linked source's Hebrew and English
// (Sefaria texts API, one request per chapter or daf); the paragraph(s) of our edition that actually quote it (a run of
// shared words) or cite it (the edition's own <a data-ref>); the source's own words that were matched, for highlighting.
// A connection quoted or cited nowhere in the section is dropped. Writes <out>/connections/<slug>.json, <out>/report.json
// and <out>/needs-translation.json (connected sources whose quoted segment has no English).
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
      const r = await fetch(url, { headers: { 'User-Agent': 'AkivaPublishing-accuracy-audit' } });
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
const catalog = JSON.parse(fs.readFileSync(path.join(LIB, 'data/catalog.json'), 'utf8'));
const LIBTITLES = catalog.map(b => b.title);
const isLib = r => LIBTITLES.some(t => r === t || r.startsWith(t + ' ') || r.startsWith(t + ','));
const report = { books: {}, dropped_samples: [] }, needs = new Map();
function leaves(n, out = []) { if (Array.isArray(n)) n.forEach(x => leaves(x, out)); else if (n && typeof n === 'object') { if (n.ref && n.id != null && !Array.isArray(n.shape)) out.push(n); else if (n.ref && n.id != null) n.shape.forEach((_, c) => out.push({ ref: n.ref + ' ' + (c + 1), id: n.id + '-' + (c + 1), chapter: true })); /* a node split into chapters: one file per chapter */ for (const v of Object.values(n)) if (v && typeof v === 'object') leaves(v, out); } return out; }
for (const book of catalog) {
  if (ONLY.length && !ONLY.includes(book.slug)) continue;
  const dir = path.join(LIB, 'data', book.slug);
  if (!fs.existsSync(path.join(dir, 'toc.json'))) continue;
  const toc = JSON.parse(fs.readFileSync(path.join(dir, 'toc.json'), 'utf8'));
  const out = {}; const st = { sections: 0, links: 0, quoted: 0, cited: 0, dropped: 0, internal: 0 };
  const all = leaves(toc.toc), plain = new Set(all.filter(n => !n.chapter).map(n => n.ref));
  // a chapter file only where no section of that name exists already (Pri Tzaddik keeps its Lublin Hebrew in chapter files too)
  const secs = [...new Map(all.filter(n => !n.chapter || !plain.has(n.ref)).map(n => [n.ref, n])).values()];
  const POOL = +(process.env.AUDIT_POOL || 4);
  let next = 0;
  const worker = async () => { while (next < secs.length) { const n = secs[next++]; await doSection(n); } };
  async function doSection(n) {
    const f = path.join(dir, n.id + '.json'); if (!fs.existsSync(f)) return;
    let data; try { data = JSON.parse(fs.readFileSync(f, 'utf8')); } catch { return; }
    if (!Array.isArray(data)) return;
    const links = await get(`${API}/api/links/${encodeURIComponent(n.ref)}?with_text=0`);
    if (links === undefined) { st.sectionsUnfetched = (st.sectionsUnfetched || 0) + 1; return; }   // left unfiltered in the reader
    if (!Array.isArray(links) || !links.length) { out[n.ref] = {}; return; }
    st.sections++;
    const paras = data.filter(p => !(p && typeof p === 'object' && p.h != null && !p.p && !p.he)).map((p, k) => {   // editorial headings are not paragraphs
      const phrases = typeof p === 'string' ? [[p, '']] : Array.isArray(p.p) ? p.p : [[p.he || '', p.en || '']];
      const raw = phrases.map(x => Array.isArray(x) ? x.join(' ') : String(x)).join(' ');
      const heRaw = strip(phrases.map(x => Array.isArray(x) ? x[0] : x).join(' ')).replace(/[\u0591-\u05C7]/g, '');
      return { n: p.n ?? k + 1, raw: heRaw, words: norm(phrases.map(x => Array.isArray(x) ? x[0] : x).join(' ')), cites: [...raw.matchAll(/data-ref="([^"]+)"/g)].map(m => m[1]), enCites: raw };
    });
    const sec = {};
    for (const l of links) {
      const ref = l.ref || l.sourceRef; if (!ref) continue;
      st.links++;
      if (isLib(ref)) { st.internal++; continue; }
      const src = await sourceSegment(ref);
      if (src === undefined) { st.unfetched = (st.unfetched || 0) + 1; (sec['?'] ||= []).push(ref); continue; }   // not judged: the reader keeps it as it was
      const sw = src ? norm(src.he) : [];
      let placed = false;
      if (src && src.general) { st.general = (st.general || 0) + 1; continue; }
      const scored = paras.map(p => {
        const cited = p.cites.some(c => c === ref || chapterOf(c) === chapterOf(ref) && (segIndex(c) == null || segIndex(c) === segIndex(ref))) || citedByName(src && citeKey(src.heRef), p.raw);
        const run = sw.length ? bestRun(sw, p.words) : { len: 0, content: 0 };
        return { p, cited, run, quoted: run.content >= 3 || (run.content >= 2 && sw.length <= 8) };
      });
      const top = Math.max(0, ...scored.filter(x => x.quoted).map(x => x.run.content));
      for (const x of scored) {
        const best = x.quoted && x.run.content === top;
        if (!x.cited && !best) continue;
        placed = true;
        (sec[x.p.n] ||= []).push([ref, best ? norm0(src.he).slice(x.run.at, x.run.at + x.run.len).join(' ') : '', best ? 'quoted' : 'cited', l.category || '']);
        if (best) st.quoted++; else st.cited++;
      }
      if (!placed) { st.dropped++; if ((report.per_book_samples ||= {}, (report.per_book_samples[book.slug] ||= [])).length < 60) report.per_book_samples[book.slug].push([n.ref, ref, l.category || '', l.type || '']); }
      else if (src && !src.hasEn && sw.length) needs.set(ref, { ref, he: strip(src.he).trim(), heRef: src.heRef, book: book.slug });
    }
    out[n.ref] = sec;
  }
  await Promise.all(Array.from({ length: POOL }, worker));
  fs.writeFileSync(path.join(OUT, 'connections', book.slug + '.json'), JSON.stringify(out));
  report.books[book.slug] = st;
  console.log(book.slug, JSON.stringify(st));
  fs.writeFileSync(path.join(OUT, 'report.json'), JSON.stringify(report, null, 1));
}
fs.writeFileSync(path.join(OUT, 'needs-translation.json'), JSON.stringify([...needs.values()], null, 0));
console.log('needs translation', needs.size);
