import {patchDynamicPagination} from './sefer-pro-layout-candidate.mjs';
import {createRequire} from 'node:module';
import {readFile,mkdir,writeFile} from 'node:fs/promises';
import {join,resolve} from 'node:path';
const require=createRequire(join(process.env.RUNNER_TEMP,'sefer-pro-benchmark/package.json'));
const {chromium}=require('playwright');
const output=resolve('layout-probe-output');await mkdir(output,{recursive:true});
const original=await readFile('dist/sefer-studio/index.html','utf8');
const helper=await readFile('dist/sefer-studio/studio-pdf-download.js','utf8');
const base='https://akivagutnicki-crypto.github.io/akiva-publishing-kisvei-rav-tzadok/sefer-pro/';
const minimumNoteFunction=`
      function minimumFootnoteStartHeight(note) {
        let end=0, height=0;
        while (end<note.lines.length) {
          const start=end, first=note.lines[start], st=first.layout || {};
          while (end<note.lines.length && note.lines[end].paraIndex===first.paraIndex) end++;
          const count=st.keepLines ? end-start : Math.min(end-start,st.widowControl===false ? 1 : 2);
          height+=note.lines.slice(start,start+count).reduce((sum,line)=>sum+line.beforePx+line.heightPx+line.afterPx,0);
          if (count<end-start || !st.keepNext) break;
        }
        return height;
      }
`;
const variants=[
 {name:'geometric-baseline',custom:true,split:true,protect:true,singleRaise:true,kerning:'none',geometric:true},
 {name:'geometric-smart-justified',custom:true,split:true,protect:true,singleRaise:true,kerning:'none',geometric:true,smartJustify:true},
 {name:'geometric-smart-justified-sup58',custom:true,split:true,protect:true,singleRaise:true,kerning:'none',geometric:true,smartJustify:true,sup58:true},
 {name:'dynamic-geometric-smart-chains',custom:true,dynamic:true,chains:true,singleRaise:true,kerning:'none',geometric:true,smartJustify:true,sup58:true},
];
function replaceOnce(html,from,to){if(html.split(from).length!==2)throw new Error('Ambiguous test patch '+from.slice(0,80));return html.replace(from,to);}
function candidate(variant){
 let html=original;
 if(variant.custom)html=replaceOnce(html,'          docState.sectionLayouts = newSections;','          docState.sectionLayouts = newSections;\n          if (newParas.some(para => para.runs.some(run => run.type === \'fnRef\' && run.customMark))) docState.footnoteConfig.numberingMode = \'customMark\';');
 if(variant.split){
  html=replaceOnce(html,'      function rebuildDocumentLayout() {',minimumNoteFunction+'\n      function rebuildDocumentLayout() {');
  html=replaceOnce(html,'const newNoteHeight = newNotes.reduce((sum, fid) => sum + noteLayout(fid, curPage.contentWidthPx).heightPx, 0);',
   variant.firstOnly ? 'const newNoteHeight = newNotes.length ? minimumFootnoteStartHeight(noteLayout(newNotes[0], curPage.contentWidthPx)) : 0;' : 'const newNoteHeight = newNotes.reduce((sum, fid, index) => { const note = noteLayout(fid, curPage.contentWidthPx); return sum + (index === newNotes.length - 1 ? minimumFootnoteStartHeight(note) : note.heightPx); }, 0);');
 }
 if(variant.protect)html=replaceOnce(html,'if (!pendingNotes.length) appendNotePart(item, 0);','if (!pendingNotes.length) appendNotePart(item, Math.max(0, protectedHeight - line.heightPx - afterCost));');
 if(variant.kerning){
  html=replaceOnce(html,"      const measureCtx = measureCanvas.getContext('2d');","      const measureCtx = measureCanvas.getContext('2d');\n      measureCtx.fontKerning = '"+variant.kerning+"';");
  html=replaceOnce(html,'    .ws-page-sheet {\n','    .ws-page-sheet { font-kerning:'+variant.kerning+';\n');
 }
 if(variant.singleRaise){
  html=replaceOnce(html,'      const PAGE_BODY_INK_INSET_PX = 6;','      const PAGE_BODY_INK_INSET_PX = 0;');
  html=replaceOnce(html,'font-size: 0.74em; vertical-align: super;','font-size: 0.74em; vertical-align: baseline; position: relative; top: -0.5em;');
  html=replaceOnce(html,'font-size:0.72em;line-height:0;vertical-align:super;font-weight:400;margin:0','font-size:0.72em;line-height:0;vertical-align:baseline;position:relative;top:-0.5em;font-weight:400;margin:0');
 }
 if(variant.dynamic)html=patchDynamicPagination(html,variant);
 if(variant.tabs){
  html=replaceOnce(html,"          const a = atoms[i];\n          if (a.kind === 'lineBreak')",`          const a = atoms[i];
          if(a.kind === 'tab' && para.style !== 'BookContents') {
            const x=indentL+(lines.length===0?firstLineIndentPx:0)+curW;
            const stops=[indentL,...(st.tabs || []).filter(t=>t.align==='left').map(t=>t.positionPt*DPI/72)].filter(v=>v>x+0.01);
            const nextDefault=(Math.floor((x+0.01)/48)+1)*48;
            a.width=Math.max(0,Math.min(nextDefault,...stops)-x);
          }
          if (a.kind === 'lineBreak')`);
  html=replaceOnce(html,`html += '<span class="ws-toc-dots"></span>';`,`html += '<span style="display:inline-block;width:'+a.width+'px;text-indent:0"></span>';`);
 }
 html=replaceOnce(html,'        docState.pages = pages;',`        globalThis.__layoutStats = {pageCount:pages.length, pages:pages.map(p=>({page:p.pageIndex+1,body:p.usedBodyH,notes:p.usedFnH,available:p.availHeightPx,gap:p.availHeightPx-p.usedBodyH-p.usedFnH,paragraphs:p.slices.map(s=>s.paraIdx),start:p.slices.map(s=>s.atoms.filter(a=>a.text).map(a=>a.text).join('')).join(' ').slice(0,140),end:p.slices.map(s=>s.atoms.filter(a=>a.text).map(a=>a.text).join('')).join(' ').slice(-140),noteIds:p.footnotes.map(n=>n.fnId),continuations:p.footnotes.filter(n=>n.isContinuation).length}))};
        docState.pages = pages;`);
 if(variant.wordSup)html=html.replaceAll('* 0.72','* 0.65').replaceAll('font-size:0.72em','font-size:0.65em');
 html=replaceOnce(html,'        docState.pages = pages;',`        globalThis.__noteMeasure = Array.from(footnoteLayouts.entries()).map(([id,n])=>({id,lines:n.lines.length,height:n.heightPx,textLines:['1','4','8','15','21','22','23','24'].includes(id.split(':')[0])?n.lines.map(l=>l.atoms.map(a=>a.text || '').join('')):undefined}));
        docState.pages = pages;`);
 if(variant.geometric){
  html=replaceOnce(html,"      const measureCtx = measureCanvas.getContext('2d');","      const measureCtx = measureCanvas.getContext('2d'); measureCtx.textRendering = 'geometricPrecision';");
  html=replaceOnce(html,'    .ws-page-sheet { font-kerning:none;\n','    .ws-page-sheet { font-kerning:none; text-rendering:geometricPrecision;\n');
 }
 if(variant.sup58)html=html.replaceAll('* 0.72','* 0.58').replaceAll('font-size:0.72em','font-size:0.58em');
 if(variant.compressed){
  html=replaceOnce(html,"isSpace ? ' ' : part", "isSpace ? ' ' : part");
  html=replaceOnce(html,'atoms.push({ kind: \'word\', text: part, isSpace: isSpace, width: w, run: run });',"atoms.push({ kind: 'word', text: part, isSpace: isSpace, width: isSpace && basePt===8.5 ? w*0.8 : w, run: run });");
  html=replaceOnce(html,'data-fn-paragraph="${group.paraIndex}" dir=', 'data-fn-paragraph="${group.paraIndex}" data-diagnostic="compressed-space" dir=');
  html=replaceOnce(html,'font-size:${basePt}pt;line-height:${first.heightPx}px','font-size:${basePt}pt;word-spacing:-0.425pt;line-height:${first.heightPx}px');
 }
 if(variant.smartJustify){
  html=replaceOnce(html,"          if (!attachToPrev && !a.isSpace && curW + attachedWidth > availableWidth && curAtoms.some((atom) => !atom.isSpace)) {",`          const contentAtoms=curAtoms.slice();while(contentAtoms.length && contentAtoms[contentAtoms.length-1].isSpace)contentAtoms.pop();
          const contentWidth=contentAtoms.reduce((s,x)=>s+x.width,0),spaces=curAtoms.filter(x=>x.isSpace).reduce((s,x)=>s+x.width,0),originalSpaces=contentAtoms.filter(x=>x.isSpace).reduce((s,x)=>s+x.width,0);
          const overflow=curW+attachedWidth-availableWidth;
          const expandedRatio=originalSpaces ? (availableWidth-contentWidth+originalSpaces)/originalSpaces : 1;
          const shrunkRatio=spaces>overflow ? spaces/(spaces-overflow) : Infinity;
          const canShrink=st.jc==='both' && !curAtoms.some(x=>x.kind==='tab') && curW<=availableWidth && overflow>0 && overflow<=spaces*0.25 && shrunkRatio < 1+(expandedRatio-1)/1.7;
          if (!attachToPrev && !a.isSpace && curW + attachedWidth > availableWidth && !canShrink && curAtoms.some((atom) => !atom.isSpace)) {`);
 }
 return html;
}
const browser=await chromium.launch({headless:true});const results=[];
try{for(const variant of variants){
 const context=await browser.newContext({serviceWorkers:'block',acceptDownloads:true,viewport:{width:1440,height:1100},locale:'en-US'});
 const page=await context.newPage();const html=candidate(variant);
 await page.route(base+'**',async route=>{const path=new URL(route.request().url()).pathname;if(path===new URL(base).pathname)return route.fulfill({contentType:'text/html',body:html});if(path.endsWith('/studio-pdf-download.js'))return route.fulfill({contentType:'application/javascript',body:helper});return route.continue();});
 await page.goto(base+'#/studio',{waitUntil:'domcontentloaded',timeout:60000});
 const promise=page.waitForEvent('filechooser');await page.getByRole('banner').getByRole('button',{name:'Open .DOCX',exact:true}).click();
 await(await promise).setFiles(resolve('sources/akiva/docx/Tzidkas_HaTzaddik_Volume_I_7x10.docx'));
 await page.getByRole('contentinfo').getByText('2,084 bottom-of-page footnotes',{exact:true}).waitFor({state:'visible',timeout:60000});
 await page.locator('#loading-overlay').waitFor({state:'hidden',timeout:60000});
 const footer=await page.getByRole('contentinfo').innerText();
 const chapters=await page.locator('#sidebar-list button[data-goto-page]').evaluateAll(nodes=>nodes.map(n=>({label:n.querySelector('span')?.textContent,page:Number(n.getAttribute('data-goto-page'))})).filter(n=>/^Siman\s+\d+$/.test(n.label||'')));
 await page.locator('#status-page-indicator').click();await page.locator('#goto-p-inp').fill('8');await page.getByRole('button',{name:'Jump',exact:true}).click();
 await page.locator('.ws-page-sheet[data-page-sheet="7"]').waitFor({state:'visible',timeout:15000});
 const geometry=await page.locator('.ws-page-sheet').evaluateAll(sheets=>sheets.map(sheet=>{
  const body=sheet.querySelector('.ws-page-body'),note=sheet.querySelector('.ws-page-footnotes'),b=body.getBoundingClientRect(),n=note?.getBoundingClientRect();
  const paragraphs=Array.from(body.children);const last=Math.max(b.top,...paragraphs.map(p=>p.getBoundingClientRect().bottom));
  return {page:Number(sheet.getAttribute('data-page-sheet'))+1,bodyCapacityPx:b.height,bodyContentPx:last-b.top,gapBeforeNotesPx:n?n.top-last:null,
    body:paragraphs.map(p=>({paragraph:p.getAttribute('data-para-idx'),lineHeight:getComputedStyle(p).lineHeight,fontSize:getComputedStyle(p).fontSize})),
    notes:Array.from(sheet.querySelectorAll('[data-fn-body]')).map(note=>({id:note.getAttribute('data-fn-body'),label:note.querySelector('sup')?.textContent,height:note.getBoundingClientRect().height}))};
 }));
 const stats=await page.evaluate(()=>globalThis.__layoutStats);
 const result={variant,footer,chapters,geometry,stats};results.push(result);await writeFile(join(output,'variants.json'),JSON.stringify(results,null,2));
 console.log('PAGINATION_VARIANT '+JSON.stringify({name:variant.name,footer,chapters,geometry:geometry.filter(p=>p.page>=7&&p.page<=10),stats:{firstPages:stats.pages.filter(p=>p.page>=7&&p.page<=12),totalGap:stats.pages.slice(6).reduce((s,p)=>s+p.gap,0),continuations:stats.pages.reduce((s,p)=>s+p.continuations,0),largestGaps:stats.pages.slice(6).sort((a,b)=>b.gap-a.gap).slice(0,8)}}));
 console.log('NOTE_MEASURE '+JSON.stringify({name:variant.name,totalLines:(await page.evaluate(()=>globalThis.__noteMeasure)).reduce((s,n)=>s+n.lines,0),examples:(await page.evaluate(()=>globalThis.__noteMeasure)).filter(n=>n.textLines)}));
 for(const p of [7,8,9,10]){
  await page.locator('#status-page-indicator').click();await page.locator('#goto-p-inp').fill(String(p));await page.getByRole('button',{name:'Jump',exact:true}).click();
  const sheet=page.locator('.ws-page-sheet[data-page-sheet="'+(p-1)+'"]');await sheet.waitFor({state:'visible',timeout:15000});
  const actual=await sheet.locator('[data-fn-body]').evaluateAll(notes=>notes.filter(n=>['4','8','15','21','22','23','24'].includes(n.getAttribute('data-fn-body'))).map(n=>{
    const lines=new Map();const walker=document.createTreeWalker(n,NodeFilter.SHOW_TEXT);
    for(let node;node=walker.nextNode();) {if(node.parentElement.closest('sup'))continue;for(const m of node.textContent.matchAll(/\S+/gu)) {const range=document.createRange();range.setStart(node,m.index);range.setEnd(node,m.index+m[0].length);for(const r of range.getClientRects()){if(r.height<10)continue;const y=Math.round(r.top*2)/2;const row=lines.get(y)||[];row.push({x:r.left,text:m[0]});lines.set(y,row);}}}
    return {id:n.getAttribute('data-fn-body'),allocatedHeight:n.getBoundingClientRect().height,lines:Array.from(lines).sort((a,b)=>a[0]-b[0]).map(([y,row])=>row.sort((a,b)=>a.x-b.x).map(w=>w.text).join(' '))};
  }));console.log('ACTUAL_NOTE_LINES '+JSON.stringify({name:variant.name,page:p,notes:actual}));
 }
 await context.close();
} } finally{await browser.close();}
await writeFile(join(output,'variants.json'),JSON.stringify(results,null,2));
