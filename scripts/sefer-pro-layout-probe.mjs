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
 {name:'baseline'},
 {name:'custom-split-protect',custom:true,split:true,protect:true},
 {name:'custom-split-kerning-none',custom:true,split:true,protect:true,kerning:'none'},
 {name:'custom-split-kerning-normal',custom:true,split:true,protect:true,kerning:'normal'},
 {name:'custom-split-single-raise',custom:true,split:true,protect:true,singleRaise:true},
 {name:'custom-split-single-raise-none',custom:true,split:true,protect:true,singleRaise:true,kerning:'none'},
 {name:'custom-split-single-raise-normal',custom:true,split:true,protect:true,singleRaise:true,kerning:'normal'},
 {name:'ordered-continuations-single-raise-normal',custom:true,split:true,firstOnly:true,protect:true,singleRaise:true,kerning:'normal'},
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
 const result={variant,footer,chapters,geometry};results.push(result);await writeFile(join(output,'variants.json'),JSON.stringify(results,null,2));
 console.log('PAGINATION_VARIANT '+JSON.stringify({name:variant.name,footer,chapters:chapters.filter(c=>Number(c.label.match(/\d+/)[0])<=15),geometry:geometry.filter(p=>p.page>=7&&p.page<=10)}));
 await context.close();
} } finally{await browser.close();}
await writeFile(join(output,'variants.json'),JSON.stringify(results,null,2));
