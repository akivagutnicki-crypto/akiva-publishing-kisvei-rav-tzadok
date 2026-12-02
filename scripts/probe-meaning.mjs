// Ask the live meaning search a list of questions and print the top refs (for checking quality).
// Usage: node scripts/probe-meaning.mjs [questions.json]   (default: a few built-in questions)
import fs from 'node:fs';
const ENDPOINT = 'https://akiva-publishing-kisvei-rav-tzadok.akivagutnicki.workers.dev/mcp';
let id = 0;
async function call(name, args) {
  const res = await fetch(ENDPOINT, { method: 'POST', signal: AbortSignal.timeout(90000),
    headers: { 'content-type': 'application/json', accept: 'application/json, text/event-stream', 'mcp-protocol-version': '2025-06-18' },
    body: JSON.stringify({ jsonrpc: '2.0', id: ++id, method: 'tools/call', params: { name, arguments: args } }) });
  const text = await res.text();
  const line = text.startsWith('event:') || text.startsWith('data:') ? text.split('\n').find(l => l.startsWith('data:')).slice(5) : text;
  const j = JSON.parse(line); return j.result?.content?.[0]?.text || JSON.stringify(j.error || j);
}
const qs = process.argv[2] ? JSON.parse(fs.readFileSync(process.argv[2], 'utf8')) : [
  'why does a person need to fall before rising',
  'the power of the Oral Torah that comes from Israel',
  'שמחה בעבודת השם',
  'how can one do teshuvah out of love',
  'what is the inner meaning of Chanukah lights',
  'אין אדם עומד על דברי תורה אלא אם כן נכשל בהן',
];
const out = [];
for (const q of qs) {
  const t0 = Date.now(); const r = await call('kisvei_meaning_search', { query: q, limit: 8, show_text: 0 });
  out.push({ q, ms: Date.now() - t0, r });
  console.log(`\n### ${q}  (${Date.now() - t0} ms)\n${r.slice(0, 1500)}`);
}
if (process.env.OUT) fs.writeFileSync(process.env.OUT, JSON.stringify(out, null, 1));
const s = await call('mafteach_study', { question: 'why does a person need to fall before rising', shape: 'shiur' });
console.log('\n### mafteach_study\n' + s.slice(0, 3000));
