/* Shiurim on a passage: a player and inline transcript under each section of the sefarim. */
(() => {
  'use strict';
  const P = window.AkivaShiurPlayer;
  if (!P) return;
  const V = 'sefer-shiurim-20261201b';
  const R2 = 'https://akiva-publishing-kisvei-rav-tzadok.akivagutnicki.workers.dev/audio-files/';
  const SPEEDS = [0.75, 1, 1.25, 1.5, 1.75, 2];
  const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&#39;'}[c]));
  const clock = n => { n = Math.max(0, Math.floor(n || 0)); return `${Math.floor(n / 60)}:${String(n % 60).padStart(2, '0')}`; };
  const clean = t => String(t).replace(/^Rabbi [^-]+ - /, '').replace(/^\d{3} - /, '');
  let data = null;
  const load = () => data || (data = Promise.all([
    fetch('audio/sefer-shiurim.json?v=' + V).then(r => r.json()),
    fetch('audio/shiurim-transcripts.json?v=' + V).then(r => r.json())
  ]).then(([map, idx]) => ({map, byId: new Map(idx.map(t => [t.id, t]))})).catch(e => { data = null; throw e; }));

  const card = t => `<aside class="shiur-audio sefer-shiur" data-id="${esc(t.id)}">
      <h3>🎧 ${esc(clean(t.title))}</h3>
      <p class="shiur-audio-meta">${esc(t.speaker)} · ${esc(t.series)}${t.duration ? ' · ' + esc(t.duration) : ''}</p>
      ${t.audio ? `<audio controls preload="none" src="${esc(R2 + t.audio)}" aria-label="${esc(t.speaker)}, ${esc(clean(t.title))}"></audio>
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
  P.render = ref => render(ref) + `<div class="sefer-shiurim" data-ref="${esc(ref)}" hidden></div>`;
  P.mount = section => {
    const first = mount(section); let gone = false; const cleanups = [];
    const host = section.querySelector('.sefer-shiurim');
    if (host) load().then(({map, byId}) => {
      if (gone) return;
      const list = (map[host.dataset.ref] || []).map(id => byId.get(id)).filter(Boolean);
      if (!list.length) return;
      host.innerHTML = `<h3 class="sefer-shiurim-title">Shiurim on this passage${list.length > 1 ? ` (${list.length})` : ''}</h3>` + list.map(card).join('');
      host.hidden = false;
      host.querySelectorAll('.sefer-shiur').forEach(el => cleanups.push(mountCard(el, byId.get(el.dataset.id), () => gone)));
    }).catch(() => {});
    return () => { gone = true; cleanups.forEach(f => f()); if (first) first(); };
  };
})();
