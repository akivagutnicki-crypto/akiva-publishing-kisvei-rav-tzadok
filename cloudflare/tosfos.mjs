// One server-side key pair for the Reader. Both keys stay inside the playback service.
// Media is provisioned by committing an RSA-OAEP envelope for the playback service.
const options = { name: 'RSA-OAEP', hash: 'SHA-256' };
export class TosfosPlayback {
  constructor(state) {
    state.blockConcurrencyWhile(async () => {
      let pair = await state.storage.get('v1');
      if (!pair) {
        const keys = await crypto.subtle.generateKey({
          ...options, modulusLength: 2048, publicExponent: new Uint8Array([1, 0, 1])
        }, true, ['encrypt', 'decrypt']);
        pair = { public: await crypto.subtle.exportKey('spki', keys.publicKey),
                 private: await crypto.subtle.exportKey('pkcs8', keys.privateKey) };
        await state.storage.put('v1', pair);
      }
      this.publicKey = base64(pair.public);
      this.ticketKey = await state.storage.get('tickets');
      if (!this.ticketKey) {
        this.ticketKey = crypto.getRandomValues(new Uint8Array(32));
        await state.storage.put('tickets',this.ticketKey);
      }
      this.privateKey = await crypto.subtle.importKey('pkcs8', pair.private, options, false, ['decrypt']);
    });
  }
  async fetch(request) {
    const path = new URL(request.url).pathname;
    // This method is reachable only by the Worker's internal binding.
    if (path === '/mb-public') return new Response(this.publicKey,{headers:{'Content-Type':'text/plain'}});
    if (path === '/mb-catalog' && request.method === 'POST') {
      const sealed = from64(await request.text());
      const raw = await crypto.subtle.decrypt({name:'RSA-OAEP', label:utf8('mb-sources-v1')},this.privateKey,sealed);
      return new Response(raw);
    }
    if (path !== '/playback-keys') return new Response(null, {status:404});
    if (!this.mediaKey) {
      this.mediaKey = await crypto.subtle.decrypt({ name: 'RSA-OAEP' }, this.privateKey, from64(SEALED));
    }
    return Response.json([base64(this.mediaKey),base64(this.ticketKey)]);
  }
}

