// The parsha and Yom Tov builder data (mcp-data/mafteach/parsha/): for each parsha and Yom Tov, every section of every sefer
// in the library on it (Pri Tzaddik, Mei HaShiloach, Beis Yaakov, Sod Yesharim, Ne'os Deshe, Tiferes HaChanochi, Toras Emes,
// Imrei Emes ...), passage by passage with its opening words, its strongest concepts and the shiurim on it; the concepts that
// run through several schools on that parsha; and the shiurim given on it. Read by mafteach_build (cloudflare/mcp.mjs) and the
// reader's shiur builder (#/shiur?parsha=...). Akiva Publishing's own arrangement: never lines of the printed index.
import fs from 'node:fs';
import path from 'node:path';

const P = [
  ['Bereishis', 'בראשית', 'Bereshit|Bereishit'], ['Noach', 'נח', ''], ['Lech Lecha', 'לך לך', 'Lech Lecha'], ['Vayeira', 'וירא', 'Vayera'],
  ['Chayei Sarah', 'חיי שרה', 'Chayei Sara'], ['Toldos', 'תולדות', 'Toldot|Toldos Midrash HaNe\'elam'], ['Vayeitzei', 'ויצא', 'Vayetzei'], ['Vayishlach', 'וישלח', ''],
  ['Vayeishev', 'וישב', 'Vayeshev'], ['Mikeitz', 'מקץ', 'Miketz'], ['Vayigash', 'ויגש', ''], ['Vayechi', 'ויחי', ''],
  ['Shemos', 'שמות', 'Shemot'], ["Va'eira", 'וארא', 'Vaera'], ['Bo', 'בא', ''], ['Beshalach', 'בשלח', ''], ['Yisro', 'יתרו', 'Yitro'], ['Mishpatim', 'משפטים', ''],
  ['Terumah', 'תרומה', ''], ['Tetzaveh', 'תצוה', ''], ['Ki Sisa', 'כי תשא', 'Ki Tisa'], ['Vayakhel', 'ויקהל', ''], ['Pekudei', 'פקודי', 'Pikudei'],
  ['Vayikra', 'ויקרא', ''], ['Tzav', 'צו', ''], ['Shemini', 'שמיני', 'Shmini'], ['Tazria', 'תזריע', ''], ['Metzora', 'מצורע', ''], ['Acharei Mos', 'אחרי מות', 'Acharei|Achrei Mot|Acharei Mot'],
  ['Kedoshim', 'קדושים', ''], ['Emor', 'אמור', ''], ['Behar', 'בהר', ''], ['Bechukosai', 'בחוקותי', 'Bechukotai'],
  ['Bamidbar', 'במדבר', 'Portion of Bamidbar'], ['Naso', 'נשא', 'Nasso'], ["Beha'aloscha", 'בהעלותך', "Beha'alotcha|Behaaloscha|Behaalosecha"], ['Shelach', 'שלח', "Sh'lach"],
  ['Korach', 'קרח', ''], ['Chukas', 'חקת', 'Chukat'], ['Balak', 'בלק', ''], ['Pinchas', 'פינחס', ''], ['Mattos', 'מטות', 'Matos|Matot'], ['Masei', 'מסעי', ''],
  ['Devarim', 'דברים', ''], ["Va'eschanan", 'ואתחנן', 'Vaetchanan'], ['Eikev', 'עקב', ''], ["Re'eh", 'ראה', ''], ['Shoftim', 'שופטים', ''], ['Ki Seitzei', 'כי תצא', 'Ki Teitzei'],
  ['Ki Savo', 'כי תבוא', 'Ki Tavo'], ['Nitzavim', 'נצבים', ''], ['Vayeilech', 'וילך', 'Vayelech'], ["Ha'azinu", 'האזינו', 'Haazinu'], ["V'zos HaBerachah", 'וזאת הברכה', "VeZos HaBerachah|V'Zot HaBerachah"],
].map(([en, he, alt]) => ({ en, he, kind: 'parsha', alt: alt ? alt.split('|') : [] }));
const Y = [
  ['Rosh Hashanah', 'ראש השנה', '', /rosh hashan/], ['Yom Kippur', 'יום הכפורים', '', /yom kippur/], ['Sukkos', 'סוכות', 'Sukkot', /sukk|hoshana/],
  ['Shemini Atzeres', 'שמיני עצרת', 'Shemini Atzeret', /shemini atzer|simch[ae][ts] torah/], ['Chanukah', 'חנוכה', '', /chanuk/], ['Tu BiShvat', 'ט"ו בשבט', '', /tu bishvat/],
  ['Shekalim', 'פרשת שקלים', '', null], ['Purim', 'פורים', 'Zachor|Zakhor', /purim/], ['Parah', 'פרשת פרה', '', null], ['HaChodesh', 'פרשת החודש', '', /hachodesh/],
  ['Shabbos HaGadol', 'שבת הגדול', 'Shabbat HaGadol', /shabb[ao][ts] hagadol/], ['Pesach', 'פסח', '', /pesach|passover/], ['Lag BaOmer', 'ל"ג בעומר', '', /lag ba?omer/],
  ['Shavuos', 'שבועות', 'Shavuot', /shavu/], ["Tu B'Av", 'ט"ו באב', 'The Fifteenth of Av', /fifteenth of av|tu b.?av/], ['Rosh Chodesh', 'ראש חודש', '', /^rosh chodesh/],
].map(([en, he, alt, re]) => ({ en, he, kind: 'moed', alt: alt ? alt.split('|') : [], re }));
export const PARSHA_LIST = [...P, ...Y];
const key = s => String(s).toLowerCase().normalize('NFKD').replace(/[̀-ͯ]/g, '').replace(/[^a-z]/g, '');
const ALIAS = new Map();
for (const x of PARSHA_LIST) for (const a of [x.en, ...x.alt]) ALIAS.set(key(a), x);
const fileKey = s => String(s).toLowerCase().normalize('NFKD').replace(/[̀-ͯ]/g, '').replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '');

