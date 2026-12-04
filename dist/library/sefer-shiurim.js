/* Shiurim on a passage: a player and inline transcript under each section of the sefarim. */
(() => {
  'use strict';
  const P = window.AkivaShiurPlayer;
  if (!P) return;
  const V = 'sefer-shiurim-20261204-zakutinsky';
  const R2 = 'https://akiva-publishing-kisvei-rav-tzadok.akivagutnicki.workers.dev/audio-files/';
  const SPEEDS = [0.75, 1, 1.25, 1.5, 1.75, 2];
  const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&#39;'}[c]));
  const clock = n => { n = Math.max(0, Math.floor(n || 0)); return `${Math.floor(n / 60)}:${String(n % 60).padStart(2, '0')}`; };
  const clean = t => String(t).replace(/^Rabbi [^-]+ - /, '').replace(/^\d{3} - /, '');
  let data = null;
  const load = () => data || (data = Promise.all([
    fetch('audio/sefer-shiurim.json?v=' + V).then(r => r.json()),
    fetch('audio/shiurim-transcripts.json?v=' + V).then(r => r.json()),
    // Collection shiurim (e.g. Vayeishev and Chanukah) keep their recordings on this site, not in R2.
    fetch('audio/catalog.json?v=' + V).then(r => r.ok ? r.json() : {tracks: []}).catch(() => ({tracks: []})),
    // A short title saying what each shiur is about, taken from its transcript.
    fetch('audio/shiur-titles.json?v=' + V).then(r => r.ok ? r.json() : {}).catch(() => ({}))
  ]).then(([map, idx, cat, titles]) => {
    const byId = new Map(idx.map(t => [t.id, {...t, src: t.audio ? R2 + t.audio : ''}]));
    for (const t of cat.tracks || []) if (!byId.has(t.id)) byId.set(t.id, {...t, src: t.audio || ''});
    for (const [id, about] of Object.entries(titles || {})) if (typeof about === 'string' && byId.has(id)) byId.get(id).about = about;
    // Where each shiur sits in the sefarim, for the os label in the Audio section.
    const refsOf = new Map();
    for (const [ref, ids] of Object.entries(map)) for (const id of ids) (refsOf.get(id) || refsOf.set(id, []).get(id)).push(ref);
    for (const [id, twin] of Object.entries((titles || {})._same || {})) if (!refsOf.has(id) && refsOf.has(twin)) refsOf.set(id, refsOf.get(twin));
    return {map, byId, titles: titles || {}, refsOf};
  }).catch(e => { data = null; throw e; }));

  // "Peri Tzadik, Chanukah 15" -> "Pri Tzaddik, Chanukah · Os Tes-Vav"
  const ONES = ['', 'Aleph', 'Beis', 'Gimmel', 'Daled', 'Heh', 'Vav', 'Zayin', 'Ches', 'Tes'];
  const TENS = ['', 'Yud', 'Kaf', 'Lamed', 'Mem', 'Nun', 'Samech', 'Ayin', 'Pei', 'Tzadi'];
  const HUNDREDS = ['', 'Kuf', 'Reish', 'Shin', 'Tav'];
  const osName = n => {
    const parts = [HUNDREDS[Math.floor(n / 100)] || ''];
    let r = n % 100;
    if (r === 15) parts.push('Tes', 'Vav'); else if (r === 16) parts.push('Tes', 'Zayin');
    else parts.push(TENS[Math.floor(r / 10)], ONES[r % 10]);
    return parts.filter(Boolean).join('-');
  };
  const osLabel = ref => {
    const m = /^(.*\D)\s(\d+)$/.exec(String(ref || ''));
    if (!m || +m[2] < 1 || +m[2] > 499) return '';
    return `${m[1].replace(/^Peri Tzadik\b/, 'Pri Tzaddik').replace(/,\s*$/, '')} · Os ${osName(+m[2])}`;
  };
  const card = (t, ref) => `<aside class="shiur-audio sefer-shiur" data-id="${esc(t.id)}">
      <h3>🎧 ${esc(t.about || clean(t.title))}</h3>
      ${(osLabel(ref) || t.about) ? `<p class="shiur-audio-meta sefer-shiur-os">${esc(osLabel(ref) || clean(t.title))}</p>` : ''}
      <p class="shiur-audio-meta">${esc(t.speaker)} · ${esc(t.series)}${t.duration ? ' · ' + esc(t.duration) : ''}</p>
      ${t.src ? `<audio controls preload="none" src="${esc(t.src)}" aria-label="${esc(t.speaker)}, ${esc(clean(t.title))}"></audio>
      <div class="shiur-audio-controls"><label>Speed <select class="sefer-shiur-speed" aria-label="Playback speed">${SPEEDS.map(n => `<option value="${n}"${n === 1 ? ' selected' : ''}>${n}×</option>`).join('')}</select></label>
        <button class="btn sefer-shiur-resume" type="button" hidden>Resume</button>
        <a class="btn" href="#/audio/shiur/${esc(t.id)}">Open in Shiurim</a></div>` : `<p class="shiur-audio-meta">The transcript is below; there is no recording for this shiur.</p>`}
      <details class="sefer-shiur-pdf"><summary>📄 Preview the shiur transcript</summary>
        <div class="al-pdf sefer-shiur-pages"></div>
        <div class="shiur-audio-actions"><a class="btn" href="${esc(t.pdf)}" target="_blank" rel="noopener noreferrer">Open or download PDF ↗</a><a class="btn" href="${esc(t.docx)}" download>↓ Word</a></div>
      </details>
    </aside>`;

  function mountCard(el, t, isGone) {
    const off = [];
    const on = (n, e, f) => { n.addEventListener(e, f); off.push(() => n.removeEventListener(e, f)); };
    const det = el.querySelector('details');
    on(det, 'toggle', () => {
      const box = el.querySelector('.sefer-shiur-pages');
      if (det.open && !box.dataset.loaded && window.AkivaAudioLibrary?.showPdf) { box.dataset.loaded = '1'; window.AkivaAudioLibrary.showPdf(box, t.pdf, isGone); }
    });
    const audio = el.querySelector('audio'); if (!audio) return () => off.forEach(f => f());
    const speed = el.querySelector('select'), resume = el.querySelector('.sefer-shiur-resume');
    const key = 'akiva.shiur.' + t.id; let pos = 0, last = 0;
    try { const s = JSON.parse(localStorage.getItem(key) || '{}'); pos = Number.isFinite(s.position) ? s.position : 0; if (SPEEDS.includes(s.speed)) speed.value = String(s.speed); } catch {}
    resume.hidden = pos < 1; resume.textContent = 'Resume from ' + clock(pos);
    const save = () => { try { localStorage.setItem(key, JSON.stringify({position: audio.ended ? 0 : audio.currentTime, speed: Number(speed.value)})); } catch {} };
    on(speed, 'change', () => { audio.playbackRate = Number(speed.value); save(); });
    on(audio, 'play', () => { audio.playbackRate = Number(speed.value); });
    on(audio, 'timeupdate', () => { if (Date.now() - last > 5000) { last = Date.now(); save(); } });
    on(audio, 'pause', save);
    on(resume, 'click', () => { const go = () => { audio.currentTime = pos; audio.play().catch(() => {}); };
      if (audio.readyState >= 1) go(); else { audio.addEventListener('loadedmetadata', go, {once: true}); audio.load(); } resume.hidden = true; });
    return () => { if (!audio.paused) save(); off.forEach(f => f()); };
  }

  const render = P.render, mount = P.mount;
  // Audio section: give each shiur its descriptive title and the os it teaches.
  const osOf = (D, id) => [...new Set((D.refsOf.get(id) || []).map(osLabel).filter(Boolean))].join('; ');
  const titleOf = (D, id) => typeof D.titles[id] === 'string' ? D.titles[id] : '';
  const decorate = D => {
    document.querySelectorAll('a.al-row[href^="#/audio/shiur/"]:not([data-sl])').forEach(a => {
      a.dataset.sl = '1';
      const id = decodeURIComponent(a.getAttribute('href').slice('#/audio/shiur/'.length));
      const t = titleOf(D, id), os = osOf(D, id);
      const strong = a.querySelector('strong'), meta = a.querySelector('.al-row-meta');
      if (t && strong) strong.textContent = t;
      if (os && meta) meta.textContent = os + ' · ' + meta.textContent;
    });
    const m = /^#\/audio\/shiur\/([^/?#]+)/.exec(location.hash);
    const h1 = m && document.querySelector('h1.al-title:not([data-sl])');
    if (h1) {
      h1.dataset.sl = '1';
      const id = decodeURIComponent(m[1]), t = titleOf(D, id), os = osOf(D, id);
      if (t) h1.textContent = t;
      const meta = h1.nextElementSibling;
      if (os && meta && meta.classList.contains('al-row-meta')) meta.textContent = os + ' · ' + meta.textContent;
    }
  };
  let queued = false;
  const watch = () => {
    if (queued || !document.querySelector('a.al-row:not([data-sl]), h1.al-title:not([data-sl])')) return;
    queued = true;
    requestAnimationFrame(() => load().then(D => { queued = false; decorate(D); }, () => { queued = false; }));
  };
  if (typeof MutationObserver === 'function' && document.body) {
    new MutationObserver(watch).observe(document.body, {childList: true, subtree: true});
    watch();
  }

  P.render = ref => render(ref) + `<div class="sefer-shiurim" data-ref="${esc(ref)}" hidden></div>`;
  P.mount = section => {
    const first = mount(section); let gone = false; const cleanups = [];
    const host = section.querySelector('.sefer-shiurim');
    if (host) load().then(({map, byId}) => {
      if (gone) return;
      const list = (map[host.dataset.ref] || []).map(id => byId.get(id)).filter(Boolean);
      if (!list.length) return;
      host.innerHTML = `<h3 class="sefer-shiurim-title">Shiurim on this passage${list.length > 1 ? ` (${list.length})` : ''}</h3>` + list.map(t => card(t, host.dataset.ref)).join('');
      host.hidden = false;
      host.querySelectorAll('.sefer-shiur').forEach(el => cleanups.push(mountCard(el, byId.get(el.dataset.id), () => gone)));
    }).catch(() => {});
    return () => { gone = true; cleanups.forEach(f => f()); if (first) first(); };
  };
})();
