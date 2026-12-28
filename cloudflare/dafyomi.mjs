// Live relay for Kollel Iyun Hadaf (dafyomi.co.il) pages, so the Shas & Halachah Library can show the page in its own
// fonts and colors (reader view), with credit and a link to the original. Nothing is stored beyond a short edge cache.
// Only dafyomi.co.il .htm pages, GET only, and only for the library's own origins.
const ALLOW = ['https://akivagutnicki-crypto.github.io', 'https://akiva-publishing-kisvei-rav-tzadok.akivagutnicki.workers.dev'];
export default async function dafyomi(request) {
  const origin = request.headers.get('Origin') || '';
  const cors = { 'Access-Control-Allow-Origin': ALLOW.includes(origin) ? origin : ALLOW[0], 'Vary': 'Origin' };
  if (request.method === 'OPTIONS') return new Response(null, { headers: { ...cors, 'Access-Control-Allow-Methods': 'GET' } });
  if (request.method !== 'GET') return new Response('GET only', { status: 405, headers: cors });
  const p = new URL(request.url).searchParams.get('p') || '';
  if (!/^\/[a-z0-9_\-\/]+\.html?$/i.test(p) || p.includes('..')) return new Response('Not a dafyomi.co.il page', { status: 400, headers: cors });
  const r = await fetch('https://www.dafyomi.co.il' + p, { cf: { cacheTtl: 86400, cacheEverything: true }, headers: { 'User-Agent': 'Mozilla/5.0 (Akiva Publishing reader view)' } });
  if (!r.ok) return new Response('Page not found', { status: r.status, headers: cors });
  const buf = await r.arrayBuffer();
  const head = new TextDecoder('latin1').decode(buf.slice(0, 4000));
  const cs = ((r.headers.get('content-type') || '').match(/charset=([\w-]+)/i) || head.match(/charset=["']?([\w-]+)/i) || [0, 'windows-1255'])[1].toLowerCase();
  let html; try { html = new TextDecoder(cs).decode(buf); } catch { html = new TextDecoder('windows-1255').decode(buf); }
  return new Response(html, { headers: { ...cors, 'Content-Type': 'text/html; charset=utf-8', 'Cache-Control': 'public, max-age=86400', 'X-Source': 'https://www.dafyomi.co.il' + p } });
}
