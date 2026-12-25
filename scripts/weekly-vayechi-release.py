#!/usr/bin/env python3
"""Publish the illustrated Vayechi essay next to the existing shiur, preserving the complete Reader."""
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
release.ROOT = Path('.weekly-vayechi-site')
release.META = Path('weekly-vayechi-publication.json')
release.STATE = Path('weekly-vayechi-baseline.json')
release.REPORT = Path('weekly-vayechi-verification.json')
release.GUARDS += ['library/blog/index.html', 'library/audio/catalog.json', 'library/audio/sefer-shiurim.json']
manifest = json.loads(Path('incoming/weekly-vayechi-5787/manifest.json').read_text())
entry = json.loads(Path('incoming/gutnicki-vayechi-20261224/manifest.json').read_text())['entries'][0]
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
    assert 'illustratedEssay: t.illustratedEssay' in js and 'essayLinks(t)' in js
    js, n = re.subn(r"""audio/catalog\.json\?v=[^'" ]+""", 'audio/catalog.json?v=' + mark, js)
    assert n == 1
    audio.write_text(js)
    cards = lib / 'sefer-shiurim.js'
    js = cards.read_text()
    assert 't.illustratedEssay' in js
    js, n = re.subn(r"const V = '[^']+'", "const V = '" + mark + "'", js)
    assert n == 1
    cards.write_text(js)


def weekly(lib):
    reader = lib / 'index.html'
    text = reader.read_text()
    actions = f'''<a class="btn primary" href="{url}">Read the essay</a>
        <a class="btn" href="{shiur}">Listen to the shiur</a>
        <a class="btn" href="{pdf}" target="_blank" rel="noopener">Illustrated PDF ↗</a>'''
    feature = f'''<section class="weekly-vayechi-feature has-picture" aria-labelledby="weekly-vayechi-title">
      <a class="weekly-picture" href="{url}" tabindex="-1" aria-hidden="true"><img src="{post['image']}" alt="" style="object-position:50% 25%" loading="lazy" decoding="async"></a>
      <div class="eyebrow">Weekly Torah · Parshas Vayechi 5787</div>
      <h2 id="weekly-vayechi-title">{title}</h2>
      <p>{escape(post['subtitle'])}</p>
      <div class="vayechi-links">{actions}</div>
    </section>'''
    if 'id="weekly-vayechi-title"' not in text:
        anchor = next(a for a in ['<section class="weekly-vayigash-feature has-picture"', '<section class="weekly-vayigash-feature"', '<section class="weekly-mikeitz-feature"', '<section class="weekly-chanukah-feature"',
            '<section class="weekly-vayeishev-feature"', '<div class="download-callout">'] if text.count(a) == 1)
        text = once(text, anchor, feature + '\n      ' + anchor)
    anchor = '<section class="library-weekly">'
    sidebar = f'''<h3 id="vayechi-weekly">Parshas Vayechi</h3><p><strong>{title}</strong><br>Rabbi Akiva Gutnicki</p>
        <a class="link" href="{url}">Read the essay →</a>
        <a class="link" href="{shiur}">Listen to the shiur →</a>
        <a class="link" href="{pdf}" target="_blank" rel="noopener">Illustrated PDF ↗</a>'''
    text = once(text, anchor, anchor + sidebar)
    css = '''<style id="weekly-vayechi-style">
.weekly-vayechi-feature{margin:24px 0;padding:22px;background:var(--panel);border:1px solid var(--line);border-radius:8px}
.weekly-vayechi-feature h2{font:500 1.7rem/1.2 var(--en);margin:8px 0}
.weekly-vayechi-feature p{color:var(--muted);line-height:1.55;margin:0 0 16px}
.vayechi-links{display:flex;flex-wrap:wrap;align-items:center;gap:10px}
</style>'''
    text = once(text, '</head>', css + '\n</head>')
    reader.write_text(text)
    archive = lib / 'blog/index.html'
    body = archive.read_text()
    card = f'''<article class="card" aria-labelledby="vayechi-feature-title">
      <div class="eyebrow">December 24, 2026 · Parshas Vayechi 5787</div>
      <h2 id="vayechi-feature-title"><a href="{post['slug']}/" style="text-decoration:none">{title}</a></h2>
      <p class="subtitle" style="margin:0 0 15px;text-align:left">{escape(post['subtitle'])}</p>
      <a href="{post['slug']}/"><img width="1254" height="1254" style="display:block;width:100%;height:auto;aspect-ratio:3.25;object-fit:cover;object-position:50% 20%" src="{post['image'][5:]}" alt="Dan walks at the rear of the camps in the desert."></a>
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
    assert len(targets) == 1, 'Expected the published Vayechi shiur once'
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
    prior = [x for x in blog['posts'] if x.get('id') == post['id'] or x.get('slug') == post['slug'] or x.get('title') == post['title']]
    assert not prior or prior == [post], 'Review existing article before changing it'
    if not prior:
        blog['posts'].insert(0, post)
        blog['updatedAt'] = '2026-12-24T22:42:00-05:00'
        data.write_text(json.dumps(blog,indent=2,ensure_ascii=False)+'\n')
    for obj in manifest['files']:
        origin, dest = Path('dist') / obj['path'], release.ROOT / obj['path']
        assert base.digest(origin) == obj['sha256'] and origin.stat().st_size == obj['bytes']
        assert not dest.exists() or base.digest(dest) == obj['sha256'], 'Existing asset differs'
        dest.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(origin,dest)
    patch_players(lib)
    weekly(lib)
    print('Linked the illustrated PDF and essay to the original recording and all existing passage cards.')


def verify():
    release.verify()
    lib = release.ROOT / 'library'
    assert json.loads((lib / 'blog-data.json').read_text())['posts'][0] == post
    assert (lib / 'blog/index.html').read_text().count('id="vayechi-feature-title"') == 1
    assert (lib / 'index.html').read_text().count('id="weekly-vayechi-title"') == 1
    assert (lib / 'index.html').read_text().count('id="vayechi-weekly"') == 1
    assert next(t for t in json.loads((lib / 'audio/catalog.json').read_text())['tracks'] if t['id']==track['id'])['illustratedEssay']==illustration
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
