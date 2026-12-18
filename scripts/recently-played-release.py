#!/usr/bin/env python3
"""Add a Recently Played tab (In progress and Finished, kept on each device) to the Reader's Audio section.

Only five files of the live Reader change: audio-library.js, audio-library.css and sefer-shiurim.js get the
feature by exact anchored inserts, and index.html and sw.js get new cache versions for those three files."""
import importlib.util
import json
from pathlib import Path
import re
import sys
import time

spec = importlib.util.spec_from_file_location('audio_release', Path(__file__).with_name('audio-library-release.py'))
release = importlib.util.module_from_spec(spec)
spec.loader.exec_module(release)
base = release.base
release.ROOT = Path('.recently-played-site')
release.META = Path('recently-played-publication.json')
release.STATE = Path('recently-played-baseline.json')
release.REPORT = Path('recently-played-verification.json')
release.GUARDS += ['library/audio-library.js', 'library/audio-library.css', 'library/sefer-shiurim.js']
MARK = 'recently-played-20261218'
ASSETS = ['audio-library.js', 'audio-library.css', 'sefer-shiurim.js']
allowed = {'library/' + name for name in ['index.html', 'sw.js'] + ASSETS}
release.allowed = lambda: allowed


def once(text, old, new):
    if new in text:
        return text
    assert text.count(old) == 1, 'Missing or ambiguous Reader anchor: ' + old[:100]
    return text.replace(old, new, 1)


