// Review candidate only; this module is used by the isolated full-book test.
export function applyReconciliation(original, options={widows:true,headingChains:true,suppressTopBefore:true,supBaseline:true,noteCohorts:true,packPending:true,noteWidows:true,inkInsetPx:0.5}) {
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

 if(variant.wordSup)html=html.replaceAll('* 0.72','* 0.65').replaceAll('font-size:0.72em','font-size:0.65em');
 if(variant.geometric){
  html=replaceOnce(html,"      const measureCtx = measureCanvas.getContext('2d');","      const measureCtx = measureCanvas.getContext('2d'); measureCtx.textRendering = 'geometricPrecision';");
  html=replaceOnce(html,'    .ws-page-sheet { font-kerning:none;\n','    .ws-page-sheet { font-kerning:none; text-rendering:geometricPrecision;\n');
 }
 if(variant.sup58) {
  for(const expr of ['(run.pt || basePt)','rPt','(refRun.pt || basePt)','(r.pt || basePt)','fnSizePt'])html=html.replaceAll(expr+' * 0.72',expr+' * 0.58');
  html=html.replaceAll('run.pt / 0.72','run.pt / 0.58').replaceAll('font-size:0.72em','font-size:0.58em');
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

 const html=candidate({custom:true,split:true,protect:true,singleRaise:true,kerning:'none',geometric:true,smartJustify:true,sup58:true});
 return patchPdfRetryProgress(patchDocumentTypography(patchPageBreakRules(patchFixedPagePositions(patchMeasuredRendering(html)),options)));
}
function patchPdfRetryProgress(html) {
 return html.replace('downloadImmediately:!prepareOnly});',`downloadImmediately:!prepareOnly,onRetry:()=>{
            if (exportStatus) exportStatus.textContent='Creating PDF… retrying once';
            setLoading(true,'Retrying PDF export…','The connection took too long. Retrying automatically.',60);
          }});`)
 .replace('pages:result.pageCount,seconds:+seconds,bytes:result.size','pages:result.pageCount,seconds:+seconds,bytes:result.size,attempts:result.attempts')
 .replace('studio-pdf-download.js?v=4','studio-pdf-download.js?v=5');
}
function measuredLinesHtml(lines,basePt,st,contentWidth,lead='') {
 const pad=((st.indentLeftPt||0)+(st.indentRightPt||0))*DPI/72;
 return lines.map(line=>{
  const sourceAtoms=line.atoms;
  const atoms=sourceAtoms.slice();while(atoms.length&&atoms[atoms.length-1].isSpace)atoms.pop();while(atoms.length&&atoms[0].isSpace)atoms.shift();
  const indent=line.isFirst ? (st.firstLinePt||0)*DPI/72 : 0;
  const natural=atoms.reduce((sum,a)=>sum+a.width,0),spaces=atoms.filter(a=>a.isSpace).length;
  const spacing=spaces ? Math.min(0,(contentWidth-pad-indent-natural)/spaces) : 0;
  const hasLead=atoms.some(a=>a.run?.footnoteLead);
  const body=renderAtomsHtml(sourceAtoms.filter(a=>!a.run?.footnoteLead),basePt,st);
  const justified=st.jc==='both'&&!line.isLast;
  return `<div class="ws-layout-line" style="height:${line.heightPx}px;text-indent:${indent}px;word-spacing:${spacing}px;text-align-last:${justified?'justify':'auto'}">${hasLead?lead:''}${body||'<br/>'}</div>`;
 }).join('');
}
function patchMeasuredRendering(html){
 const replace=(from,to)=>{if(html.split(from).length!==2)throw Error('Ambiguous print correction '+from.slice(0,50));html=html.replace(from,to);};
 replace('    .ws-para-slice {','    .ws-layout-line { display:block;white-space:nowrap;overflow:visible;line-height:inherit; }\n    .ws-para-slice {');
 replace('      function buildPageSheetHtml(pg, scale, editable) {',measuredLinesHtml.toString()+'\n      function buildPageSheetHtml(pg, scale, editable) {');
 replace('            activeSlice.atoms.push(...line.atoms);','            if(!activeSlice.visualLines)activeSlice.visualLines=[];\n            activeSlice.visualLines.push(line);\n            activeSlice.atoms.push(...line.atoms);');
 replace('const inner = renderAtomsHtml(tocReference ? tocReference.atoms : sl.atoms, basePt, st) +','const inner = (isToc || !sl.visualLines ? renderAtomsHtml(tocReference ? tocReference.atoms : sl.atoms, basePt, st) : measuredLinesHtml(sl.visualLines,basePt,st,pg.contentWidthPx)) +');
 replace('const body = renderAtomsHtml(atoms.filter((atom) => !(atom.run && atom.run.footnoteLead)), basePt, st);','const body = measuredLinesHtml(group.lines,basePt,st,pg.contentWidthPx,lead);');
 replace("${lead}${body || '<br/>'}","${body || '<br/>'}");
 replace("if (node !== container && ['DIV','P'].includes(node.tagName) && node.nextSibling)","if (node !== container && !node.classList.contains('ws-layout-line') && ['DIV','P'].includes(node.tagName) && node.nextSibling)");
 return html;
}

function fixedPageComposition() {
 const inset=(css)=>`position:absolute;left:${pg.padLeft}px;right:${pg.padRight}px;${css};`;
 const position=(markup,css)=>markup.replace('style="','style="'+inset(css));
 return `<div class="ws-page-sheet" data-page-sheet="${pg.pageIndex}" style="${sheetStyle}">` +
   position(headerHtml,'top:0') +
   `<div class="ws-page-body" style="${inset(`top:${pg.padTop}px;bottom:${pg.padBottom+pg.usedFnH}px`)}padding-top:${PAGE_BODY_INK_INSET_PX}px">${bodyHtml}</div>` +
   position(fnSectionHtml,`bottom:${pg.padBottom}px`) +
   position(footerHtml,'bottom:0') +
   '</div>';
}
function patchFixedPagePositions(html) {
 const from='        return `<div class="ws-page-sheet" data-page-sheet="${pg.pageIndex}" style="${sheetStyle}">` +';
 const start=html.indexOf(from),end=html.indexOf('      function renderStagesVirtual',start);
 if(start<0||end<0)throw Error('Missing page composition');
 const fn=fixedPageComposition.toString(),body=fn.slice(fn.indexOf('{')+1,-1);
 return html.slice(0,start)+body+'\n      }\n\n'+html.slice(end);
}
function headingCarryHelpers() {
 function takeHeadingChain() {
  const result=[];
  for(let i=curPage.slices.length-1;i>=0;i--) {
   const sl=curPage.slices[i];
   if(!sl.isStart||!sl.isEnd||!sl.layout.keepNext||sl.atoms.some(a=>a.kind==='fnRef'))break;
   result.unshift(sl);
  }
  if(result.length===curPage.slices.length && !curPage.footnotes.length)return [];
  for(const sl of result)curPage.usedBodyH-=sl.beforePx+sl.afterPx+sl.visualLines.reduce((sum,l)=>sum+l.heightPx,0);
  if(result.length)curPage.slices.splice(-result.length);
  curPage.trailingAfterPx=curPage.slices.at(-1)?.afterPx||0;
  return result;
 }
 function headingChainHeight(chain,automatic) {
  let height=0,after=0;
  for(let i=0;i<chain.length;i++) {
   const sl=chain[i],st=sl.layout;
   const before=i===0&&automatic&&SUPPRESS_AUTO_TOP_BEFORE?0:Math.max(0,(st.beforePt||0)*DPI/72-after);
   height+=before+sl.visualLines.reduce((sum,l)=>sum+l.heightPx,0)+sl.afterPx;after=sl.afterPx;
  }
  return height;
 }
 function putHeadingChain(chain,automatic) {
  for(let i=0;i<chain.length;i++) {
   const sl={...chain[i]};
   sl.beforePx=i===0&&automatic&&SUPPRESS_AUTO_TOP_BEFORE?0:Math.max(0,(sl.layout.beforePt||0)*DPI/72-curPage.trailingAfterPx);
   curPage.slices.push(sl);curPage.usedBodyH+=sl.beforePx+sl.afterPx+sl.visualLines.reduce((sum,l)=>sum+l.heightPx,0);
   curPage.trailingAfterPx=sl.afterPx;
   for(const bookmark of wrapParagraphIntoLines(docState.paragraphs[sl.paraIdx],sl.paraIdx,curPage.contentWidthPx).bookmarks)docState.bookmarkPageMap[bookmark]=curPage.pageIndex+1;
  }
 }
}
function patchPageBreakRules(html,options) {
 const replace=(from,to)=>{if(html.split(from).length!==2)throw Error('Ambiguous pagination correction '+from.slice(0,70));html=html.replace(from,to);};
 if(options.packPending)replace('            if (pendingNotes.length) curPage = makeNewPage();','            if (item.startLine < item.layout.lines.length) curPage = makeNewPage();');
 if(options.supBaseline)replace('    .ws-para-slice {','    .ws-page-sheet sup,.ws-page-sheet sub { vertical-align:baseline;position:relative;line-height:0; }\n    .ws-para-slice {');
 if(options.inkInsetPx)replace('const PAGE_BODY_INK_INSET_PX = 0;','const PAGE_BODY_INK_INSET_PX = '+Number(options.inkInsetPx)+';');
 if(options.widows) {
  replace("            if (pendingNotes.length) { beginNextPage(line.heightPx); activeSlice = null; }\n            const newNotes = line.fnIds.filter((fid) => !allocatedNotes.has(fid));",`            const protectedCount=st.widowControl===false ? 1 : lIdx===0&&wrapped.lines.length===3 ? 3 : wrapped.lines.length>1&&(lIdx===0||lIdx===wrapped.lines.length-2) ? 2 : 1;
            const protectedLines=wrapped.lines.slice(lIdx,lIdx+protectedCount);
            const protectedIds=[...new Set(protectedLines.flatMap(item=>item.fnIds))].filter(fid=>!allocatedNotes.has(fid));
            const newNotes = line.fnIds.filter((fid) => !allocatedNotes.has(fid));
            const protectedNoteCost=protectedIds.reduce((sum,fid,index)=>{const note=noteLayout(fid,curPage.contentWidthPx);return sum+(index===protectedIds.length-1?minimumFootnoteStartHeight(note):note.heightPx);},0);
            const futureNoteReserve=protectedIds.some(fid=>!newNotes.includes(fid)) ? Math.max(0,protectedNoteCost-newNotes.reduce((sum,fid)=>sum+noteLayout(fid,curPage.contentWidthPx).heightPx,0)) : 0;
            if (pendingNotes.length && protectedIds.length) { beginNextPage(protectedLines.reduce((sum,item)=>sum+item.heightPx,0)+protectedNoteCost); activeSlice = null; }`);
  replace('            let protectedHeight = line.heightPx + afterCost;\n            if (st.widowControl !== false && wrapped.lines.length > 1 && (lIdx === 0 || lIdx === wrapped.lines.length - 2)) protectedHeight += wrapped.lines[lIdx + 1].heightPx;', '            const protectedHeight = protectedLines.reduce((sum,item)=>sum+item.heightPx+(item.isLast?wrapped.afterPx:0),0);');
  replace('const newNoteHeight = newNotes.reduce((sum, fid, index) => { const note = noteLayout(fid, curPage.contentWidthPx); return sum + (index === newNotes.length - 1 ? minimumFootnoteStartHeight(note) : note.heightPx); }, 0);','const newNoteHeight = protectedNoteCost;');
  if(options.noteCohorts) {
   const expression='const protectedNoteCost=protectedIds.reduce((sum,fid,index)=>{const note=noteLayout(fid,curPage.contentWidthPx);return sum+(index===protectedIds.length-1?minimumFootnoteStartHeight(note):note.heightPx);},0);';
   replace(expression,`const cohorts=protectedLines.map(item=>item.fnIds.filter(fid=>protectedIds.includes(fid)));
            const lastCohort=cohorts.filter(ids=>ids.length).at(-1)||[];
            const anchorIndex=protectedIds.indexOf(lastCohort[0]);
            const protectedNoteCost=protectedIds.slice(0,anchorIndex+1).reduce((sum,fid,index)=>{const note=noteLayout(fid,curPage.contentWidthPx);return sum+(index===anchorIndex?minimumFootnoteStartHeight(note):note.heightPx);},0);`);
  } else if(options.noteFirstOnly) {
   replace('const protectedNoteCost=protectedIds.reduce((sum,fid,index)=>{const note=noteLayout(fid,curPage.contentWidthPx);return sum+(index===protectedIds.length-1?minimumFootnoteStartHeight(note):note.heightPx);},0);','const protectedNoteCost=protectedIds.length?minimumFootnoteStartHeight(noteLayout(protectedIds[0],curPage.contentWidthPx)):0;');
  }
  replace('const separator = newNotes.length && !curPage.footnotes.length ? separatorHeightPx : 0;','const separator = protectedIds.length && !curPage.footnotes.length ? separatorHeightPx : 0;');
  replace('              beginNextPage(line.heightPx);', '              beginNextPage(protectedHeight+newNoteHeight+(lIdx===0?'+(options.suppressTopBefore?'0':'wrapped.beforePx')+':0));');
  replace('appendNotePart(item, Math.max(0, protectedHeight - line.heightPx - afterCost))','appendNotePart(item, Math.max(0, protectedHeight - line.heightPx - afterCost)+futureNoteReserve)');
 }
 if(options.headingChains||options.suppressTopBefore) {
  const start=html.indexOf('        function beginNextPage(bodyReserve) {'),end=html.indexOf('\n        for (let pIdx = 0;',start);
  if(start<0||end<0)throw Error('Missing automatic page creation');
  let block=html.slice(start,end).replace('function beginNextPage(bodyReserve) {',`function beginNextPage(bodyReserve,automatic=true) {
          const headings=${options.headingChains?'takeHeadingChain()':'[]'};
          bodyReserve=(bodyReserve||0)+headingChainHeight(headings,automatic);`);
  block=block.replaceAll('curPage = makeNewPage();','curPage = makeNewPage(); curPage.autoFlowBreak=automatic;');
  const last=block.lastIndexOf('        }');block=block.slice(0,last)+'          putHeadingChain(headings,automatic);\n'+block.slice(last);
  const helper=headingCarryHelpers.toString();const functions=helper.slice(helper.indexOf('{')+1,-1).replaceAll('SUPPRESS_AUTO_TOP_BEFORE',String(!!options.suppressTopBefore));
  html=html.slice(0,start)+functions+'\n'+block+html.slice(end);
  replace('beginNextPage(wrapped.lines[0].heightPx);\n          const paragraphHeight','beginNextPage(wrapped.lines[0].heightPx,false);\n          const paragraphHeight');
  if(options.suppressTopBefore) {
   replace('let beforeCost = lIdx === 0 ? Math.max(0, wrapped.beforePx - curPage.trailingAfterPx) : 0;','let beforeCost = lIdx === 0 && !(curPage.autoFlowBreak && !curPage.usedBodyH) ? Math.max(0, wrapped.beforePx - curPage.trailingAfterPx) : 0;');
   replace('beforeCost = lIdx === 0 ? wrapped.beforePx : 0;','beforeCost = lIdx === 0 && !curPage.autoFlowBreak ? wrapped.beforePx : 0;');
  }
 }
 return options.noteWidows?patchFootnoteWidows(html):html;
}
function fitFootnoteFragmentEnd(note,start,end,maxHeight) {
 const lines=note.lines;
 if(end<lines.length && end>start) {
  const para=lines[end].paraIndex,st=lines[end].layout||{};
  let a=end,b=end;while(a>0&&lines[a-1].paraIndex===para)a--;while(b<lines.length&&lines[b].paraIndex===para)b++;
  const shown=end-Math.max(a,start),remaining=b-end;
  const wholeHeight=lines.slice(a,b).reduce((sum,l)=>sum+l.beforePx+l.heightPx+l.afterPx,0);
  if(shown>0) {
   if(st.keepLines&&wholeHeight<=maxHeight)end=Math.max(a,start);
   else if(st.widowControl!==false) {
    if(shown===1||remaining===1&&shown===2)end=Math.max(a,start);
    else if(remaining===1)end--;
   }
  }
 }
 return end;
}
function patchFootnoteWidows(html) {
 const replace=(from,to)=>{if(html.split(from).length!==2)throw Error('Ambiguous note split correction '+from.slice(0,50));html=html.replace(from,to);};
 replace("const count=st.keepLines ? end-start : Math.min(end-start,st.widowControl===false ? 1 : 2);","const count=st.keepLines ? end-start : Math.min(end-start,st.widowControl===false ? 1 : end-start===3 ? 3 : 2);");
 replace('        function appendNotePart(item, bodyReserve) {',fitFootnoteFragmentEnd.toString()+'\n        function appendNotePart(item, bodyReserve) {');
 replace(`          if (end === start) return false;
          // Avoid a lone continuation line when two or more fit in this fragment.
          if (note.lines.length - end === 1 && end - start > 2) {
            end--;
            const last = note.lines[end];
            height -= last.beforePx + last.heightPx + last.afterPx;
          }`,`          end=fitFootnoteFragmentEnd(note,start,end,curPage.availHeightPx-separatorHeightPx);
          if (end === start) return false;
          height=note.lines.slice(start,end).reduce((sum,line)=>sum+line.beforePx+line.heightPx+line.afterPx,0);`);
 return html;
}
function runKerning(run,style,pt) {
 const threshold=run?.kerningPt??style?.kerningPt;
 return Number.isFinite(threshold)&&pt>=threshold?'normal':'none';
}
function patchDocumentTypography(html) {
 const replace=(from,to)=>{if(html.split(from).length!==2)throw Error('Ambiguous typography correction '+from.slice(0,65));html=html.replace(from,to);};
 replace("else if (name === 'spacing' && Number.isFinite(+val)) fmt.letterSpacingPt = +val / 20;","else if (name === 'spacing' && Number.isFinite(+val)) fmt.letterSpacingPt = +val / 20;\n          else if (name === 'kern' && Number.isFinite(+val)) fmt.kerningPt = +val / 2;");
 replace('                  i: fmt.italic\n                });','                  i: fmt.italic,\n                  kerningPt: fmt.kerningPt\n                });');
 replace('if (fmt.letterSpacingPt !== undefined) runObj.letterSpacingPt = fmt.letterSpacingPt;','if (fmt.letterSpacingPt !== undefined) runObj.letterSpacingPt = fmt.letterSpacingPt;\n                if (fmt.kerningPt !== undefined) runObj.kerningPt = fmt.kerningPt;');
 replace('      function measureWordPx(word, pt, bold, italic, fontFamily) {',runKerning.toString()+'\n      function measureWordPx(word, pt, bold, italic, fontFamily, kerning="none") {');
 replace("const key = font + ':' + word;","const key = font + ':' + kerning + ':' + word;");
 replace('const w = measureCtx.measureText(word).width;','if (measureCtx.fontKerning!==kerning) measureCtx.fontKerning=kerning;\n        const w = measureCtx.measureText(word).width;');
 replace('resolveFontFamily(run.fontFamily || st.fontFamily));\n            atoms.push({ kind: \'fnRef\'', 'resolveFontFamily(run.fontFamily || st.fontFamily),runKerning(run,st,run.pt||basePt));\n            atoms.push({ kind: \'fnRef\'');
 replace('run.b ?? st.bold, run.i ?? st.italic, family);','run.b ?? st.bold, run.i ?? st.italic, family,runKerning(run,st,rPt));');
 replace("const styles = [`font-size:${r.pt || basePt}pt`, 'line-height:0'];","const styles = [`font-size:${r.pt || basePt}pt`, 'line-height:0',`font-kerning:${runKerning(r,st,r.pt||basePt)}`];");
 replace('font-family:${resolveFontFamily(refRun.fontFamily || st.fontFamily)};padding:0','font-family:${resolveFontFamily(refRun.fontFamily || st.fontFamily)};font-kerning:${runKerning(refRun,st,refRun.pt||basePt)};padding:0');
 replace("if (changed('letterSpacingPt')) value(rPr, 'spacing', format.letterSpacingPt == null ? null : Math.round(format.letterSpacingPt * 20));","if (changed('letterSpacingPt')) value(rPr, 'spacing', format.letterSpacingPt == null ? null : Math.round(format.letterSpacingPt * 20));\n          if (changed('kerningPt')) value(rPr, 'kern', format.kerningPt == null ? null : Math.round(format.kerningPt * 2));");
 replace("          docState.footnoteConfig.numberingMode = 'sequential';\n          const settingsEntry", "          docState.footnoteConfig.numberingMode = 'sequential';\n          docState.compatibilityMode = 14;\n          const settingsEntry");
 replace("const mirror = settings.getElementsByTagNameNS('*', 'mirrorMargins')[0];","const mode=Array.from(settings.getElementsByTagNameNS('*','compatSetting')).find(el=>getAttr(el,'name')==='compatibilityMode');\n            if (mode && Number.isInteger(+getAttr(mode,'val'))) docState.compatibilityMode=+getAttr(mode,'val');\n            const mirror = settings.getElementsByTagNameNS('*', 'mirrorMargins')[0];");
 replace("const canShrink=st.jc==='both'", "const canShrink=(docState.compatibilityMode??15)>=15 && st.jc==='both'");
 return html;
}
