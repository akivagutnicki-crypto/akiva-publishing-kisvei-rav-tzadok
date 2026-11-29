// Reader shelf tidy (November 28, 2026): the sefer descriptions on the shelf say what each sefer is, without the edition's
// "source notes, parallels and Sefaria links" tail, and the six Beit Yaakov volumes share one shelf card that links to each
// volume. Each volume still opens as its own book, so every ref and link keeps working. Safe to run again.
export const SHELF_TIDY_MARKER = 'const shelfCards = list =>';

const dropSefariaSentences = d => d.split(/(?<=\.)\s+/).filter(s => !/Sefaria/.test(s)).join(' ');

export function tidyShelf(html) {
  // 1. descriptions in the INFO table
  const start = html.indexOf('const INFO = {'), end = html.indexOf('\n};', start);
  if (start < 0 || end < 0) throw new Error('Shelf descriptions (INFO) not found');
  const table = html.slice(start, end).replace(/^(  (?:'(?:[^'\\]|\\.)*'|"[^"]*"): \{d:')((?:[^'\\]|\\.)*)(')/gm,
    (m, a, d, z) => a + dropSefariaSentences(d) + z);
  html = html.slice(0, start) + table + html.slice(end);
  // Ne'ot Deshe: say whose sefer it is, like the other descriptions
  html = html.split(`"Ne'ot Deshe": {d:'Izhbitz–Radzin teachings on the Torah and the festivals.`)
    .join(`"Ne'ot Deshe": {d:'Rabbi Shmuel Dov Asher Leiner of Biskovitz, son of the Mei HaShiloach, on the Torah and the festivals, in the Izhbitz–Radzin tradition.`);
  // 2. the Meshiv HaTa'anah notice on the home page
  html = html.split('Read the Hebrew with phrase-by-phrase English, editorial explanations, topic headings, and linked Sefaria sources.')
    .join('Read the Hebrew with phrase-by-phrase English, editorial explanations and topic headings.');
  // 3. one shelf card for the Beit Yaakov volumes
  if (!html.includes(SHELF_TIDY_MARKER)) {
    const use = "${list.map(card).join('')}";
    if (html.split(use).length !== 2) throw new Error('Shelf list markup not found');
    html = html.replace(use, '${shelfCards(list)}');
    const anchor = '  app.innerHTML = `\n  <div class="page home-grid">';
    if (html.split(anchor).length !== 2) throw new Error('Home markup anchor not found');
    html = html.replace(anchor, `  const BY_VOLS = ['Beit Yaakov on Torah', 'Beit Yaakov, Shemos', 'Beit Yaakov, Vayikra', 'Beit Yaakov, Bamidbar', 'Beit Yaakov, Devarim', 'Beit Yaakov, Moadim'];
  const byName = t => t === 'Beit Yaakov on Torah' ? 'Bereishis' : t.replace(/^Beit Yaakov, /, '');
  const byCard = vols => \`<div class="book book-set">
      <div class="book-titles"><a class="book-title" href="#/book/\${toHash(vols[0].title)}">Beit Yaakov</a><span class="book-he" lang="he">בית יעקב</span></div>
      <p>Teachings of Rabbi Yaakov Leiner of Izhbitza–Radzin, son of the Mei HaShiloach, on the Torah and the festivals, in \${vols.length} volumes.</p>
      <span class="tag">Interlinear English · Akiva Publishing</span>
      <nav class="book-vols" aria-label="Beit Yaakov volumes">\${vols.map(v => \`<a href="#/book/\${toHash(v.title)}">\${esc(byName(v.title))}</a>\`).join('')}</nav></div>\`;
  ${SHELF_TIDY_MARKER} {
    const vols = BY_VOLS.map(t => list.find(b => b.title === t)).filter(Boolean);
    if (vols.length < 2) return list.map(card).join('');
    let shown = false;
    return list.map(b => !BY_VOLS.includes(b.title) ? card(b) : shown ? '' : (shown = true, byCard(vols))).join('');
  };
` + anchor);
    const css = '.book:hover .book-title{color:var(--ox)}';
    if (html.split(css).length < 2) throw new Error('Shelf CSS anchor not found');
    html = html.replace(css, css + '\n.book-set .book-title{color:inherit;text-decoration:none}.book-set .book-vols{display:flex;flex-wrap:wrap;gap:8px;margin-top:12px}.book-set .book-vols a{font:600 .86rem/1 var(--sans,Arial,sans-serif);padding:8px 12px;border:1px solid var(--rule,#d8cfbf);border-radius:999px;text-decoration:none}.book-set .book-vols a:hover{color:var(--ox);border-color:var(--ox)}');
  }
  // 4. the Beit Yaakov and Pri Tzaddik Lech Lecha downloads keep their label (the Mei HaShiloach release renamed them by mistake)
  html = html.split('Lech Lecha · earlier study DOCX').join('Lech Lecha · Interlinear DOCX');
  return html;
}
