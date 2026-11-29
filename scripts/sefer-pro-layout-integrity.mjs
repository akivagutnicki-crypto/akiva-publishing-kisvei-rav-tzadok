function captureLayoutIntegrity(){
 const fragments=new Map();for(const pg of pages)for(const n of pg.footnotes){if(!fragments.has(n.fnId))fragments.set(n.fnId,[]);fragments.get(n.fnId).push([n.startLine,n.endLine]);}
 const noteErrors=[];for(const fid of docState.fnOrder){let next=0;for(const [start,end]of fragments.get(fid)||[]){if(start!==next)noteErrors.push({fid,start,expected:next});next=end;}const expected=noteLayout(fid,firstMetrics.contentWidthPx).lines.length;if(next!==expected)noteErrors.push({fid,end:next,expected});}
 const noteChunks=new Map();for(const pg of pages)for(const n of pg.footnotes){for(let a=n.startLine;a<n.endLine;){const para=n.lines[a-n.startLine].paraIndex;let b=a+1;while(b<n.endLine&&n.lines[b-n.startLine].paraIndex===para)b++;const key=n.fnId+':'+para;if(!noteChunks.has(key))noteChunks.set(key,[]);noteChunks.get(key).push({page:pg.pageIndex+1,lines:b-a,widows:n.lines[a-n.startLine].layout.widowControl!==false});a=b;}}
 const noteWidowErrors=Array.from(noteChunks,([id,parts])=>({id,parts})).filter(({parts})=>parts.length>1&&parts[0].widows&&(parts[0].lines===1||parts.at(-1).lines===1));
 const chunks=new Map();for(const pg of pages)for(const sl of pg.slices){if(!chunks.has(sl.paraIdx))chunks.set(sl.paraIdx,[]);chunks.get(sl.paraIdx).push({page:pg.pageIndex+1,lines:sl.visualLines?.length||0});}
 const widowErrors=[];for(const [idx,parts]of chunks){if(parts.length>1&&resolveParagraphLayout(docState.paragraphs[idx]).widowControl!==false&&(parts[0].lines===1||parts.at(-1).lines===1))widowErrors.push({idx,parts});}
 const headingErrors=pages.filter(pg=>pg.slices.length&&pg.slices.at(-1).layout.keepNext).map(pg=>({page:pg.pageIndex+1,paragraph:pg.slices.at(-1).paraIdx}));
 const overflow=pages.filter(pg=>pg.usedBodyH+pg.usedFnH>pg.availHeightPx+0.02).map(pg=>({page:pg.pageIndex+1,overflow:pg.usedBodyH+pg.usedFnH-pg.availHeightPx}));
 const selected=pages.filter(pg=>pg.pageIndex>=13&&pg.pageIndex<=17).map(pg=>({page:pg.pageIndex+1,bodyHeight:pg.usedBodyH,noteHeight:pg.usedFnH,gap:pg.availHeightPx-pg.usedBodyH-pg.usedFnH,body:pg.slices.map(sl=>({idx:sl.paraIdx,before:sl.beforePx,after:sl.afterPx,lines:sl.visualLines.length,text:sl.atoms.map(a=>a.text||'').join('').slice(0,110)})),notes:pg.footnotes.map(n=>({id:n.fnId,label:n.label,start:n.startLine,end:n.endLine}))}));
 globalThis.__layoutIntegrity={pages:pages.length,noteErrors,noteWidowErrors,widowErrors,headingErrors,overflow,bodyParagraphs:chunks.size,noteIds:fragments.size,selected};
}
export function installLayoutIntegrity(html) {
 const marker='        docState.pages = pages;';if(html.split(marker).length!==2)throw Error('Missing layout integrity hook');
 const source=captureLayoutIntegrity.toString(),body=source.slice(source.indexOf('{')+1,-1);
 return html.replace(marker,body+'\n'+marker);
}
