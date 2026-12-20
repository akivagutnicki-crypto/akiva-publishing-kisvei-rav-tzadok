// Checks the Shas & Halachah Library connector (cloudflare/shas.mjs) against the app's published data.
// usage: SHAS_SITE_ORIGIN=https://akivagutnicki-crypto.github.io/akiva-halachah-library node scripts/test-shas-mcp.mjs
import shas, { callTool } from '../cloudflare/shas.mjs';
const env = { SHAS_SITE_ORIGIN: process.env.SHAS_SITE_ORIGIN || 'https://akivagutnicki-crypto.github.io/akiva-halachah-library' };
await shas(new Request('http://x/shas-mcp', { method: 'POST', body: JSON.stringify({ jsonrpc: '2.0', id: 1, method: 'ping' }) }), env);
const checks = [
  ['library_contents', {}, 'Orach Chaim (oc)'],
  ['halachah_get_text', { ref: 'Shulchan Aruch OC 1:1' }, 'יִתְגַּבֵּר כָּאֲרִי'],
  ['halachah_get_text', { ref: 'Mishnah Berurah 1:4' }, "Se'if Katan 4"],
  ['halachah_get_text', { ref: 'Kaf HaChaim 1:5' }, 'Os 5'],
  ['halachah_connections', { ref: 'Shulchan Aruch OC 1:1' }, 'Berakhot 28b'],
  ['talmud_get_text', { ref: 'Berachos 2a:1' }, 'cited in'],
  ['talmud_get_text', { ref: 'Rambam Hilchos Shabbos 1:1' }, 'Hilchos Shabbos 1:1'],
  ['find_source_in_halachah', { ref: 'Berachos 28b' }, 'Orach Chaim 1, Se\'if 1'],
  ['tosafos_read', { ref: 'Shabbos 2a:4' }, 'פָּשַׁט'],
  ['library_search', { query: 'יתגבר כארי', kinds: ['halachah'], sections: ['oc'] }, 'Orach Chaim 1'],
];
let bad = 0;
for (const [name, args, want] of checks) {
  const r = await callTool({ name, arguments: args });
  const t = r.result?.content?.[0]?.text || JSON.stringify(r.error);
  const ok = !r.result?.isError && t.includes(want);
  if (!ok) bad++;
  console.log(`${ok ? 'ok  ' : 'FAIL'} ${name} ${JSON.stringify(args)}${ok ? '' : '\n' + t.slice(0, 400)}`);
}
console.log(bad ? `${bad} failed` : 'all passed');
process.exit(bad ? 1 : 0);
