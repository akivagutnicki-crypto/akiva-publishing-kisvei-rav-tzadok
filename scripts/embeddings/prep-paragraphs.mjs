// Every reader paragraph (Hebrew, plus the Akiva English where the edition has it), for the meaning search:
// paragraphs.jsonl.gz {ref: "<section ref>:<n>", book, t}. usage: node prep-paragraphs.mjs <site library dir> <out>
import fs from 'node:fs'; import path from 'node:path'; import zlib from 'node:zlib';
const [LIB, OUT] = process.argv.slice(2);
const catalog = JSON.parse(fs.readFileSync(path.join(LIB, 'data/catalog.json'), 'utf8'));
const clean = s => String(s || '').replace(/<[^>]+>/g, ' ').replace(/[֑-ׇ]/g, '').replace(/\s+/g, ' ').trim();
function leaves(n, out = []) { if (Array.isArray(n)) n.forEach(x => leaves(x, out)); else if (n && typeof n === 'object') { if (n.ref && n.id != null && !Array.isArray(n.shape)) out.push(n); else if (n.ref && n.id != null) n.shape.forEach((_, c) => out.push({ ref: n.ref + ' ' + (c + 1), id: n.id + '-' + (c + 1), chapter: true })); for (const v of Object.values(n)) if (v && typeof v === 'object') leaves(v, out); } return out; }
const lines = []; let chars = 0;
for (const book of catalog) {
  const dir = path.join(LIB, 'data', book.slug);
  if (!fs.existsSync(path.join(dir, 'toc.json'))) continue;
  const all = leaves(JSON.parse(fs.readFileSync(path.join(dir, 'toc.json'), 'utf8')).toc), plain = new Set(all.filter(n => !n.chapter).map(n => n.ref));
  for (const n of new Map(all.filter(n => !n.chapter || !plain.has(n.ref)).map(n => [n.ref, n])).values()) {
    const f = path.join(dir, n.id + '.json'); if (!fs.existsSync(f)) continue;
    let data; try { data = JSON.parse(fs.readFileSync(f, 'utf8')); } catch { continue; }
    if (!Array.isArray(data)) continue;
    data.filter(p => !(p && typeof p === 'object' && p.h != null && !p.p && !p.he)).forEach((p, k) => {
      const num = (p && typeof p === 'object' && p.n != null) ? p.n : k + 1;
      let he = '', en = '';
      if (typeof p === 'string') he = p;
      else if (Array.isArray(p.p)) { he = p.p.map(x => Array.isArray(x) ? x[0] : x).join(' '); en = p.p.map(x => Array.isArray(x) ? (x[1] || '') : '').join(' '); }
      else { he = p.he || ''; en = p.en || ''; }
      const t = (clean(he) + (en ? ' || ' + clean(en) : '')).slice(0, Number(process.env.MAX_CHARS || 1400));
      if (t.length < 40) return;
      lines.push(JSON.stringify({ ref: `${n.ref}:${num}`, book: book.title, t })); chars += t.length;
    });
  }
}
fs.writeFileSync(OUT, zlib.gzipSync(lines.join('\n')));
console.log('paragraphs', lines.length, 'chars', chars);
