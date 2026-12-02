// Score the live meaning search against HaMafteach HaShalem: each question is the English (or Hebrew) of one index
// line, and the passages that line lists are the answer key. Usage: node scripts/eval-meaning.mjs tests/meaning/questions.json
import fs from 'node:fs';
const ENDPOINT = 'https://akiva-publishing-kisvei-rav-tzadok.akivagutnicki.workers.dev/mcp';
const RT = ['Tzidkat HaTzadik', 'Peri Tzadik', 'Takanat HaShavin', 'Resisei Layla', 'Divrei Soferim', 'Divrei Chalomot', 'Et HaOchel',
  'Poked Akarim', 'Ohr Zarua LaTzadik', 'Kometz HaMinchah', 'Sefer HaZikhronot', 'Meshiv HaTa\'anah', 'Meshiv Tzedek', 'Toldos HaKohen',
  'Dover Tzedek', 'Machshavot Charutz', 'Likkutei Maamarim', 'Yisrael Kedoshim', 'Sichat Malakhei HaSharet', 'Sichat Shedim'];
let id = 0;
async function call(name, args) {
  for (let a = 0; a < 3; a++) {
    try {
      const res = await fetch(ENDPOINT, { method: 'POST', signal: AbortSignal.timeout(90000),
        headers: { 'content-type': 'application/json', accept: 'application/json, text/event-stream', 'mcp-protocol-version': '2025-06-18' },
        body: JSON.stringify({ jsonrpc: '2.0', id: ++id, method: 'tools/call', params: { name, arguments: args } }) });
      const text = await res.text();
      const line = text.startsWith('event:') || text.startsWith('data:') ? text.split('\n').find(l => l.startsWith('data:')).slice(5) : text;
      return JSON.parse(line).result?.content?.[0]?.text || '';
    } catch (e) { if (a === 2) throw e; await new Promise(r => setTimeout(r, 3000)); }
  }
}
const refsOf = t => [...t.matchAll(/^\d+\. (.+?) — [\d.]+ ·/gm)].map(m => m[1]);
const section = r => r.replace(/:\d+$/, '');
const qs = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const out = [];
for (const [scope, books] of [['all', undefined], ['rav-tzadok', RT]]) {
  for (const q of qs) {
    const t0 = Date.now();
    const got = refsOf(await call('kisvei_meaning_search', { query: q.q, limit: 20, show_text: 0, mode: process.env.MODE || 'fused', ...(books ? { books } : {}) }));
    const truth = new Set(q.truth);
    const hit = r => truth.has(r) || truth.has(section(r));
    const ranks = got.map((r, i) => hit(r) ? i + 1 : 0).filter(Boolean);
    out.push({ scope, id: q.id, lang: q.lang, corpus: q.corpus, q: q.q, first: ranks[0] || null, hits10: ranks.filter(r => r <= 10).length,
      found: got.slice(0, 10).filter(hit), top3: got.slice(0, 3), truth: q.truth, ms: Date.now() - t0 });
  }
}
fs.writeFileSync(process.env.OUT || 'eval.json', JSON.stringify(out, null, 1));
const pct = (a, b) => b ? (100 * a / b).toFixed(0) + '%' : '-';
for (const scope of ['all', 'rav-tzadok']) for (const g of [['all', () => true], ['English', r => r.lang === 'en'], ['Hebrew', r => r.lang === 'he'], ['R. Tzadok sefarim', r => r.corpus === 'rt'], ['Pri Tzaddik', r => r.corpus === 'pt']]) {
  const R = out.filter(r => r.scope === scope && g[1](r)), n = R.length;
  const at = k => R.filter(r => r.first && r.first <= k).length;
  const mrr = R.reduce((s, r) => s + (r.first ? 1 / r.first : 0), 0) / n;
  console.log(`${scope.padEnd(10)} ${g[0].padEnd(18)} n=${n}  hit@1 ${pct(at(1), n)}  hit@5 ${pct(at(5), n)}  hit@10 ${pct(at(10), n)}  hit@20 ${pct(at(20), n)}  MRR ${mrr.toFixed(3)}  median ${R.map(r => r.ms).sort((a, b) => a - b)[n >> 1]} ms`);
}
