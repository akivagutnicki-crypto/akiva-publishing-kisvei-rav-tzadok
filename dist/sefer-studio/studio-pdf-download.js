/* Direct selectable-text PDF download; no manuscript is uploaded until requested. */
(function () {
  'use strict';
  const service = 'https://akiva-publishing-kisvei-rav-tzadok.akivagutnicki.workers.dev';
  const fontCache = new Map();
  let preparedPdfUrl = null;
  function clearPreparedPdf() {
    if (preparedPdfUrl) URL.revokeObjectURL(preparedPdfUrl);
    preparedPdfUrl = null;
  }
  const knownFonts = new Set(['Frank Ruhl Libre','David Libre','Noto Serif Hebrew','Noto Rashi Hebrew','Miriam Libre','Heebo','Rubik','Assistant','Secular One','Crimson Pro','EB Garamond','Playfair Display','Inter']);
  function compactHtml(html) {
    const boundary = html.indexOf('</head>');
    if (boundary < 0) throw new Error('The PDF proof is missing its page styles.');
    const styles = new Map();
    const decode = text => text.replace(/&(?:quot|amp|lt|gt|#39);/g, token => ({'&quot;':'"','&amp;':'&','&lt;':'<','&gt;':'>','&#39;':"'"}[token]));
    const body = html.slice(boundary + 7).replace(/<span\b[^>]*>/gi, tag => {
      tag = tag.replace(/\sdata-source-[a-z-]+="[^"]*"/gi, '');
      const style = /\sstyle="([^"]*)"/i.exec(tag);
      if (!style) return tag;
      if (!styles.has(style[1])) styles.set(style[1], 'spdf-run-' + styles.size);
      const name = styles.get(style[1]);
      tag = tag.replace(style[0], '');
      const classes = /\sclass="([^"]*)"/i.exec(tag);
      return classes ? tag.replace(classes[0], ' class="' + classes[1] + ' ' + name + '"') : tag.replace(/^<span\b/i, '<span class="' + name + '"');
    });
    const css = Array.from(styles, ([style, name]) => '#print-export-mount span.' + name + '{' + decode(style) + '}').join('\n').replace(/<\/style/gi, '<\\/style');
    return html.slice(0, boundary) + '<style id="spdf-run-styles">' + css + '</style></head>' + body;
  }
  async function request(path, options = {}) {
    const response = await fetch(service + path, {...options, cache:'no-store', credentials:'omit'});
    if (!response.ok) {
      let error; try { error = await response.json(); } catch (_) { /* safe generic error below */ }
      throw Object.assign(new Error(error?.message || 'The PDF download could not finish. Try again shortly.'), {status:response.status});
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
  async function download({html, fileName, pageCount, pageSizes, downloadImmediately = true, onRetry}) {
    clearPreparedPdf();
    const originalHtmlBytes = new Blob([html]).size;
    html = compactHtml(html);
    const body = JSON.stringify({html,fileName,pageCount});
    console.info('Sefer Pro PDF export ' + JSON.stringify({pages:pageCount,originalHtmlBytes,optimizedHtmlBytes:new Blob([html]).size,requestBytes:new Blob([body]).size}));
    let session;
    try {
      session = await (await request('/studio-api/session/create',{method:'POST',headers:{'content-type':'application/json'},body:'{"allowEditing":false}',signal:AbortSignal.timeout(15000)})).json();
      const path = '/studio-api/session/'+encodeURIComponent(session.sessionId);
      let bytes, attempts=0;
      while (attempts<2) {
        attempts++;
        try {
          const response = await request(path+'/pdf',{method:'POST',headers:{'content-type':'application/json',authorization:'Bearer '+session.ownerToken},body,signal:AbortSignal.timeout(90000)});
          bytes = new Uint8Array(await response.arrayBuffer());
          break;
        } catch (error) {
          const temporary = [408,502,503,504].includes(error.status) || ['TimeoutError','AbortError','TypeError'].includes(error.name);
          if (attempts===2 || !temporary) {
            if (['TimeoutError','AbortError'].includes(error.name)) throw new Error('PDF export took too long. Try again shortly or choose a shorter page range.');
            throw error;
          }
          console.info('Sefer Pro PDF retry '+JSON.stringify({attempt:attempts+1,reason:error.status||error.name}));
          if (onRetry) onRetry();
          await new Promise(resolve=>setTimeout(resolve,1500));
        }
      }
      if (bytes.length<20 || String.fromCharCode(...bytes.subarray(0,5))!=='%PDF-') throw new Error('The download did not contain a finished PDF.');
      if (!window.PDFLib) throw new Error('PDF validation is still loading. Try again shortly.');
      const proof = await window.PDFLib.PDFDocument.load(bytes);
      if (proof.getPageCount()!==pageCount) throw new Error('PDF page count differs from the preview. Use Print / Save as PDF and review the proof.');
      if (pageSizes && proof.getPages().some((page,index) => Math.abs(page.getWidth()-pageSizes[index].width)>0.1 || Math.abs(page.getHeight()-pageSizes[index].height)>0.1)) throw new Error('PDF trim size differs from the manuscript. Use Print / Save as PDF and review the proof.');
      const blob = new Blob([bytes],{type:'application/pdf'});
      const url = URL.createObjectURL(blob);
      if (!downloadImmediately) {
        preparedPdfUrl = url;
        return {pageCount:proof.getPageCount(),size:bytes.length,assetUrl:url,attempts};
      }
      const link=document.createElement('a');
      link.href=url;link.download=fileName;document.body.appendChild(link);link.click();link.remove();
      setTimeout(()=>URL.revokeObjectURL(url),60000);
      return {pageCount:proof.getPageCount(),size:bytes.length,attempts};
    } finally {
      if (session) {
        try { await request('/studio-api/session/'+encodeURIComponent(session.sessionId)+'/disconnect',{method:'POST',headers:{'content-type':'application/json',authorization:'Bearer '+session.ownerToken},body:'{}',signal:AbortSignal.timeout(10000)}); } catch (_) { /* session expiry is the fallback; no manuscript was stored */ }
      }
    }
  }
  window.SeferPdfDownload = Object.freeze({printFonts,download,compactHtml,clearPreparedPdf});
})();
