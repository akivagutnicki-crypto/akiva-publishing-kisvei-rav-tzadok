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
