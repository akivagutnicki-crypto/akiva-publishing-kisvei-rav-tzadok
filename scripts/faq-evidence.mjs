// For each FAQ question: the fused search results, the text of the strongest passages (one per sefer), and the shiurim
// that discuss it. usage: node scripts/faq-evidence.mjs tests/faq/questions.json > evidence.json
import fs from 'node:fs';
const ENDPOINT = 'https://akiva-publishing-kisvei-rav-tzadok.akivagutnicki.workers.dev/mcp';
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
    } catch (e) { if (a === 2) return ''; await new Promise(r => setTimeout(r, 3000)); }
  }
}
const book = r => r.replace(/[ ,]+[^ ,]*\d.*$/, '');
const qs = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const out = [];
for (const [n, q] of qs.entries()) {
  const t = await call('kisvei_meaning_search', { query: q.q, limit: 10, show_text: 0 });
  const hits = []; let cur = null;
  for (const l of t.split('\n')) {
    const m = l.match(/^\d+\. (.+?) — [\d.]+ ·/); if (m) { cur = { ref: m[1], why: [] }; hits.push(cur); continue; }
    const w = l.match(/^\s+Index: (.+)$/); if (w && cur) cur.why.push(w[1]);
  }
  const shiurim = [...t.matchAll(/^- (.+?) · (https:\S+)$/gm)].map(m => ({ label: m[1], url: m[2] }));
  const texts = [], seen = new Set();
  for (const h of hits) {
    if (texts.length >= 4) break;
    const b = book(h.ref); if (seen.has(b)) continue; seen.add(b);
    const x = await call('kisvei_get_text', { ref: h.ref, view: 'both', include_notes: false, include_citations: false, max_chars: 1500 });
    if (x && !/^Error|not found/i.test(x)) texts.push({ ref: h.ref, text: x.replace(/^Reader: .*$/m, '').replace(/\n{3,}/g, '\n\n').slice(0, 1500) });
  }
  out.push({ n, theme: q.theme, q: q.q, hits, shiurim, texts });
  console.error(n, q.q.slice(0, 50), hits.length, shiurim.length, texts.length);
}
process.stdout.write(JSON.stringify(out, null, 1));
