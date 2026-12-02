// Try fused-ranking weight sets on a question file; print hit@1/5/20 and MRR for each.
// usage: node scripts/tune-fused.mjs <questions.json> '<json array of weight objects>'
import fs from 'node:fs';
const ENDPOINT = 'https://akiva-publishing-kisvei-rav-tzadok.akivagutnicki.workers.dev/mcp';
let id = 0;
async function call(args) {
  for (let a = 0; a < 3; a++) {
    try {
      const res = await fetch(ENDPOINT, { method: 'POST', signal: AbortSignal.timeout(90000),
        headers: { 'content-type': 'application/json', accept: 'application/json, text/event-stream', 'mcp-protocol-version': '2025-06-18' },
        body: JSON.stringify({ jsonrpc: '2.0', id: ++id, method: 'tools/call', params: { name: 'kisvei_meaning_search', arguments: args } }) });
      const text = await res.text();
      const line = text.startsWith('event:') || text.startsWith('data:') ? text.split('\n').find(l => l.startsWith('data:')).slice(5) : text;
      return JSON.parse(line).result?.content?.[0]?.text || '';
    } catch (e) { if (a === 2) return ''; await new Promise(r => setTimeout(r, 3000)); }
  }
}
const refsOf = t => [...t.matchAll(/^\d+\. (.+?) — [\d.]+ ·/gm)].map(m => m[1]);
const section = r => r.replace(/:\d+$/, '');
const qs = JSON.parse(fs.readFileSync(process.argv[2], 'utf8')), grid = JSON.parse(process.argv[3]);
const rows = [];
for (const w of grid) {
  let a1 = 0, a5 = 0, a20 = 0, mrr = 0;
  for (const q of qs) {
    const got = refsOf(await call({ query: q.q, limit: 20, show_text: 0, weights: w }));
    const t = new Set(q.truth); const i = got.findIndex(r => t.has(r) || t.has(section(r)));
    if (i >= 0) { mrr += 1 / (i + 1); if (i < 1) a1++; if (i < 5) a5++; a20++; }
  }
  const n = qs.length, r = { w, hit1: a1 / n, hit5: a5 / n, hit20: a20 / n, mrr: mrr / n };
  rows.push(r); console.log(JSON.stringify(w), `hit@1 ${(100 * r.hit1).toFixed(0)}% hit@5 ${(100 * r.hit5).toFixed(0)}% hit@20 ${(100 * r.hit20).toFixed(0)}% MRR ${r.mrr.toFixed(3)}`);
}
fs.writeFileSync(process.env.OUT || 'tune.json', JSON.stringify(rows, null, 1));
