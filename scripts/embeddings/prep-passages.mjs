// Every reader section's Hebrew (no nikkud, no markup), for the Gemini embeddings: passages.jsonl.gz {ref, book, he}.
// usage: node scripts/embeddings/prep-passages.mjs <site library dir> <out.jsonl.gz>
import fs from 'node:fs'; import path from 'node:path'; import zlib from 'node:zlib';
const [LIB, OUT] = process.argv.slice(2);
const catalog = JSON.parse(fs.readFileSync(path.join(LIB, 'data/catalog.json'), 'utf8'));
const strip = s => String(s || '').replace(/<[^>]+>/g, ' ').replace(/[֑-ׇ]/g, '').replace(/[^א-ת"' .,:;?!()-]/g, ' ').replace(/\s+/g, ' ').trim();
function leaves(n, out = []) { if (Array.isArray(n)) n.forEach(x => leaves(x, out)); else if (n && typeof n === 'object') { if (n.ref && n.id != null && !Array.isArray(n.shape)) out.push(n); else if (n.ref && n.id != null) n.shape.forEach((_, c) => out.push({ ref: n.ref + ' ' + (c + 1), id: n.id + '-' + (c + 1), chapter: true })); for (const v of Object.values(n)) if (v && typeof v === 'object') leaves(v, out); } return out; }
const lines = []; const per = {};
for (const book of catalog) {
  const dir = path.join(LIB, 'data', book.slug);
  if (!fs.existsSync(path.join(dir, 'toc.json'))) continue;
  const all = leaves(JSON.parse(fs.readFileSync(path.join(dir, 'toc.json'), 'utf8')).toc), plain = new Set(all.filter(n => !n.chapter).map(n => n.ref));
  for (const n of new Map(all.filter(n => !n.chapter || !plain.has(n.ref)).map(n => [n.ref, n])).values()) {
    const f = path.join(dir, n.id + '.json'); if (!fs.existsSync(f)) continue;
    let data; try { data = JSON.parse(fs.readFileSync(f, 'utf8')); } catch { continue; }
    if (!Array.isArray(data)) continue;
    const he = strip(data.filter(p => !(p && typeof p === 'object' && p.h != null && !p.p && !p.he)).map(p => typeof p === 'string' ? p : Array.isArray(p.p) ? p.p.map(x => Array.isArray(x) ? x[0] : x).join(' ') : (p.he || '')).join(' '));
    if (he.length < 80) continue;
    lines.push(JSON.stringify({ ref: n.ref, book: book.title, he })); per[book.title] = (per[book.title] || 0) + 1;
  }
}
fs.writeFileSync(OUT, zlib.gzipSync(lines.join('\n')));
console.log('passages', lines.length, 'books', Object.keys(per).length);
