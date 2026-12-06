/* Editorial contents and individual maamar reading, retaining canonical paragraph citations. */
(() => {
  'use strict';
  const VERSION = 'sod-yesharim-maamarim-2026120602';
  const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const hash = ref => encodeURIComponent(ref).replace(/%20/g, '_').replace(/%2C/g, ',').replace(/%3A/g, ':');
  const href = (ref, n, paragraph) => '#/read/' + hash(ref + (paragraph ? ':' + paragraph : '')) + '?maamar=' + n;
  const letters = n => {
    let out = '';
    for (const [value, letter] of [[400,'ת'],[300,'ש'],[200,'ר'],[100,'ק']]) while (n >= value) {out += letter; n -= value;}
    if (n === 15 || n === 16) return out + (n === 15 ? 'טו' : 'טז');
    return out + (' יכלמנסעפצ'[Math.floor(n / 10)] || '').trim() + (' אבגדהוזחט'[n % 10] || '').trim();
  };
  let catalog = null;
  const load = () => catalog || (catalog = fetch('data/sod-yesharim/navigation.json?v=' + VERSION)
    .then(r => {if (!r.ok) throw Error('Sod Yesharim contents could not load'); return r.json();})
    .catch(e => {catalog = null; throw e;}));
  const hasContents = node => Boolean(node.syMaamarToc || node.maamarim);
  function renderContents(node, isRoot = true) {
    if (node.maamarim) {
      return `<section class="sy-toc-section" data-sy-section="${esc(node.ref)}"><details><summary><span>${esc(node.en)}</span> <span lang="he" dir="rtl">${esc(node.he)}</span> <small>${node.maamarim.length} maamarim</small></summary>
        <ol class="sy-maamar-list">${node.maamarim.map(m => `<li><details class="sy-toc-maamar"><summary><a data-sy-maamar="${m.number}" href="${esc(href(node.ref, m.number))}"><span class="sy-maamar-number">Maamar <span lang="he">${letters(m.number)}</span></span> ${esc(m.title)}</a></summary>
          <ol class="sy-topic-list">${m.paragraphs.map(p => `<li><a href="${esc(href(node.ref, m.number, p.n))}"><span>Ois ${p.os} <span lang="he">(${letters(p.os)})</span></span> ${esc(p.title)}</a></li>`).join('')}</ol></details></li>`).join('')}</ol></details></section>`;
    }
    const children = (node.children || []).map(child => renderContents(child, false)).join('');
    return isRoot ? `<div class="sy-contents"><h2>Table of Contents</h2><p>Choose a parsha or Yom Tov, then a maamar or topic. The titles and divisions are editorial.</p>${children}</div>`
      : `<section class="sy-toc-group"><h3>${esc(node.en)} <span lang="he" dir="rtl">${esc(node.he)}</span></h3>${children}</section>`;
  }
  function scopeData(d, selected, m, section, sequence) {
    const result = {...d};
    for (const key of ['he', 'en', 'phrases', 'nums']) if (Array.isArray(d[key])) result[key] = selected.map(i => d[key][i]);
    if (!result.nums) result.nums = selected.map(i => i + 1);
    for (const key of ['heads','phraseHeads','paragraphBreaks','tables','transcriptionNotes','sourceNotes','annotations','related']) {
      if (!d[key]) continue;
      result[key] = Object.fromEntries(selected.flatMap((old, i) => d[key][old] === undefined ? [] : [[i, d[key][old]]]));
    }
    const index = sequence.findIndex(x => x.ref === section.ref && x.number === m.number);
    result.syMaamar = {...m, section, previous: sequence[index - 1] || null, next: sequence[index + 1] || null};
    result.displayTitle = section.en + ' — Maamar ' + letters(m.number) + ': ' + m.title;
    // Each reading view ends at its maamar; navigation is supplied below.
    result.next = null; result.prev = null;
    return result;
  }
  async function prepare(d, requested, jump, highlight) {
    if (d.book !== 'Sod Yesharim') return d;
    const nav = await load(); const section = nav.sections.find(s => s.ref === d.sectionRef);
    if (!section || jump.get('maamar') === 'all') return d;
    const numbers = d.nums || d.he.map((_, i) => i + 1);
    const target = highlight && Number(highlight.slice(highlight.lastIndexOf(':') + 1));
    const explicit = Number(jump.get('maamar'));
    const m = section.maamarim.find(x => x.number === explicit) || section.maamarim.find(x => target >= x.start && target <= x.end) || section.maamarim[0];
    const selected = numbers.map((n, i) => n >= m.start && n <= m.end ? i : -1).filter(i => i >= 0);
    if (selected.length !== m.paragraphs.length) throw Error('Sod Yesharim paragraph range differs from its contents');
    const sequence = nav.sections.flatMap(s => s.maamarim.map(x => ({ref:s.ref, section:s.en, number:x.number, title:x.title})));
    return scopeData(d, selected, m, section, sequence);
  }
  function updateNavigation(d) {
    if (!d?.syMaamar) return;
    for (const [id, target] of [['prevBtn', d.syMaamar.previous], ['nextBtn', d.syMaamar.next]]) {
      const button = document.getElementById(id); if (!button) continue;
      button.disabled = !target;
      button.title = target ? `${id === 'prevBtn' ? 'Previous' : 'Next'} maamar: ${target.section}, Maamar ${letters(target.number)}` : 'End of the book';
      button.onclick = () => {if (target) location.hash = href(target.ref, target.number);};
    }
  }
  function mount(d) {
    if (!d.syMaamar) return;
    const sec = [...document.querySelectorAll('#text > .sec')].find(x => x.dataset.ref === d.sectionRef);
    if (!sec) return;
    const m = d.syMaamar; sec.classList.add('sy-reader-maamar');
    sec.dataset.syStart = m.start; sec.dataset.syEnd = m.end;
    const nav = document.createElement('nav'); nav.className = 'sy-reader-navigation'; nav.setAttribute('aria-label', 'Maamar navigation');
    const item = (target, label) => target ? `<a class="btn" href="${esc(href(target.ref, target.number))}">${label}</a>` : '';
    nav.innerHTML = `<a class="btn" href="#/book/Sod_Yesharim">Table of Contents</a><label>Maamar <select aria-label="Choose maamar">${m.section.maamarim.map(x => `<option value="${x.number}"${x.number === m.number ? ' selected' : ''}>${letters(x.number)} — ${esc(x.title)}</option>`).join('')}</select></label><span class="sy-editorial">Editorial headings</span>`;
    nav.querySelector('select').addEventListener('change', e => {location.hash = href(d.sectionRef, Number(e.target.value));});
    sec.prepend(nav);
    const end = document.createElement('nav'); end.className = 'sy-reader-navigation sy-maamar-end'; end.setAttribute('aria-label', 'Next maamar');
    end.innerHTML = item(m.previous, '← Previous maamar') + item(m.next, 'Next maamar →') + `<a class="btn" href="${esc(href(d.sectionRef, 'all'))}">Read the whole section</a>`;
    sec.append(end);
    sec.querySelectorAll('.subhead').forEach(h => {h.setAttribute('role','heading'); h.setAttribute('aria-level', h.classList.contains('reader-section-break') ? '2' : '3');});
    updateNavigation(d);
  }
  function includeShiur(track, dataset) {
    if (!dataset.syStart || !track.sourceRef?.startsWith(dataset.ref + ':')) return true;
    const n = Number(track.sourceRef.slice(dataset.ref.length + 1));
    return !Number.isFinite(n) || (n >= Number(dataset.syStart) && n <= Number(dataset.syEnd));
  }
  window.AkivaSodYesharim = {hasContents, renderContents, prepare, mount, updateNavigation, includeShiur, scopeData};
})();
