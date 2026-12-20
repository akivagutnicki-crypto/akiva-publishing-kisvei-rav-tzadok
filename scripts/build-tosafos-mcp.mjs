// The Akiva Publishing bilingual Tosafos on Shas and Ran on Nedarim (the 4-format daf edition) for the MCP server.
//
// Usage: node scripts/build-tosafos-mcp.mjs [MCP_DATA_DIR=dist/mcp-data]
// Reads sources/akiva/tosafos/ (editions.json and one <slug>.json.gz per masechta: {tractate, title, rows}) and writes
//   <dir>/tosafos/index.json          the editions, in Shas order, with each amud's number of dibburim
//   <dir>/tosafos/text/<slug>.json.gz the edition itself (read by tosafos_get_text), copied unchanged
//   <dir>/tosafos/search/<slug>.json.gz  one row per dibbur for tosafos_search:
//                                    [ref, amud, dibbur hamaschil, its English, search form of the dibbur (Hebrew and
//                                     English, analysis and footnotes), search form of the meforshim's notes]
// The search form is cloudflare/mcp.mjs norm(..., 'exact'): no nikkud, final letters as medial, no quote marks,
// Latin lowercase. Without the source folder (a sparse checkout) the published files are left as they are.
import fs from 'node:fs';
import path from 'node:path';
import zlib from 'node:zlib';

const SRC = 'sources/akiva/tosafos';
const DIR = process.argv[2] || 'dist/mcp-data';
if (!fs.existsSync(path.join(SRC, 'editions.json'))) { console.log('tosafos: no source folder; published files left as they are'); process.exit(0); }

function table() {
  const t = new Array(65536);
  for (let c = 0; c < 65536; c++) t[c] = String.fromCharCode(c);
  for (let c = 0x41; c <= 0x5a; c++) t[c] = String.fromCharCode(c + 32);
  for (let c = 0xc0; c <= 0x24f; c++) t[c] = String.fromCharCode(c).normalize('NFKD').replace(/[̀-ͯ]/g, '').toLowerCase();
  for (let c = 0x300; c <= 0x36f; c++) t[c] = '';
  for (let c = 0x591; c <= 0x5c7; c++) t[c] = '';
  for (const c of [0x5be, 0x5c0, 0x5c3, 0x5c6]) t[c] = ' ';
  t[0x5da] = 'כ'; t[0x5dd] = 'מ'; t[0x5df] = 'נ'; t[0x5e3] = 'פ'; t[0x5e5] = 'צ';
  for (let c = 0xfb1d; c <= 0xfb4f; c++) t[c] = [...String.fromCharCode(c).normalize('NFKD')].map(x => t[x.charCodeAt(0)]).join('');
  for (const ch of '׳״\'"`´ʼ‘’‚‛“”„​‌‍‎‏­⁠﻿') t[ch.charCodeAt(0)] = '';
  for (const ch of ' \t\n\r\f\v                 　.,;:!?()[]{}<>«»‹›–—―‐‑‒-…/\\|*~_=+•·§¶#@$%^&') t[ch.charCodeAt(0)] = ' ';
  return t;
}
const T = table();
function norm(s) {
  let out = ' ', sp = true;
  for (let i = 0; i < s.length; i++) {
    const r = T[s.charCodeAt(i)];
    if (r === ' ') { if (!sp) { out += ' '; sp = true; } } else if (r) { out += r; sp = false; }
  }
  if (!sp) out += ' ';
  return out;
}
const str = x => (typeof x === 'string' ? x : x && typeof x === 'object' ? `${x.ref || ''}: ${x.text || ''}` : '');

const SHAS = ['Berakhot', 'Shabbat', 'Eruvin', 'Pesachim', 'Rosh Hashanah', 'Yoma', 'Sukkah', 'Beitzah', 'Taanit', 'Megillah', 'Moed Katan', 'Chagigah',
  'Yevamot', 'Ketubot', 'Nedarim', 'Nazir', 'Sotah', 'Gittin', 'Kiddushin', 'Bava Kamma', 'Bava Metzia', 'Bava Batra', 'Sanhedrin', 'Makkot', 'Shevuot',
  'Avodah Zarah', 'Horayot', 'Zevachim', 'Menachot', 'Chullin', 'Bekhorot', 'Arakhin', 'Temurah', 'Keritot', 'Meilah', 'Niddah'];
const meta = JSON.parse(fs.readFileSync(path.join(SRC, 'editions.json'), 'utf8'));
const editions = meta.editions.slice().sort((a, b) => SHAS.indexOf(a.tractate) - SHAS.indexOf(b.tractate) || (a.commentary === 'Ran') - (b.commentary === 'Ran'));
fs.mkdirSync(path.join(DIR, 'tosafos/text'), { recursive: true });
fs.mkdirSync(path.join(DIR, 'tosafos/search'), { recursive: true });
let dhs = 0, notes = 0, largest = 0;
for (const e of editions) {
  const gz = fs.readFileSync(path.join(SRC, `${e.slug}.json.gz`));
  const d = JSON.parse(zlib.gunzipSync(gz).toString('utf8'));
  if (d.rows.length !== e.dhs) throw new Error(`${e.slug}: ${d.rows.length} rows, editions.json says ${e.dhs}`);
  const rows = d.rows.map(r => {
    const secs = r.s || [];
    const he = [r.h, ...secs.flatMap(s => (s.phrases || []).map(p => p.he))].join(' ');
    const en = [r.e, ...secs.map(s => s.note), ...secs.flatMap(s => (s.phrases || []).flatMap(p => [p.en, ...(p.footnotes || []).map(str)]))].join(' ');
    const mf = (r.m || []).map(str).join(' ');
    notes += (r.m || []).length;
    return [r.r, r.a, r.h, r.e || '', norm(he) + norm(en).slice(1), mf ? norm(mf) : ''];
  });
  dhs += rows.length;
  const out = zlib.gzipSync(Buffer.from(JSON.stringify(rows)), { level: 9 });
  fs.writeFileSync(path.join(DIR, 'tosafos/search', `${e.slug}.json.gz`), out);
  fs.writeFileSync(path.join(DIR, 'tosafos/text', `${e.slug}.json.gz`), gz);
  largest = Math.max(largest, out.length, gz.length);
}
fs.writeFileSync(path.join(DIR, 'tosafos/index.json'), JSON.stringify({ version: meta.version, editions }));
if (largest > 10_000_000) throw new Error('a Tosafos data file is over 10 MB');
console.log(`tosafos: ${editions.length} editions, ${dhs} dibburim, ${notes} notes of the meforshim; largest file ${(largest / 1e6).toFixed(1)} MB`);
