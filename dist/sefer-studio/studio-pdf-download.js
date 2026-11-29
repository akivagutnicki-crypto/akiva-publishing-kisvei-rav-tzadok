/* Direct selectable-text PDF download; no manuscript is uploaded until requested. */
(function () {
  'use strict';
  const service = 'https://akiva-publishing-kisvei-rav-tzadok.akivagutnicki.workers.dev';
  const fontCache = new Map();
  const knownFonts = new Set(['Frank Ruhl Libre','David Libre','Noto Serif Hebrew','Noto Rashi Hebrew','Miriam Libre','Heebo','Rubik','Assistant','Secular One','Crimson Pro','EB Garamond','Playfair Display','Inter']);
  async function request(path, options = {}) {
    const response = await fetch(service + path, {...options, cache:'no-store', credentials:'omit'});
    if (!response.ok) {
      let error; try { error = await response.json(); } catch (_) { /* safe generic error below */ }
      throw new Error(error?.message || 'The PDF download could not finish. Try again shortly.');
    }
    return response;
  }
  function dataUrl(blob) {
    return new Promise((resolve, reject) => { const reader = new FileReader(); reader.onload=()=>resolve(reader.result); reader.onerror=()=>reject(new Error('A print font could not be included.')); reader.readAsDataURL(blob); });
  }
  async function printFonts(requests, embeddedCss) {
    const families = new Set(['Tinos','Noto Serif Hebrew']);
    for (const font of knownFonts) if (requests.some(request => request.includes('"'+font+'"') || request.includes("'"+font+"'"))) families.add(font);
    const query = Array.from(families).sort().map(font => 'family='+encodeURIComponent(font)+(font==='Tinos'?':ital,wght@0,400;0,700;1,400;1,700':font==='Secular One'?':wght@400':':wght@400;700')).join('&');
    if (!fontCache.has(query)) fontCache.set(query, (async () => {
      const response = await fetch('https://fonts.googleapis.com/css2?'+query+'&display=block',{credentials:'omit'});
      if (!response.ok) throw new Error('Print fonts could not be loaded. Reconnect and try again.');
      let css = await response.text();
      const urls = [...new Set(Array.from(css.matchAll(/url\((https:\/\/fonts\.gstatic\.com\/[^)]+)\)/g), m=>m[1]))];
      if (!urls.length || urls.length>160) throw new Error('The print font response was incomplete.');
      const embedded = await Promise.all(urls.map(async url => {
        const font = await fetch(url,{credentials:'omit'});
        if (!font.ok) throw new Error('A print font could not be downloaded.');
        const blob = await font.blob();
        if (blob.size>2000000) throw new Error('A print font is too large.');
        return [url, await dataUrl(blob)];
      }));
      for (const [url, data] of embedded) css = css.split(url).join(data);
      // Tinos is the portable Times-style fallback. Imported embedded fonts keep priority.
      const tinos = Array.from(css.matchAll(/@font-face\s*\{[^}]*font-family:\s*'Tinos'[^}]*\}/g), m=>m[0]);
      css += '\n' + tinos.map(face=>face.replace("'Tinos'",'"Times New Roman"')).join('\n');
      return css;
    })().catch(error=>{fontCache.delete(query);throw error;}));
    return embeddedCss+'\n'+await fontCache.get(query);
  }
  async function download({html, fileName, pageCount, pageSizes}) {
    let session;
    const signal = AbortSignal.timeout(90000);
    try {
      session = await (await request('/studio-api/session/create',{method:'POST',headers:{'content-type':'application/json'},body:'{"allowEditing":false}',signal})).json();
      const path = '/studio-api/session/'+encodeURIComponent(session.sessionId);
      const response = await request(path+'/pdf',{method:'POST',headers:{'content-type':'application/json',authorization:'Bearer '+session.ownerToken},body:JSON.stringify({html,fileName,pageCount}),signal});
      const bytes = new Uint8Array(await response.arrayBuffer());
      if (bytes.length<20 || String.fromCharCode(...bytes.subarray(0,5))!=='%PDF-') throw new Error('The download did not contain a finished PDF.');
      if (!window.PDFLib) throw new Error('PDF validation is still loading. Try again shortly.');
      const proof = await window.PDFLib.PDFDocument.load(bytes);
      if (proof.getPageCount()!==pageCount) throw new Error('PDF page count differs from the preview. Use Print / Save as PDF and review the proof.');
      if (pageSizes && proof.getPages().some((page,index) => Math.abs(page.getWidth()-pageSizes[index].width)>0.1 || Math.abs(page.getHeight()-pageSizes[index].height)>0.1)) throw new Error('PDF trim size differs from the manuscript. Use Print / Save as PDF and review the proof.');
      const blob = new Blob([bytes],{type:'application/pdf'});
      const url = URL.createObjectURL(blob), link=document.createElement('a');
      link.href=url;link.download=fileName;document.body.appendChild(link);link.click();link.remove();
      setTimeout(()=>URL.revokeObjectURL(url),60000);
      return {pageCount:proof.getPageCount(),size:bytes.length};
    } finally {
      if (session) {
        try { await request('/studio-api/session/'+encodeURIComponent(session.sessionId)+'/disconnect',{method:'POST',headers:{'content-type':'application/json',authorization:'Bearer '+session.ownerToken},body:'{}',signal:AbortSignal.timeout(10000)}); } catch (_) { /* session expiry is the fallback; no manuscript was stored */ }
      }
    }
  }
  window.SeferPdfDownload = Object.freeze({printFonts,download});
})();
