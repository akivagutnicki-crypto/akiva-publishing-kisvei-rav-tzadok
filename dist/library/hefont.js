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
