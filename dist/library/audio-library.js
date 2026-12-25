/* Audio shiurim: browse by parsha, Yom Tov, sefer and speaker; each shiur with its recording and transcript. */
(() => {
  'use strict';
  const esc = v => String(v ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const SPEEDS = [0.75, 1, 1.25, 1.5, 1.75, 2];
  const clock = n => `${Math.floor(n / 60)}:${String(Math.floor(n % 60)).padStart(2, '0')}`;
  const slug = s => String(s).toLowerCase().normalize('NFKD').replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
  const R2 = 'https://akiva-publishing-kisvei-rav-tzadok.akivagutnicki.workers.dev/audio-files/';

  const CHUMASH = {
    Bereishis: ['Bereishis','Noach','Lech Lecha','Vayeira','Chayei Sarah','Toldos','Vayeitzei','Vayishlach','Vayeishev','Mikeitz','Vayigash','Vayechi'],
    Shemos: ['Shemos',"Va'eira",'Bo','Beshalach','Yisro','Mishpatim','Terumah','Tetzaveh','Ki Sisa','Vayakhel','Pikudei'],
    Vayikra: ['Vayikra','Tzav','Shemini','Tazria','Metzora','Acharei Mos','Kedoshim','Emor','Behar','Bechukosai'],
    Bamidbar: ['Bamidbar','Naso','Behaalosecha','Shelach','Korach','Chukas','Balak','Pinchas','Mattos','Masei'],
    Devarim: ['Devarim','Vaeschanan','Eikev',"Re'eh",'Shoftim','Ki Seitzei','Ki Savo','Nitzavim','Vayeilech',"Ha'azinu",'Vezos HaBracha']
  };
  // spellings found in titles -> parsha name
  const VAR = {'vayera':'Vayeira','vayeira':'Vayeira','vayetzei':'Vayeitzei','vayeitzei':'Vayeitzei','vayeshev':'Vayeishev','vayeishev':'Vayeishev','miketz':'Mikeitz','mikeitz':'Mikeitz','vayechei':'Vayechi','vaera':"Va'eira",'vaeira':"Va'eira",'vaeyra':"Va'eira",'yitro':'Yisro','yisro':'Yisro','pekudei':'Pikudei','pikudei':'Pikudei','shmini':'Shemini','metzorah':'Metzora','achrei':'Acharei Mos','acharei':'Acharei Mos','behaloscha':'Behaalosecha','behaaloscha':'Behaalosecha','behaalosecha':'Behaalosecha','behaalotecha':'Behaalosecha','chukat':'Chukas','chukas':'Chukas','matos':'Mattos','mattos':'Mattos','vaetchanan':'Vaeschanan','vaeschanan':'Vaeschanan','reeh':"Re'eh",'setzei':'Ki Seitzei','seitzei':'Ki Seitzei','savo':'Ki Savo','sisa':'Ki Sisa','tisa':'Ki Sisa','lecha':'Lech Lecha','lcha':'Lech Lecha','chayei':'Chayei Sarah','toldot':'Toldos','toldos':'Toldos','tolodos':'Toldos','shemos':'Shemos','shemot':'Shemos','teruma':'Terumah','terumah':'Terumah'};
  const MOADIM = [
    ['Elul', /\belul\b/i], ['Rosh Hashanah', /rosh hashan/i], ['Yom Kippur', /yom kippur/i], ['Sukkos', /sukk/i],
    ['Chanukah', /chanuk|kislev/i], ['Purim', /purim|zachor|\bparah\b/i], ['Shabbos HaGadol', /shabbos hagadol/i],
    ['Pesach Sheini', /pesach sheini/i], ['Pesach', /pesach/i], ['Lag BaOmer', /lag b.?omer/i], ['Sefiras HaOmer', /sefiras|omer/i],
    ['Shavuos', /shavuos|shavuot/i], ['Three Weeks', /three weeks|3 weeks|tisha b|menachem av/i], ["Tu B'Av", /tu b.?av/i],
    ['Rosh Chodesh', /rosh chodesh/i]
  ];
  const SEFARIM = [['Beis Yaakov', /beis yaakov/i], ['Noam Elimelech', /noam elimelech/i], ['Poked Akarim', /poked akarim/i], ['Yisrael Kedoshim', /yisrael kedoshim/i], ['Likkutei Maamarim', /likkutei maamarim/i], ['Divrei Sofrim', /divrei so/i], ['Dover Tzedek', /dover tzedek/i], ['Tzidkas HaTzaddik', /tzidkas/i], ['Resisei Laylah', /resisei|risesai/i], ['Machshavos Charutz', /machshavos/i], ['Kometz HaMinchah', /kometz/i], ['Divrei Chalomos', /divrei chalomos/i], ['Sod Yesharim', /sod yesharim/i], ['Mei HaShiloach', /mei hashiloach/i], ['Pri Tzaddik', /pri tzad/i], ['Reb Leibele Eiger', /leibele|leibel eiger/i], ['Sefer HaZichronos', /zichronos/i]];

  function parshaOf(t) {
    const words = t.toLowerCase().replace(/[’']/g, '').replace(/[^a-z ]/g, ' ').split(/\s+/);
    for (const names of Object.values(CHUMASH)) for (const p of names) if (new RegExp('(^|[^a-z])' + p.toLowerCase().replace(/'/g, "'?") + '([^a-z]|$)').test(t.toLowerCase().replace(/’/g, "'"))) return p;
    for (const w of words) if (VAR[w]) return VAR[w];
    return null;
  }
  const chumashOf = p => Object.keys(CHUMASH).find(c => CHUMASH[c].includes(p)) || null;
  // Hebrew titles (nikkud stripped; ו/י ignored): "פרשת X" names the parsha; the Yamim Tovim by their Hebrew names
  const HEP = {'בראשית':'Bereishis','נח':'Noach','לך לך':'Lech Lecha','לךלך':'Lech Lecha','וירא':'Vayeira','חיי שרה':'Chayei Sarah','תולדות':'Toldos','ויצא':'Vayeitzei','וישלח':'Vayishlach','וישב':'Vayeishev','מקץ':'Mikeitz','ויגש':'Vayigash','ויחי':'Vayechi',
    'שמות':'Shemos','וארא':"Va'eira",'בא':'Bo','בשלח':'Beshalach','יתרו':'Yisro','משפטים':'Mishpatim','תרומה':'Terumah','תצוה':'Tetzaveh','תצווה':'Tetzaveh','כי תשא':'Ki Sisa','ויקהל':'Vayakhel','פקודי':'Pikudei',
    'ויקרא':'Vayikra','צו':'Tzav','שמיני':'Shemini','תזריע':'Tazria','מצורע':'Metzora','אחרי מות':'Acharei Mos','קדושים':'Kedoshim','אמור':'Emor','בהר':'Behar','בחקתי':'Bechukosai','בחוקותי':'Bechukosai',
    'במדבר':'Bamidbar','נשא':'Naso','נשוא':'Naso','בהעלתך':'Behaalosecha','בהעלותך':'Behaalosecha','שלח':'Shelach','קרח':'Korach','קורח':'Korach','חקת':'Chukas','חוקת':'Chukas','בלק':'Balak','פנחס':'Pinchas','פינחס':'Pinchas','מטות':'Mattos','מסעי':'Masei',
    'דברים':'Devarim','ואתחנן':'Vaeschanan','עקב':'Eikev','ראה':"Re'eh",'שופטים':'Shoftim','כי תצא':'Ki Seitzei','כי תבוא':'Ki Savo','נצבים':'Nitzavim','וילך':'Vayeilech','האזינו':"Ha'azinu",'וזאת הברכה':'Vezos HaBracha'};
  const HEM = [['Elul', ['אלול']], ['Rosh Hashanah', ['ראש השנה']], ['Yom Kippur', ['יום כפור', 'יום הכפורים']], ['Sukkos', ['סוכות', 'סכות']], ['Chanukah', ['חנוכה', 'חנכה']],
    ['Purim', ['פורים', 'פרשת זכור']], ['Shabbos HaGadol', ['שבת הגדול']], ['Pesach', ['פסח', 'פרשת החדש']], ['Lag BaOmer', ['לג בעומר']], ['Sefiras HaOmer', ['ספירת העומר']],
    ['Shavuos', ['שבועות']], ['Three Weeks', ['בין המצרים', 'תשעה באב', 'שבת חזון']], ['Rosh Chodesh', ['ראש חודש']]];
  const heKey = (s, vy) => ' ' + String(s).replace(/[־–—-]/g, ' ').replace(/[\u0591-\u05C7"״׳']/g, '').replace(/[^\u05D0-\u05EA ]+/g, ' ').replace(vy ? /$^/ : /[וי]/g, '').replace(/[ךםןףץ]/g, c => 'כמנפצ'['ךםןףץ'.indexOf(c)]).replace(/\s+/g, ' ') + ' ';
  const HEPK = Object.entries(HEP).map(([h, e]) => [heKey(h, 1), e]).sort((a, b) => b[0].length - a[0].length);
  const parshaHe = t => { const k = heKey(t, 1); const m = k.match(/ פרשת (.+)/); if (!m) return null; const r = HEPK.find(([h]) => m[1].startsWith(h.trim() + ' ')); return r ? r[1] : null; };
  const HEMK = HEM.map(([m, ws]) => [m, ws.map(w => heKey(w))]);
  const moedHe = t => { const k = heKey(t); return (HEMK.find(([, ws]) => ws.some(w => k.includes(w))) || [])[0] || null; };
  // the track id spells the parsha or Yom Tov in English when the title gives it only in Hebrew (Rabbi Zakutinsky's shiurim)
  const idWords = id => String(id || '').replace(/-/g, ' ').replace(/\b(19|20)\d\d \d\d \d\d\b/, '');
  function classify(tr) {
    const t = tr.title; let parsha = parshaOf(t) || parshaHe(t); let moed = (MOADIM.find(([, re]) => re.test(t)) || [])[0] || moedHe(t) || null;
    if (!parsha && !moed) { parsha = parshaOf(idWords(tr.id)); moed = (MOADIM.find(([, re]) => re.test(idWords(tr.id))) || [])[0] || null; }
    const sefer = (SEFARIM.find(([, re]) => re.test(t + ' ' + tr.series)) || [])[0] || null;
    const sefarim = Array.isArray(tr.sefarim) && tr.sefarim.length ? tr.sefarim : [sefer].filter(Boolean);
    return {...tr, parsha, chumash: parsha ? chumashOf(parsha) : null, moed, sefer, sefarim};
  }

  // Addition order is independent of the recording date. Unindexed new IDs go first.
  function recentTracks(tracks, order, limit = 30) {
    const rank = new Map((order || []).map((id, i) => [id, i]));
    const unique = [...new Map(tracks.map(t => [t.id, t])).values()];
    return unique.map((t, i) => ({t, rank: rank.has(t.id) ? rank.get(t.id) : rank.size + i}))
      .sort((a, b) => b.rank - a.rank).slice(0, limit).map(x => x.t);
  }
  let DATA = null, loadedAt = 0;
  async function load() {
    if (DATA && Date.now() - loadedAt < 30000) return DATA;
    const [a, b, extra] = await Promise.all([
      fetch('audio/shiurim-transcripts.json?v=20261204-recent', {cache: 'no-store'}).then(r => {if (!r.ok) throw Error('Transcript catalog unavailable'); return r.json();}),
      fetch('audio/catalog.json?v=weinrib-vayechi-20261225', {cache: 'no-store'}).then(r => {if (!r.ok) throw Error('Audio catalog unavailable'); return r.json();}),
      fetch('audio/sefer-extra-tracks.json?v=20261204-recent', {cache: 'no-store'}).then(r => r.ok ? r.json() : {tracks: []}).catch(() => ({tracks: []}))
    ]);
    const tracks = [];
    for (const t of a) tracks.push(classify({id: t.id, title: t.title.replace(/^\d{3} - /, '').replace(/^Rabbi [A-Z][a-z]+(?: [A-Z][a-z]+)* - (?:Mei HaShiloach - |Reb Leibele Eiger |Rav Tzadok on Chanukah - |Sefer HaZichronos - )?/, ''), num: (t.title.match(/^(\d{3}) - /) || [])[1] || '', speaker: t.speaker, series: t.series, duration: t.duration,
      audio: t.audio ? R2 + t.audio : null, pdf: t.pdf, docx: t.docx}));
    for (const t of b.tracks || []) tracks.push(classify({id: t.id, title: t.title, speaker: t.speaker, series: t.series, duration: t.duration, date: t.date, audio: t.audio, pdf: t.pdf, docx: t.docx, sourcePdf: t.sourcePdf, readerSources: t.readerSources, illustratedEssay: t.illustratedEssay, sefarim: t.sefarim}));
    for (const t of extra.tracks || []) if (!tracks.some(x => x.id === t.id)) tracks.push(classify(t));
    const series = new Map();
    for (const t of tracks) {
      const k = slug(t.speaker + ' ' + t.series);
      if (!series.has(k)) series.set(k, {key: k, speaker: t.speaker, title: t.series, tracks: []});
      series.get(k).tracks.push(t);
    }
    DATA = {tracks, recent: recentTracks(tracks, b.additionOrder), series: [...series.values()], byId: new Map(tracks.map(t => [t.id, t]))};
    loadedAt = Date.now();
    return DATA;
  }

  const DESC = {
    'Rav Tzadok Shiurim': 'Rabbi Akiva Gutnicki’s chabura on Pri Tzaddik, Tzidkas HaTzaddik, Divrei Sofrim, Dover Tzedek, Resisei Laylah and more.',
    'Shabbos in Ishbitz': 'The weekly parsha and the Yamim Tovim through the Mei HaShiloach, Beis Yaakov and the Ishbitz–Radzin seforim.',
    'Pri Tzadik': 'Reb Tzadok HaKohen of Lublin’s Pri Tzaddik on the weekly parsha and the Moadim.',
    'Mei HaShiloach': 'The Ishbitzer’s Mei HaShiloach, parsha by parsha.',
    'Reb Leibele Eiger': 'The life, Torah and stories of Reb Leibele Eiger of Lublin.',
    'Rav Tzadok on Chanukah': 'Rav Tzadok HaKohen on Chanukah, with stories of tzaddikim.',
    'Sefer HaZichronos': 'Rav Tzadok HaKohen’s Sefer HaZichronos on emunah and Kabbalah, section by section.',
    'Rav Tzadok HaKohen': 'Shiurim on the writings of Rav Tzadok HaKohen.'
  };
  const TABS = [['recent', 'Recently Added Shiurim'], ['played', 'Recently Played'], ['parsha', 'The Parsha'], ['moadim', 'Yamim Tovim & Moadim'], ['sefarim', 'By Sefer'], ['speakers', 'All Speakers']];

  function seriesCard(s, filterLabel, href) {
    return `<a class="al-card" href="${esc(href || '#/audio/series/' + s.key)}"><h3>${esc(filterLabel || s.title)}</h3><p class="al-card-who">${esc(s.speaker)}</p>
      <p class="al-card-desc">${esc(DESC[s.title] || '')}</p><p class="al-card-foot"><span>${s.tracks.length} Shiurim</span><span>View All ›</span></p></a>`;
  }
  function essayLinks(t) {
    const essay = t.illustratedEssay;
    return essay ? `<div class="audio-library-actions illustrated-essay">
      <a class="btn" href="${esc(essay.pdf)}" target="_blank" rel="noopener noreferrer">Illustrated PDF ↗</a>
      <a href="${esc(essay.url)}">${esc(essay.title)}</a></div>` : '';
  }
  function row(t) {
    return `<a class="al-row" href="#/audio/shiur/${esc(t.id)}"><span class="al-play" aria-hidden="true">▶</span><span class="al-row-main"><strong>${esc(t.title)}</strong>
      <span class="al-row-meta">${[t.speaker, t.duration].filter(Boolean).map(esc).join(' · ')}</span></span></a>`;
  }

  // Recently played: kept on this device only. Finished = played to the end or into its last minute.
  const PLAYED = 'akiva.played', RESUME = 'akiva.played.resume';
  const playedRead = () => { try { const v = JSON.parse(localStorage.getItem(PLAYED) || '{}'); return v && typeof v === 'object' && !Array.isArray(v) ? v : {}; } catch { return {}; } };
  const playedWrite = v => { try { localStorage.setItem(PLAYED, JSON.stringify(v)); } catch {} };
  const toSecs = s => { const p = String(s || '').split(':').map(Number); return p.length > 1 && p.every(Number.isFinite) ? p.reduce((a, n) => a * 60 + n, 0) : 0; };
  const nearEnd = (pos, dur) => dur > 0 && pos >= dur - Math.min(60, dur * 0.05);
  function trackPlay(audio, id) {
    if (!audio || !id) return () => {};
    let heard = 0, prev = null, last = 0;
    const note = () => {
      const dur = Number.isFinite(audio.duration) && audio.duration > 0 ? audio.duration : 0;
      const pos = Number.isFinite(audio.currentTime) ? audio.currentTime : 0;
      const all = playedRead(), e = all[id] || {};
      delete e.removed; e.at = Date.now(); if (dur) e.dur = Math.round(dur);
      if (audio.ended || nearEnd(pos, dur)) { e.done = Date.now(); e.pos = 0; heard = 0; }
      else { if (pos >= 1 || !e.pos) e.pos = Math.floor(pos); if (e.done && heard >= 30) delete e.done; }
      all[id] = e; playedWrite(all);
    };
    const onPlay = () => { prev = audio.currentTime; note(); };
    const onTime = () => {
      const now = audio.currentTime;
      if (!audio.paused && prev !== null && now > prev && now - prev < 3) heard += now - prev;
      prev = now;
      if (!audio.paused && Date.now() - last > 5000) { last = Date.now(); note(); }
    };
    const onStop = () => { prev = null; note(); };
    audio.addEventListener('play', onPlay); audio.addEventListener('timeupdate', onTime);
    audio.addEventListener('pause', onStop); audio.addEventListener('ended', onStop);
    return () => {
      if (!audio.paused) note();
      audio.removeEventListener('play', onPlay); audio.removeEventListener('timeupdate', onTime);
      audio.removeEventListener('pause', onStop); audio.removeEventListener('ended', onStop);
    };
  }
  const takeResume = id => { try { const v = sessionStorage.getItem(RESUME); sessionStorage.removeItem(RESUME); return v === id; } catch { return false; } };
  function playedRemove(id) { const all = playedRead(); all[id] = {removed: Date.now()}; playedWrite(all); }
  function playedLists(D) {
    const all = playedRead();
    // A place saved by the player before this list existed still counts as in progress.
    try {
      for (let i = 0; i < localStorage.length; i++) {
        const k = localStorage.key(i);
        if (!k || !k.startsWith('akiva.shiur.') || all[k.slice(12)]) continue;
        const s = JSON.parse(localStorage.getItem(k) || '{}');
        if (Number.isFinite(s.position) && s.position >= 1) all[k.slice(12)] = {at: 0, pos: Math.floor(s.position)};
      }
    } catch {}
    const items = Object.entries(all).map(([id, e]) => ({t: D.byId.get(id), e: e || {}})).filter(x => x.t && !x.e.removed);
    return {
      going: items.filter(x => !x.e.done && x.e.pos >= 1).sort((a, b) => (b.e.at || 0) - (a.e.at || 0)),
      done: items.filter(x => x.e.done).sort((a, b) => b.e.done - a.e.done)
    };
  }
  function playedRow(t, e, done) {
    const dur = e.dur || toSecs(t.duration);
    const pct = dur ? Math.max(2, Math.min(100, Math.round(e.pos / dur * 100))) : 0;
    const when = done ? new Date(e.done).toLocaleDateString(undefined, {month: 'short', day: 'numeric', year: 'numeric'}) : '';
    const status = done ? 'Finished ' + when : 'Resume from ' + clock(e.pos) + (dur ? ' of ' + clock(dur) : '');
    return `<div class="al-played-item${done ? ' is-done' : ''}" data-id="${esc(t.id)}"><a class="al-row" href="#/audio/shiur/${esc(t.id)}"${done ? '' : ' data-resume="1"'}><span class="al-play" aria-hidden="true">${done ? '✓' : '▶'}</span><span class="al-row-main"><strong>${esc(t.title)}</strong>
      <span class="al-row-meta">${[t.speaker, t.duration].filter(Boolean).map(esc).join(' · ')}</span>
      <span class="al-played-status">${esc(status)}</span>${done ? '' : `<span class="al-played-bar" aria-hidden="true"><span style="width:${pct}%"></span></span>`}</span></a>
      <button type="button" class="al-played-remove" data-remove="${esc(t.id)}" aria-label="Remove ${esc(t.title)} from Recently Played">Remove</button></div>`;
  }
  function playedBody(D) {
    const {going, done} = playedLists(D);
    let html = '<h2>Recently Played</h2><p class="audio-library-intro">Shiurim you have played on this device. Each device keeps its own list.</p>';
    if (!going.length && !done.length) return html + '<p class="al-played-empty">Nothing played yet on this device. A shiur you start shows here under In progress, and moves to Finished when you reach the end.</p>';
    html += `<h3 class="al-h3" id="alInProgress">In progress <span class="al-played-count">(${going.length})</span></h3>`;
    html += going.length ? `<div class="al-list al-played">${going.map(x => playedRow(x.t, x.e, false)).join('')}</div>` : '<p class="al-played-empty">Nothing in progress.</p>';
    html += `<h3 class="al-h3" id="alFinished">Finished <span class="al-played-count">(${done.length})</span></h3>`;
    html += done.length ? `<div class="al-list al-played">${done.map(x => playedRow(x.t, x.e, true)).join('')}</div>` : '<p class="al-played-empty">No finished shiurim yet.</p>';
    return html;
  }

  function home(app, D, tab, cleanup) {
    tab = TABS.some(([k]) => k === tab) ? tab : 'recent';
    let body = '';
    if (tab === 'recent') {
      body = `<h2>Recently Added Shiurim</h2><p class="audio-library-intro">The 30 most recently added shiurim, newest first. This list updates as shiurim are added.</p><div class="al-list" id="alRecent">${D.recent.map(row).join('')}</div>`;
    } else if (tab === 'played') {
      body = playedBody(D);
    } else if (tab === 'parsha') {
      body = Object.keys(CHUMASH).map(c => {
        const ps = CHUMASH[c].filter(p => D.tracks.some(t => t.parsha === p));
        if (!ps.length) return '';
        return `<h3 class="al-h3">${esc(c)}</h3><div class="al-chips">${ps.map(p => `<a class="al-chip" href="#/audio/parsha/${esc(slug(p))}">${esc(p)} <span>${D.tracks.filter(t => t.parsha === p).length}</span></a>`).join('')}</div>`;
      }).join('') + `<h3 class="al-h3">Series on the Parsha</h3><div class="al-grid">${D.series.filter(s => s.tracks.some(t => t.parsha)).map(s => seriesCard(s)).join('')}</div>`;
    } else if (tab === 'moadim') {
      body = `<div class="al-grid">${MOADIM.map(([m]) => m).filter(m => D.tracks.some(t => t.moed === m)).map(m => {
        const n = D.tracks.filter(t => t.moed === m); const sp = [...new Set(n.map(t => t.speaker))];
        return `<a class="al-card" href="#/audio/moed/${esc(slug(m))}"><h3>${esc(m)}</h3><p class="al-card-desc">${esc(sp.join(', '))}</p><p class="al-card-foot"><span>${n.length} Shiurim</span><span>View All ›</span></p></a>`;
      }).join('')}</div>`;
    } else if (tab === 'sefarim') {
      body = `<div class="al-grid">${SEFARIM.map(([s]) => s).filter(s => D.tracks.some(t => (t.sefarim || [t.sefer]).includes(s))).map(s => {
        const n = D.tracks.filter(t => (t.sefarim || [t.sefer]).includes(s));
        return `<a class="al-card" href="#/audio/sefer/${esc(slug(s))}"><h3>${esc(s)}</h3><p class="al-card-desc">${esc([...new Set(n.map(t => t.speaker))].join(', '))}</p><p class="al-card-foot"><span>${n.length} Shiurim</span><span>View All ›</span></p></a>`;
      }).join('')}</div>`;
    } else {
      body = `<div class="al-grid">${D.series.map(s => seriesCard(s)).join('')}</div>`;
    }
    app.innerHTML = `<section class="audio-library al"><p class="audio-library-eyebrow">AKIVA PUBLISHING</p><h1>Audio Shiurim</h1>
      <p class="audio-library-intro">${D.tracks.length} shiurim on Rav Tzadok HaKohen and Ishbitz–Radzin, each with its Hebrew–English transcript, headings and source footnotes.</p>
      <label class="al-search"><span class="sr-only">Search shiurim</span><input type="search" placeholder="Search by title, parsha, Yom Tov or speaker…" id="alSearch"></label>
      <nav class="al-tabs" role="tablist">${TABS.map(([k, l]) => `<a role="tab" class="al-tab" href="#/audio/${k}" aria-selected="${k === tab}">${esc(l)}</a>`).join('')}</nav>
      <div id="alBody">${body}</div></section>`;
    const input = app.querySelector('#alSearch'), box = app.querySelector('#alBody');
    input.addEventListener('input', () => {
      const q = input.value.trim().toLowerCase();
      if (!q) { box.innerHTML = body; return; }
      const hits = D.tracks.filter(t => [t.title, t.speaker, t.series, t.parsha, t.moed, t.sefer, ...(t.sefarim || [])].join(' ').toLowerCase().includes(q));
      box.innerHTML = `<p class="al-count">${hits.length} Shiurim</p><div class="al-list">${hits.slice(0, 200).map(row).join('')}</div>`;
    });
    if (tab === 'played') {
      box.addEventListener('click', e => {
        const rm = e.target.closest('[data-remove]');
        if (rm) { e.preventDefault(); playedRemove(rm.dataset.remove); body = playedBody(D); if (!input.value.trim()) box.innerHTML = body; return; }
        const go = e.target.closest('a[data-resume]');
        if (go) { try { sessionStorage.setItem(RESUME, go.closest('[data-id]').dataset.id); } catch {} }
      });
    }
    if (tab === 'recent') {
      const timer = setInterval(async () => {
        try {
          const fresh = await load();
          if (!app.contains(box)) return;
          D = fresh;
          body = `<h2>Recently Added Shiurim</h2><p class="audio-library-intro">The 30 most recently added shiurim, newest first. This list updates as shiurim are added.</p><div class="al-list" id="alRecent">${D.recent.map(row).join('')}</div>`;
          if (!input.value.trim()) box.innerHTML = body;
        } catch {} // Keep the last complete list while offline.
      }, 60000);
      cleanup.push(() => clearInterval(timer));
    }
  }

  function listPage(app, D, title, sub, tracks, back) {
    const chums = Object.keys(CHUMASH).filter(c => tracks.some(t => t.chumash === c));
    const draw = (chip, q, sort) => {
      let L = tracks.filter(t => (!chip || t.chumash === chip) && (!q || (t.title + ' ' + t.speaker).toLowerCase().includes(q)));
      L = [...L].sort((a, b) => (a.num || a.title).localeCompare(b.num || b.title, undefined, {numeric: true}) * (sort === 'old' ? 1 : -1));
      return `<p class="al-count">${L.length} Shiurim</p><div class="al-list">${L.map(t => row(t) + essayLinks(t)).join('')}</div>`;
    };
    app.innerHTML = `<section class="audio-library al"><nav class="al-crumbs"><a href="#/audio">Shiurim</a> / <span>${esc(title)}</span></nav><h1>${esc(title)}</h1>${sub ? `<p class="audio-library-intro">${esc(sub)}</p>` : ''}
      ${chums.length > 1 ? `<div class="al-chips" id="alChips"><button class="al-chip" aria-pressed="true" data-c="">All</button>${chums.map(c => `<button class="al-chip" aria-pressed="false" data-c="${esc(c)}">${esc(c)}</button>`).join('')}</div>` : ''}
      <label class="al-search"><span class="sr-only">Search</span><input type="search" id="alQ" placeholder="Search ${esc(title)}…"></label>
      <div class="al-sort">Sort: <button class="al-chip" data-s="new" aria-pressed="false">Newest</button><button class="al-chip" data-s="old" aria-pressed="true">Oldest</button></div>
      <div id="alL"></div><p><a class="al-back" href="${esc(back || '#/audio')}">← Back to Shiurim</a></p></section>`;
    let chip = '', sort = 'old'; const q = app.querySelector('#alQ'), L = app.querySelector('#alL');
    const redraw = () => { L.innerHTML = draw(chip, q.value.trim().toLowerCase(), sort); };
    app.querySelectorAll('#alChips [data-c]').forEach(b => b.addEventListener('click', () => { chip = b.dataset.c; app.querySelectorAll('#alChips [data-c]').forEach(x => x.setAttribute('aria-pressed', x === b)); redraw(); }));
    app.querySelectorAll('[data-s]').forEach(b => b.addEventListener('click', () => { sort = b.dataset.s; app.querySelectorAll('[data-s]').forEach(x => x.setAttribute('aria-pressed', x === b)); redraw(); }));
    q.addEventListener('input', redraw); redraw();
  }

  // PDF pages drawn with PDF.js, so the transcript shows inline on Android and iOS too.
  let pdfjs = null;
  async function loadPdfJs() {
    if (pdfjs) return pdfjs;
    pdfjs = await import(new URL('vendor/pdfjs/pdf.min.mjs', location.href).href);
    pdfjs.GlobalWorkerOptions.workerSrc = new URL('vendor/pdfjs/pdf.worker.min.mjs', location.href).href;
    return pdfjs;
  }
  async function showPdf(box, url, isDisposed) {
    box.innerHTML = '<p class="audio-library-status">Loading the transcript…</p>';
    try {
      const lib = await loadPdfJs(); const doc = await lib.getDocument(url).promise; if (isDisposed()) return;
      box.innerHTML = '';
      const width = Math.min(box.clientWidth || 800, 900);
      for (let i = 1; i <= doc.numPages; i++) {
        const page = await doc.getPage(i); if (isDisposed()) return;
        const v1 = page.getViewport({scale: 1}); const scale = width / v1.width; const dpr = Math.min(window.devicePixelRatio || 1, 2);
        const vp = page.getViewport({scale: scale * dpr}); const c = document.createElement('canvas');
        c.width = vp.width; c.height = vp.height; c.style.width = '100%'; c.setAttribute('aria-label', 'Transcript page ' + i);
        box.appendChild(c); await page.render({canvasContext: c.getContext('2d'), viewport: vp}).promise;
      }
    } catch {
      box.innerHTML = `<iframe src="${esc(url)}#view=FitH" title="Transcript PDF" loading="lazy"></iframe>`;
    }
  }

  function shiurPage(app, D, id, cleanup) {
    const t = D.byId.get(id);
    if (!t) { app.innerHTML = '<section class="audio-library al"><h1>Shiur not found</h1><p><a href="#/audio">Back to Shiurim</a></p></section>'; return; }
    const S = D.series.find(s => s.tracks.includes(t)); const L = S ? S.tracks : [t];
    const i = L.indexOf(t), prev = L[i - 1], next = L[i + 1];
    app.innerHTML = `<section class="audio-library al"><nav class="al-crumbs"><a href="#/audio">Shiurim</a> / <a href="#/audio/series/${esc(S?.key || '')}">${esc(t.series)}</a></nav>
      <h1 class="al-title">${esc(t.title)}</h1><p class="al-row-meta">${[t.speaker, t.parsha && 'Parshas ' + t.parsha, t.moed, t.duration].filter(Boolean).map(esc).join(' · ')}</p>
      ${t.audio ? `<div class="al-player" data-audio-id="${esc(t.id)}"><audio controls preload="none" src="${esc(t.audio)}"></audio>
        <div class="audio-library-controls"><label>Speed <select>${SPEEDS.map(n => `<option value="${n}"${n === 1 ? ' selected' : ''}>${n}×</option>`).join('')}</select></label>
        <button type="button" class="btn al-resume" hidden>Resume</button><a class="btn" href="${esc(t.audio)}?download">↓ Download audio</a></div>
        <p class="audio-library-status" role="status">Your place is saved automatically in this browser.</p></div>` : '<p class="audio-library-status">No recording for this shiur; the transcript is below.</p>'}
      ${essayLinks(t)}
      <div class="audio-library-actions">${t.pdf ? `<a class="btn" href="${esc(t.pdf)}" download>↓ Transcript PDF</a>` : ''}${t.docx ? `<a class="btn" href="${esc(t.docx)}" download>↓ Word transcript</a>` : ''}${t.sourcePdf ? `<a class="btn" href="${esc(t.sourcePdf)}" download>↓ Interlinear source PDF</a>` : ''}<button type="button" class="btn" id="alShare">Share</button></div>
      ${t.readerSources?.length ? `<nav class="al-reader-sources" aria-label="Sources in the Reader">
        <h2>Sources in the Reader</h2>
        ${t.readerSources.map(group => `<p><strong>${esc(group.name)}</strong> · ${group.refs.map(ref => `<a href="#/read/${esc(ref.replace(/ /g, '_'))}" target="_blank" rel="noopener" aria-label="${esc(ref)}">${esc(ref.slice(group.name.length + 1))}</a>`).join(' · ')}${group.note ? `<br><small>${esc(group.note)}</small>` : ''}</p>`).join('')}
      </nav>` : ''}
      ${t.pdf ? `<details class="audio-library-transcript" open><summary>Read the transcript</summary><div class="al-pdf" id="alPdf"></div></details>` : ''}
      <div class="al-pn">${prev ? `<a class="al-card" href="#/audio/shiur/${esc(prev.id)}"><p class="al-card-who">PREVIOUS</p><h3>${esc(prev.title)}</h3></a>` : '<span></span>'}${next ? `<a class="al-card" href="#/audio/shiur/${esc(next.id)}"><p class="al-card-who">NEXT</p><h3>${esc(next.title)}</h3></a>` : ''}</div>
      <p><a class="al-back" href="#/audio/series/${esc(S?.key || '')}">← Back to ${esc(t.series)}</a></p></section>`;
    let gone = false; cleanup.push(() => { gone = true; });
    app.querySelector('#alShare')?.addEventListener('click', async () => { const url = location.href; try { if (navigator.share) await navigator.share({title: t.title, url}); else { await navigator.clipboard.writeText(url); app.querySelector('#alShare').textContent = 'Link copied'; } } catch {} });
    const box = app.querySelector('#alPdf'); if (box) showPdf(box, t.pdf, () => gone);
    const el = app.querySelector('.al-player'); if (!el) return;
    const audio = el.querySelector('audio'), speed = el.querySelector('select'), resume = el.querySelector('.al-resume'), status = el.querySelector('.audio-library-status');
    const key = 'akiva.shiur.' + t.id; let pos = 0;
    try { const s = JSON.parse(localStorage.getItem(key) || '{}'); pos = Number.isFinite(s.position) ? s.position : 0; if (SPEEDS.includes(s.speed)) speed.value = String(s.speed); } catch {}
    resume.hidden = pos < 1; resume.textContent = 'Resume from ' + clock(pos);
    audio.defaultPlaybackRate = audio.playbackRate = Number(speed.value);
    let last = 0, started = false;
    const save = () => { if (!started) return; try { localStorage.setItem(key, JSON.stringify({position: audio.ended ? 0 : audio.currentTime, speed: Number(speed.value)})); } catch {} };
    speed.addEventListener('change', () => { audio.defaultPlaybackRate = audio.playbackRate = Number(speed.value); save(); });
    audio.addEventListener('play', () => { started = true; resume.hidden = true; });
    audio.addEventListener('timeupdate', () => { if (Date.now() - last > 5000) { save(); last = Date.now(); } });
    audio.addEventListener('pause', save); audio.addEventListener('error', () => { status.textContent = 'The recording could not load. Please retry or download it.'; });
    resume.addEventListener('click', async () => { const seek = () => { audio.currentTime = pos; }; if (audio.readyState >= 1) seek(); else audio.addEventListener('loadedmetadata', seek, {once: true}); try { await audio.play(); } catch {} });
    cleanup.push(trackPlay(audio, t.id));
    if (takeResume(t.id) && pos >= 1) resume.click();
    const ph = () => save(); window.addEventListener('pagehide', ph);
    cleanup.push(() => { save(); audio.pause(); window.removeEventListener('pagehide', ph); });
  }

  async function render(app, cleanupFns, rest) {
    document.title = 'Audio Shiurim · Akiva Publishing';
    const nav = document.querySelector('.topnav a[href="#/audio"]');
    if (nav) { nav.setAttribute('aria-current', 'page'); cleanupFns.push(() => nav.removeAttribute('aria-current')); }
    app.innerHTML = '<section class="audio-library"><h1>Audio Shiurim</h1><p role="status">Loading shiurim…</p></section>';
    let D;
    try { D = await load(); } catch {
      app.innerHTML = '<section class="audio-library"><h1>Audio Shiurim</h1><p>The shiurim could not load. Please check your connection.</p></section>'; return;
    }
    const [what, arg] = (rest || []).map(decodeURIComponent);
    if (what === 'shiur') return shiurPage(app, D, arg, cleanupFns);
    if (what === 'series') { const s = D.series.find(x => x.key === arg); if (s) return listPage(app, D, s.title, `${s.speaker} · ${DESC[s.title] || ''}`, s.tracks); }
    if (what === 'parsha') { const p = Object.values(CHUMASH).flat().find(x => slug(x) === arg); if (p) return listPage(app, D, 'Parshas ' + p, 'Every speaker’s shiurim on this parsha.', D.tracks.filter(t => t.parsha === p), '#/audio/parsha'); }
    if (what === 'moed') { const m = MOADIM.find(([x]) => slug(x) === arg); if (m) return listPage(app, D, m[0], 'Shiurim for this Yom Tov and season, from every speaker.', D.tracks.filter(t => t.moed === m[0]), '#/audio/moadim'); }
    if (what === 'sefer') { const s = SEFARIM.find(([x]) => slug(x) === arg); if (s) return listPage(app, D, s[0], 'Shiurim on this sefer, from every speaker.', D.tracks.filter(t => (t.sefarim || [t.sefer]).includes(s[0])), '#/audio/sefarim'); }
    return home(app, D, what, cleanupFns);
  }
  window.AkivaAudioLibrary = {render, load, showPdf, recentTracks, trackPlay};
})();
