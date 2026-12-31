/* Akiva Publishing's own interlinear editions in the source panel. When a footnote or link cites a daf of the
   Gemara, a Rashi, Tosafos or Rashbam on the daf, or a se'if of the Shulchan Aruch, Mishnah Berurah, Aruch HaShulchan,
   Shulchan Aruch HaRav or Kaf HaChaim that the Shas & Halachah Library carries, that edition is shown first,
   phrase by phrase (Hebrew, then its English), above the reader's own source view, which stays as it is.
   The text is read from the Shas & Halachah Library's published files on the same site. */
(() => {
  'use strict';
  const LIB = window.AKIVA_SHAS_LIB || 'https://akivagutnicki-crypto.github.io/akiva-halachah-library/';
  const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const memo = new Map();
  function get(path) {
    if (!memo.has(path)) memo.set(path, (async () => {
      const r = await fetch(LIB + path, { credentials: 'omit' }); if (!r.ok) return null;
      if (!path.endsWith('.gz')) return r.json();
      return JSON.parse(await new Response(r.body.pipeThrough(new DecompressionStream('gzip'))).text());
    })().catch(() => null));
    return memo.get(path);
  }
  const SECS = { 'Orach Chayim': 'oc', 'Orach Chaim': 'oc', "Yoreh De'ah": 'yd', 'Yoreh Deah': 'yd', 'Even HaEzer': 'eh', 'Choshen Mishpat': 'cm' };
  const HAL = [
    [/^Shulchan Arukh, (Orach Chayim|Yoreh De'ah|Even HaEzer|Choshen Mishpat) (\d+)(?::(\d+))?/, 'sa', m => m[3] ? 's' + m[3] : '', null, 'Shulchan Aruch'],
    [/^Mishnah Berurah (\d+)(?::(\d+))?/, 'mb', m => m[2] ? 'k' + m[2] : '', 'Orach Chayim', 'Mishnah Berurah'],
    [/^Arukh HaShulchan, (Orach Chaim|Orach Chayim|Yoreh De'ah|Even HaEzer|Choshen Mishpat) (\d+)(?::(\d+))?/, 'ah', m => m[3] ? 's' + m[3] : '', null, 'Aruch HaShulchan'],
    [/^Shulchan Arukh HaRav, (Orach Chayim|Yoreh Deah) (\d+)(?::(\d+))?/, 'harav', m => m[3] ? 's' + m[3] : '', null, 'Shulchan Aruch HaRav'],
    [/^Kaf HaChayim on Shulchan Arukh, (Orach Chayim|Yoreh De'ah) (\d+)(?::(\d+))?/, 'kh', m => m[3] ? 'o' + m[3] : '', null, 'Kaf HaChaim']];
  async function locate(raw) {
    const ref = String(raw || '').replace(/_/g, ' ').replace(/\s+/g, ' ').trim(); let m;
    for (const [rx, w, an, fixed, name] of HAL) if ((m = ref.match(rx))) { const sec = SECS[fixed || m[1]], si = +(fixed ? m[1] : m[2]); return sec ? { k: 'hal', w, sec, si, an: an(m), name, ref } : null; }
    const P = await get('data/packs.json'); if (!P) return null;
    if ((m = ref.match(/^(Rashi|Tosafot|Tosafos|Rashbam) on (.+?) (\d+[ab])(?::\d+)*$/)) && P[m[2]] && P[m[2]].t === 'daf')
      return { k: 'com', who: m[1] === 'Tosafos' ? 'Tosafot' : m[1], p: P[m[2]].p, t: m[2], a: m[3], ref };
    if ((m = ref.match(/^(.+?) (\d+[ab])(?::(\d+)(?:-(\d+))?)?$/)) && P[m[1]] && P[m[1]].t === 'daf')
      return { k: 'daf', p: P[m[1]].p, t: m[1], a: m[2], l0: +(m[3] || 0), l1: +(m[4] || m[3] || 0), ref };
    return null;
  }
  const noNik = t => (t || '').replace(/[\u0591-\u05C7]/g, '');
  const words = t => noNik((t || '').replace(/<[^>]+>/g, ' ')).replace(/[^\u05D0-\u05EA ]/g, ' ').split(' ').filter(Boolean);
  const en = t => '<span class="lit">' + (t || '').replace(/(\([^)]*\)|\[[^\]]*\])/g, '</span><span class="add">$1</span><span class="lit">') + '</span>';
  const ph = (he, e) => '<span class="he">' + he + '</span>' + (e ? '<span class="sep"> — </span><span class="en">' + en(e) + '</span> ' : ' ');
  async function build(L) {
    if (L.k === 'daf') {
      const [E, T] = await Promise.all([get('data/etb/' + L.p + '/' + L.a + '.json.gz'), get('data/texts/' + L.p + '/' + L.a + '.json.gz')]);
      if (!E || !E.d) return null;
      let rows = E.d.flatMap(s => (s.ph || []).map(x => [x, s]));
      if (L.l0 && T && T.s) {   // the lines the citation names, found by their words in the daf
        const stream = []; T.s.forEach((ln, i) => words(ln[0]).forEach(w => stream.push([w, i + 1])));
        let pos = 0; const out = [];
        for (const [x, s] of rows) { let li = null; for (const w of words(x[0])) for (let k = pos; k < Math.min(pos + 8, stream.length); k++) if (stream[k][0] === w) { if (li == null) li = stream[k][1]; pos = k + 1; break; }
          if (li != null && li >= L.l0 && li <= L.l1) out.push([x, s]); }
        if (out.length) rows = out;
      }
      let last = null, html = '';
      for (const [x, s] of rows) { if (s !== last) { html += (last ? '</p>' : '') + '<div class="ak-sct">' + (s.k === 'MISHNAH' ? 'Mishnah' : 'Gemara') + (s.t ? ' · ' + esc(s.t) : '') + '</div><p class="ak-il">'; last = s; } html += ph(x[0], x[1]); }
      return { kind: 'Gemara · Elucidated edition', title: L.t + ' ' + L.a + (L.l0 ? ':' + L.l0 + (L.l1 > L.l0 ? '–' + L.l1 : '') : ''), html: html + '</p>', href: LIB + '#/elucidated/' + L.p + '/' + L.a };
    }
    if (L.k === 'com') {
      const ed = (L.who === 'Tosafot' ? 'tos-' : L.who === 'Rashbam' ? 'rashbam-' : 'rashi-') + L.p;
      const F = await get('data/tos/' + ed + '/' + L.a + '.json.gz'); if (!F || !F.d) return null;
      const hit = F.d.map((d, i) => [d, i]).filter(([d]) => d.r === L.ref || (d.r || '').startsWith(L.ref + ':') || (d.r && L.ref.startsWith(d.r + ':')));
      if (!hit.length) return null;
      const html = hit.map(([d]) => '<p class="ak-il"><span class="he"><b>' + d.h + '</b></span><span class="sep"> — </span><span class="en"><b>' + en(d.e) + '</b></span> ' + (d.s || []).map(sc => (sc[2] || []).map(p => ph(p[0], p[1])).join('')).join('') + '</p>').join('');
      const name = L.who === 'Tosafot' ? 'Tosafos' : L.who;
      return { kind: name + ' · Akiva Publishing edition', title: name + ' on ' + L.t + ' ' + L.a, html, href: LIB + '#/' + (L.who === 'Tosafot' ? 'tosafos' : 'rashi') + '/' + ed + '/' + L.a + '/' + (hit[0][1] + 1) };
    }
    if (L.k === 'hal') {
      const pg = await get('data/pages/' + L.w + '-' + L.sec + '-' + L.si + '.json.gz'); if (!pg || !pg.blocks) return null;
      const box = document.createElement('div'); box.innerHTML = pg.blocks.join('');
      const all = [...box.children]; let sel = [];
      if (L.an) { const i = all.findIndex(e => e.dataset.a === L.an); if (i >= 0) { sel.push(all[i]); for (let j = i + 1; j < all.length && !(all[j].dataset.a && all[j].dataset.a[0] === L.an[0]); j++) sel.push(all[j]); } }
      if (!sel.length) sel = all.slice(0, 12);
      sel.forEach(e => e.querySelectorAll('a').forEach(a => a.replaceWith(...a.childNodes)));   // the panel's own links stay as they are; these become plain text
      return { kind: L.name + ' · Akiva Publishing edition', title: L.ref, html: '<div class="ak-hal">' + sel.map(e => e.outerHTML).join('') + '</div>', href: LIB + '#/read/' + L.sec + '/' + L.w + '/' + L.si + (L.an ? '/' + L.an : '') };
    }
    return null;
  }
  const css = document.createElement('style');
  css.textContent = `#akEdHost{border:1px solid var(--line,#e2e3da);border-top:3px solid var(--gold,#b48a4f);border-radius:8px;padding:14px 16px 10px;margin:0 0 16px;background:var(--bg,#fbfaf6)}
#akEdHost .ak-kind{font:600 11.5px/1.4 var(--ui,var(--sans,system-ui));letter-spacing:.08em;text-transform:uppercase;color:var(--gold,#b48a4f);margin-bottom:2px}
#akEdHost .ak-title{font:600 14px/1.4 var(--ui,var(--sans,system-ui));color:var(--muted,#7d877f);margin-bottom:8px}
#akEdHost .ak-wait{font:13px var(--ui,var(--sans,system-ui));color:var(--muted,#7d877f)}
#akEdHost .ak-sct{font:600 11.5px var(--ui,var(--sans,system-ui));letter-spacing:.06em;text-transform:uppercase;color:var(--muted,#7d877f);margin:10px 0 2px}
#akEdHost .ak-il,#akEdHost .ak-hal p{font-family:var(--en,var(--serif,Georgia,serif));font-size:17px;line-height:1.85;margin:4px 0}
#akEdHost .he{font-family:var(--he,'Frank Ruhl Libre',serif);font-size:1.12em;direction:rtl;unicode-bidi:isolate}
#akEdHost .add{color:var(--muted,#7d877f)}#akEdHost .num{color:var(--muted,#7d877f)}
#akEdHost .ak-hal .h1,#akEdHost .ak-hal .h2{font-weight:600}
#akEdHost .ak-foot{display:flex;flex-wrap:wrap;gap:6px 14px;border-top:1px solid var(--line,#e2e3da);margin-top:10px;padding-top:8px;font:12.5px/1.5 var(--ui,var(--sans,system-ui));color:var(--muted,#7d877f)}
#akEdHost .ak-foot a{color:var(--link,#24584a);font-weight:600;text-decoration:none}`;
  document.head.appendChild(css);
  let turn = 0;
  if (typeof openSourceStudy === 'function') {
    const base = openSourceStudy;
    openSourceStudy = function (ref, context, url) {
      const done = base(ref, context, url), my = ++turn;
      document.getElementById('akEdHost')?.remove();
      (async () => {
        const L = await locate(ref); if (!L || my !== turn) return;
        const content = document.getElementById('pContent'); if (!content) return;
        const host = document.createElement('div'); host.id = 'akEdHost'; host.innerHTML = '<div class="ak-wait">Opening the Akiva Publishing edition…</div>';
        (document.getElementById('tcHost') || content).before(host);
        const b = await build(L).catch(() => null);
        if (my !== turn || !host.isConnected) return;
        if (!b) { host.remove(); return; }
        host.innerHTML = '<div class="ak-kind">' + esc(b.kind) + '</div><div class="ak-title">' + esc(b.title) + '</div>' + b.html +
          '<div class="ak-foot"><span>Interlinear, phrase by phrase · Shas &amp; Halachah Library</span><a href="' + esc(b.href) + '">Open it there ›</a></div>';
      })();
      return done;
    };
    if (typeof showTab === 'function') { const baseTab = showTab; showTab = function (...a) { turn++; document.getElementById('akEdHost')?.remove(); return baseTab(...a); }; }
    if (typeof renderConnections === 'function') { const baseConn = renderConnections; renderConnections = function (...a) { turn++; document.getElementById('akEdHost')?.remove(); return baseConn(...a); }; }
  }
  window.AkivaShasEditions = { locate, build };
})();
