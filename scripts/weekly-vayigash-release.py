#!/usr/bin/env python3
"""Publish the illustrated Vayigash essay next to the existing shiur, preserving the complete Reader."""
import importlib.util
import json
from html import escape
from pathlib import Path
import re
import shutil
import sys
import time

spec = importlib.util.spec_from_file_location('audio_release', Path(__file__).with_name('audio-library-release.py'))
release = importlib.util.module_from_spec(spec)
spec.loader.exec_module(release)
base = release.base
release.ROOT = Path('.weekly-vayigash-site')
release.META = Path('weekly-vayigash-publication.json')
release.STATE = Path('weekly-vayigash-baseline.json')
release.REPORT = Path('weekly-vayigash-verification.json')
release.GUARDS += ['library/blog/index.html', 'library/audio/catalog.json', 'library/audio/sefer-shiurim.json']
manifest = json.loads(Path('incoming/weekly-vayigash-5787/manifest.json').read_text())
entry = json.loads(Path('incoming/gutnicki-vayigash-20261217/manifest.json').read_text())['entries'][0]
post, mark, track = manifest['posts'][0], manifest['version'], entry['track']
assert post['refs'] == entry['refs'] and post['shiur'] == '#/audio/shiur/' + track['id']
assert post['audio'] == track['audio'] and post['author'] == track['speaker']
allowed = {'library/' + path for path in ['index.html', 'sw.js', 'blog/index.html', 'blog-data.json',
    'audio/catalog.json', 'audio-library.js', 'sefer-shiurim.js']} | {obj['path'] for obj in manifest['files']}
release.allowed = lambda: allowed
title, url, pdf, shiur = (escape(post[k]) for k in ('title','url','pdf','shiur'))
illustration = {k:post[k] for k in ('title','url','pdf')}


def once(text, old, new):
    if new in text:
        return text
    assert text.count(old) == 1, 'Missing or ambiguous Reader anchor: ' + old[:100]
    return text.replace(old, new, 1)


def patch_players(lib):
    audio = lib / 'audio-library.js'
    js = audio.read_text()
    js = once(js, 'sourcePdf: t.sourcePdf, sefarim: t.sefarim',
              'sourcePdf: t.sourcePdf, illustratedEssay: t.illustratedEssay, sefarim: t.sefarim')
    helper = '''  function essayLinks(t) {
    const essay = t.illustratedEssay;
    return essay ? `<div class="audio-library-actions illustrated-essay">
      <a class="btn" href="${esc(essay.pdf)}" target="_blank" rel="noopener noreferrer">Illustrated PDF ↗</a>
      <a href="${esc(essay.url)}">${esc(essay.title)}</a></div>` : '';
  }
'''
    js = once(js, '  function row(t) {', helper + '  function row(t) {')
    js = once(js, '${L.map(row).join(\'\')}', "${L.map(t => row(t) + essayLinks(t)).join('')}")
    anchor = '<div class="audio-library-actions">${t.pdf ?'
    js = once(js, anchor, '${essayLinks(t)}\n      ' + anchor)
    js, n = re.subn(r"""audio/catalog\.json\?v=[^'" ]+""", 'audio/catalog.json?v=' + mark, js)
    assert n == 1
    audio.write_text(js)
    cards = lib / 'sefer-shiurim.js'
    js = cards.read_text()
    anchor = '<details class="sefer-shiur-pdf"><summary>'
    snippet = """${t.illustratedEssay ? `<div class="shiur-audio-actions illustrated-essay">
        <a class="btn" href="${esc(t.illustratedEssay.pdf)}" target="_blank" rel="noopener noreferrer">Illustrated PDF ↗</a>
        <a href="${esc(t.illustratedEssay.url)}">${esc(t.illustratedEssay.title)}</a></div>` : ''}
      """
    js = once(js, anchor, snippet + anchor)
    js, n = re.subn(r"const V = '[^']+'", "const V = '" + mark + "'", js)
    assert n == 1
    cards.write_text(js)


