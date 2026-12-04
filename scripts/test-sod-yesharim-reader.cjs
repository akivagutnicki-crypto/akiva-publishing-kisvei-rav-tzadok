const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),http=require('node:http');
const {chromium}=require(process.env.SY_PLAYWRIGHT || 'playwright');
const root=path.resolve(process.argv[2]),liveAt=process.argv.indexOf('--url');
const live=liveAt<0?null:process.argv[liveAt+1].replace(/\/$/,'');
const server=http.createServer((req,res)=>{
 let name=decodeURIComponent(req.url.split('?')[0]);if(name.endsWith('/'))name+='index.html';const file=path.resolve(root,'.'+name);
 if(!file.startsWith(root+path.sep)||!fs.existsSync(file)||!fs.statSync(file).isFile()){res.writeHead(404).end();return;}
 res.setHeader('Content-Type',({'.html':'text/html;charset=utf-8','.css':'text/css;charset=utf-8','.js':'text/javascript;charset=utf-8','.json':'application/json;charset=utf-8','.txt':'text/plain;charset=utf-8'})[path.extname(file)]||'application/octet-stream');fs.createReadStream(file).pipe(res);
});
const hash=ref=>encodeURIComponent(ref).replace(/%20/g,'_').replace(/%2C/g,',').replace(/%3A/g,':');
(async()=>{
 await new Promise(r=>server.listen(0,'127.0.0.1',r));const base=live||'http://127.0.0.1:'+server.address().port;
 const browser=await chromium.launch({headless:true});
 try{
  const nav=JSON.parse(fs.readFileSync(path.join(root,'library/data/sod-yesharim/navigation.json')));
  for(const width of [1280,390]){
   const ctx=await browser.newContext({viewport:{width,height:900},serviceWorkers:'block'});const page=await ctx.newPage();const errors=[];page.on('pageerror',e=>errors.push(e.message));
   const ready=(ref,n)=>page.waitForFunction(({ref,n})=>document.querySelector('#text > .sec')?.dataset.ref===ref && document.querySelector('.sy-reader-navigation select')?.value===String(n),{ref,n});
   await page.goto(base+'/library/#/book/Sod_Yesharim');await page.locator('.sy-contents').waitFor();
   assert.equal(await page.locator('[data-sy-section]').count(),74);assert.equal(await page.locator('a[data-sy-maamar]').count(),628);assert.equal(await page.locator('.sy-topic-list a').count(),1587);
   const v=page.locator('[data-sy-section="Sod Yesharim, Vayeshev"]');await v.locator(':scope > details > summary').click();
   await v.locator('a[data-sy-maamar="2"]').click();
   let section=page.locator('#text > .sec').first();await ready('Sod Yesharim, Vayeshev',2);
   assert.equal(await section.locator(':scope > .seg').count(),4);assert.equal(await section.locator(':scope > .seg').first().getAttribute('data-ref'),'Sod Yesharim, Vayeshev:8');
   assert.equal(await page.locator('.sy-reader-navigation select').inputValue(),'2');
   assert(await section.locator('.subhead.en-head').count()>=4);assert(await section.locator('.seg-il .ph-he').count()>0);assert(await section.locator('.seg-il .ph-en').count()>0);
   const notes=section.locator('.seg-il .footnote-marker');assert(await notes.count()>0);
   await notes.first().click();assert(await section.locator('.reader-footnote.open').count()>0 || await page.locator('dialog[open]').count()>0);
   await page.locator('#nextBtn').click();await page.waitForURL('**maamar=3');await ready('Sod Yesharim, Vayeshev',3);
   assert.equal(await page.locator('#text > .sec > .seg').count(),2);assert.equal(await page.locator('#text > .sec > .seg').first().getAttribute('data-ref'),'Sod Yesharim, Vayeshev:12');
   for(const key of ['Noach','Rosh Hashanah','Simchat Torah','The First Night of Pesach']){
    const source=nav.sections.find(s=>s.key===key);const m=source.maamarim.at(-1);
    await page.goto(base+'/library/#/read/'+hash(source.ref)+'?maamar='+m.number);await ready(source.ref,m.number);
    assert.equal(await page.locator('#text > .sec > .seg').count(),m.paragraphs.length);
    assert.equal(await page.locator('#text > .sec > .seg').last().getAttribute('data-ref'),source.ref+':'+m.end);
   }
   await page.goto(base+'/library/#/read/Sod_Yesharim,_Vayeshev:7');await ready('Sod Yesharim, Vayeshev',1);
   assert.equal(await page.locator('.sy-reader-navigation select').inputValue(),'1');
   await page.locator('.sefer-shiur[data-id="weinrib-chanukah-in-ishbitz-5787-you-can-change-your-destiny"]').waitFor();
   assert.equal(await page.locator('#text > .sec > .seg').count(),7);
   await page.locator('.sy-reader-navigation select').selectOption('2');await page.waitForURL('**maamar=2');await ready('Sod Yesharim, Vayeshev',2);
   await page.waitForFunction(()=>document.querySelector('.sefer-shiurim')?.hidden===true);
   assert.equal(await page.locator('.sefer-shiur[data-id="weinrib-chanukah-in-ishbitz-5787-you-can-change-your-destiny"]').count(),0);
   assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
   await page.goto(base+'/library/#/audio/recent');await page.locator('#alRecent .al-row').first().waitFor();assert.equal(await page.locator('#alRecent .al-row').count(),30);
   const maf=await page.request.get(base+'/mcp-data/mafteach/passage/sod-yesharim-vayeshev-8.json');assert.equal(maf.status(),200);assert((await maf.json()).some(e=>e.sy?.maamar===2));
   assert.deepEqual(errors,[]);await ctx.close();
   console.log('PASS',width,'628-maamar TOC, 1,587 topics, individual views, previous/next, headlines, footnotes, canonical links, matching shiur, recent 30 and Mafteach links');
  }
 }finally{await browser.close();server.close();}
})().catch(e=>{console.error(e);server.close();process.exitCode=1});