// "Torat Emet, Parshas Vayeishev 1:2" -> the parsha(s) it is on; "Mei HaShiloach, Volume I, Genesis, Behar–Bechukosai 3" -> both
export function sectionsOf(ref) {
  const r = String(ref).replace(/(:\d+)+$/, '').replace(/ \d+$/, '');
  const parts = r.split(',').map(s => s.trim());
  if (parts.length < 2) return [];
  let s = parts[parts.length - 1].replace(/^(for|on)\s+/i, '').replace(/^(parshas|parashas|parashat|parshat|the)\s+/i, '').replace(/\s+HaKolel$/i, '').replace(/:.*$/, '');
  const out = new Set();
  for (const piece of s.split(/\s+and\s+(?:parshas\s+)?|[–—]/i)) {
    const x = ALIAS.get(key(piece));
    if (x) { out.add(x); continue; }
    const low = piece.toLowerCase();
    const y = Y.find(m => m.re && m.re.test(low));
    if (y) out.add(y);
  }
  return [...out];
}

export const SCHOOLS = [
  ['R. Tzadok HaKohen', /^(Peri Tzadik|Tzidkat|Resisei|Divrei|Et HaOchel|Kometz|Meshiv|Ohr Zarua|Otzar HaMelekh|Poked|Sefer HaZikhronot|Takanat|Tiferet Tzvi|Toldos HaKohen|Dover|Likkutei|Machshavot|Sichat|Yisrael Kedoshim)/],
  ['Izhbitz (Mei HaShiloach)', /^Mei HaShiloach/],
  ['Radzin (Beis Yaakov, R. Gershon Henoch, Tiferes Yosef)', /^(Beit Yaakov|Sha'ar HaEmunah|Tiferet HaChanokhi|Ein HaTekhelet|Ptil|Sefunei|Orchot Chaim|Sidrei Taharot|Sod Yesharim|Tiferet Yosef)/],
  ["Biskovitz (Ne'os Deshe)", /^Ne'ot Deshe/],
  ['R. Leibele Eiger (Toras Emes, Imrei Emes)', /^(Torat Emet|Imrei Emet)/],
];
const schoolOf = ref => (SCHOOLS.find(([, re]) => re.test(ref)) || ['Other'])[0];
const bookOf = ref => { const p = String(ref).split(','); return p.length > 2 && /^(Volume|Beit Yaakov,|Mei)/.test(p[1].trim() + ',') ? p.slice(0, 2).join(',').trim() : p[0].trim(); };
const numOf = ref => { const m = String(ref).match(/(\d+)(?::(\d+))?$/); return m ? +m[1] * 1000 + (+m[2] || 0) : 0; };

export function writeParshaFiles(base, entries, glossary, counts, shiurimFile) {
  const dir = path.join(base, 'parsha'); fs.mkdirSync(dir, { recursive: true });
  const byRef = new Map();
  for (const e of entries) for (const r of e.r) if (r[1]) { const l = byRef.get(r[1]); l ? l.push(e) : byRef.set(r[1], [e]); }
  const term = new Map(glossary.terms.map(t => [t.id, t]));
  const common = new Set(glossary.terms.filter(t => (counts.get(t.id) || 0) > 4000).map(t => t.id));   // ישראל, תורה, השם...: everywhere, no help
  const groups = new Map();
  for (const ref of byRef.keys()) for (const x of sectionsOf(ref)) { const g = groups.get(x) || []; g.push(ref); groups.set(x, g); }
  const shiurim = fs.existsSync(shiurimFile) ? JSON.parse(fs.readFileSync(shiurimFile, 'utf8')).shiurim : [];
  const index = [];
  for (const x of PARSHA_LIST) {
    const refs = (groups.get(x) || []).sort((a, b) => a.localeCompare(b) || numOf(a) - numOf(b));
    const books = new Map(), themes = new Map(), shOn = new Map();
    for (const ref of refs) {
      const L = byRef.get(ref);
      const open = L.find(e => e.ax && e.Th && /opening/.test(e.Th));
      const conc = new Map();
      for (const e of L) if (e.ax && e.nt && e.T != null && !common.has(e.T)) conc.set(e.T, Math.max(conc.get(e.T) || 0, e.n || 1));
      const printedT = [...new Set(L.filter(e => !e.ax && !e.sh && !e.ed && e.x === 't' && e.T != null).map(e => e.T))].slice(0, 6);
      const sh = [...new Set(L.filter(e => e.sh).map(e => e.sh.id))];
      for (const e of L) if (e.sh && !shOn.has(e.sh.id)) shOn.set(e.sh.id, { ...e.sh, refs: [] });
      for (const id of sh) shOn.get(id).refs.push(ref);
      const concepts = [...conc].sort((a, b) => b[1] - a[1]).slice(0, 5);
      const school = schoolOf(ref), book = bookOf(ref);
      const b = books.get(book) || { book, school, passages: [] };
      b.passages.push({ ref, title: open?.e || '', open: open ? String(open.t).slice(0, 140) : '', concepts, topics: printedT, shiurim: sh });
      books.set(book, b);
      for (const T of new Set([...concepts.map(c => c[0]), ...printedT])) {
        const t = themes.get(T) || { T, schools: new Map(), n: 0 }; t.n++;
        const s = t.schools.get(school) || []; if (s.length < 4) s.push(ref); t.schools.set(school, s); themes.set(T, t);
      }
    }
    // shiurim whose title names the parsha (Rabbi Zakutinsky's are not linked to passages)
    const names = [x.en, ...x.alt].map(n => new RegExp('(^|[^a-z])' + n.toLowerCase().replace(/[^a-z ]/g, '.?').replace(/ /g, '.?') + '([^a-z]|$)'));
    for (const s of shiurim) {
      if (shOn.has(s.id)) continue;
      const hay = (s.title + ' ' + s.id.replace(/-/g, ' ')).toLowerCase();
      if (names.some(re => re.test(hay)) || (x.kind === 'parsha' && s.title.replace(/[֑-ׇ]/g, '').includes('פרשת ' + x.he)))
        shOn.set(s.id, { id: s.id, title: s.title, speaker: s.speaker, series: s.series, pdf: s.pdf, audio: s.audio || null, refs: [] });
    }
    const T = [...themes.values()].filter(t => t.schools.size >= 2).sort((a, b) => b.schools.size - a.schools.size || b.n - a.n).slice(0, 20)
      .map(t => ({ T: t.T, he: term.get(t.T)?.he, en: term.get(t.T)?.en || '', passages: t.n, schools: Object.fromEntries(t.schools) }));
    const terms = {};
    for (const b of books.values()) for (const p of b.passages) for (const id of [...p.concepts.map(c => c[0]), ...p.topics]) { const t = term.get(id); if (t) terms[id] = [t.he, t.en || '']; }
    const order = s => SCHOOLS.findIndex(([n]) => n === s);
    const data = { key: fileKey(x.en), en: x.en, he: x.he, kind: x.kind, names: [x.en, ...x.alt],
      sefarim: [...books.values()].sort((a, b) => (order(a.school) + 9) % 9 - (order(b.school) + 9) % 9 || a.book.localeCompare(b.book)).map(b => ({ ...b, passages: b.passages.sort((p, q) => numOf(p.ref) - numOf(q.ref)) })),
      themes: T, shiurim: [...shOn.values()], terms,
      note: "Akiva Publishing's arrangement of the library by parsha and Yom Tov: opening words and concepts from the concordance, topics from HaMafteach HaShalem, shiurim from the Akiva transcripts. Read each passage before using it." };
    fs.writeFileSync(path.join(dir, data.key + '.json'), JSON.stringify(data));
    index.push({ key: data.key, en: x.en, he: x.he, kind: x.kind, names: data.names, passages: refs.length, sefarim: books.size, shiurim: shOn.size });
  }
  fs.writeFileSync(path.join(dir, 'index.json'), JSON.stringify(index));
  return index;
}
