/* Side-panel previews (reader shell add-on, loaded after the reader's own script).
   - A parallel or source tapped in the Mafteach tab or in the inline "Parallels" bar opens beside the text, Hebrew and
     English (the panel's Source language buttons), with "Open in the sefer" to go to it — instead of leaving the page.
   - The panel title always names what the panel shows: the passage on its own tabs, the source in a source view. */
(() => {
  'use strict';
  const V = 'panel-preview-20261201c';
  if (typeof openPanel !== 'function' || typeof showLinkList !== 'function' || typeof showTab !== 'function') return;
  const head = () => document.querySelector('#panel .panel-head .ttl');
  const setTitle = ref => { const t = head(); if (t && ref) t.textContent = ref; };
  // the passage's own tabs: the title is the passage (it stayed on a source after "← All connections")
  const baseShowTab = showTab;
  showTab = function (ref, tab) { setTitle(ref); return baseShowTab(ref, tab); };
  if (typeof renderConnections === 'function') {
    const baseRender = renderConnections;
    renderConnections = function (ref, c) { setTitle(ref); return baseRender(ref, c); };
  }
  const books = () => { try { return [...CATALOG, ...REMOTE].map(b => b.title); } catch { return []; } };
  const isLibrary = ref => books().some(t => ref === t || ref.startsWith(t + ' ') || ref.startsWith(t + ','));
  const refOf = href => {
    const m = String(href || '').match(/^#\/read\/([^?#]+)/); if (!m) return null;
    try { return decodeURIComponent(m[1]).replace(/_/g, ' ').trim(); } catch { return null; }
  };
  const label = c => {        // "Open in reader" -> "Open in the sefer ›", once the text has loaded
    const fix = () => c.querySelectorAll('.acts a[href^="#/read/"]').forEach(a => { if (a.textContent !== 'Open in the sefer ›') a.textContent = 'Open in the sefer ›'; if (!a.classList.contains('open-sefer')) a.classList.add('open-sefer'); });
    fix(); const mo = new MutationObserver(fix); mo.observe(c, { childList: true, subtree: true })   // text changes above are skipped when already set, so no loop; setTimeout(() => mo.disconnect(), 15000);
  };
  function preview(ref) {
    const RR = typeof R !== 'undefined' ? R : null;
    const origin = (RR && RR.selected && RR.selected.ref) || (RR && RR.sections && RR.sections[0] && RR.sections[0].sectionRef) || ref;
    const tab = document.querySelector('#panel:not([hidden]) .ptabs [aria-selected="true"]')?.dataset.tab;
    const context = typeof sourceContext === 'function' ? sourceContext(RR && RR.selected && RR.selected.el) : {};
    if (!isLibrary(ref)) { openSourceStudy(ref, { ...context, originRef: origin }); return; }   // a pasuk, daf, midrash: the source study view
    openPanel(origin, 'source');
    document.querySelectorAll('#panel .ptabs button').forEach(b => b.setAttribute('aria-selected', 'false'));
    setTitle(ref);
    const c = document.getElementById('pContent');
    const item = { sourceRef: ref, ref, category: 'Parallel passage', index_title: bookOfRef(ref), collectiveTitle: { en: bookOfRef(ref) }, local: true };
    showLinkList(origin, 'Parallel passage', [item], c, { sourceStudy: true, context });
    const back = document.getElementById('pBack');
    if (back) { back.textContent = tab === 'connections' ? '← All connections' : '← Back to the Mafteach'; back.onclick = () => showTab(origin, tab === 'connections' ? 'connections' : 'mafteach'); }
    label(c);
  }
  // capture phase: before the router follows the link
  document.addEventListener('click', e => {
    if (e.defaultPrevented || e.button !== 0 || e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return;
    const a = e.target.closest('a[href^="#/read/"]');
    if (!a || a.closest('.acts') || a.classList.contains('open-sefer')) return;
    if (!a.closest('.mafteach-panel, #panel .maf-side, #panel .maf-block, #panel .maf-list, #panel .maf-par, #panel .maf-src, #panel .maf-topics, #panel .maf-banner')) return;
    const ref = refOf(a.getAttribute('href')); if (!ref) return;
    e.preventDefault(); e.stopPropagation();
    preview(ref);
  }, true);

  // ---- Sefaria connections checked against the page (dist/library/accuracy/, scripts/accuracy/connections-audit.mjs):
  // in an edited sefer a Sefaria connection shows only on the paragraph that quotes or cites it, with the quoted words marked.
  const ACC = new Map(), MATCH = new Map();
  const accFor = slug => { if (!ACC.has(slug)) ACC.set(slug, fetch('accuracy/connections/' + slug + '.json?v=' + V).then(r => r.ok ? r.json() : null).catch(() => null)); return ACC.get(slug); };
  const isSefaria = l => l && Object.prototype.hasOwnProperty.call(l, '_id') && !l.local && !l.reviewedRecord;
  // connections we built where Sefaria has none (dist/library/accuracy/created/, scripts/accuracy/create-connections.mjs):
  // Sefaria's Linker found the citation, and each was checked on its paragraph like the rest.
  const CRE = new Map();
  const createdFor = slug => { if (!CRE.has(slug)) CRE.set(slug, fetch('accuracy/created/' + slug + '.json?v=' + V).then(r => r.ok ? r.json() : null).catch(() => null)); return CRE.get(slug); };
  const titleOf = r => r.replace(/[ ,]+\d+[ab]?(?::\d+)*$/, '') || r;
  const CATS = { Tanakh: 'Tanakh', Talmud: 'Talmud', Mishnah: 'Mishnah', Halakhah: 'Halakhah', Midrash: 'Midrash', Commentary: 'Commentary', Kabbalah: 'Kabbalah', Chasidut: 'Chasidut', Musar: 'Musar', Tosefta: 'Tosefta', Responsa: 'Responsa', 'Jewish Thought': 'Jewish Thought', 'Second Temple': 'Second Temple', Liturgy: 'Liturgy' };
  const madeLink = (x, anchor) => { const t = titleOf(x[0]); return { _id: 'akiva:' + anchor + ':' + x[0], created: true, ref: x[0], sourceRef: x[0], sourceHeRef: x[4] || '', anchorRef: anchor, category: CATS[x[3]] || 'Other', type: x[2] === 'quoted' ? 'quotation' : 'reference', index_title: t, collectiveTitle: { en: t } }; };
  if (typeof linksFor === 'function') {
    const baseLinks = linksFor;
    linksFor = async function (ref) {
      const all = await baseLinks(ref);
      try {
        const sec = R.sections.filter(s => ref === s.sectionRef || ref.startsWith(s.sectionRef + ':') || ref.startsWith(s.sectionRef + ' ')).sort((a, b) => b.sectionRef.length - a.sectionRef.length)[0];
        const slug = sec && typeof localBook === 'function' && localBook(sec.book)?.slug;
        if (!slug) return all;
        const n = ref === sec.sectionRef ? null : ref.slice(sec.sectionRef.length + 1);
        const pick = placed => n == null ? Object.entries(placed).filter(([k]) => k !== '?').flatMap(([, v]) => v) : (placed[n] || []);
        const [acc, made] = await Promise.all([accFor(slug), createdFor(slug)]);
        let out = all;
        if (acc && sec.sectionRef in acc) {                    // a section the check could not read stays as it was
          const placed = acc[sec.sectionRef];
          const unjudged = new Set(placed['?'] || []);
          const ok = new Map(pick(placed).map(x => [x[0], x]));
          out = all.filter(l => {
            if (!isSefaria(l)) return true;
            const x = ok.get(l.sourceRef || l.ref); if (!x) return unjudged.has(l.sourceRef || l.ref);
            MATCH.set(l.sourceRef || l.ref, { words: x[1], how: x[2] });
            return true;
          });
        }
        if (made && made[sec.sectionRef]) {
          const have = new Set(out.map(l => l.sourceRef || l.ref));
          for (const x of pick(made[sec.sectionRef])) {
            if (have.has(x[0])) continue; have.add(x[0]);
            MATCH.set(x[0], { words: x[1], how: x[2] });
            out.push(madeLink(x, ref));
          }
        }
        return out;
      } catch { return all; }
    };
  }
  const NK = '[֑-ׇ]*';
  const pattern = words => { const ws = String(words).replace(/[֑-ׇ]/g, '').split(/\s+/).filter(Boolean); if (!ws.length) return null;
    const FIN = { 'כ': '[כך]', 'מ': '[מם]', 'נ': '[נן]', 'פ': '[פף]', 'צ': '[צץ]' };
    return new RegExp(ws.map(w => [...w.replace(/[^א-ת]/g, '')].map(ch => (FIN[ch] || ch) + NK).join('')).join('[^א-ת]+'), 'u'); };
  const escH = s => String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  function mark(root) {
    // The verified match is shown with its source, so the reader's older "no reviewed connection yet" line only confuses.
    root.querySelectorAll('.connection-status').forEach(el => { if (/^No reviewed source connection/.test(el.textContent.trim()) && el.style.display !== 'none') el.style.display = 'none'; });
    root.querySelectorAll('.link-item[data-source-ref]').forEach(item => {
      const m = MATCH.get(item.dataset.sourceRef); if (!m || item.dataset.marked) return;
      const qh = item.querySelector('.quote .qh'); if (!qh) return;
      item.dataset.marked = '1';
      if (!item.querySelector('.acc-badge')) item.querySelector('.ref')?.insertAdjacentHTML('beforeend', `<span class="acc-badge" title="Checked against the words on the page">${m.how === 'cited' ? 'Cited here' : 'Quoted here'}</span>`);
      const re = m.words && pattern(m.words); if (!re) return;
      for (const p of item.querySelectorAll('.quote .qh')) {
        const t = p.textContent, hit = t.match(re); if (!hit) continue;
        p.innerHTML = escH(t.slice(0, hit.index)) + '<mark class="acc-quote">' + escH(hit[0]) + '</mark>' + escH(t.slice(hit.index + hit[0].length)); break;
      }
    });
  }
  const panelWatch = () => { const p = document.getElementById('panel'); if (!p || p.dataset.accWatch) return; p.dataset.accWatch = '1'; new MutationObserver(() => mark(p)).observe(p, { childList: true, subtree: true }); };
  panelWatch(); document.addEventListener('click', panelWatch, true);
  // the source's meforshim and connections: say so on the button
  const relabel = root => root.querySelectorAll('.explore-source').forEach(b => { if (b.textContent !== 'Meforshim and connections') b.textContent = 'Meforshim and connections'; });
  new MutationObserver(() => { const p = document.getElementById('panel'); if (p) relabel(p); }).observe(document.body, { childList: true, subtree: true });
  // English for connected sources that have none (accuracy/translations.json: the quoted segment only, translated from the Hebrew)
  let TR = null;
  const ours = () => TR || (TR = fetch('accuracy/translations.json?v=' + V).then(r => r.ok ? r.json() : {}).catch(() => ({}))).then(d => d);
  if (typeof publishedSourceTranslation === 'function') {
    const basePST = publishedSourceTranslation;
    publishedSourceTranslation = async function (ref) {
      const hit = await basePST(ref); if (hit) return hit;
      const t = (await ours())[sourceConnections.normalizeRef(ref).toLowerCase()];
      return t ? { ref: t.ref, he: t.he, en: t.en, sourceUrl: t.sourceUrl, provenance: t.provenance } : null;
    };
  }
  const css = document.createElement('style');
  css.textContent = '.acc-quote{background:color-mix(in srgb,var(--accent,#b8860b) 22%,transparent);color:inherit;border-radius:2px;padding:0 1px}.acc-badge{margin-inline-start:8px;font:600 .68rem/1 var(--ui,system-ui);letter-spacing:.04em;text-transform:uppercase;color:var(--muted,#777)}';
  document.head.appendChild(css);
  window.AkivaPanelPreview = { V, preview };
})();
/* Footnote pop-up links (paragraph layout, phones): a source link inside the pop-up opens the reader's own
   connections panel, as it does in an inline footnote, instead of leaving for Sefaria. The pop-up is appended to
   <body>, outside the text's click handler, and holds a copy of the note: map the tap back to the original note. */
(() => {
  'use strict';
  if (typeof openNoteDialog !== 'function' || typeof openSourceStudy !== 'function') return;
  let origin = null;
  const baseOpen = openNoteDialog;
  openNoteDialog = function (note) { origin = note; return baseOpen(note); };
  document.addEventListener('click', e => {
    const d = document.getElementById('noteDialog');
    const a = e.target.closest && e.target.closest('#noteDialog a');
    if (!d || !a || e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return;
    const linked = !a.classList.contains('footnote-cross-reference') && !a.hasAttribute('data-source-external')
      && (a.dataset.readerRef || window.AkivaSourceConnections?.sourceRefFromUrl(a.getAttribute('href')));
    if (!linked) return;
    e.preventDefault(); e.stopPropagation();
    const links = [...d.querySelectorAll('.source-note-dialog-body a')];
    const twin = origin && origin.isConnected ? [...origin.querySelectorAll('a')][links.indexOf(a)] : null;
    const same = twin && twin.getAttribute('href') === a.getAttribute('href');
    const anchor = same ? twin : (origin && origin.isConnected ? origin : a);
    let ctx = {};
    try { ctx = {...sourceContext(anchor), footnoteQuote: same && typeof footnoteSourceQuote === 'function' ? footnoteSourceQuote(twin) : null}; } catch {}
    if (typeof d.close === 'function') d.close(); else d.removeAttribute('open');
    openSourceStudy(linked, ctx, a.getAttribute('href'));
  }, true);
})();