const SEALED = 'LS93nbLSDXljTaC0d8N9gKHc7piiHkIXqQpF+hsHFTd7XL6466+X/Dz9J0rWXsbxhZPZvi4qbbSmuC1fTeaxw4L1AQOwbQDufI36Wz97FJcbEj6waEseyuImJ4Uiv2OQRQIcsBRLnTuEB1MWnUvnXRNwztY1p1K7Tn9XTC96+V0IbUBMcDOpjy+4YY/1BuP9U81d4HyxfbpO07QIUTSLon1R4ZccJ7cRU9mVnrKTG8hB8XrE4NZNeL1GxFLH6bodgIqUkoS8Jkr/VvL+BmmLy/cE1vBD+OVIWWLPdAxalKlYC/Xiy1hBWd4gWfRq1GeFnvIny8QoatFma05pfdfRCA==';
const ORIGIN = 'https://akivagutnicki-crypto.github.io';
const RAW = 'https://raw.githubusercontent.com/akivagutnicki-crypto/akiva-halachah-library/';
const books = new Set(['mishnah-berurah','kiddushin','makkot','gittin','ketubot','yevamot','bava-metzia','bava-kamma']);
const from64 = text => Uint8Array.from(atob(text), c => c.charCodeAt(0));
const base64 = buf => btoa(String.fromCharCode(...new Uint8Array(buf)));
const utf8 = text => new TextEncoder().encode(text);
const cors = {
  'Access-Control-Allow-Origin': ORIGIN, 'Vary': 'Origin', 'Cache-Control': 'private, no-store',
  'Access-Control-Allow-Methods':'POST, GET, OPTIONS', 'Access-Control-Allow-Headers':'Range',
  'Access-Control-Expose-Headers':'Content-Range, Accept-Ranges', 'X-Content-Type-Options':'nosniff',
  'Referrer-Policy':'no-referrer'
};
const empty = (status, headers={}) => new Response(null, {status,headers:{...cors,...headers}});
let keys;
async function getKeys(ns) {
  if (!keys) {
    const response = await ns.get(ns.idFromName('master-tosfos')).fetch(new Request('https://internal/playback-keys'));
    if (!response.ok) throw Error('Not ready');
    const [a, b] = await response.json();
    keys = {
      media: await crypto.subtle.importKey('raw',from64(a),'AES-GCM',false,['decrypt']),
      ticket: await crypto.subtle.importKey('raw',from64(b),{name:'HMAC',hash:'SHA-256'},false,['sign','verify'])
    };
  }
  return keys;
}
const catalog = new Map();
async function findClip(book, id) {
  let entries = catalog.get(book);
  if (!entries || entries.expires <= Date.now()) {
    const r = await fetch(RAW+'main/data/tos/'+book+'-audio.json', {cf:{cacheTtl:180,cacheEverything:true}});
    if (!r.ok) throw Error('Catalog unavailable');
    const {revision,groups} = await r.json();
    if (!/^[0-9a-f]{40}$/.test(revision)) throw Error('Revision unavailable');
    entries = {expires:Date.now()+300000, revision, tracks:new Map()};
    for (const [, , tracks] of groups) for (const clip of tracks) entries.tracks.set(clip[0],clip);
    catalog.set(book,entries);
  }
  const track = entries.tracks.get(id);
  if (!track) return;
  const [,pack,offset,length] = track;
  if (![pack,offset,length].every(Number.isSafeInteger) || pack<1 || offset<0 || length<=28 || length>24000000) return;
  const kid = book === 'kiddushin';
  const path = (kid?'kiddushin/':'media/')+Math.floor((pack-1)/(kid?18:24))+'/'+String(pack).padStart(kid?3:4,'0')+'.bin';
  return {url:RAW+entries.revision+'/'+path,offset,length};
}
async function audioBytes({url,offset,length}, media) {
  const end = offset+length;
  const headers = {'Range':'bytes='+offset+'-'+(end-1),'Accept-Encoding':'identity'};
  let r = await fetch(url,{headers,cf:{cacheEverything:true,cacheTtl:86400}});
  if (!r.ok) r = await fetch(url,{cf:{cacheEverything:true,cacheTtl:86400}});
  if (!r.ok) throw Error('Pack unavailable');
  const bytes = new Uint8Array(await r.arrayBuffer());
  const clip = bytes.length === length ? bytes : bytes.subarray(offset,end);
  if (clip.length !== length) throw Error('Incomplete audio');
  return crypto.subtle.decrypt({ name:'AES-GCM', iv:clip.subarray(0,12) },media,clip.subarray(12));
}

// The MB list contains only opaque recording IDs in the Reader. Source file IDs
// stay in a sealed manifest, fetched from the same repository as the text.
// Each addition can be sealed with the public key without re-exporting the
// original list. Only consult the supplemental index for a new recording.
const mbTables = new Map();
async function mbIndex(env, name) {
  let table = mbTables.get(name);
  if (!table || table.until <= Date.now()) {
    const res = await fetch(RAW+'main/data/mb-audio/'+name+'.json', {cf:{cacheTtl:120,cacheEverything:true}});
    if (res.status === 404 && name === 'sources-additions') return new Map();
    if (!res.ok) throw Error('Recording index unavailable');
    const {wrapped, iv, data} = await res.json();
    const ns = env.TOSFOS_PLAYBACK;
    const resp = await ns.get(ns.idFromName('master-tosfos')).fetch(new Request('https://internal/mb-catalog', {
      method:'POST', body:wrapped
    }));
    if (!resp.ok) throw Error('Index unavailable');
    const key = await crypto.subtle.importKey('raw',await resp.arrayBuffer(),'AES-GCM',false,['decrypt']);
    const bytes = await crypto.subtle.decrypt({name:'AES-GCM',iv:from64(iv),additionalData:utf8('mb-sources-v1')},key,from64(data));
    const tracks = new Map(JSON.parse(new TextDecoder().decode(bytes)));
    table = {tracks,until:Date.now()+300000};
    mbTables.set(name,table);
  }
  return table.tracks;
}
async function mbSource(env, id) {
  if (!/^[a-f0-9]{20}$/.test(id)) return;
  const original = (await mbIndex(env,'sources')).get(id);
  return original ?? (await mbIndex(env,'sources-additions')).get(id);
}
async function mbStream(request, env, id) {
  const ref = await mbSource(env,id);
  if (!ref || !/^[A-Za-z0-9_-]{20,100}$/.test(ref[0])) return empty(404);
  const range = request.headers.get('Range');
  if (range && !/^bytes=(?:\d+-\d*|-\d+)$/.test(range)) return empty(416);
  const headers = {'Accept-Encoding':'identity'};
  if (range) headers.Range = range;
  const src = 'https://drive.usercontent.google.com/download?id='+ref[0]+'&export=download&confirm=t';
  const r = await fetch(src,{headers,redirect:'follow'});
  const type = r.headers.get('Content-Type') || '';
  if (![200,206].includes(r.status) || !/^(?:audio\/|application\/octet-stream|video\/mp4)/i.test(type)) {
    await r.body?.cancel();
    return empty(r.status===416 ? 416 : 502);
  }
  const out = new Headers({...cors,'Content-Type':ref[1]?'audio/mp4':'audio/mpeg','Content-Disposition':'inline'});
  for (const h of ['Content-Length','Content-Range','Accept-Ranges']) if (r.headers.has(h)) out.set(h,r.headers.get(h));
  return new Response(r.body,{status:r.status,headers:out});
}

