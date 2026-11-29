const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const http = require('node:http');
const {chromium} = require(process.env.AUDIO_PLAYWRIGHT || 'playwright');
const root = path.resolve(process.argv[2]);
const server = http.createServer((req,res) => {
  let name = decodeURIComponent(req.url.split('?')[0]);
  if(name.endsWith('/')) name += 'index.html';
  const file = path.resolve(root,'.'+name);
  if(!file.startsWith(root+path.sep) || !fs.existsSync(file) || !fs.statSync(file).isFile()) {res.writeHead(404);res.end();return;}
  res.setHeader('Content-Type', ({'.html':'text/html','.css':'text/css','.js':'application/javascript','.json':'application/json','.pdf':'application/pdf','.mp3':'audio/mpeg'})[path.extname(file)] || 'application/octet-stream');
  const size = fs.statSync(file).size, range = req.headers.range?.match(/^bytes=(\d+)-(\d*)$/);
  if(range) {
    const start = Number(range[1]), end = range[2] ? Math.min(Number(range[2]),size-1) : size-1;
    if(start>=size) {res.writeHead(416,{'Content-Range':`bytes */${size}`});res.end();return;}
    res.writeHead(206, {'Content-Range':`bytes ${start}-${end}/${size}`,'Accept-Ranges':'bytes','Content-Length':end-start+1});
    fs.createReadStream(file,{start,end}).pipe(res);
  } else {res.setHeader('Content-Length',size);fs.createReadStream(file).pipe(res);}
});
(async()=>{
  await new Promise(r=>server.listen(0,'127.0.0.1',r));
  const base='http://127.0.0.1:'+server.address().port;
  const browser=await chromium.launch({headless:true});
  try {
    for(const width of [1280,375]) {
      const context=await browser.newContext({viewport:{width,height:950},serviceWorkers:'block'});
      const page=await context.newPage(), errors=[];
      await page.route('**/*',r=>new URL(r.request().url()).hostname==='127.0.0.1' ? r.continue() : r.abort());
      page.on('pageerror',e=>errors.push(e.message));
      await page.goto(base+'/library/#/audio');
      await page.locator('.audio-library-card').first().waitFor();
      const catalog=JSON.parse(fs.readFileSync(path.join(root,'library/audio/catalog.json'),'utf8'));
      assert.equal(await page.locator('.audio-library-card').count(),catalog.tracks.length);
      assert.equal(await page.locator('.topnav a[href="#/audio"]').getAttribute('aria-current'),'page');
      const cards=page.locator('.audio-library-card');
      for(let i=0;i<catalog.tracks.length;i++) {
        const card=cards.nth(i), audio=card.locator('audio');
        assert.equal(await audio.getAttribute('preload'),'none');
        assert.equal(await audio.evaluate(a=>a.controls),true);
        assert.equal(await card.locator('iframe').count(),0);
        const track=catalog.tracks[i];
        assert.equal(await card.locator('h2').textContent(),track.title);
        const pdf=await card.getByRole('link',{name:'Download transcript PDF',exact:true}).getAttribute('href');
        const response=await page.request.get(base+'/library/'+pdf);
        assert.equal(response.status(),200);assert((await response.body()).subarray(0,5).equals(Buffer.from('%PDF-')));
        if(track.docx){
          const word=await card.getByRole('link',{name:'Download Word transcript',exact:true}).getAttribute('href');
          const wordResponse=await page.request.get(base+'/library/'+word);
          assert.equal(wordResponse.status(),200);assert((await wordResponse.body()).subarray(0,2).equals(Buffer.from('PK')));
          assert.equal(await card.locator('.audio-library-sources a').count(),track.sources.length);
        }
        await card.locator('summary').click();
        assert.equal(await card.locator('iframe').getAttribute('src'),pdf+'#view=FitH');
        await card.locator('summary').click();
        await card.locator('select').selectOption('1.5');
        await audio.evaluate(a=>{a.muted=true;a.load();});
        await page.waitForFunction(index=>document.querySelectorAll('.audio-library-card audio')[index].readyState>=1,i);
        const duration=track.duration.split(':').map(Number).reduce((a,n)=>a*60+n,0);
        assert(Math.abs(await audio.evaluate(a=>a.duration)-duration)<2);
        assert.equal(await audio.evaluate(a=>a.playbackRate),1.5);
        await audio.evaluate(async a=>{a.currentTime=120;await a.play();});
        await page.waitForFunction(index=>document.querySelectorAll('.audio-library-card audio')[index].currentTime>120.1,i);
        await audio.evaluate(a=>a.pause());
      }
      assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true);
      fs.mkdirSync('artifacts/audio-library',{recursive:true});
      await page.screenshot({path:`artifacts/audio-library/${width}.png`,fullPage:true});
      await page.locator('.audio-library-back').click();
      await page.waitForFunction(()=>!document.querySelector('.audio-library-card'));
      await page.locator('.topnav a[href="#/audio"]').click();
      await page.locator('.audio-library-resume').first().waitFor({state:'visible'});
      assert.match(await page.locator('.audio-library-resume').first().textContent(),/Resume from 2:/);
      assert.equal(await cards.first().locator('select').inputValue(),'1.5');
      await cards.first().locator('audio').evaluate(a=>{a.muted=true;});
      await page.locator('.audio-library-resume').first().click();
      await page.waitForFunction(()=>document.querySelector('.audio-library-card audio').currentTime>=120);
      assert.equal(await cards.first().locator('audio').evaluate(a=>a.playbackRate),1.5);
      assert.deepEqual(errors,[]);
      await context.close();
    }
  } finally {await browser.close();server.close();}
  console.log('PASS: desktop/mobile audio route, every recording, playback/seek/speed/resume, matching PDF/Word links, source links, and home navigation.');
})().catch(error=>{console.error(error);server.close();process.exitCode=1;});
