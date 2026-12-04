const fs = require('node:fs'), vm = require('node:vm'), assert = require('node:assert/strict');
const nav = JSON.parse(fs.readFileSync('incoming/sod-yesharim-navigation/navigation.json'));
const sandbox = {window:{}, fetch:async()=>({ok:true,json:async()=>nav}), Map, Number, Error, URLSearchParams};
vm.runInNewContext(fs.readFileSync('dist/library/sod-yesharim-navigation.js','utf8'),sandbox);
const api = sandbox.window.AkivaSodYesharim;
(async()=>{
  let paragraphs = 0, maamarim = 0;
  for (const section of nav.sections) {
    const covered = [];
    const data = {book:'Sod Yesharim',sectionRef:section.ref,he:[],en:[],phrases:[],nums:[],annotations:{},heads:{}};
    const numbers = section.maamarim.flatMap(m=>m.paragraphs.map(p=>p.n));
    for (let i=0;i<section.paragraphs;i++) {
      data.nums.push(numbers[i]);data.he.push('Hebrew '+(i+1));data.en.push('English '+(i+1));data.phrases.push([['he '+i,'en '+i]]);
      data.annotations[i]=[{number:i+1,text:'native source note '+i}];data.heads[i]=['paragraph '+(i+1)];
    }
    const original=JSON.stringify(data);
    for (const maamar of section.maamarim) {
      const result = await api.prepare(data,section.ref,new URLSearchParams({maamar:String(maamar.number)}),null);
      assert.equal(result.nums[0],maamar.start);assert.equal(result.nums.at(-1),maamar.end);
      assert.equal(result.phrases.length,maamar.paragraphs.length);
      result.nums.forEach((n,i)=>{const old=data.nums.indexOf(n);assert.equal(result.he[i],data.he[old]);assert.equal(result.en[i],data.en[old]);assert.deepEqual(result.annotations[i],data.annotations[old]);assert.deepEqual(result.heads[i],data.heads[old]);});
      covered.push(...result.nums);maamarim++;
    }
    assert.equal(JSON.stringify(data),original);
    assert.equal(JSON.stringify(covered),JSON.stringify(data.nums));paragraphs+=covered.length;
  }
  assert.equal(maamarim,628);assert.equal(paragraphs,1587);
  const section=nav.sections.find(s=>s.key==='Vayeshev');const d={book:'Sod Yesharim',sectionRef:section.ref,he:Array(24).fill('he'),en:Array(24).fill('en')};
  const old=await api.prepare(d,section.ref+':7',new URLSearchParams(),section.ref+':7');assert.equal(old.syMaamar.number,1);assert(old.nums.includes(7));
  assert(api.includeShiur({sourceRef:section.ref+':7'},{ref:section.ref,syStart:'1',syEnd:'7'}));
  assert(!api.includeShiur({sourceRef:section.ref+':7'},{ref:section.ref,syStart:'8',syEnd:'11'}));
  console.log('PASS: 628 maamarim partition all 1,587 paragraphs exactly once; text, notes and canonical anchors preserved; legacy paragraph 7 and correct shiur placement');
})().catch(e=>{console.error(e);process.exitCode=1;});