// The Reader obtains a short-lived playback ticket. Ordinary links, direct
// navigation, other sites and requests for arbitrary objects are refused.
export async function playback(request,env) {
  const u = new URL(request.url);
  // Public encryption key for preparing the recording list. No file IDs or playback credentials.
  if (u.pathname === '/tosfos-playback/mb-public' && request.method === 'GET' && env.TOSFOS_PLAYBACK) {
    const ns = env.TOSFOS_PLAYBACK;
    return ns.get(ns.idFromName('master-tosfos')).fetch(new Request('https://internal/mb-public'));
  }
  const match = /^\/tosfos-playback\/(start|stream)\/([a-z-]+)\/([A-Za-z0-9_-]{1,64})$/.exec(u.pathname);
  if (!match || !books.has(match[2]) || !env.TOSFOS_PLAYBACK) return empty(404);
  if (request.headers.get('origin') !== ORIGIN) return empty(403);
  if (request.method === 'OPTIONS') return empty(204);
  const [,action,book,id] = match;
  const dest = request.headers.get('Sec-Fetch-Dest');
  if (action==='start' ? request.method!=='POST' : request.method!=='GET') return empty(405);
  if (action==='stream' && dest && dest!=='audio') return empty(403);
  try {
    const {ticket,media} = await getKeys(env.TOSFOS_PLAYBACK);
    const now = Math.floor(Date.now()/1000);
    const signable = exp => utf8(book+'/'+id+'/'+exp);
    if (action === 'start') {
      const until = now+3600;
      const sig = base64(await crypto.subtle.sign('HMAC',ticket,signable(until)));
      const params = new URLSearchParams({until:String(until),sig});
      return new Response(params.toString(),{headers:{...cors,'Content-Type':'text/plain'}});
    }
    const exp = Number(u.searchParams.get('until')), sig = u.searchParams.get('sig') || '';
    if (!Number.isSafeInteger(exp) || exp <= now || exp > now+3600 || !/^[a-zA-Z0-9+/]{43}=$/.test(sig)
        || !await crypto.subtle.verify('HMAC',ticket,from64(sig),signable(exp))) return empty(403);
    if (book === 'mishnah-berurah') return await mbStream(request,env,id);
    const clip = await findClip(book,id);
    if (!clip) return empty(404);
    const size = clip.length-28;
    const range = request.headers.get('Range');
    const m = range && /^bytes=(\d*)-(\d*)$/.exec(range);
    const suffix = m && !m[1];
    const start = suffix ? Math.max(0, size - Number(m[2])) : m ? Number(m[1]) : 0;
    const end = m && !suffix && m[2] ? Math.min(Number(m[2]),size-1) : size-1;
    if ((range && !m) || start>end || start>=size) return empty(416,{'Content-Range':'bytes */'+size});
    const data = await audioBytes(clip,media);
    const headers = {...cors,'Content-Type':'audio/mpeg','Accept-Ranges':'bytes',
      'Content-Length':String(end-start+1),'Content-Disposition':'inline'};
    if (m) headers['Content-Range']='bytes '+start+'-'+end+'/'+size;
    return new Response(data.slice(start,end+1),{status:m?206:200,headers});
  } catch { return empty(503); }
}
