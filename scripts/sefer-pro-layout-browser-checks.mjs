function layoutBrowserChecks() {
 const passed=[];
 function check(name,condition){if(!condition)throw Error('Layout edit regression: '+name);passed.push(name);}
 const style={pt:9.5,jc:'left',fontFamily:'Times New Roman',line:1.15,beforePt:0,afterPt:0,indentLeftPt:0,indentRightPt:0,firstLinePt:0};
 const original={type:'text',text:'Alpha beta gamma delta',sourceRunIndex:0,pt:9.5,b:false,i:false,fontFamily:'Times New Roman'};
 const atom=text=>({kind:'word',text,isSpace:/^\s+$/.test(text),width:measureWordPx(text,9.5,false,false,resolveFontFamily('Times New Roman')),run:original});
 const lines=[{atoms:[atom('Alpha'),atom(' '),atom('beta'),atom(' ')],heightPx:16,isFirst:true,isLast:false},{atoms:[atom('gamma'),atom(' '),atom('delta')],heightPx:16,isFirst:false,isLast:true}];
 const box=document.createElement('div');box.style.cssText='font-size:9.5pt;color:#000;font-family:'+resolveFontFamily('Times New Roman');document.body.appendChild(box);
 const plain=runs=>runs.map(r=>r.type==='lineBreak'?'\n':r.text||'').join('');
 try {
  box.innerHTML=measuredLinesHtml(lines,9.5,style,500);
  check('wrapped rows retain source spaces and add no hard breaks',plain(readEditedInlineRuns(box,[original]))===original.text);
  const second=box.querySelectorAll('.ws-layout-line')[1].querySelector('[data-source-run-index]');second.firstChild.nodeValue=second.firstChild.nodeValue.replace('gamma','GAMMA');
  check('editing a wrapped row retains the paragraph',plain(readEditedInlineRuns(box,[original]))==='Alpha beta GAMMA delta');
  box.innerHTML=measuredLinesHtml([{...lines[0],atoms:[atom('Alpha'),{kind:'lineBreak',width:0,run:original}]},{...lines[1],atoms:[atom('gamma')]}],9.5,style,500);
  check('authored line breaks survive editing',plain(readEditedInlineRuns(box,[original]))==='Alpha\ngamma');
  const sup={...original,text:'23',sup:true,pt:8.5};box.innerHTML=renderAtomsHtml([{kind:'word',text:'23',width:5,isSpace:false,run:sup}],9.5,style);
  const recovered=readEditedInlineRuns(box,[sup])[0];check('superscript editing retains its authored point size',recovered.sup&&Math.abs(recovered.pt-8.5)<0.03);
  const xml=new DOMParser().parseFromString('<w:rPr xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:kern w:val="12"/></w:rPr>','application/xml');
  check('OpenXML kerning thresholds retain half-point units',parseRunFormatting(xml.documentElement).kerningPt===6);
  check('kerning inherits and obeys its size threshold',runKerning({}, {kerningPt:6},9.5)==='normal'&&runKerning({kerningPt:12},{kerningPt:6},9.5)==='none'&&runKerning({}, {},9.5)==='none');
  const prior=docState.compatibilityMode;
  try {
   const words='alpha beta gamma delta epsilon zeta eta theta';
   const width=measureWordPx('alpha beta gamma delta',9.5,false,false,resolveFontFamily('Times New Roman'))-measureWordPx(' ',9.5,false,false,resolveFontFamily('Times New Roman'))*.1;
   docState.compatibilityMode=14;const old=wrapParagraphIntoLines({runs:[{...original,text:words}]},-1,width,{...style,jc:'both'});
   docState.compatibilityMode=15;const modern=wrapParagraphIntoLines({runs:[{...original,text:words}]},-1,width,{...style,jc:'both'});
   check('Word compatibility mode controls shrinking justified spaces',modern.lines[0].atoms.filter(a=>a.kind==='word'&&!a.isSpace).length>old.lines[0].atoms.filter(a=>a.kind==='word'&&!a.isSpace).length);
  }finally{docState.compatibilityMode=prior;}
 }finally{box.remove();}
 return {passed:passed.length,names:passed};
}
export function installLayoutBrowserChecks(html) {
 const marker='        docState.pages = pages;';if(html.split(marker).length!==2)throw Error('Missing test hook');
 return html.replace(marker,'        globalThis.__checkLayoutEditor = '+layoutBrowserChecks.toString()+';\n'+marker);
}
