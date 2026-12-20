// Tests tosafos_search and tosafos_get_text on built data. Usage: node scripts/test-tosafos-mcp.mjs [MCP_DATA_DIR=dist/mcp-data]
process.env.MCP_DATA_DIR = process.argv[2] || 'dist/mcp-data';
const { default: handler } = await import('../cloudflare/mcp.mjs');
let id = 0, passed = 0;
const fail = [];
async function call(name, args) {
  const req = new Request('https://example.org/mcp', { method: 'POST', headers: { 'content-type': 'application/json', accept: 'application/json, text/event-stream', 'mcp-protocol-version': '2025-06-18' },
    body: JSON.stringify({ jsonrpc: '2.0', id: ++id, method: 'tools/call', params: { name, arguments: args } }) });
  const j = await (await handler(req, { siteOrigin: 'https://example.org' })).json();
  return { text: j.result?.content?.[0]?.text || '', error: j.result?.isError };
}
const check = (ok, what) => { ok ? passed++ : fail.push(what); };
let r = await call('tosafos_get_text', {});
check(!r.error && /37 editions/.test(r.text) && /Tosafos Niddah/.test(r.text) && /Ran on Nedarim/.test(r.text), 'list of editions');
r = await call('tosafos_get_text', { ref: 'Shabbos 2a', meforshim: false, max_chars: 150000 });
check(!r.error && /## Tosafot on Shabbat 2a:4:1/.test(r.text) && /פָּשַׁט בַּעַל הַבַּיִת/.test(r.text) && /Summary of the Tosafos/.test(r.text), 'Shabbos 2a with analysis');
r = await call('tosafos_get_text', { ref: 'Tosafot on Shabbat 2a:4:1' });
check(!r.error && (r.text.match(/^## /gm) || []).length === 1, 'one dibbur by Sefaria ref');
r = await call('tosafos_get_text', { ref: 'Ran Nedarim 2a', analysis: false, meforshim: false });
check(!r.error && /Ran on Nedarim 2a:1:1/.test(r.text) && /Ran_on_Nedarim\.2a\.1\.1/.test(r.text) && !/Tosafot on Nedarim/.test(r.text), 'Ran on Nedarim 2a');
r = await call('tosafos_get_text', { ref: 'Nedarim 2a', analysis: false, meforshim: false });
check(!r.error && /Tosafot on Nedarim 2a/.test(r.text) && !/Ran on Nedarim 2a/.test(r.text), 'Nedarim 2a means the Tosafos');
r = await call('tosafos_get_text', { ref: 'תוספות כתובות ב ע"א', analysis: false, meforshim: false });
check(!r.error && /Tosafot on Ketubot 2a:1:1/.test(r.text), 'Hebrew ref');
r = await call('tosafos_get_text', { ref: 'Bava Basra' });
check(!r.error && /1343 dibburim/.test(r.text), 'masechta lists its amudim');
r = await call('tosafos_get_text', { ref: 'Shabbos 300a' });
check(r.error && /runs 2a–157b/.test(r.text), 'missing amud');
r = await call('tosafos_search', { query: '"פשט בעל הבית"', masechta: 'Shabbos' });
check(!r.error && /Tosafot on Shabbat 2a:4:1/.test(r.text), 'Hebrew phrase in one masechta');
r = await call('tosafos_search', { query: 'כנויי נדרים', masechta: 'Ran' });
check(!r.error && /Ran on Nedarim 2a:1:1/.test(r.text), 'the Ran');
r = await call('tosafos_search', { query: 'Rabbeinu Tam tefillin', limit: 3 });
check(!r.error && /dibburim; showing 1–3/.test(r.text), 'English across Shas');
r = await call('tosafos_search', { query: 'Maharsha', include_meforshim: true, limit: 2 });
check(!r.error && /dibburim; showing 1–2/.test(r.text), 'meforshim notes');
console.log(`test-tosafos-mcp: ${passed} passed${fail.length ? `, ${fail.length} failed:\n- ${fail.join('\n- ')}` : ''}`);
if (fail.length) process.exit(1);
