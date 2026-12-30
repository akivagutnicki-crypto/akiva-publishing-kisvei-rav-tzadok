// node --test cloudflare/test/mb-catalog.test.mjs
import test from 'node:test';
import assert from 'node:assert/strict';
import { playback, TosfosPlayback } from '../tosfos.mjs';

test('Mishnah Berurah streams the original index first and new shiurim on demand', async t => {
  const store = new Map();
  let ready;
  const binding = new TosfosPlayback({
    storage: {get: k => store.get(k), put: (k,v) => store.set(k,v)},
    blockConcurrencyWhile: fn => { ready = fn(); }
  });
  await ready;
  // Use a test-only media key for the existing shared ticket service.
  binding.mediaKey = crypto.getRandomValues(new Uint8Array(32));
  const env = {TOSFOS_PLAYBACK: {idFromName: k => k, get: () => binding}};
  const label = new TextEncoder().encode('mb-sources-v1');
  const pub = await crypto.subtle.importKey('spki', store.get('v1').public,
    {name:'RSA-OAEP', hash:'SHA-256'}, false, ['encrypt']);
  const base64 = bytes => Buffer.from(bytes).toString('base64');
  async function seal(rows) {
    const raw = crypto.getRandomValues(new Uint8Array(32));
    const iv = crypto.getRandomValues(new Uint8Array(12));
    const key = await crypto.subtle.importKey('raw',raw,'AES-GCM',false,['encrypt']);
    const data = await crypto.subtle.encrypt({name:'AES-GCM',iv,additionalData:label},key,
      new TextEncoder().encode(JSON.stringify(rows)));
    const wrapped = await crypto.subtle.encrypt({name:'RSA-OAEP',label},pub,raw);
    return {wrapped:base64(wrapped),iv:base64(iv),data:base64(data)};
  }
  const old = 'a'.repeat(20), extra = 'b'.repeat(20);
  const original = await seal([[old,['original'.repeat(4),0]]]);
  const supplement = await seal([[extra,['addition'.repeat(4),0]]]);
  const requested = [];
  t.mock.method(globalThis,'fetch',async (url, opts) => {
    const u = new URL(url);
    requested.push(u.pathname.split('/').pop());
    if (u.pathname.endsWith('/sources.json')) return Response.json(original);
    if (u.pathname.endsWith('/sources-additions.json')) return Response.json(supplement);
    assert.equal(u.hostname,'drive.usercontent.google.com');
    assert.equal(opts.headers.Range,'bytes=0-7');
    return new Response(u.searchParams.get('id').slice(0,8), {status:206,
      headers:{'Content-Type':'audio/mpeg','Content-Range':'bytes 0-7/123'}});
  });
  const origin = 'https://akivagutnicki-crypto.github.io';
  const stream = async id => {
    const base = 'https://example.org/tosfos-playback/';
    const path = '/mishnah-berurah/' + id;
    const start = await playback(new Request(base+'start'+path,{method:'POST',headers:{origin}}),env);
    assert.equal(start.status,200);
    return playback(new Request(base+'stream'+path+'?'+await start.text(),
      {headers:{origin,range:'bytes=0-7'}}),env);
  };
  assert.equal(await (await stream(old)).text(),'original');
  assert.deepEqual(requested,['sources.json','download']);
  const response = await stream(extra);
  assert.equal(response.status,206);
  assert.equal(response.headers.get('Content-Range'),'bytes 0-7/123');
  assert.equal(await response.text(),'addition');
  assert.equal((await stream('c'.repeat(20))).status,404);
  assert.deepEqual(requested,['sources.json','download','sources-additions.json','download']);
});
