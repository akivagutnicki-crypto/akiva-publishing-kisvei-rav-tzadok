import {createRequire} from 'node:module';
import {readFile,writeFile,mkdir,copyFile} from 'node:fs/promises';
import {resolve,join} from 'node:path';
import {createHash} from 'node:crypto';
const require=createRequire(join(process.env.RUNNER_TEMP,'shiur-browser/package.json'));
const {chromium}=require('playwright');
const manifest=JSON.parse(await readFile('incoming/vayeishev-chanukah-20261129/manifest.json','utf8'));
const items=[...manifest.tracks,manifest.compendium];
const browser=await chromium.launch({headless:true});
const reports=[];
try {
  for(const item of items){
    const source=resolve(item.sourceDocx),data=await readFile(source);
    if(createHash('sha256').update(data).digest('hex')!==item.docxSha256)throw Error('DOCX source checksum mismatch');
    const context=await browser.newContext({acceptDownloads:true,serviceWorkers:'block',viewport:{width:1440,height:1100}});
    const page=await context.newPage();
    try {
      await page.goto('https://akivagutnicki-crypto.github.io/akiva-publishing-kisvei-rav-tzadok/sefer-pro/#/studio',{waitUntil:'domcontentloaded',timeout:60000});
      const banner=page.getByRole('banner');
      const choose=page.waitForEvent('filechooser');
      await banner.getByRole('button',{name:'Open .DOCX',exact:true}).click();
      await (await choose).setFiles(source);
      await page.getByRole('contentinfo').getByText(item.footnotes+' bottom-of-page footnotes',{exact:true}).waitFor({state:'visible',timeout:90000});
      await page.locator('#loading-overlay').waitFor({state:'hidden',timeout:90000});
      const footer=await page.getByRole('contentinfo').innerText();
      await banner.getByRole('button',{name:'Convert to PDF',exact:true}).click();
      let status='';
      for(let attempt=0;attempt<3;attempt++){
        if(attempt)await page.waitForTimeout(65000);
        await page.getByRole('button',{name:'Prepare PDF',exact:true}).click();
        await page.locator('#status-pdf-export').filter({hasText:/^(PDF ready:|PDF:)/}).waitFor({state:'visible',timeout:220000});
        status=await page.locator('#status-pdf-export').innerText();
        if(status.startsWith('PDF ready:'))break;
        if(!/minute|temporar|retry|again/i.test(status))throw Error(status);
      }
      if(!status.startsWith('PDF ready:'))throw Error(status);
      const dest=resolve('dist/library',item.pdf);await mkdir(resolve(dest,'..'),{recursive:true});
      const download=page.waitForEvent('download',{timeout:10000});
      await page.locator('#status-pdf-file').click();await (await download).saveAs(dest);
      const docx=resolve('dist/library',item.docx);await copyFile(source,docx);
      const pdf=await readFile(dest);
      reports.push({id:item.id||'compendium',source:item.sourceDocx,pdf:item.pdf,docx:item.docx,docxSha256:item.docxSha256,pdfSha256:createHash('sha256').update(pdf).digest('hex'),pdfBytes:pdf.length,expectedFootnotes:item.footnotes,footer,status});
      console.log(JSON.stringify({id:item.id||'compendium',status,pdfBytes:pdf.length,footnotes:item.footnotes}));
    }finally{await context.close();}
    await new Promise(r=>setTimeout(r,14000));
  }
}finally{await browser.close();}
await mkdir('review/vayeishev-shiurim',{recursive:true});
await writeFile('review/vayeishev-shiurim/render-summary.json',JSON.stringify(reports,null,2)+'\n');
