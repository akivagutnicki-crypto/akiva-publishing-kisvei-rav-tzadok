import {readFileSync} from 'node:fs';
import vm from 'node:vm';
import assert from 'node:assert/strict';
const source=readFileSync(new URL('../../dist/sefer-studio/studio-pdf-download.js',import.meta.url),'utf8');
async function checkCase({count=2,width=504,header='%PDF-',shouldFail=false,prepareOnly=false,failures=0,status=503,timeout=false,expectedRetries=0}={}) {
  const requests=[], clicks=[], revoked=[];
  let pdfCalls=0,retries=0;
  const context={Blob,FileReader:class {},AbortSignal,setTimeout:(fn,ms)=>{if(ms===1500)queueMicrotask(fn);},Uint8Array,URL:{createObjectURL:()=> 'blob:test-proof',revokeObjectURL:url=>revoked.push(url)},window:{PDFLib:{PDFDocument:{load:async()=>({getPageCount:()=>count,getPages:()=>Array.from({length:count},()=>({getWidth:()=>width,getHeight:()=>720}))})}}},document:{body:{appendChild:()=>{}},createElement:()=>({click(){clicks.push('download');},remove(){}})},fetch:async(url,options)=>{
    requests.push({url,options});
    if(url.endsWith('/create'))return new Response(JSON.stringify({sessionId:'a'.repeat(32),ownerToken:'b'.repeat(43)}));
    if(url.endsWith('/disconnect'))return new Response('{}');
    if(++pdfCalls<=failures){
      if(timeout)throw new DOMException('The request timed out','TimeoutError');
      return new Response(JSON.stringify({message:'Test export unavailable'}),{status});
    }
    return new Response(header+'1.7\nA finished test proof',{headers:{'content-type':'application/pdf'}});
  }};
  vm.runInNewContext(source,context);
  const work=context.window.SeferPdfDownload.download({html:'<!doctype html><html><head></head><body>private proof</body></html>',fileName:'Book.pdf',pageCount:2,pageSizes:[{width:504,height:720},{width:504,height:720}],downloadImmediately:!prepareOnly,onRetry:()=>retries++});
  if(shouldFail)await assert.rejects(work);else {
    const result=await work;
    assert.equal(result.attempts,pdfCalls);
    if(prepareOnly){
      assert.equal(result.assetUrl,'blob:test-proof');
      assert.equal(revoked.length,0,'Prepared PDF remains available until cleared');
      context.window.SeferPdfDownload.clearPreparedPdf();
      assert.deepEqual(revoked,['blob:test-proof']);
      context.window.SeferPdfDownload.clearPreparedPdf();
      assert.equal(revoked.length,1,'Clearing twice does not revoke twice');
    }
  }
  assert.equal(clicks.length,shouldFail||prepareOnly?0:1);
  assert.ok(requests.at(-1).url.endsWith('/disconnect'),'Temporary session must always be removed');
  assert.equal(requests[0].options.credentials,'omit');
  assert.equal(requests[0].options.cache,'no-store');
  assert.equal(retries,expectedRetries);
  assert.equal(pdfCalls,expectedRetries+1);
  assert.equal(requests.filter(r=>r.url.endsWith('/create')).length,1);
  assert.equal(requests.filter(r=>r.url.endsWith('/disconnect')).length,1);
}
await checkCase();
await checkCase({count:3,shouldFail:true});
await checkCase({width:612,shouldFail:true});
await checkCase({header:'<html>',shouldFail:true});
await checkCase({prepareOnly:true});
await checkCase({prepareOnly:true,count:3,shouldFail:true});
await checkCase({failures:1,expectedRetries:1});
await checkCase({failures:1,timeout:true,expectedRetries:1,prepareOnly:true});
await checkCase({failures:2,shouldFail:true,expectedRetries:1});
await checkCase({failures:1,status:403,shouldFail:true});
await checkCase({failures:1,status:429,shouldFail:true});
console.log('11 client checks passed: validation, prepared assets, bounded retry after a temporary failure or timeout, no retry after authorization or rate-limit errors, one download only, and session cleanup.');
