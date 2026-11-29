import {createRequire} from 'node:module';
import {readFile,mkdir,writeFile} from 'node:fs/promises';
import {join,resolve} from 'node:path';
import {applyReconciliation} from './sefer-pro-reconciliation-candidate.mjs';
const require=createRequire(join(process.env.RUNNER_TEMP,'sefer-pro-benchmark/package.json'));
const {chromium}=require('playwright');
const output=resolve('layout-probe-output');await mkdir(output,{recursive:true});
const original=await readFile('dist/sefer-studio/index.html','utf8'),helper=await readFile('dist/sefer-studio/studio-pdf-download.js','utf8');
const reference=JSON.parse(await readFile(join(output,'libreoffice-layout.json'),'utf8')).chapter_pages;
const base='https://akivagutnicki-crypto.github.io/akiva-publishing-kisvei-rav-tzadok/sefer-pro/';
const variants=[
 {name:'packed-ordered-coanchors',widows:true,headingChains:true,suppressTopBefore:true,supBaseline:true,noteCohorts:true,packPending:true},
 {name:'footnote-paragraph-widows',widows:true,headingChains:true,suppressTopBefore:true,supBaseline:true,noteCohorts:true,packPending:true,noteWidows:true},
];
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
const browser=await chromium.launch({headless:true});const results=[];
try{for(const variant of variants){
 const context=await browser.newContext({serviceWorkers:'block',viewport:{width:1440,height:1100},locale:'en-US'}),page=await context.newPage();
 let html=applyReconciliation(original,variant);
 const fn=captureLayoutIntegrity.toString(),body=fn.slice(fn.indexOf('{')+1,-1);
 html=html.replace('        docState.pages = pages;',body+'\n        docState.pages = pages;');
 await page.route(base+'**',route=>{const path=new URL(route.request().url()).pathname;if(path===new URL(base).pathname)return route.fulfill({contentType:'text/html',body:html});if(path.endsWith('/studio-pdf-download.js'))return route.fulfill({contentType:'application/javascript',body:helper});return route.continue();});
 const errors=[];page.on('pageerror',e=>errors.push(e.message));
 await page.goto(base+'#/studio',{waitUntil:'domcontentloaded',timeout:60000});
 const chooser=page.waitForEvent('filechooser');await page.getByRole('banner').getByRole('button',{name:'Open .DOCX',exact:true}).click();await(await chooser).setFiles(resolve('sources/akiva/docx/Tzidkas_HaTzaddik_Volume_I_7x10.docx'));
 await page.getByRole('contentinfo').getByText('2,084 bottom-of-page footnotes',{exact:true}).waitFor({state:'visible',timeout:60000});await page.locator('#loading-overlay').waitFor({state:'hidden',timeout:60000});
 const footer=await page.getByRole('contentinfo').innerText();
 const chapters=await page.locator('#sidebar-list button[data-goto-page]').evaluateAll(nodes=>nodes.map(n=>({label:n.querySelector('span')?.textContent,page:Number(n.getAttribute('data-goto-page'))})).filter(n=>/^Siman\s+\d+$/.test(n.label||'')));
 const integrity=await page.evaluate(()=>globalThis.__layoutIntegrity);
 const matches=chapters.filter(c=>reference[Number(c.label.match(/\d+/)[0])]===c.page).length;
 const result={variant,footer,chapters,matches,integrity,errors};results.push(result);await writeFile(join(output,'variants.json'),JSON.stringify(results,null,2));
 console.log('LAYOUT_RULE_RESULT '+JSON.stringify({name:variant.name,footer,matches,chapters,integrity:{...integrity,selected:undefined},errors}));
 if(variant.name==='complete-rules')console.log('LAYOUT_DETAIL '+JSON.stringify(integrity.selected));
 await context.close();
}}finally{await browser.close();}
