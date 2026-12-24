/* The bar across the top (site-bar.css): turns Weekly Torah and Audio into lists that open by tap or keyboard, the newest
   first, filled from what the site already lists (the Weekly Torah page and the Audio catalog). Loaded with "defer". */
(() => {
  'use strict';
  const D = document, bar = D.getElementById('siteBar'); if (!bar) return;
  const ROOT = new URL('.', D.currentScript.src).href, reader = !!D.getElementById('app');
  const esc = v => String(v ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const slug = s => String(s).toLowerCase().normalize('NFKD').replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
  const inLib = h => reader ? h : ROOT + h;                        // "#/audio" inside the reader, the full address elsewhere
  const items = bar.querySelector('.sb-items'), menu = bar.querySelector('.sb-menu');
  const folded = () => getComputedStyle(menu).display !== 'none';
  const text = r => { if (!r.ok) throw Error(r.status); return r.text(); }, json = r => { if (!r.ok) throw Error(r.status); return r.json(); };

  /* ---------- Weekly Torah: the page's own cards, with the essays only the reader's list has ---------- */
  async function weekly() {
    const [page, data] = await Promise.all([fetch(ROOT + 'blog/').then(text), fetch(ROOT + 'blog-data.json').then(json).catch(() => ({ posts: [] }))]);
    const list = new Map(), day = s => { const t = Date.parse(s); return Number.isNaN(t) ? 0 : t; };
    const add = (path, title, when, label) => { const p = path.replace(/^blog\//, '').replace(/\/?$/, '/'); if (!list.has(p) && !p.includes('newsletter')) list.set(p, { p, title, when: day(when), label }); };
    new DOMParser().parseFromString(page, 'text/html').querySelectorAll('article.card').forEach(c => {
      const a = c.querySelector('h2 a[href]') || c.querySelector('a.btn[href$="/"]'), h = c.querySelector('h2'), e = (c.querySelector('.eyebrow')?.textContent || '').split('·').map(x => x.trim());
      if (!a || !h || /^(?:https?:|\.\.|#)/.test(a.getAttribute('href'))) return;
      const dated = e.find(x => day(x)), about = e.find(x => /^(?:parshas|parashat|chanukah|purim|pesach|shavuos|sukkos|rosh|yom|yahrzeit)/i.test(x)) || e.find(x => x !== dated) || '';
      add(a.getAttribute('href'), h.textContent.trim(), dated, about.replace(/^Parshas\s+/i, '').replace(/\s+57\d\d.*$/, ''));
    });
    for (const p of data.posts || []) if (p.status === 'published' && !/weekly-feature$/.test(p.slug)) add(p.url || p.slug, p.title, p.publishedAt, String((p.tags || [])[0] || '').replace(/^Parshas\s+/i, ''));
    const all = [...list.values()].sort((x, y) => y.when - x.when), one = (x, first) => `<a href="${esc(ROOT + 'blog/' + x.p)}"${first ? ' class="new"' : ''}>${first ? '<small>Newest</small>' : ''}<b>${esc(x.label || x.title)}</b>${x.label ? `<small>${esc(x.title)}</small>` : ''}</a>`;
    if (!all.length) throw Error('none');
    return one(all[0], true) + all.slice(1, 7).map(x => one(x)).join('');
  }
  /* ---------- Audio: the newest shiur, then the sefarim ---------- */
  const SEFARIM = [['Divrei Sofrim', /divrei so/i], ['Dover Tzedek', /dover tzedek/i], ['Tzidkas HaTzaddik', /tzidkas/i], ['Resisei Laylah', /resisei|risesai/i], ['Machshavos Charutz', /machshavos/i], ['Kometz HaMinchah', /kometz/i], ['Divrei Chalomos', /divrei chalomos/i], ['Sod Yesharim', /sod yesharim/i], ['Mei HaShiloach', /mei hashiloach/i], ['Pri Tzaddik', /pri tzad/i], ['Reb Leibele Eiger', /leibele|leibel eiger/i], ['Sefer HaZichronos', /zichronos/i]];
  async function shiurim() {
    if (window.AkivaAudioLibrary?.load) { const d = await window.AkivaAudioLibrary.load(); return { tracks: d.tracks, newest: d.recent[0] }; }
    const [a, b] = await Promise.all([fetch(ROOT + 'audio/shiurim-transcripts.json').then(json), fetch(ROOT + 'audio/catalog.json').then(json)]);     // on a Weekly Torah page: the same two lists
    const tracks = [...a, ...b.tracks].map(t => ({ ...t, sefarim: t.sefarim?.length ? t.sefarim : [(SEFARIM.find(([, re]) => re.test(t.title + ' ' + t.series)) || [])[0]].filter(Boolean) }));
    const id = (b.additionOrder || []).at(-1); return { tracks, newest: tracks.find(t => t.id === id) || b.tracks.at(-1) };
  }
  const audioLinks = `<div class="sb-kick">More ways to browse</div><div class="sb-two"><a href="${inLib('#/audio/parsha')}">By parsha</a><a href="${inLib('#/audio/moadim')}">Yamim Tovim</a><a href="${inLib('#/audio/speakers')}">By speaker</a><a href="${inLib('#/audio/recent')}">Recently added</a></div>`;
  async function audio() {
    const { tracks, newest } = await shiurim(), n = new Map(); for (const t of tracks) for (const s of t.sefarim || []) n.set(s, (n.get(s) || 0) + 1);
    return `<a class="new" href="${esc(inLib('#/audio/shiur/' + newest.id))}"><small>Newest</small><b>${esc(newest.title)}</b><small>${esc([newest.speaker, newest.duration].filter(Boolean).join(' · '))}</small></a>
      <div class="sb-kick">By sefer</div><div class="sb-two">${[...n].sort((x, y) => y[1] - x[1]).map(([s, c]) => `<a href="${esc(inLib('#/audio/sefer/' + slug(s)))}">${esc(s)}<span>${c}</span></a>`).join('')}</div>` + audioLinks;
  }

  /* ---------- the two lists ---------- */
  const groups = [['weekly', weekly, ROOT + 'blog/', 'See all Weekly Torah', ''], ['audio', audio, inLib('#/audio'), 'See all audio', audioLinks]].map(([key, fill, href, all, plain]) => {
    const link = items.querySelector(`[data-n="${key}"]`), box = D.createElement('div'), b = D.createElement('button'), drop = D.createElement('div');
    box.className = 'sb-group'; b.type = 'button'; b.className = link.className; b.dataset.n = key; b.textContent = link.textContent; b.setAttribute('aria-expanded', 'false'); b.setAttribute('aria-controls', drop.id = 'sb-' + key); drop.className = 'sb-drop'; drop.hidden = true;
    link.replaceWith(box); box.append(b, drop);
    const g = { b, drop, at: 0 }, draw = html => { const f = drop.contains(D.activeElement); drop.innerHTML = html + `<a class="all" href="${esc(href)}">${all} ›</a>`; if (f) drop.querySelector('a').focus(); };
    draw('<div class="sb-kick" role="status">Loading…</div>');
    g.load = () => { if (Date.now() - g.at < 600000) return; g.at = Date.now(); fill().then(draw, () => { g.at = 0; draw(plain); }); };       // no connection: the plain links stay
    b.onclick = () => { const open = drop.hidden; groups.forEach(x => show(x, false)); show(g, open); };
    return g;
  });
  function show(g, on) { g.drop.hidden = !on; g.b.setAttribute('aria-expanded', on); if (on) { g.load(); if (folded()) requestAnimationFrame(() => g.b.scrollIntoView({ block: 'nearest' })); } }
  const sheet = on => { items.classList.toggle('open', on); menu.setAttribute('aria-expanded', on); if (on) { const h = menu.closest('header.top') || bar; items.style.setProperty('--sb-top', Math.max(0, Math.round(h.getBoundingClientRect().bottom)) + 'px'); } };
  const close = () => { groups.forEach(g => show(g, false)); sheet(false); };
  menu.onclick = () => { const on = !items.classList.contains('open'); close(); sheet(on); };
  D.addEventListener('click', e => { if (!bar.contains(e.target) && !menu.contains(e.target)) close(); else if (e.target.closest('a')) close(); });
  D.addEventListener('focusin', e => { if (!folded() && !bar.contains(e.target)) close(); });
  D.addEventListener('keydown', e => {
    const g = groups.find(x => !x.drop.hidden);
    if (e.key === 'Escape' && (g || items.classList.contains('open'))) { e.stopPropagation(); if (g) { show(g, false); g.b.focus(); } else { close(); menu.focus(); } return; }
    if (e.key !== 'ArrowDown' && e.key !== 'ArrowUp' || !bar.contains(D.activeElement)) return;
    const own = groups.find(x => x.b === D.activeElement); if (own && own.drop.hidden) own.b.click(); const open = groups.find(x => !x.drop.hidden); if (!open) return;
    e.preventDefault(); const all = [...open.drop.querySelectorAll('a')], i = all.indexOf(D.activeElement), next = e.key === 'ArrowDown' ? Math.min(i + 1, all.length - 1) : i - 1; (next < 0 ? open.b : all[next]).focus();
  }, true);
  const here = () => { const k = !reader ? 'weekly' : /^#\/audio/.test(location.hash) ? 'audio' : 'library'; bar.querySelectorAll('.sb-top').forEach(x => { x.classList.toggle('on', x.dataset.n === k); if (x.dataset.n === k) x.setAttribute('aria-current', 'true'); else x.removeAttribute('aria-current'); }); };
  addEventListener('hashchange', () => { close(); here(); }); addEventListener('resize', () => { if (!folded()) sheet(false); }); here();
  // in the reader the Explore button sits in the reading toolbar, so a phone gives up no reading space
  const crumbs = D.querySelector('header.top .nl-crumbs'); if (reader && crumbs) crumbs.after(menu);
})();
