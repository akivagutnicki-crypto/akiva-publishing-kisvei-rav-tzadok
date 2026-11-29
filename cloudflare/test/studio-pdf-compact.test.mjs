import test from 'node:test';
import assert from 'node:assert/strict';
import vm from 'node:vm';
import {readFileSync} from 'node:fs';
const source=readFileSync(new URL('../../dist/sefer-studio/studio-pdf-download.js',import.meta.url),'utf8');
const context={window:{},console};vm.runInNewContext(source,context);
const compact=context.window.SeferPdfDownload.compactHtml;
const doc=body=>'<!doctype html><html><head><style>@page{size:7in 10in;margin:0}</style></head><body><div id="print-export-mount">'+body+'</div></body></html>';
test('PDF compaction preserves Hebrew, footnote anchors and structural page geometry',()=>{
 const html=doc('<div data-page-sheet="0" style="width:672px;height:960px;padding-left:79.296px"><span class="ws-run" data-source-run-index="12" style="font-family:&quot;Times New Roman&quot;,serif;font-size:9.5pt">שָׁלוֹם</span><sup data-fn-ref="2084">2084</sup></div>');
 const out=compact(html);
 assert.match(out,/width:672px;height:960px;padding-left:79.296px/);
 assert.match(out,/data-page-sheet="0"/);assert.match(out,/data-fn-ref="2084"/);
 assert.match(out,/שָׁלוֹם/);assert.match(out,/class="ws-run spdf-run-0"/);
 assert.match(out,/#print-export-mount span\.spdf-run-0\{font-family:"Times New Roman",serif;font-size:9.5pt\}/);
 assert.doesNotMatch(out,/data-source-run-index/);
});
test('shared run styles reduce a full-book-sized span stream without dropping words',()=>{
 const run='<span style="font-family:&quot;Times New Roman&quot;,serif;font-size:9.5pt;font-weight:400;font-style:normal;direction:ltr;unicode-bidi:isolate" data-source-run-index="123">covenant </span>';
 const html=doc(run.repeat(117000)),out=compact(html);
 assert.equal((out.match(/covenant /g)||[]).length,117000);
 assert.equal((out.match(/#print-export-mount span\.spdf-run-0\{/g)||[]).length,1);
 assert.ok(Buffer.byteLength(out)<Buffer.byteLength(html)*0.35);
 assert.match(out,/@page\{size:7in 10in;margin:0\}/);
});
test('font data and body text that mentions source attributes remain unchanged',()=>{
 const html=doc('<p>data-source-name=&quot;keep this text&quot;</p><span style="font-size:9.5pt">Text &amp; Hebrew</span>').replace('<head>','<head><style>@font-face{src:url(data:font/woff2;base64,ABCDEF)}</style>');
 const out=compact(html);assert.match(out,/data:font\/woff2;base64,ABCDEF/);assert.match(out,/data-source-name=&quot;keep this text&quot;/);assert.match(out,/Text &amp; Hebrew/);
});
test('distinct run styles remain distinct and closing style text is escaped',()=>{
 const out=compact(doc('<span style="font-size:9.5pt">A</span><span style="font-size:12pt">B</span><span style="font-family:&quot;&lt;/style&gt;&quot;">C</span>'));
 assert.match(out,/spdf-run-0\{font-size:9.5pt\}/);assert.match(out,/spdf-run-1\{font-size:12pt\}/);
 assert.match(out,/<\\\/style>/);assert.equal((out.match(/<\/style>/g)||[]).length,2);
});
