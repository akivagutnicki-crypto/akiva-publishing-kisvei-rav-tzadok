// Search by meaning over every reader paragraph. The paragraphs were embedded with the open model BAAI/bge-m3 in GitHub
// Actions (scripts/embeddings/), reduced to 384 dimensions and stored as int8 in library/meaning/; the question is embedded
// here with the same model on Cloudflare Workers AI, so nothing leaves Cloudflare.
const version = m => m.version || `${m.count}-${m.dims}-${m.variance_kept}`;
export const MEANING_MODEL = '@cf/baai/bge-m3';
let IX = null;
let IX_AT = 0, IX_V = '';
async function get(origin, path, kind, ttl = 86400) {
  const r = await fetch(origin + '/library/meaning/' + path, { cf: { cacheTtl: ttl, cacheEverything: true } });
  if (!r.ok) throw new Error('meaning index: ' + path + ' ' + r.status);
  return kind === 'json' ? r.json() : r.arrayBuffer();
}
// index.json is re-read every 10 minutes; the big files are cached for a day under the index's version, so a new index
// never mixes with the old one's files.
export async function loadMeaning(origin) {
  if (IX && Date.now() - IX_AT > 600000) {
    IX_AT = Date.now();
    try { const m = await get(origin, 'index.json?t=' + Math.floor(Date.now() / 600000), 'json', 600); if (version(m) !== IX_V) IX = null; } catch {}
  }
  IX = IX || (async () => {
    const meta = await get(origin, 'index.json?t=' + Math.floor(Date.now() / 600000), 'json', 600);
    const v = '?v=' + encodeURIComponent(version(meta));
    const [parts, pca, mean, refs] = await Promise.all([
      Promise.all(meta.files.map(f => get(origin, f + v))), get(origin, meta.pca + v), get(origin, meta.mean + v), get(origin, meta.refs + v, 'json')]);
    IX_V = version(meta); IX_AT = Date.now();
    const vec = new Int8Array(parts.reduce((a, p) => a + p.byteLength, 0)); let o = 0;
    for (const p of parts) { vec.set(new Int8Array(p), o); o += p.byteLength; }
    return { meta, vec, pca: new Float32Array(pca), mean: new Float32Array(mean), refs };
  })().catch(e => { IX = null; throw e; });
  return IX;
}
export async function embed(ai, text) {
  const r = await ai.run(MEANING_MODEL, { text: [String(text).slice(0, 2000)] });
  const v = r?.data?.[0] || r?.response?.[0];
  if (!v || v.length < 100) throw new Error('no embedding');
  return v;
}
// -> [{ref, score}] best first. books: optional list of title prefixes to keep.
const FRONT = /(?:Approbations?|Haskamo|Notice|Title Page|Public Appeal|Colophon|Chronology|Sources|Bibliography|Introduction of the Publisher|Publisher's|Table of Contents)(?:[ ,:]|$)/i;
const HALACHA = /^(?:Sidrei Taharot|Otzar HaMelekh|Tiferet Tzvi)/;
export async function meaningSearch({ ai, origin, q, k = 20, books = null, exclude = null }) {
  if (!ai) throw new Error('Workers AI is not available here');
  const [ix, raw] = await Promise.all([loadMeaning(origin), embed(ai, q)]);
  const F = ix.meta.full, D = ix.meta.dims;
  let n = 0; for (let i = 0; i < F; i++) n += raw[i] * raw[i]; n = Math.sqrt(n) || 1;
  const y = new Float32Array(D);
  for (let i = 0; i < F; i++) { const x = raw[i] / n - ix.mean[i]; if (x) for (let j = 0, b = i * D; j < D; j++) y[j] += x * ix.pca[b + j]; }
  let yn = 0; for (let j = 0; j < D; j++) yn += y[j] * y[j]; yn = Math.sqrt(yn) * 127 || 1;
  const keep = books && books.length ? r => books.some(b => r === b || r.startsWith(b + ' ') || r.startsWith(b + ',') || r.startsWith(b + ':')) : null;
  // Front matter (approbations, notices, title pages, chronologies, source lists) never answers a question.
  const skip = r => FRONT.test(r);
  // Halachic works answer halachic questions; for a general question they get a small handicap unless asked for by name.
  const handicap = keep ? (() => 0) : (r => HALACHA.test(r) ? 0.03 : 0);
  const top = [];   // small sorted list, best first
  const N = ix.refs.length, vec = ix.vec;
  for (let r = 0, b = 0; r < N; r++, b += D) {
    let s = 0; for (let j = 0; j < D; j++) s += vec[b + j] * y[j];
    s /= yn;
    if (top.length < k * 3 || s > top[top.length - 1].score) {
      const ref = ix.refs[r];
      if ((keep && !keep(ref)) || (exclude && exclude(ref)) || skip(ref)) continue;
      s -= handicap(ref);
      if (top.length >= k * 3 && s <= top[top.length - 1].score) continue;
      top.push({ ref, score: s }); top.sort((a, c) => c.score - a.score); if (top.length > k * 3) top.pop();
    }
  }
  return top.slice(0, k).map(t => ({ ref: t.ref, score: Math.round(t.score * 1000) / 1000 }));
}

// ---- Fused search: paragraphs by meaning + HaMafteach index lines by meaning + index headings named in the question.
// The three ranked lists are combined per passage (section) by reciprocal rank. lines/ holds the 29,614 topic lines of
// HaMafteach HaShalem embedded with the same model and projected with the paragraphs' PCA, so one question vector serves both.
let LX = null, LX_V = '';
async function loadLines(origin, v) {
  if (LX && LX_V === v) return LX;
  LX_V = v;
  LX = (async () => {
    const meta = await get(origin, 'lines/index.json?v=' + encodeURIComponent(v), 'json');
    const [parts, info] = await Promise.all([Promise.all(meta.files.map(f => get(origin, 'lines/' + f + '?v=' + encodeURIComponent(v)))), get(origin, 'lines/' + meta.info + '?v=' + encodeURIComponent(v), 'json')]);
    const vec = new Int8Array(parts.reduce((a, p) => a + p.byteLength, 0)); let o = 0;
    for (const p of parts) { vec.set(new Int8Array(p), o); o += p.byteLength; }
    return { meta, vec, ...info };       // info: {sections: [..], r: [[section idx..] per line], T: [heading id per line], en: [short English per line]}
  })().catch(e => { LX = null; throw e; });
  return LX;
}
let SX = null, SX_V = '';
async function loadShiurim(origin, v) {
  if (SX && SX_V === v) return SX;
  SX_V = v;
  SX = (async () => {
    const q = '?v=' + encodeURIComponent(v);
    const meta = await get(origin, 'shiurim/index.json' + q, 'json');
    const [parts, info] = await Promise.all([Promise.all(meta.files.map(f => get(origin, 'shiurim/' + f + q))), get(origin, 'shiurim/' + meta.info + q, 'json')]);
    const vec = new Int8Array(parts.reduce((a, p) => a + p.byteLength, 0)); let o = 0;
    for (const p of parts) { vec.set(new Int8Array(p), o); o += p.byteLength; }
    return { meta, vec, ...info };
  })().catch(e => { SX = null; throw e; });
  return SX;
}
function project(ix, raw) {
  const F = ix.meta.full, D = ix.meta.dims;
  let n = 0; for (let i = 0; i < F; i++) n += raw[i] * raw[i]; n = Math.sqrt(n) || 1;
  const y = new Float32Array(D);
  for (let i = 0; i < F; i++) { const x = raw[i] / n - ix.mean[i]; if (x) for (let j = 0, b = i * D; j < D; j++) y[j] += x * ix.pca[b + j]; }
  let yn = 0; for (let j = 0; j < D; j++) yn += y[j] * y[j]; yn = Math.sqrt(yn) || 1;
  for (let j = 0; j < D; j++) y[j] /= yn * 127;
  return y;
}
function topK(vec, D, N, y, k, keep) {
  const top = [];
  for (let r = 0, b = 0; r < N; r++, b += D) {
    let s = 0; for (let j = 0; j < D; j++) s += vec[b + j] * y[j];
    if (top.length < k || s > top[top.length - 1][1]) {
      if (keep && !keep(r)) continue;
      top.push([r, s]); top.sort((a, c) => c[1] - a[1]); if (top.length > k) top.pop();
    }
  }
  return top;
}
const sectionOf = ref => ref.replace(/:\d+$/, '');
// Tuned 2 Dec 2026 on the 150 index-worded questions, confirmed on the 150 reworded ones (top-5 70%→75%, first result 39%→55%).
export const DEFAULT_WEIGHTS = { p: 0.5, l: 1.5, h: 0.5, rrf: 30, hal: 0.5, s: 0.5 };
// headings: Set of HaMafteach heading ids that the question names (found by the caller with the index's own matcher).
export async function fusedSearch({ ai, origin, q, k = 20, books = null, headings = null, weights: W = {} }) {
  const weights = { ...DEFAULT_WEIGHTS, ...W };
  if (!ai) throw new Error('Workers AI is not available here');
  const [ix, raw] = await Promise.all([loadMeaning(origin), embed(ai, q)]);
  let lx = null, lxErr = null; try { lx = await loadLines(origin, IX_V); } catch (e) { lxErr = String(e?.message || e); }
  const D = ix.meta.dims, y = project(ix, raw);
  const inBooks = books && books.length ? r => books.some(b => r === b || r.startsWith(b + ' ') || r.startsWith(b + ',') || r.startsWith(b + ':')) : () => true;
  const okPara = i => { const r = ix.refs[i]; return !FRONT.test(r) && inBooks(r); };
  // 1. paragraphs
  const P = topK(ix.vec, D, ix.refs.length, y, 150, okPara);
  const sec = new Map();      // section -> {score, best paragraph, why: []}
  const add = (s, w, rank, extra) => {
    let o = sec.get(s); if (!o) sec.set(s, o = { section: s, fused: 0, sim: 0, ref: null, why: [] });
    o.fused += w / (weights.rrf + rank); if (extra) extra(o);
  };
  const halacha = r => (books && books.length) ? 1 : HALACHA.test(r) ? weights.hal : 1;
  let rank = 0; const seenP = new Set();
  for (const [i, s] of P) {
    const s0 = sectionOf(ix.refs[i]); if (seenP.has(s0)) continue; seenP.add(s0);
    add(s0, weights.p * halacha(s0), rank++, o => { o.ref = ix.refs[i]; o.sim = Math.max(o.sim, s); });
  }
  // 2. index lines by meaning, 3. index lines under the headings the question names (ranked by meaning too)
  if (lx) {
    const N = lx.T.length;
    const L = topK(lx.vec, D, N, y, 80, null);
    const H = headings && headings.size ? topK(lx.vec, D, N, y, 60, i => headings.has(lx.T[i])) : [];
    for (const [list, w, tag] of [[L, weights.l, 'index'], [H, weights.h, 'heading']]) {
      let r2 = 0; const seenL = new Set();
      for (const [i] of list) {
        for (const si of lx.r[i]) {
          const s0 = lx.sections[si]; if (seenL.has(s0) || !inBooks(s0)) continue; seenL.add(s0);
          add(s0, w * halacha(s0), r2++, o => { if (o.why.length < 2 && lx.en[i] && !lx.en[i].includes('[?]') && !o.why.includes(lx.en[i])) o.why.push(lx.en[i]); });
        }
      }
    }
  }
  // 4. the shiur transcripts: the closest paragraphs, best per shiur; a shiur on a passage also votes for that passage
  let shiurim = [];
  try {
    const sx = await loadShiurim(origin, IX_V), SD = sx.meta.dims;
    let n = 0; for (let j = 0; j < SD; j++) n += y[j] * y[j]; n = Math.sqrt(n) * 127 || 1;
    const ys = new Float32Array(SD); for (let j = 0; j < SD; j++) ys[j] = y[j] * 127 / n;
    const S = topK(sx.vec, SD, sx.s.length, ys, 60, null);
    const best = new Map();
    for (const [i, sc] of S) { const si = sx.s[i]; if (!best.has(si)) best.set(si, { i, sc }); }
    let r3 = 0;
    for (const [si, { i, sc }] of best) {
      const m = sx.shiurs[si];
      shiurim.push({ id: m.id, title: m.title, speaker: m.speaker, pdf: m.pdf, head: sx.heads[sx.h[i]], para: sx.k[i], score: Math.round(sc * 1000) / 1000 });
      for (const ps of m.passages || []) if (inBooks(ps)) add(ps, weights.s * halacha(ps), r3, o => { if (o.why.length < 2) o.why.push('Taught in the shiur: ' + m.title + (m.speaker ? ' (' + m.speaker + ')' : '')); });
      r3++;
    }
    shiurim = shiurim.slice(0, 8);
  } catch {}
  const top = [...sec.values()].sort((a, b) => b.fused - a.fused).slice(0, k);
  // A section found through an index line or a shiur: point to its paragraph closest to the question (refs are sorted).
  for (const o of top) {
    if (o.ref) continue;
    const pre = o.section + ':'; let lo = 0, hi = ix.refs.length;
    while (lo < hi) { const m = (lo + hi) >> 1; if (ix.refs[m] < pre) lo = m + 1; else hi = m; }
    let bi = -1, bs = -Infinity;
    for (let i = lo; i < ix.refs.length && ix.refs[i].startsWith(pre); i++) {
      if (!/^\d+$/.test(ix.refs[i].slice(pre.length))) continue;
      let sc = 0; for (let j = 0, b = i * D; j < D; j++) sc += ix.vec[b + j] * y[j];
      if (sc > bs) { bs = sc; bi = i; }
    }
    if (bi >= 0) o.ref = ix.refs[bi];
  }
  const out = top.map(o => ({ ref: o.ref || o.section, section: o.section, score: Math.round(o.fused * 10000) / 10000, why: o.why }));
  out.linesUsed = lx ? lx.T.length : 0; out.linesError = lxErr; out.shiurim = shiurim;
  return out;
}
