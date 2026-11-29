// Review candidate only; this module is used by the isolated full-book test.
export function applyReconciliation(original) {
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
 if(variant.sup58)html=html.replaceAll('* 0.72','* 0.58').replaceAll('font-size:0.72em','font-size:0.58em');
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
 return patchFixedPagePositions(patchMeasuredRendering(html));
}
function measuredLinesHtml(lines,basePt,st,contentWidth,lead='') {
 const pad=((st.indentLeftPt||0)+(st.indentRightPt||0))*DPI/72;
 return lines.map(line=>{
  const atoms=line.atoms.slice();while(atoms.length&&atoms[atoms.length-1].isSpace)atoms.pop();while(atoms.length&&atoms[0].isSpace)atoms.shift();
  const indent=line.isFirst ? (st.firstLinePt||0)*DPI/72 : 0;
  const natural=atoms.reduce((sum,a)=>sum+a.width,0),spaces=atoms.filter(a=>a.isSpace).length;
  const spacing=spaces ? Math.min(0,(contentWidth-pad-indent-natural)/spaces) : 0;
  const hasLead=atoms.some(a=>a.run?.footnoteLead);
  const body=renderAtomsHtml(atoms.filter(a=>!a.run?.footnoteLead),basePt,st);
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
