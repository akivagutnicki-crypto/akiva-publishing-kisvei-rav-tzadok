import test from 'node:test';
import assert from 'node:assert/strict';
import vm from 'node:vm';
import {readFileSync} from 'node:fs';
const raw=readFileSync(new URL('../../dist/sefer-studio/index.html',import.meta.url),'utf8');
const html=raw;
const from=html.indexOf('      function minimumFootnoteStartHeight(note) {'),to=html.indexOf('\n      // =========================================================================\n      // 7.',from);
const code=html.slice(from,to);
function paginate(paras,notes,settings={}) {
 const styles={pt:9.5,line:1,beforePt:0,afterPt:0,widowControl:true,...settings};
 const wrapped=(p)=>({styleObj:{...styles,...p.style},beforePx:(p.style?.beforePt||0)/72,afterPx:0,bookmarks:p.bookmarks||[],lines:p.refs.map((refs,i)=>({atoms:[{kind:'word',text:'line'+i,run:{}}],fnIds:refs,heightPx:10,isFirst:i===0,isLast:i===p.refs.length-1}))});
 const docState={pageSetup:{widthIn:100,heightIn:100,marginTopIn:0,marginBottomIn:0,marginLeftIn:0,marginRightIn:0,gutterIn:0},sectionLayouts:[],paragraphs:paras.map(p=>({...p,runs:p.refs.flatMap(refs=>refs.map(fnId=>({type:'fnRef',fnId})))})),footnoteConfig:{numberingMode:'sequential'},footnotes:{},ui:{}};
 const context={docState,studioBridgeRevision:0,DPI:1,PAGE_BODY_INK_INSET_PX:0,document:{getElementById:()=>({style:{},textContent:''})},layoutDefaultFont:'',resolveFontFamily:()=>'',wrapParagraphIntoLines:wrapped,computeFootnoteLayout:id=>({heightPx:notes[id]*5,lines:Array.from({length:notes[id]},(_,i)=>({heightPx:5,beforePx:0,afterPx:0,paraIndex:0,isFirst:i===0,isLast:i===notes[id]-1,layout:{widowControl:true}}))}),renderStagesVirtual(){},renderSidebar(){},updateStatusBar(){},toRoman:x=>String(x)};
 vm.runInNewContext(code+'\nrebuildDocumentLayout();',context);Object.defineProperty(docState.pages,'bookmarkPages',{value:docState.bookmarkPageMap});return docState.pages;
}
test('long note can continue while later body lines use the same page',()=>{
 const pages=paginate([{refs:[['a'],[],[],[],[],[],[],[],[],[]]}],{a:16});
 assert.equal(pages.length,3);assert.ok(pages[0].slices[0].atoms.length>=2);assert.ok(pages[1].footnotes[0].isContinuation);
 assert.equal(pages.reduce((s,p)=>s+p.footnotes.reduce((n,f)=>n+f.lines.length,0),0),16);
 for(const p of pages)assert.ok(p.usedBodyH+p.usedFnH<=p.availHeightPx+0.01);
});
test('later references follow older footnote continuations without missing lines',()=>{
 const pages=paginate([{refs:[['a'],[],[],['b'],[],[],[],[],[],[]]}],{a:22,b:7});
 const fragments=pages.flatMap(p=>p.footnotes);
 for(const [id,count] of Object.entries({a:22,b:7}))assert.equal(fragments.filter(f=>f.fnId===id).reduce((s,f)=>s+f.lines.length,0),count);
 const order=fragments.map(f=>f.fnId).join('');assert.doesNotMatch(order,/ba/);
});
test('heading chains remain with the next body lines and their note start',()=>{
 const pages=paginate([{refs:[[],[],[],[],[],[]]},{refs:[[]],style:{keepNext:true,keepLines:true}},{refs:[[]],style:{keepNext:true,keepLines:true}},{refs:[['a'],[],[],[]]}],{a:8});
 assert.deepEqual(Array.from(pages[0].slices,p=>p.paraIdx),[0]);
 assert.deepEqual(Array.from(pages[1].slices,p=>p.paraIdx),[1,2,3]);
});

test('a three-line paragraph stays whole when its footnote continues',()=>{
 const pages=paginate([{refs:[['a'],[],[]]}],{a:16});
 assert.equal(pages[0].slices[0].visualLines.length,3);
 assert.equal(pages[1].footnotes[0].isContinuation,true);
});
test('a note on the second line is reserved before placing the opening body line',()=>{
 const pages=paginate([{refs:[[],[],[],[],[],[]]},{refs:[[],['a'],[]]}],{a:8});
 assert.deepEqual(Array.from(pages[0].slices,p=>p.paraIdx),[0]);
 assert.equal(pages[1].slices[0].visualLines.length,3);
});

test('automatic page breaks suppress leading paragraph space but explicit breaks preserve it',()=>{
 const automatic=paginate([{refs:Array.from({length:8},()=>[])},{refs:[[],[]],style:{beforePt:720}}],{});
 assert.equal(automatic[1].slices[0].beforePx,0);
 const authored=paginate([{refs:Array.from({length:8},()=>[])},{refs:[[],[]],pageBreakBefore:true,style:{beforePt:720}}],{});
 assert.equal(authored[1].slices[0].beforePx,10);
});

test('several pending notes share the continuation page when they fit',()=>{
 const pages=paginate([{refs:[['a','b'],[],[]]}],{a:16,b:8});
 assert.equal(pages.length,2);
 assert.deepEqual(Array.from(pages[1].footnotes,n=>n.fnId),['a','b']);
 assert.equal(pages.flatMap(p=>p.footnotes).reduce((s,n)=>s+n.lines.length,0),24);
});

test('a three-line footnote paragraph is not split into one and two lines after another note',()=>{
 const pages=paginate([{refs:[['a','b'],[],[]]}],{a:10,b:3});
 const parts=pages.flatMap(p=>p.footnotes).filter(n=>n.fnId==='b');
 assert.equal(parts.length,1);assert.equal(parts[0].lines.length,3);
});

test('carrying a heading updates the linked contents destination',()=>{
 const pages=paginate([{refs:[[],[],[],[],[],[]]},{refs:[[]],style:{keepNext:true,keepLines:true},bookmarks:['chapter']},{refs:[[]],style:{keepNext:true,keepLines:true},bookmarks:['topic']},{refs:[['a'],[],[],[]]}],{a:8});
 assert.equal(pages.bookmarkPages.chapter,2);assert.equal(pages.bookmarkPages.topic,2);
});
test('explicitly disabled widow control permits a one-line ending',()=>{
 const pages=paginate([{refs:[[],['a'],[]],style:{widowControl:false}}],{a:16});
 assert.equal(pages.at(-1).slices.at(-1).visualLines.length,1);
});
test('all executable inline scripts compile',()=>{
 let count=0;for(const m of html.matchAll(/<script([^>]*)>([\s\S]*?)<\/script>/g)){if(m[2].trim()&&!m[1].includes('application/json')){new vm.Script(m[2]);count++;}}assert.ok(count>=10);
});