def weekly(lib):
    reader = lib / 'index.html'
    text = reader.read_text()
    actions = f'''<a class="btn primary" href="{url}">Read the essay</a>
        <a class="btn" href="{shiur}">Listen to the shiur</a>
        <a class="btn" href="{pdf}" target="_blank" rel="noopener">Illustrated PDF ↗</a>'''
    feature = f'''<section class="weekly-vayigash-feature" aria-labelledby="weekly-vayigash-title">
      <div class="eyebrow">Weekly Torah · Parshas Vayigash 5787</div>
      <h2 id="weekly-vayigash-title">{title}</h2>
      <p>{escape(post['subtitle'])}</p>
      <div class="vayigash-links">{actions}</div>
    </section>'''
    if 'id="weekly-vayigash-title"' not in text:
        anchor = next(a for a in ['<section class="weekly-mikeitz-feature"', '<section class="weekly-chanukah-feature"',
            '<section class="weekly-vayeishev-feature"', '<div class="download-callout">'] if text.count(a) == 1)
        text = once(text, anchor, feature + '\n      ' + anchor)
    anchor = '<section class="library-weekly">'
    sidebar = f'''<h3 id="vayigash-weekly">Parshas Vayigash</h3><p><strong>{title}</strong><br>Rabbi Akiva Gutnicki</p>
        <a class="link" href="{url}">Read the essay →</a>
        <a class="link" href="{shiur}">Listen to the shiur →</a>
        <a class="link" href="{pdf}" target="_blank" rel="noopener">Illustrated PDF ↗</a>'''
    text = once(text, anchor, anchor + sidebar)
    css = '''<style id="weekly-vayigash-style">
.weekly-vayigash-feature{margin:24px 0;padding:22px;background:var(--panel);border:1px solid var(--line);border-radius:8px}
.weekly-vayigash-feature h2{font:500 1.7rem/1.2 var(--en);margin:8px 0}
.weekly-vayigash-feature p{color:var(--muted);line-height:1.55;margin:0 0 16px}
.vayigash-links,.illustrated-essay{display:flex;flex-wrap:wrap;align-items:center;gap:10px}
.illustrated-essay{margin:10px 0;overflow-wrap:anywhere}
.illustrated-essay a:not(.btn){font:500 1.05rem/1.4 var(--en);text-decoration:underline;text-underline-offset:3px}
</style>'''
    text = once(text, '</head>', css + '\n</head>')
    reader.write_text(text)
    archive = lib / 'blog/index.html'
    body = archive.read_text()
    card = f'''<article class="card" aria-labelledby="vayigash-feature-title">
      <div class="eyebrow">December 18, 2026 · Parshas Vayigash 5787</div>
      <h2 id="vayigash-feature-title"><a href="{post['slug']}/" style="text-decoration:none">{title}</a></h2>
      <p class="subtitle" style="margin:0 0 15px;text-align:left">{escape(post['subtitle'])}</p>
      <a href="{post['slug']}/"><img width="1881" height="836" style="display:block;width:100%;height:auto" src="{post['image'][5:]}" alt="Yosef reveals his identity to his eleven brothers in Egypt. AI-generated illustration."></a>
      <p>{escape(post['excerpt'])} By Rabbi Akiva Gutnicki.</p>
      <div class="actions" style="justify-content:flex-start">
        <a class="btn" href="{post['slug']}/">Read the essay →</a>
        <a class="btn secondary" href="../{shiur}">Listen to the shiur</a>
        <a class="btn secondary" href="{pdf[5:]}" download>Illustrated PDF ↓</a>
      </div></article>'''
    anchor = '<main class="index-layout"><div>'
    archive.write_text(once(body, anchor, anchor + card))
    for name in ('index.html','sw.js'):
        f = lib / name
        text = f.read_text()
        for asset in ['audio-library.js','sefer-shiurim.js']:
            text = re.sub(re.escape(asset) + r"""\?v=[^'"<>\s]+""", asset + '?v=' + mark, text)
        if name == 'sw.js':
            text = once(text, 'const SHELL = `', 'const SHELL = `' + mark + '-')
            files = ['./'+url, './'+pdf] + ['./'+item['path'][8:] for item in manifest['files'] if item['path'].endswith('.jpg')]
            head = 'const SHELL_FILES = ['
            text = once(text, head, head + '\n  ' + ', '.join(map(json.dumps,files)) + ',')
        f.write_text(text)


def apply():
    lib = release.ROOT / 'library'
    cat = lib / 'audio/catalog.json'
    c = json.loads(cat.read_text())
    targets = [t for t in c['tracks'] if t['id'] == track['id']]
    assert len(targets) == 1, 'Expected the published Vayigash shiur once'
    t = targets[0]
    for key in ('audio','speaker','pdf','docx','sourcePdf'):
        assert t[key] == track[key]
    links = json.loads((lib / 'audio/sefer-shiurim.json').read_text())
    for ref in post['refs']:
        assert links[ref].count(track['id']) == 1, ref
    for k in ('pdf','docx','sourcePdf'):
        assert base.digest(lib / track[k]) == track[k+'Sha256']
    assert t.get('illustratedEssay', illustration) == illustration
    t['illustratedEssay'] = illustration
    cat.write_text(json.dumps(c,indent=2)+'\n')
    data = lib / 'blog-data.json'
    blog = json.loads(data.read_text())
    prior = [x for x in blog['posts'] if x.get('id') == post['id']]
    assert not prior or prior == [post], 'Review existing article before changing it'
    if not prior:
        blog['posts'].insert(0, post)
        blog['updatedAt'] = '2026-12-18T00:00:00-05:00'
        data.write_text(json.dumps(blog,indent=2,ensure_ascii=False)+'\n')
    for obj in manifest['files']:
        origin, dest = Path('dist') / obj['path'], release.ROOT / obj['path']
        assert base.digest(origin) == obj['sha256'] and origin.stat().st_size == obj['bytes']
        assert not dest.exists() or base.digest(dest) == obj['sha256'], 'Existing asset differs'
        dest.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(origin,dest)
    patch_players(lib)
    weekly(lib)
    print('Linked the illustrated PDF and essay to the original recording and all three sefer cards.')


def verify():
    release.verify()
    lib = release.ROOT / 'library'
    for item in manifest['files']:
        assert base.digest(release.ROOT/item['path']) == item['sha256']
    assert (lib/url/'index.html').is_file() and (lib/pdf).is_file()
    for name in ['index.html','sw.js']:
        assert 'audio-library.js?v='+mark in (lib/name).read_text()
    print('Verified the illustrated PDF, article, images and Reader cache versions.')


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
                time.sleep(8)
    print('Public files match the verified article, illustrated PDF, images and Reader links.')


if __name__ == '__main__':
    mode = sys.argv[1]
    if mode == 'restore':
        release.restore(sys.argv[2])
    elif mode == 'source':
        patch_players(Path('dist/library'))
    else:
        {'metadata':release.metadata, 'apply':apply, 'verify':verify,
         'guard':release.guard, 'published':published}[mode]()
