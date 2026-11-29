/* Audio shiurim and their source-annotated transcript PDFs. */
(() => {
  'use strict';
  const escape = value => String(value).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const speeds = [0.75, 1, 1.25, 1.5, 1.75, 2];
  const clock = n => `${Math.floor(n / 60)}:${String(Math.floor(n % 60)).padStart(2, '0')}`;
  function card(track) {
    const date = track.date ? new Intl.DateTimeFormat('en-US', {dateStyle:'long',timeZone:'UTC'}).format(new Date(track.date + 'T12:00:00Z')) : '';
    return `<article class="audio-library-card" id="${escape(track.id)}" data-audio-id="${escape(track.id)}">
      <p class="audio-library-meta">${[track.series,date,track.duration].filter(Boolean).map(escape).join(' · ')}</p>
      <h2>${escape(track.title)}</h2><p class="audio-library-he" lang="he" dir="rtl">${escape(track.hebrewTitle)}</p>
      <p>${escape(track.description)}</p><p class="audio-library-speaker">${escape(track.speaker)}</p>
      <audio controls preload="none" src="${escape(track.audio)}" aria-label="Listen to ${escape(track.title)}"></audio>
      <div class="audio-library-controls"><label>Playback speed <select aria-label="Playback speed for ${escape(track.title)}">${speeds.map(n=>`<option value="${n}"${n===1?' selected':''}>${n}×</option>`).join('')}</select></label>
      <button type="button" class="btn audio-library-resume" hidden>Resume</button></div>
      <p class="audio-library-status" role="status" aria-live="polite">Your listening place is saved in this browser.</p>
      <div class="audio-library-actions"><a class="btn" href="${escape(track.audio)}" download>Download audio</a><a class="btn" href="${escape(track.pdf)}" download>Download transcript PDF</a>${track.docx?`<a class="btn" href="${escape(track.docx)}" download>Download Word transcript</a>`:''}<a class="btn" href="${escape(track.pdf)}" target="_blank" rel="noopener">Open PDF</a></div>
      ${track.sources?.length?`<p class="audio-library-sources">Study the source: ${track.sources.map(s=>`<a href="${escape(s.url)}">${escape(s.ref)}</a>`).join(' · ')}</p>`:''}
      <details class="audio-library-transcript"><summary>Read the transcript · ${track.pdfPages} pages</summary><div class="audio-library-pdf" data-pdf="${escape(track.pdf)}"><p>Open or download the PDF if your browser does not support inline PDF reading.</p></div></details>
    </article>`;
  }
  async function render(app, cleanupFns) {
    document.title = 'Audio Shiurim · Akiva Publishing';
    let disposed = false;
    const disposers = [];
    cleanupFns.push(() => {disposed=true;disposers.forEach(f=>f());});
    app.innerHTML = '<section class="audio-library"><h1>Audio Shiurim</h1><p role="status">Loading shiurim…</p></section>';
    try {
      const response = await fetch('audio/catalog.json?v=20261129-zakutinsky');
      if (!response.ok) throw new Error('catalog');
      const catalog = await response.json();
      if (disposed) return;
      const nav = document.querySelector('.topnav a[href="#/audio"]');
      if (nav) {nav.setAttribute('aria-current','page');disposers.push(()=>nav.removeAttribute('aria-current'));}
      app.innerHTML = `<section class="audio-library"><a class="audio-library-back" href="#/">Back to the library</a><p class="audio-library-eyebrow">AKIVA PUBLISHING</p><h1>Audio Shiurim</h1><p class="audio-library-intro">Listen to shiurim on Rav Tzadok HaKohen and Ishbitz–Radzin, with accompanying Hebrew–English transcripts, headings and source footnotes.</p><p class="audio-library-note">The transcripts have not been fully checked against the recordings.</p>${(catalog.collections||[]).map(c=>`<p class="audio-library-collection"><strong>${escape(c.title)}</strong>: <a href="${escape(c.pdf)}" download>Download complete PDF</a> · <a href="${escape(c.docx)}" download>Download complete Word volume</a></p>`).join('')}<div class="audio-library-list">${catalog.tracks.map(card).join('')}</div></section>`;
      for (const el of app.querySelectorAll('[data-audio-id]')) {
        const audio=el.querySelector('audio'), speed=el.querySelector('select'), resume=el.querySelector('.audio-library-resume'), status=el.querySelector('.audio-library-status'), details=el.querySelector('details');
        const key='akiva.shiur.'+el.dataset.audioId;
        let position=0;
        try {const saved=JSON.parse(localStorage.getItem(key)||'{}');position=Number.isFinite(saved.position)?saved.position:0;speed.value=speeds.includes(saved.speed)?String(saved.speed):'1';} catch {}
        const showResume=()=>{resume.hidden=position<1;resume.textContent='Resume from '+clock(position);};showResume();
        audio.defaultPlaybackRate=audio.playbackRate=Number(speed.value);
        let lastSave=0, started=false, released=false;
        const save=()=>{if(!started||released)return;try {localStorage.setItem(key,JSON.stringify({position:audio.ended?0:audio.currentTime,speed:Number(speed.value)}));}catch{status.textContent='Your browser could not save the listening position.';}};
        speed.addEventListener('change',()=>{audio.defaultPlaybackRate=audio.playbackRate=Number(speed.value);save();});
        audio.addEventListener('play',()=>{started=true;for(const other of document.querySelectorAll('audio'))if(other!==audio)other.pause();});
        audio.addEventListener('timeupdate',()=>{if(Date.now()-lastSave>5000){save();lastSave=Date.now();}});
        audio.addEventListener('pause',save);audio.addEventListener('ended',save);audio.addEventListener('error',()=>{status.textContent='Audio could not load. Please retry or use Download audio.';});
        resume.addEventListener('click',async()=>{const seek=()=>{audio.currentTime=Math.min(position,Math.max(0,audio.duration-1));};if(audio.readyState>=1)seek();else audio.addEventListener('loadedmetadata',seek,{once:true});try {await audio.play();resume.hidden=true;}catch{status.textContent='Press play to resume listening.';}});
        details.addEventListener('toggle',()=>{const box=details.querySelector('[data-pdf]');if(details.open&&!box.querySelector('iframe')){const frame=document.createElement('iframe');frame.src=box.dataset.pdf+'#view=FitH';frame.title='Transcript PDF';frame.loading='lazy';box.prepend(frame);}});
        const pagehide=()=>save();window.addEventListener('pagehide',pagehide);
        disposers.push(()=>{save();released=true;audio.pause();audio.removeAttribute('src');audio.load();window.removeEventListener('pagehide',pagehide);});
      }
    } catch {
      if(!disposed)app.innerHTML='<section class="audio-library"><h1>Audio Shiurim</h1><p>The recordings could not load. Please check your connection.</p><button class="btn" id="audioLibraryRetry" type="button">Try again</button></section>';
      app.querySelector('#audioLibraryRetry')?.addEventListener('click',()=>{cleanupFns.forEach(f=>f());cleanupFns.length=0;render(app,cleanupFns);});
    }
  }
  window.AkivaAudioLibrary={render};
})();
