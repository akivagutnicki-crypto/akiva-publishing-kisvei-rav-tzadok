import {installLayoutIntegrity} from './sefer-pro-layout-integrity.mjs';
import {installLayoutBrowserChecks} from './sefer-pro-layout-browser-checks.mjs';
import {applyReconciliation} from './sefer-pro-reconciliation-candidate.mjs';
// Integration test in an isolated CI browser. No files touch the user's Chrome.
import {createRequire} from 'node:module';
import {readFile, mkdir, writeFile} from 'node:fs/promises';
import {join, resolve} from 'node:path';
import {createHash} from 'node:crypto';
const require = createRequire(join(process.env.RUNNER_TEMP, 'sefer-pro-benchmark/package.json'));
const {chromium} = require('playwright');
const playwrightVersion = require('playwright/package.json').version;
const output = resolve('sefer-pro-benchmark-output');
await mkdir(output, {recursive:true});
const source = resolve('sources/akiva/docx/Tzidkas_HaTzaddik_Volume_I_7x10.docx');
const sha256 = createHash('sha256').update(await readFile(source)).digest('hex');
if (sha256 !== '1a899ad293821014a7c932be1e4017ea8537db363531004aad8165aa3d682806') throw new Error('Source differs from the local full-book input');
const base = 'https://akivagutnicki-crypto.github.io/akiva-publishing-kisvei-rav-tzadok/sefer-pro/';
const browser = await chromium.launch({headless:true});
const context = await browser.newContext({acceptDownloads:true,serviceWorkers:'block',viewport:{width:1440,height:1100},locale:'en-US'});
const page = await context.newPage();
const diagnostics = [];
const serviceTiming=new Map();
const isPdfService=url=>url.startsWith('https://akiva-publishing-kisvei-rav-tzadok.akivagutnicki.workers.dev/studio-api/');
const servicePath=url=>new URL(url).pathname.replace(/session\/[^/]+\//,'session/[id]/');
let injectedTransientFailures=0;
await page.route('https://akiva-publishing-kisvei-rav-tzadok.akivagutnicki.workers.dev/studio-api/session/*/pdf',async route=>{
  if(injectedTransientFailures===0){
    injectedTransientFailures++;
    return route.fulfill({status:503,contentType:'application/json',body:JSON.stringify({message:'Temporary test connection failure'})});
  }
  return route.continue();
});
page.on('request',request=>{if(isPdfService(request.url()))serviceTiming.set(request,performance.now());});
page.on('response',response=>{if(isPdfService(response.url()))console.log('PDF_SERVICE_RESPONSE '+JSON.stringify({path:servicePath(response.url()),status:response.status(),seconds:+((performance.now()-(serviceTiming.get(response.request())||performance.now()))/1000).toFixed(2)}));});
page.on('requestfailed',request=>{if(isPdfService(request.url()))console.log('PDF_SERVICE_REQUEST_FAILED '+JSON.stringify({path:servicePath(request.url()),error:request.failure()?.errorText}));});
let requestMetadata, completedMetadata;
page.on('console', message => {
  const text = message.text();
  for (const [prefix, target] of [['Sefer Pro PDF export ', 'request'],['Sefer Pro PDF ready ', 'completed']]) {
    if (!text.startsWith(prefix)) continue;
    const data = JSON.parse(text.slice(prefix.length));
    if (target==='request') requestMetadata=data; else completedMetadata=data;
    console.log(prefix+JSON.stringify(data));
  }
});
page.on('pageerror', error => diagnostics.push(error.message.slice(0,300)));
// Serve the exact candidate application files at its ordinary authorized origin.
// Other app assets/CDNs remain the live published versions; no auth is bypassed.
await page.route(base+'**', async route => {
  const url = new URL(route.request().url());
  if (url.pathname === new URL(base).pathname) return route.fulfill({contentType:'text/html',body:installLayoutIntegrity(installLayoutBrowserChecks(applyReconciliation(await readFile('dist/sefer-studio/index.html','utf8'))))});
  if (url.pathname.endsWith('/studio-pdf-download.js')) return route.fulfill({contentType:'application/javascript',body:await readFile('dist/sefer-studio/studio-pdf-download.js')});
  return route.continue();
});
try {
  await page.goto(base+'#/studio',{waitUntil:'domcontentloaded',timeout:60000});
  const banner=page.getByRole('banner');
  const chooserPromise=page.waitForEvent('filechooser');
  await banner.getByRole('button',{name:'Open .DOCX',exact:true}).click();
  const chooser=await chooserPromise;
  const importStart=performance.now();
  await chooser.setFiles(source);
  await page.getByRole('contentinfo').getByText('2,084 bottom-of-page footnotes',{exact:true}).waitFor({state:'visible',timeout:60000});
  await page.locator('#loading-overlay').waitFor({state:'hidden',timeout:60000});
  const importWallSeconds=(performance.now()-importStart)/1000;
  const initialLayout=await page.evaluate(()=>globalThis.__layoutIntegrity);
  if(initialLayout.noteErrors.length||initialLayout.widowErrors.length||initialLayout.noteWidowErrors.length||initialLayout.headingErrors.length||initialLayout.overflow.length)throw Error('Layout constraints failed after import');
  const importStatus=await page.locator('#status-import-time').innerText();
  const importStages=await page.locator('#status-import-time').getAttribute('title');
  const layoutEditorChecks=await page.evaluate(()=>globalThis.__checkLayoutEditor());
  console.log('LAYOUT_EDITOR_CHECKS '+JSON.stringify(layoutEditorChecks));
  const footerBeforeExport=await page.getByRole('contentinfo').innerText();
  await banner.getByRole('textbox',{name:'Document Title',exact:true}).fill('Tzidkas Volume I Sefer Pro Comparison Proof');
  await banner.getByRole('button',{name:'Convert to PDF',exact:true}).click();
  const modal=await page.locator('#modal-body').innerText();
  const exportStart=performance.now();
  let automaticDownloads=0;
  page.on('download',()=>automaticDownloads++);
  await page.getByRole('button',{name:'Prepare PDF',exact:true}).click();
  await page.locator('#status-pdf-export').filter({hasText:/^(PDF ready:|PDF:)/}).waitFor({state:'visible',timeout:220000});
  const preparedStatus=await page.locator('#status-pdf-export').innerText();
  if(!preparedStatus.startsWith('PDF ready:'))throw Error(preparedStatus);
  if(automaticDownloads!==0)throw new Error('Prepare PDF unexpectedly triggered a browser download');
  const preparedLink=page.locator('#status-pdf-file');
  await preparedLink.waitFor({state:'visible',timeout:10000});
  if(!(await preparedLink.getAttribute('href')).startsWith('blob:'))throw new Error('Missing prepared PDF asset');
  const downloadPromise=page.waitForEvent('download',{timeout:10000});
  await preparedLink.click();
  const download=await downloadPromise;
  await download.saveAs(join(output,'Tzidkas_Volume_I_Sefer_Pro_Comparison.pdf'));
  await page.locator('#loading-overlay').waitFor({state:'hidden',timeout:20000});
  const exportWallSeconds=(performance.now()-exportStart)/1000;
  const pdfStatus=await page.locator('#status-pdf-export').innerText();
  if (!pdfStatus.startsWith('PDF ready:')) throw new Error('Missing persistent PDF success status: '+pdfStatus);
  const finalLayout=await page.evaluate(()=>globalThis.__layoutIntegrity);
  if(finalLayout.noteErrors.length||finalLayout.widowErrors.length||finalLayout.noteWidowErrors.length||finalLayout.headingErrors.length||finalLayout.overflow.length)throw Error('Layout constraints failed after loading print fonts');
  delete finalLayout.selected;
  const report={layoutIntegrity:finalLayout,source_sha256:sha256,playwrightVersion,browserVersion:browser.version(),
    environment:'Isolated GitHub Actions ubuntu-24.04 browser plus the actual Cloudflare PDF service',
    importWallSeconds:Number(importWallSeconds.toFixed(3)),importStatus,importStages,footerBeforeExport,
    exportWallSeconds:Number(exportWallSeconds.toFixed(3)),pdfStatus,requestMetadata,completedMetadata,
    modal,diagnostics,layoutEditorChecks,prepareTriggeredAutomaticDownloads:false,injectedTransientFailures,
    timingLimit:'One integration observation; source transfer and UI automation included in wall times, dependencies excluded. Cloudflare rendering is remote, unlike local LibreOffice.'};
  if(injectedTransientFailures!==1||completedMetadata?.attempts!==2)throw Error('PDF export did not recover from the injected temporary failure');
  await writeFile(join(output,'comparison.json'),JSON.stringify(report,null,2));
  await page.screenshot({path:join(output,'export-result.png')});
  console.log('SEFER_PRO_BENCHMARK_REPORT '+JSON.stringify(report));
} catch (error) {
  const status=await page.locator('#status-pdf-export').innerText().catch(()=>null);
  const loading=await page.locator('#loading-title').innerText().catch(()=>null);
  const failure={message:error.message,status,loading,requestMetadata,completedMetadata,diagnostics};
  await writeFile(join(output,'failure.json'),JSON.stringify(failure,null,2));
  console.log('SEFER_PRO_FAILURE '+JSON.stringify(failure));
  await page.screenshot({path:join(output,'failure.png')}).catch(()=>{});
  throw error;
} finally {
  await context.close();
  await browser.close();
}
