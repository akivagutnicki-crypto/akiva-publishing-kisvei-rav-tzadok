/* The Shas & Halachah Library's layout in the Rav Tzadok reader (December 2026). Runs last inside the reader's own
   script and uses its functions; it changes no text, note or link. History and bookmarks stay on this device. */
(() => {
  'use strict';
  const D = document, root = D.documentElement; root.classList.add('nl');
  const el = (h) => { const t = D.createElement('template'); t.innerHTML = h.trim(); return t.content.firstElementChild; };
  const header = D.querySelector('header.top'), appEl = D.getElementById('app'), search = D.getElementById('searchForm');
  const WORKS = [['Peri Tzadik', 'Rav Tzadok on the parsha and Yamim Tovim'], ['Tzidkat HaTzadik', 'His foundational teachings, in 264 simanim'], ['Resisei Layla', 'Night, exile and the hidden light'], ['Dover Tzedek', 'On Shas, mitzvos and the parsha'], ['Mei HaShiloach', 'R’ Mordechai Yosef of Izhbitz'], ['Beit Yaakov on Torah', 'R’ Yaakov of Izhbitz–Radzin']];
  // once: open in the paragraph interlinear, and start the history from the places already remembered
  if (!store.get('nl1', false)) {
    prefs.layout = 'flow'; store.set('layout', 'flow'); store.set('nl1', true);
    if (!store.get('history', []).length) store.set('history', store.get('recent', []).map(r => ({ ref: r.ref, seg: '', book: r.book, t: r.displayTitle || r.ref, he: r.heRef || '', at: 0 })));
  }
  // day and night only, in the Shas & Halachah Library's colors: a device that kept the old parchment opens in day
  if (prefs.theme !== 'dark' && prefs.theme !== 'light') { prefs.theme = 'light'; store.set('theme', 'light'); applyTheme(); }
  /* ---------- frame ---------- */
  const side = el(`<aside class="nl-side" aria-label="Library navigation"><a class="nl-brand" href="#/" aria-label="Akiva Publishing, library home"><span class="nl-mark" aria-hidden="true">ע</span><span><span class="nl-b1">AKIVA</span><span class="nl-b2">PUBLISHING</span></span></a>
   <button class="nl-x" type="button" aria-label="Close">✕</button>
   <div class="nl-pick" role="tablist" aria-label="Library or menu"><button type="button" role="tab" id="nlTabBooks" data-t="books" aria-controls="nlBooks">Sefarim</button><button type="button" role="tab" id="nlTabMenu" data-t="menu" aria-controls="nlMenu">Menu</button></div>
   <nav class="nl-nav" id="nlMenu" aria-label="Menu"><a href="#/" data-n="home"><span>▤</span>Library</a><a href="#/mafteach" data-n="mafteach"><span>☰</span>Mafteach</a><a href="#/audio" data-n="audio"><span>♪</span>Audio</a><a href="blog/"><span>✦</span>Weekly Torah</a><a href="../"><span>❏</span>Our books</a><a href="#/history" data-n="history"><span>◷</span>Reading history</a><a href="#/bookmarks" data-n="bookmarks"><span>☆</span>My bookmarks</a><a href="#/downloads" data-n="downloads"><span>↓</span>Downloads</a><a href="../#method"><span>ⓘ</span>About</a><a href="#/support" data-n="support"><span>♥</span>Support</a><a href="#" id="nlShare"><span>↗</span>Share</a></nav>
   <div class="nl-books" id="nlBooks"><div class="nl-slot"></div><div class="nl-groups" id="nlGroups" role="group" aria-label="Which sefarim"></div><button class="nl-all" id="nlAll" type="button" hidden>‹ All sefarim</button><div class="nl-open" id="nlListKick" hidden></div><input class="nl-find" id="nlFind" type="search" placeholder="Find in this sefer…" aria-label="Find in this sefer" autocomplete="off" hidden><div class="nl-list" id="nlList" tabindex="-1"></div></div></aside>`);
  const frame = el('<div class="nl-app"></div>'), main = el('<div class="nl-main"></div>'), scrim = el('<div class="nl-scrim"></div>');
  header.before(frame); main.append(header, appEl); frame.append(side, main); D.body.append(scrim);
  side.querySelector('.nl-slot').replaceWith(search);
  const menu = el('<button class="nl-btn" type="button" aria-label="Menu">☰</button>'), crumbs = el('<nav class="nl-crumbs" aria-label="Where you are"></nav>'), ctl = el(`<div class="nl-ctl"><select id="nlSec" aria-label="Go to a section" hidden></select><select id="nlPar" aria-label="Go to a paragraph" hidden></select><span class="nl-tgl" role="group" aria-label="Language"><button data-l="he" title="Hebrew only" aria-label="Hebrew only">עב</button><button data-l="bi" title="Hebrew and English" aria-label="Hebrew and English">עב·EN</button><button data-l="en" title="English only" aria-label="English only">EN</button></span><span class="nl-tgl fs" role="group" aria-label="Text size"><button data-s="-1" aria-label="Smaller text">A−</button><button data-s="1" aria-label="Larger text">A+</button></span><button class="nl-btn" id="nlTheme" type="button" aria-label="Day or night"></button></div>`);
  header.prepend(menu, crumbs, ctl);
  const small = () => matchMedia('(max-width:860px),(max-width:1100px) and (orientation:portrait),(max-height:560px)').matches;
  const closeNav = () => { side.classList.remove('open'); scrim.classList.remove('on'); };
  // two full-height views in one panel: the sefarim (always first) and the menu
  const pick = t => { side.dataset.tab = t; side.querySelectorAll('.nl-pick button').forEach(b => { const on = b.dataset.t === t; b.classList.toggle('on', on); b.setAttribute('aria-selected', on); b.tabIndex = on ? 0 : -1; }); if (t === 'books') requestAnimationFrame(() => markCurrent()); };
  side.querySelector('.nl-pick').addEventListener('click', e => { const b = e.target.closest('button'); if (b) pick(b.dataset.t); });
  side.querySelector('.nl-pick').addEventListener('keydown', e => { if (e.key !== 'ArrowLeft' && e.key !== 'ArrowRight') return; pick(side.dataset.tab === 'books' ? 'menu' : 'books'); side.querySelector('.nl-pick .on').focus(); });
  side.querySelector('.nl-x').onclick = () => { closeNav(); menu.focus(); };
  menu.onclick = () => { if (small()) { pick('books'); side.classList.add('open'); scrim.classList.add('on'); } else { frame.classList.toggle('nav-off'); store.set('nlNavOff', frame.classList.contains('nav-off')); } };
  D.getElementById('nlShare').onclick = e => { e.preventDefault(); const b = D.getElementById('akivaShareButton'); if (b) { e.stopPropagation(); closeNav(); b.click(); } else location.hash = '#/install'; };
  scrim.onclick = closeNav; side.addEventListener('click', e => { if (e.target.closest('a')) closeNav(); });
  if (store.get('nlNavOff', false)) frame.classList.add('nav-off');
  D.addEventListener('keydown', e => { if (e.key !== 'Escape') return; closeNav(); if (!D.getElementById('noteDialog')?.open && D.body.classList.contains('panel-open')) closePanel(); });
  /* ---------- settings ---------- */
  const NEXT = { light: 'dark', dark: 'light' }, ICONS = { light: '☀', dark: '☾' };
  function sync() {
    ctl.querySelectorAll('[data-l]').forEach(b => { b.classList.toggle('on', b.dataset.l === prefs.lang); b.setAttribute('aria-pressed', b.dataset.l === prefs.lang); });
    D.querySelectorAll('.nl-tabs [data-v]').forEach(b => { b.classList.toggle('on', b.dataset.v === prefs.layout); b.setAttribute('aria-pressed', b.dataset.v === prefs.layout); });
    const n = NEXT[prefs.theme] || 'dark', tb = D.getElementById('nlTheme'); tb.textContent = ICONS[n]; tb.title = tb.ariaLabel = n === 'dark' ? 'Night mode' : 'Day mode';
  }
  const setPref = (k, v) => { prefs[k] = v; store.set(k, v); applyTheme(); syncPrefs(); };
  const baseSync = syncPrefs; syncPrefs = function () { baseSync(); sync(); };
  ctl.addEventListener('click', e => { const b = e.target.closest('button'); if (!b) return;
    if (b.dataset.l) setPref('lang', b.dataset.l); else if (b.dataset.s) setPref('fs', Math.min(1.6, Math.max(.8, +(prefs.fs + .1 * b.dataset.s).toFixed(2)))); else if (b.id === 'nlTheme') setPref('theme', NEXT[prefs.theme] || 'dark'); });
  /* ---------- side list: the sefarim, or the sections of the open sefer ---------- */
  const list = D.getElementById('nlList'), groupsEl = D.getElementById('nlGroups'), find = D.getElementById('nlFind'), kick = D.getElementById('nlListKick');
  let group = store.get('nlGroup', GROUPS[0].id), listFor = '', secs = [];
  const filter = () => { const q = find.value.trim().toLowerCase(); const num = /^[\d:]+$/.test(q) && !!(listFor); list.querySelectorAll('a').forEach(a => { const ref = (a.dataset.ref || '').toLowerCase(); a.hidden = !!q && !(num ? ref.match(/\d+(?::\d+)*$/)?.[0].split(':').some((x, i, all) => x === q || all.join(':') === q) : a.textContent.toLowerCase().includes(q) || ref.includes(q)); }); list.scrollTop = 0; list.querySelectorAll('.g').forEach(g => { g.hidden = !!q; }); };
  find.oninput = filter;
  const all = D.getElementById('nlAll'), slotSearch = side.querySelector('.search');
  const view = inBook => { groupsEl.hidden = slotSearch.hidden = inBook; all.hidden = kick.hidden = find.hidden = !inBook; };
  const openBook = () => { const h = location.hash.replace(/^#\/?/, ''); return h.startsWith('book/') ? fromHash(h.slice(5).split('?')[0]) : h.startsWith('read/') ? R?.sections.find(s => s.sectionRef === R.current)?.book : ''; };
  let browsing = false;                                        // "All sefarim" was chosen while a sefer is open
  all.onclick = () => { const t = openBook(), g = t && localBook(t)?.group; if (g && GROUPS.some(x => x.id === g)) group = t === 'Machshavot Charutz' ? GROUPS[0].id : g; browsing = true; showBooks(); list.querySelector('a.on')?.scrollIntoView({ block: 'center' }); };
  function showBooks() {
    listFor = ''; secs = []; view(false); find.value = '';
    const count = id => [...CATALOG, ...REMOTE.filter(r => !localBook(r.title))].filter(b => (b.title === 'Machshavot Charutz' ? GROUPS[0].id : b.group) === id).length;
    groupsEl.innerHTML = GROUPS.map(g => `<button type="button" data-g="${esc(g.id)}" class="${g.id === group ? 'on' : ''}">${g.id === 'Izhbitz' ? 'Izhbitz–Radzin' : g.id === 'Maharal' ? 'Maharal' : g.id === 'Rabbeinu Tam' ? 'Rabbeinu Tam' : 'Rav Tzadok'} <small>${count(g.id)}</small></button>`).join('');
    const books = [...CATALOG, ...REMOTE.filter(r => !localBook(r.title))].map(b => ({ ...b, group: b.title === 'Machshavot Charutz' ? GROUPS[0].id : b.group })).filter(b => b.group === group).sort((x, y) => (ORDER.indexOf(x.title) + 1 || 99) - (ORDER.indexOf(y.title) + 1 || 99));
    list.classList.add('books'); list.innerHTML = books.map(b => `<a href="#/book/${toHash(b.title)}" class="${b.title === openBook() ? 'on' : ''}"><b>${esc(b.title)}</b><i lang="he">${esc(b.he)}</i></a>`).join(''); list.scrollTop = 0;
  }
  groupsEl.onclick = e => { const b = e.target.closest('button'); if (b) { group = b.dataset.g; store.set('nlGroup', group); showBooks(); } };
  async function showSections(title) {
    if (listFor === title || browsing) return; const lb = localBook(title); if (!lb) return showBooks();
    listFor = title; let toc; try { toc = await loadToc(lb.slug); } catch { listFor = ''; return; } if (listFor !== title) return;
    view(true); list.classList.remove('books'); kick.textContent = title; find.value = ''; secs = []; let html = '', last = '';
    const walk = (n, parent) => { if (n.children) return n.children.forEach(c => walk(c, n.children.length > 1 ? n.en || parent : '')); for (const a of sectionsOf(n)) { const ref = secRefOf(n, a); if (!ref) continue; secs.push(ref);
      if (parent && parent !== last && parent !== title) { html += `<div class="g">${esc(parent)}</div>`; } last = parent;
      const one = sectionsOf(n).length === 1, no = one && n.en && !/\d/.test(n.en) && ref.startsWith(title + ' ') && ref.slice(title.length).match(/^ (\d+)$/)?.[1]; html += `<a href="#/read/${toHash(ref)}" data-ref="${esc(ref)}"${no ? ' class="numbered"' : ''}>${no ? `<b class="no">${no}</b>` : ''}${no ? '<span>' : ''}${esc(one && n.en && !/^\d+$/.test(n.en) ? n.en : ref.replace(title, '').replace(/^[, ]+/, '') || title)}${one && n.he ? `<i lang="he">${esc(n.he)}</i>` : ''}${no ? '</span>' : ''}</a>`; } };
    walk(toc.toc, ''); list.innerHTML = html; markCurrent();
    const s = D.getElementById('nlSec'); s.innerHTML = secs.map(r => `<option value="${esc(r)}">${esc(r.replace(title, '').replace(/^[, ]+/, '') || title)}</option>`).join(''); s.hidden = secs.length < 2; if (R?.current) s.value = R.current;
  }
  D.getElementById('nlSec').onchange = e => { location.hash = '#/read/' + toHash(e.target.value); };
  D.getElementById('nlPar').onchange = e => { const x = [...D.querySelectorAll('#text .seg')].find(s => s.dataset.ref === e.target.value); if (x) { x.scrollIntoView({ block: 'center' }); x.classList.add('flash'); setTimeout(() => x.classList.remove('flash'), 1800); } };
  function markCurrent() { const cur = R?.current; list.querySelectorAll('a.on').forEach(a => a.classList.remove('on')); const a = cur && [...list.querySelectorAll('a')].find(x => x.dataset.ref === cur); if (a) { a.classList.add('on'); list.scrollTop = a.offsetTop - list.clientHeight / 3; } }
  /* ---------- history, bookmarks, last place ---------- */
  const hist = () => store.get('history', []), marks = () => store.get('bookmarks', []);
  function remember(ref, seg) {
    const d = R?.sections.find(s => s.sectionRef === ref); if (!d) return; const h = hist().filter(x => x.ref !== ref), old = hist().find(x => x.ref === ref);
    h.unshift({ ref, seg: seg || old?.seg || '', book: d.book, t: d.displayTitle || ref, he: d.heRef || '', at: Date.now() }); store.set('history', h.slice(0, 200));
  }
  const when = t => !t ? '' : new Date(t).toLocaleString([], { month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit' });
  const go = x => `<a href="#/read/${toHash(x.ref)}" data-seg="${esc(x.seg || '')}">`;
  function listPage(kind) {
    const items = kind === 'history' ? hist() : marks(), name = kind === 'history' ? 'Reading history' : 'My bookmarks'; D.title = name + ' · Rav Tzadok Library';
    appEl.innerHTML = `<div class="page"><div class="nl-kick">On this device</div><h1 class="nl-h1">${name}</h1>${items.length ? `<div class="nl-hist">${items.map(x => `${go(x)}<div><div class="nl-kick">${esc(x.book || '')}</div><div class="t">${esc(x.t)}</div><div lang="he" class="he" style="text-align:left">${esc(x.he)}</div></div><div class="d">${esc(when(x.at))}</div></a>`).join('')}</div><p><button type="button" class="btn" id="nlClear">Clear this list</button></p>` : `<p>${kind === 'history' ? 'Nothing read yet.' : 'Tap ☆ on any page to bookmark it.'}</p>`}</div>`;
    const c = D.getElementById('nlClear'); if (c) c.onclick = () => { store.set(kind, []); listPage(kind); };
  }
  let resume = '';                                             // the paragraph to return to, set by a tap on a history link
  D.addEventListener('click', e => { const a = e.target.closest('a[data-seg]'); if (a) resume = a.dataset.seg; });
  /* ---------- home ---------- */
  const baseHome = renderHome;
  renderHome = async function () {
    const k = location.hash.replace(/^#\/?/, '').split(/[?/]/)[0]; if (k === 'history' || k === 'bookmarks') { await catalogReady; return listPage(k); }
    await baseHome(); const grid = appEl.querySelector('.home-grid'); if (!grid || grid.querySelector('.nl-hero')) return;
    const last = hist()[0], books = WORKS.map(([t, d]) => { const b = localBook(t) || REMOTE.find(r => r.title === t); return b ? `<a href="#/book/${toHash(t)}"><b>${esc(t)}</b><i lang="he">${esc(b.he)}</i><small>${esc(d)}</small></a>` : ''; }).join('');
    grid.prepend(el(`<section class="nl-hero"><div><div class="k">● Kisvei Rav Tzadok and Izhbitz–Radzin</div><h1>The Rav Tzadok Library</h1><div class="h" lang="he">כתבי רבי צדוק הכהן מלובלין</div><p>Read Rav Tzadok HaKohen and the masters of Izhbitz and Radzin phrase by phrase, with every source beside the text. Tap a note, a source or a parallel and it opens next to what you are learning.</p><a class="b" href="#/read/${toHash('Tzidkat HaTzadik 1')}">Begin learning</a><a class="b o" href="#/mafteach">HaMafteach ›</a><a class="b o" href="#/audio">Shiurim ›</a></div><div class="nl-works">${books}</div></section>`));
    if (last) grid.querySelector('.nl-hero').after(el(`<section class="nl-resume"><div><div class="nl-kick">Continue where you left off</div><div class="t">${esc(last.t)}</div><div class="d">${last.seg ? 'Paragraph ' + esc(last.seg.split(':').pop()) + ' · ' : ''}${esc(when(last.at))}</div></div>${go(last).replace('<a', '<a class="btn primary"')}Continue ›</a></section>`));
  };
  /* ---------- reader ---------- */
  const shortTitle = d => { const t = d.displayTitle || d.sectionRef; return t.startsWith(d.book) ? t.slice(d.book.length).replace(/^[, ]+/, '') || d.book : t; };
  const headTitle = d => { const t = shortTitle(d); return /^[\d:]+$/.test(t) ? d.book + ' ' + t : t; };
  const LAY = [['flow', 'Paragraph'], ['inter', 'Interlinear'], ['stack', 'Stacked'], ['side', 'Side by side']];
  let sideFor = '';
  function chrome(ref) {
    const d = R.sections.find(s => s.sectionRef === ref), textEl = D.getElementById('text'); if (!d || !textEl) return; const col = textEl.closest('.textcol');
    if (!col.querySelector('.nl-rhead')) {
      textEl.before(el('<div class="nl-top"></div>')); const cols = el('<div class="nl-cols"></div>'); textEl.before(cols); cols.append(textEl, el('<aside class="nl-sidecol" aria-label="Parallels and sources of this page"></aside>')); sideFor = '';
      col.querySelector('.nl-top').innerHTML = `<a class="nl-back" href="#/book/${toHash(d.book)}">← ${esc(d.book)}</a><div class="nl-rhead"><div><div class="nl-kick"></div><h1></h1><div class="h" lang="he"></div></div><button class="nl-btn" id="nlStar" type="button" aria-label="Bookmark this page">☆</button></div>`;
      col.querySelector('.nl-top').after(el(`<div class="nl-tabs" role="group" aria-label="Reading layout">${LAY.map(([v, t]) => `<button type="button" data-v="${v}">${t}</button>`).join('')}<a href="#" id="nlPrev">← Previous</a><a href="#" id="nlNext">Next →</a></div>`));
      col.querySelector('.nl-tabs').onclick = e => { const b = e.target.closest('button'); if (b) { if (prefs.lang !== 'bi') prefs.lang = 'bi', store.set('lang', 'bi'); setPref('layout', b.dataset.v); } if (e.target.id === 'nlPrev' || e.target.id === 'nlNext') { e.preventDefault(); D.getElementById(e.target.id === 'nlPrev' ? 'prevBtn' : 'nextBtn').click(); } };
      D.getElementById('nlStar').onclick = () => { const cur = R.current, c = R.sections.find(s => s.sectionRef === cur); let m = marks(); const had = m.some(x => x.ref === cur); m = m.filter(x => x.ref !== cur); if (!had) m.unshift({ ref: cur, book: c.book, t: c.displayTitle || cur, he: c.heRef || '', at: Date.now() }); store.set('bookmarks', m); star(); toast(had ? 'Bookmark removed' : 'Bookmarked'); };
      sync();
    }
    const g = GROUPS.find(x => x.id === localBook(d.book)?.group);
    col.querySelector('.nl-rhead .nl-kick').textContent = [g ? (g.id === 'Izhbitz' ? 'Izhbitz–Radzin' : g.id === 'Maharal' ? 'Maharal of Prague' : g.id === 'Rabbeinu Tam' ? 'Rabbeinu Tam' : 'Rav Tzadok HaKohen') : 'Source', d.book].join(' · ');
    col.querySelector('.nl-rhead h1').textContent = headTitle(d); col.querySelector('.nl-rhead .h').textContent = d.heRef || ''; star();
    crumbs.innerHTML = `<a href="#/">Library</a><b>/</b><a href="#/book/${toHash(d.book)}">${esc(d.book)}</a><b>/</b>${esc(shortTitle(d))}`;
    const s = D.getElementById('nlSec'); if (listFor === d.book) s.value = ref; markCurrent(); showSections(d.book);
    const segs = [...D.querySelectorAll(`#text .sec[data-ref="${CSS.escape(ref)}"] .seg`)], p = D.getElementById('nlPar'); p.innerHTML = '<option value="">Paragraph</option>' + segs.map((x, i) => `<option value="${esc(x.dataset.ref)}">${esc(x.querySelector('.num')?.dataset.n || i + 1)}</option>`).join(''); p.hidden = segs.length < 2;
    sideCol(ref);
  }
  const star = () => { const b = D.getElementById('nlStar'); if (b) { const on = marks().some(x => x.ref === R.current); b.textContent = on ? '★' : '☆'; b.setAttribute('aria-pressed', on); } };
  async function sideCol(ref) {
    const c = D.querySelector('.nl-sidecol'); if (!c || sideFor === ref || !window.AkivaMafteach?.panelTab || !matchMedia('(min-width:1101px)').matches) return; sideFor = ref;
    c.innerHTML = '<div class="nl-kick">Parallels and sources</div><p style="color:var(--muted);line-height:1.55;margin:0 0 6px">Tap one and it opens beside the text. Tap a note number for its note.</p><div class="b"></div>';
    await window.AkivaMafteach.panelTab(ref, c.querySelector('.b'), { toHash, esc, sectionRef: ref, alive: () => sideFor === ref && c.isConnected });
  }
  const baseTitle = updateTitle;
  updateTitle = function (ref) {
    baseTitle(ref); chrome(ref); remember(ref);
    if (resume) { const id = resume; resume = ''; requestAnimationFrame(() => { const x = [...D.querySelectorAll('#text .seg')].find(s => s.dataset.ref === id); if (x) { x.scrollIntoView({ block: 'center' }); x.classList.add('flash'); setTimeout(() => x.classList.remove('flash'), 1800); } }); }
  };
  let tick; addEventListener('scroll', () => { clearTimeout(tick); tick = setTimeout(() => { if (!/^#\/read\//.test(location.hash) || !R?.current) return; const line = innerHeight * .3; let cur = null; for (const s of D.querySelectorAll('#text .seg')) { if (s.getBoundingClientRect().top < line) cur = s; else break; } if (cur) remember(cur.closest('.sec').dataset.ref, cur.dataset.ref); }, 350); }, { passive: true });
  // a note opens as a card in every layout, not inside the text
  D.addEventListener('click', e => {
    const m = e.target.closest?.('#text .footnote-marker'); if (!m) return;
    const box = m.dataset.fn ? (m.dataset.scope === 'ph' ? m.closest('.ph') : m.closest('.seg')?.querySelector('.segment-annotations')) : null;
    const note = m.dataset.fn ? box?.querySelector(m.dataset.noteKey ? `.reader-footnote[data-note-key="${CSS.escape(m.dataset.noteKey)}"]` : `.reader-footnote[data-fn="${CSS.escape(m.dataset.fn)}"]`) : m.nextElementSibling;
    if (!note || !note.classList.contains('footnote')) return; e.preventDefault(); e.stopPropagation(); openNoteDialog(note);
  }, true);
  /* ---------- panel ---------- */
  const baseOpen = openPanel; openPanel = function (ref, tab) { const r = baseOpen(ref, tab), t = D.querySelector('#panel .panel-head .ttl'); if (t) { const w = el('<div><div class="nl-kick"></div></div>'); w.firstChild.textContent = tab === 'source' ? 'Source' : 'Connections'; t.before(w); w.append(t); } return r; };
  /* ---------- each page ---------- */
  const NAMES = { mafteach: 'Mafteach', shiur: 'Shiur builder', audio: 'Audio', history: 'Reading history', bookmarks: 'My bookmarks', downloads: 'Downloads', support: 'Support', install: 'The app' };
  async function page() {
    closeNav(); browsing = false;
    const h = location.hash.replace(/^#\/?/, ''), k = h.split(/[?/]/)[0]; side.querySelectorAll('.nl-nav a').forEach(a => a.classList.toggle('on', a.dataset.n === (k in NAMES ? (k === 'shiur' ? 'mafteach' : k) : 'home')));
    if (k !== 'read') { D.getElementById('nlSec').hidden = D.getElementById('nlPar').hidden = true; await catalogReady; if (k === 'book') { const t = fromHash(h.slice(5).split('?')[0]); crumbs.innerHTML = `<a href="#/">Library</a><b>/</b>${esc(t)}`; showSections(t).then(() => { D.getElementById('nlSec').hidden = true; }); } else { crumbs.innerHTML = NAMES[k] ? `<a href="#/">Library</a><b>/</b>${NAMES[k]}` : 'Library'; showBooks(); } }
    else { D.getElementById('nlSec').hidden = secs.length < 2; const r = fromHash(h.slice(5).split('?')[0]); if (r && !(R?.current && r.startsWith(R.current))) crumbs.innerHTML = `<a href="#/">Library</a><b>/</b>${esc(r)}`; }
    sync();
  }
  list.addEventListener('click', e => { if (e.target.closest('a')) browsing = false; });      // the open sefer again brings its contents back
  pick('books'); addEventListener('hashchange', page); page();
  route();                                                     // draw the first page again, now in this layout
})();

/* Hebrew font choice for the reader: Frank Ruhl (default), David, Noto Serif Hebrew, Rashi script, Heebo or Rubik.
   A small menu beside the text-size buttons; the choice is remembered on this device and loaded from Google Fonts only when picked. */
(() => {
  const FONTS = [
    ['frank', 'Frank Ruhl', '"Frank Ruhl Libre","Noto Serif Hebrew","Times New Roman",serif', 'Frank+Ruhl+Libre:wght@400;500;700'],
    ['david', 'David', '"David Libre","David","Noto Serif Hebrew",serif', 'David+Libre:wght@400;500;700'],
    ['noto', 'Noto Serif Hebrew', '"Noto Serif Hebrew","Frank Ruhl Libre",serif', 'Noto+Serif+Hebrew:wght@400;500;700'],
    ['rashi', 'Rashi script (כתב רש״י)', '"Noto Rashi Hebrew","Frank Ruhl Libre",serif', 'Noto+Rashi+Hebrew:wght@400;500;700'],
    ['heebo', 'Heebo (sans)', '"Heebo","Noto Sans Hebrew",sans-serif', 'Heebo:wght@400;500;700'],
    ['rubik', 'Rubik (sans)', '"Rubik","Noto Sans Hebrew",sans-serif', 'Rubik:wght@400;500;700'],
  ];
  const KEY = 'akiva:hefont';
  const get = () => { try { return localStorage.getItem(KEY) || 'frank'; } catch { return 'frank'; } };
  const loaded = new Set(['frank']);
  function apply(id) {
    const f = FONTS.find(x => x[0] === id) || FONTS[0];
    if (!loaded.has(f[0])) { loaded.add(f[0]); const l = document.createElement('link'); l.rel = 'stylesheet'; l.href = 'https://fonts.googleapis.com/css2?family=' + f[3] + '&display=swap'; document.head.appendChild(l); }
    for (const el of [document.documentElement, document.body, ...document.querySelectorAll('.nl')]) if (el) el.style.setProperty('--he', f[2]);
    document.querySelectorAll('select.hefont').forEach(s => { s.value = f[0]; });
  }
  function place() {
    const host = document.querySelector('.tgl.fs, .nl-tgl.fs'); if (!host || host.parentElement.querySelector('select.hefont')) return;
    const s = document.createElement('select'); s.className = 'hefont'; s.title = 'Hebrew font'; s.setAttribute('aria-label', 'Hebrew font');
    s.innerHTML = FONTS.map(f => `<option value="${f[0]}">א ${f[1]}</option>`).join('');
    s.value = get(); s.addEventListener('change', () => { try { localStorage.setItem(KEY, s.value); } catch {} apply(s.value); });
    host.insertAdjacentElement('afterend', s);
  }
  const st = document.createElement('style');
  st.textContent = 'select.hefont{height:34px;border:1px solid var(--line,#d9d6cc);border-radius:10px;background:var(--panel,var(--card,#fff));color:var(--ink,#222);padding:0 8px;margin:0 6px;font:14px var(--ui,var(--sans,system-ui));max-width:12.5em;cursor:pointer}@media (max-width:700px){select.hefont{max-width:7.5em;margin:0 3px}}';
  document.head.appendChild(st);
  const go = () => { apply(get()); place(); };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', go); else go();
  new MutationObserver(() => { place(); if (get() !== 'frank') { const b = document.body; if (b && !b.style.getPropertyValue('--he')) apply(get()); } }).observe(document.documentElement, { childList: true, subtree: true });
})();