HELPERS = r'''  // Recently played: kept on this device only. Finished = played to the end or into its last minute.
  const PLAYED = 'akiva.played', RESUME = 'akiva.played.resume';
  const playedRead = () => { try { const v = JSON.parse(localStorage.getItem(PLAYED) || '{}'); return v && typeof v === 'object' && !Array.isArray(v) ? v : {}; } catch { return {}; } };
  const playedWrite = v => { try { localStorage.setItem(PLAYED, JSON.stringify(v)); } catch {} };
  const toSecs = s => { const p = String(s || '').split(':').map(Number); return p.length > 1 && p.every(Number.isFinite) ? p.reduce((a, n) => a * 60 + n, 0) : 0; };
  const nearEnd = (pos, dur) => dur > 0 && pos >= dur - Math.min(60, dur * 0.05);
  function trackPlay(audio, id) {
    if (!audio || !id) return () => {};
    let heard = 0, prev = null, last = 0;
    const note = () => {
      const dur = Number.isFinite(audio.duration) && audio.duration > 0 ? audio.duration : 0;
      const pos = Number.isFinite(audio.currentTime) ? audio.currentTime : 0;
      const all = playedRead(), e = all[id] || {};
      delete e.removed; e.at = Date.now(); if (dur) e.dur = Math.round(dur);
      if (audio.ended || nearEnd(pos, dur)) { e.done = Date.now(); e.pos = 0; heard = 0; }
      else { if (pos >= 1 || !e.pos) e.pos = Math.floor(pos); if (e.done && heard >= 30) delete e.done; }
      all[id] = e; playedWrite(all);
    };
    const onPlay = () => { prev = audio.currentTime; note(); };
    const onTime = () => {
      const now = audio.currentTime;
      if (!audio.paused && prev !== null && now > prev && now - prev < 3) heard += now - prev;
      prev = now;
      if (!audio.paused && Date.now() - last > 5000) { last = Date.now(); note(); }
    };
    const onStop = () => { prev = null; note(); };
    audio.addEventListener('play', onPlay); audio.addEventListener('timeupdate', onTime);
    audio.addEventListener('pause', onStop); audio.addEventListener('ended', onStop);
    return () => {
      if (!audio.paused) note();
      audio.removeEventListener('play', onPlay); audio.removeEventListener('timeupdate', onTime);
      audio.removeEventListener('pause', onStop); audio.removeEventListener('ended', onStop);
    };
  }
  const takeResume = id => { try { const v = sessionStorage.getItem(RESUME); sessionStorage.removeItem(RESUME); return v === id; } catch { return false; } };
  function playedRemove(id) { const all = playedRead(); all[id] = {removed: Date.now()}; playedWrite(all); }
  function playedLists(D) {
    const all = playedRead();
    // A place saved by the player before this list existed still counts as in progress.
    try {
      for (let i = 0; i < localStorage.length; i++) {
        const k = localStorage.key(i);
        if (!k || !k.startsWith('akiva.shiur.') || all[k.slice(12)]) continue;
        const s = JSON.parse(localStorage.getItem(k) || '{}');
        if (Number.isFinite(s.position) && s.position >= 1) all[k.slice(12)] = {at: 0, pos: Math.floor(s.position)};
      }
    } catch {}
    const items = Object.entries(all).map(([id, e]) => ({t: D.byId.get(id), e: e || {}})).filter(x => x.t && !x.e.removed);
    return {
      going: items.filter(x => !x.e.done && x.e.pos >= 1).sort((a, b) => (b.e.at || 0) - (a.e.at || 0)),
      done: items.filter(x => x.e.done).sort((a, b) => b.e.done - a.e.done)
    };
  }
  function playedRow(t, e, done) {
    const dur = e.dur || toSecs(t.duration);
    const pct = dur ? Math.max(2, Math.min(100, Math.round(e.pos / dur * 100))) : 0;
    const when = done ? new Date(e.done).toLocaleDateString(undefined, {month: 'short', day: 'numeric', year: 'numeric'}) : '';
    const status = done ? 'Finished ' + when : 'Resume from ' + clock(e.pos) + (dur ? ' of ' + clock(dur) : '');
    return `<div class="al-played-item${done ? ' is-done' : ''}" data-id="${esc(t.id)}"><a class="al-row" href="#/audio/shiur/${esc(t.id)}"${done ? '' : ' data-resume="1"'}><span class="al-play" aria-hidden="true">${done ? '✓' : '▶'}</span><span class="al-row-main"><strong>${esc(t.title)}</strong>
      <span class="al-row-meta">${[t.speaker, t.duration].filter(Boolean).map(esc).join(' · ')}</span>
      <span class="al-played-status">${esc(status)}</span>${done ? '' : `<span class="al-played-bar" aria-hidden="true"><span style="width:${pct}%"></span></span>`}</span></a>
      <button type="button" class="al-played-remove" data-remove="${esc(t.id)}" aria-label="Remove ${esc(t.title)} from Recently Played">Remove</button></div>`;
  }
  function playedBody(D) {
    const {going, done} = playedLists(D);
    let html = '<h2>Recently Played</h2><p class="audio-library-intro">Shiurim you have played on this device. Each device keeps its own list.</p>';
    if (!going.length && !done.length) return html + '<p class="al-played-empty">Nothing played yet on this device. A shiur you start shows here under In progress, and moves to Finished when you reach the end.</p>';
    html += `<h3 class="al-h3" id="alInProgress">In progress <span class="al-played-count">(${going.length})</span></h3>`;
    html += going.length ? `<div class="al-list al-played">${going.map(x => playedRow(x.t, x.e, false)).join('')}</div>` : '<p class="al-played-empty">Nothing in progress.</p>';
    html += `<h3 class="al-h3" id="alFinished">Finished <span class="al-played-count">(${done.length})</span></h3>`;
    html += done.length ? `<div class="al-list al-played">${done.map(x => playedRow(x.t, x.e, true)).join('')}</div>` : '<p class="al-played-empty">No finished shiurim yet.</p>';
    return html;
  }

'''

HOME_HOOK = '''    if (tab === 'played') {
      box.addEventListener('click', e => {
        const rm = e.target.closest('[data-remove]');
        if (rm) { e.preventDefault(); playedRemove(rm.dataset.remove); body = playedBody(D); if (!input.value.trim()) box.innerHTML = body; return; }
        const go = e.target.closest('a[data-resume]');
        if (go) { try { sessionStorage.setItem(RESUME, go.closest('[data-id]').dataset.id); } catch {} }
      });
    }
'''

CSS = '''
/* Recently Played */
.al-played-item{position:relative;min-width:0;display:flex}
.al-played-item .al-row{flex:1;padding-right:96px}
.al-played-item.is-done .al-play{background:var(--forest,#254c3e)}
.al-played-status{font-size:.875rem;font-weight:600;color:var(--forest,#254c3e);margin-top:2px}
.al-played-bar{display:block;height:5px;border-radius:3px;background:var(--line,#c7d0ca);margin-top:8px;overflow:hidden;width:100%;max-width:260px}
.al-played-bar span{display:block;height:100%;background:var(--brass,#b28b55)}
.al-played-remove{position:absolute;top:10px;right:10px;font:inherit;font-size:.85rem;padding:6px 12px;min-height:36px;border-radius:999px;border:1px solid var(--line,#c7d0ca);background:var(--panel,#fff);color:var(--muted,#526159);cursor:pointer}
.al-played-remove:hover{color:inherit}
.al-played-count{font-weight:500}
.al-played-empty{color:var(--muted,#526159)}
'''


