/* Side-panel previews (reader shell add-on, loaded after the reader's own script).
   - A parallel or source tapped in the Mafteach tab or in the inline "Parallels" bar opens beside the text, Hebrew and
     English (the panel's Source language buttons), with "Open in the sefer" to go to it — instead of leaving the page.
   - The panel title always names what the panel shows: the passage on its own tabs, the source in a source view. */
(() => {
  'use strict';
  const V = 'panel-preview-20261201a';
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
  window.AkivaPanelPreview = { V, preview };
})();
