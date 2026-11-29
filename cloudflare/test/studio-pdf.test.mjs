import test from 'node:test';
import assert from 'node:assert/strict';
import {renderStudioPdf} from '../studio-pdf.mjs';

const proof = {html:'<!doctype html><html><head><style>@page{size:7in 10in;margin:0}</style></head><body><p>שלום 1</p></body></html>',fileName:'Book.pdf',pageCount:1};
function env(overrides={}) { return {STUDIO_PDF_RATE_LIMITER:{limit:async()=>({success:true})},STUDIO_PDF_BROWSER:{quickAction:async()=>new Response('%PDF-1.7\nproof',{headers:{'content-type':'application/pdf'}})},...overrides}; }
test('PDF renderer returns a private download and locks the trim and print settings',async()=>{
  let payload;
  const response=await renderStudioPdf(proof,env({STUDIO_PDF_BROWSER:{quickAction:async(action,args)=>{assert.equal(action,'pdf');payload=args;return new Response('%PDF-1.7\nproof',{headers:{'content-type':'application/pdf'}});}}}));
  assert.equal(response.headers.get('content-disposition'),'attachment; filename="Book.pdf"');
  assert.equal(response.headers.get('cache-control'),'no-store');
  assert.equal(payload.pdfOptions.preferCSSPageSize,true);
  assert.equal(payload.pdfOptions.scale,1);
  assert.equal(payload.pdfOptions.displayHeaderFooter,false);
  assert.deepEqual(payload.pdfOptions.margin,{top:'0',bottom:'0',left:'0',right:'0'});
  assert.match(payload.html,/script-src 'none'/);
  assert.match(payload.html,/font-src data:/);
  assert.deepEqual(payload.rejectRequestPattern,['.*']);
});
test('PDF does not render without a configured browser or rate limiter',async()=>{
  await assert.rejects(()=>renderStudioPdf(proof,env({STUDIO_PDF_BROWSER:null})),{status:503});
  await assert.rejects(()=>renderStudioPdf(proof,env({STUDIO_PDF_RATE_LIMITER:null})),{status:503});
});
test('PDF rate limit blocks the render and errors stay private',async()=>{
  await assert.rejects(()=>renderStudioPdf(proof,env({STUDIO_PDF_RATE_LIMITER:{limit:async()=>({success:false})}})),{status:429});
  await assert.rejects(()=>renderStudioPdf(proof,env({STUDIO_PDF_BROWSER:{quickAction:async()=>{throw Error('private provider diagnostics');}}})),error=>error.status===502&&!error.message.includes('private provider'));
});
test('rejects active content, unsupported fields, file names and oversized pages',async()=>{
  for(const fields of [{html:proof.html.replace('<p>','<script>bad</script><p>')},{html:proof.html.replace('<p>','<iframe src="https://example.com"></iframe><p>')},{fileName:'../../private.pdf'},{pageCount:0},{pageCount:1201},{url:'https://example.com'}]) await assert.rejects(()=>renderStudioPdf({...proof,...fields},env()));
});
test('discard navigation metadata and hyperlink annotations and install a trusted CSP first',async()=>{
  let html;
  await renderStudioPdf({...proof,html:proof.html.replace('<head>','<head><meta http-equiv="refresh" content="0;url=https://example.com">').replace('שלום 1','<a href="https://example.com">שלום 1</a>')},env({STUDIO_PDF_BROWSER:{quickAction:async(_,args)=>{html=args.html;return new Response('%PDF-1.7\nproof',{headers:{'content-type':'application/pdf'}});}}}));
  assert.doesNotMatch(html,/http-equiv="refresh"|<a\b/);
  assert.match(html,/<head><meta charset="utf-8"><meta http-equiv="Content-Security-Policy"/);
});
test('never returns a provider error or an HTML response as a PDF',async()=>{
  for(const response of [new Response('secret diagnostic',{status:500}),new Response('<html>error</html>',{headers:{'content-type':'text/html'}})]) await assert.rejects(()=>renderStudioPdf(proof,env({STUDIO_PDF_BROWSER:{quickAction:async()=>response}})),{status:502});
});