def patch_players(lib):
    audio = lib / 'audio-library.js'
    js = audio.read_text()
    js = once(js, "['recent', 'Recently Added Shiurim'], ['parsha',",
              "['recent', 'Recently Added Shiurim'], ['played', 'Recently Played'], ['parsha',")
    if 'function playedBody(D)' not in js:
        js = once(js, '  function home(app, D, tab, cleanup) {', HELPERS + '  function home(app, D, tab, cleanup) {')
    js = once(js, "    } else if (tab === 'parsha') {",
              "    } else if (tab === 'played') {\n      body = playedBody(D);\n    } else if (tab === 'parsha') {")
    if "if (tab === 'played') {\n      box.addEventListener" not in js:
        js = once(js, "    if (tab === 'recent') {\n      const timer", HOME_HOOK + "    if (tab === 'recent') {\n      const timer")
    js = once(js, "    const ph = () => save(); window.addEventListener('pagehide', ph);",
              "    cleanup.push(trackPlay(audio, t.id));\n    if (takeResume(t.id) && pos >= 1) resume.click();\n"
              "    const ph = () => save(); window.addEventListener('pagehide', ph);")
    js = once(js, 'window.AkivaAudioLibrary = {render, load, showPdf, recentTracks};',
              'window.AkivaAudioLibrary = {render, load, showPdf, recentTracks, trackPlay};')
    audio.write_text(js)
    css = lib / 'audio-library.css'
    text = css.read_text()
    if '/* Recently Played */' not in text:
        css.write_text(text.rstrip('\n') + '\n' + CSS)
    cards = lib / 'sefer-shiurim.js'
    js = cards.read_text()
    js = once(js, "    on(audio, 'pause', save);\n",
              "    on(audio, 'pause', save);\n    const untrack = window.AkivaAudioLibrary?.trackPlay?.(audio, t.id); if (untrack) off.push(untrack);\n")
    cards.write_text(js)


def bump(lib):
    for name in ('index.html', 'sw.js'):
        f = lib / name
        text = f.read_text()
        for asset in ASSETS:
            text, n = re.subn(re.escape(asset) + r"""\?v=[^'"<>\s`]+""", asset + '?v=' + MARK, text)
            if name == 'index.html':
                assert n >= 1, 'Reader does not load ' + asset
        if name == 'sw.js' and 'const SHELL = `' + MARK not in text:
            text = once(text, 'const SHELL = `', 'const SHELL = `' + MARK + '-')
        f.write_text(text)


def apply():
    lib = release.ROOT / 'library'
    patch_players(lib)
    bump(lib)
    print('Added the Recently Played tab and refreshed the cache versions of its three files.')


def verify():
    release.verify()
    lib = release.ROOT / 'library'
    js = (lib / 'audio-library.js').read_text()
    for needle in ["['played', 'Recently Played']", 'function playedBody(D)', 'cleanup.push(trackPlay(audio, t.id));', 'trackPlay};']:
        assert js.count(needle) == 1, needle
    assert 'AkivaAudioLibrary?.trackPlay' in (lib / 'sefer-shiurim.js').read_text()
    for name in ('index.html', 'sw.js'):
        assert 'audio-library.js?v=' + MARK in (lib / name).read_text(), name
    print('Verified the tab, the play tracking in both players and the Reader cache versions.')


def published():
    expected = json.loads(release.REPORT.read_text())['expected']
    for path, digest in expected.items():
        for attempt in range(12):
            try:
                assert base.live_digest(path) == digest, path
                break
            except (OSError, AssertionError):
                if attempt == 11:
                    raise
                time.sleep(10)
    print('Public files match the verified Recently Played release.')


if __name__ == '__main__':
    mode = sys.argv[1]
    if mode == 'restore':
        release.restore(sys.argv[2])
    elif mode == 'source':
        patch_players(Path('dist/library'))
    elif mode == 'stage':  # local testing: patch and bump a copied site
        release.ROOT = Path(sys.argv[2])
        apply()
    else:
        {'metadata': release.metadata, 'apply': apply, 'verify': verify,
         'guard': release.guard, 'published': published}[mode]()
