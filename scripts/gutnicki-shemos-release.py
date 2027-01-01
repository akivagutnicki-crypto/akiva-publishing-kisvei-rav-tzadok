#!/usr/bin/env python3
"""Add Rabbi Akiva Gutnicki's Shemos recording and supplied documents to the current Reader."""
import hashlib
import importlib.util
import json
from pathlib import Path
from html import escape
import re
import shutil
import subprocess
import sys
import time
import urllib.request

spec = importlib.util.spec_from_file_location('audio_release', Path(__file__).with_name('audio-library-release.py'))
release = importlib.util.module_from_spec(spec)
spec.loader.exec_module(release)
release.ROOT = Path('.gutnicki-shemos-site')
release.META = Path('gutnicki-shemos-publication.json')
release.STATE = Path('gutnicki-shemos-baseline.json')
release.REPORT = Path('gutnicki-shemos-verification.json')
MANIFEST = Path('incoming/gutnicki-shemos-20261231/manifest.json')
manifest = json.loads(MANIFEST.read_text())
ENTRY = manifest['entries'][0]
TRACK, MARK = ENTRY['track'], manifest['mark']
DOC_KINDS = ('pdf', 'docx')
ASSETS = ['index.html', 'sw.js', 'audio-library.js', 'sefer-shiurim.js',
          'audio/catalog.json', 'audio/sefer-shiurim.json'] + [TRACK[k] for k in DOC_KINDS]
track, entry, mark = TRACK, ENTRY, MARK
base = release.base
post = manifest['posts'][0]
title, url, pdf, shiur = (escape(post[k]) for k in ('title','url','pdf','shiur'))
assert post['refs'] == entry['refs'] and post['shiur'] == '#/audio/shiur/' + track['id']
assert post['audio'] == track['audio'] and post['author'] == track['speaker']
assert track['illustratedEssay'] == {k: post[k] for k in ('title','url','pdf')}
ASSETS += ['blog/index.html', 'blog-data.json'] + [obj['path'][8:] for obj in manifest['files']]
release.GUARDS += ['library/blog/index.html','library/blog-data.json']
release.assets = lambda: ASSETS
release.allowed = lambda: {'library/' + name for name in ASSETS}
release.GUARDS += ['library/audio/catalog.json', 'library/audio/sefer-shiurim.json']


def upload():
    source = Path(TRACK['id'] + '.m4a')
    with source.open('wb') as output:
        for part in ENTRY['chunks']:
            chunk = Path(part['path'])
            assert chunk.stat().st_size == part['bytes']
            assert release.base.digest(chunk) == part['sha256'], 'Recording part differs'
            with chunk.open('rb') as stream:
                shutil.copyfileobj(stream, output)
    assert source.stat().st_size == TRACK['audioBytes']
    assert release.base.digest(source) == TRACK['audioSha256'], 'Original recording differs'
    key = source.name
    assert re.fullmatch(r'[a-z0-9-]+\.m4a', key)
    assert TRACK['audio'] == 'https://akiva-publishing-kisvei-rav-tzadok.akivagutnicki.workers.dev/audio-files/' + key
    endpoint = 'https://a0d02d4a20cbc470a8d4c8efd601f930.r2.cloudflarestorage.com'
    common = ['aws', 's3api', '--endpoint-url', endpoint]
    head = subprocess.run(common + ['head-object', '--bucket', 'akiva-audio', '--key', key], capture_output=True, text=True)
    if head.returncode == 0:
        existing = json.loads(head.stdout)
        assert existing['ContentLength'] == TRACK['audioBytes'], 'Existing audio size differs'
        assert existing.get('Metadata', {}).get('sha256') == TRACK['audioSha256'], 'Existing audio hash differs'
    else:
        assert '404' in head.stderr or 'Not Found' in head.stderr, 'Cannot inspect audio storage: ' + head.stderr
        subprocess.run(['aws', 's3', 'cp', str(source), 's3://akiva-audio/' + key,
                        '--endpoint-url', endpoint, '--content-type', 'audio/mp4',
                        '--metadata', 'sha256=' + TRACK['audioSha256'], '--only-show-errors'], check=True)
    request = urllib.request.Request(TRACK['audio'] + '?verify=' + str(time.time_ns()), headers={'User-Agent': 'akiva-audio-check'})
    with urllib.request.urlopen(request, timeout=120) as response:
        digest = hashlib.sha256(); size = 0
        while block := response.read(1024 * 1024):
            digest.update(block); size += len(block)
    assert size == TRACK['audioBytes'] and digest.hexdigest() == TRACK['audioSha256']
    print('Original M4A recording verified byte for byte.')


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
    if "['Kedushas Levi'," not in js:
        js = once(js, 'const SEFARIM = [', "const SEFARIM = [['Kedushas Levi', /kedush(?:as|at) levi/i], ")
    assert all("['" + name + "'," in js for name in TRACK['sefarim'])
    # Source links open in the Reader. The new Shelach source also has a direct link
    # to the corresponding pages of the supplied transcript.
    note = '${group.note ? '
    page_link = """${group.transcriptPage && t.pdf ? ` · <a class="al-passage-pdf" href="${esc(t.pdf)}#page=${Number(group.transcriptPage)}" target="_blank" rel="noopener">Transcript, p. ${Number(group.transcriptPage)}</a>` : ''}"""
    js = once(js, note, page_link + note)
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
    feature = f'''<section class="weekly-shemos-feature has-picture" aria-labelledby="weekly-shemos-title">
      <a class="weekly-picture" href="{url}" tabindex="-1" aria-hidden="true"><img src="{post['image']}" alt="" style="object-position:48% 45%" loading="lazy" decoding="async"></a>
      <div class="eyebrow">Weekly Torah · Parshas Shemos 5787</div>
      <h2 id="weekly-shemos-title">{title}</h2>
      <p>{escape(post['subtitle'])}</p>
      <div class="shemos-links">{actions}</div>
    </section>'''
    if 'id="weekly-shemos-title"' not in text:
        anchor = next(a for a in ['<section class="weekly-vayechi-feature has-picture"', '<section class="weekly-vayigash-feature has-picture"', '<section class="weekly-vayigash-feature"', '<section class="weekly-mikeitz-feature"', '<section class="weekly-chanukah-feature"',
            '<section class="weekly-vayeishev-feature"', '<div class="download-callout">'] if text.count(a) == 1)
        text = once(text, anchor, feature + '\n      ' + anchor)
    anchor = '<section class="library-weekly">'
    sidebar = f'''<h3 id="shemos-weekly">Parshas Shemos</h3><p><strong>{title}</strong><br>Rabbi Akiva Gutnicki</p>
        <a class="link" href="{url}">Read the essay →</a>
        <a class="link" href="{shiur}">Listen to the shiur →</a>
        <a class="link" href="{pdf}" target="_blank" rel="noopener">Illustrated PDF ↗</a>'''
    text = once(text, anchor, anchor + sidebar)
    css = '''<style id="weekly-shemos-style">
.weekly-shemos-feature{margin:24px 0;background:var(--panel);border:1px solid var(--line);border-radius:8px}
.weekly-shemos-feature h2{font:500 1.7rem/1.2 var(--en);margin:8px 0}
.weekly-shemos-feature p{color:var(--muted);line-height:1.55;margin:0 0 16px}
.shemos-links{display:flex;flex-wrap:wrap;align-items:center;gap:10px}
</style>'''
    text = once(text, '</head>', css + '\n</head>')
    reader.write_text(text)
    archive = lib / 'blog/index.html'
    body = archive.read_text()
    card = f'''<article class="card" aria-labelledby="shemos-feature-title">
      <div class="eyebrow">December 31, 2026 · Parshas Shemos 5787</div>
      <h2 id="shemos-feature-title"><a href="{post['slug']}/" style="text-decoration:none">{title}</a></h2>
      <p class="subtitle" style="margin:0 0 15px;text-align:left">{escape(post['subtitle'])}</p>
      <a href="{post['slug']}/"><img width="1774" height="887" style="display:block;width:100%;height:auto;aspect-ratio:2;object-fit:cover;object-position:center" src="{post['image'][5:]}" alt="AI-generated illustration of the Lubavitcher Rebbe meeting Joseph Cabiliv at 770."></a>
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
    root = release.ROOT / 'library'
    catalog = json.loads((root / 'audio/catalog.json').read_text())
    links = json.loads((root / 'audio/sefer-shiurim.json').read_text())
    release.base.write_json('gutnicki-shemos-original.json', {'catalog': catalog, 'links': links})
    assert catalog.get('additionOrder'), 'Recent list order missing'
    assert not any(t.get('audioSha256') == TRACK['audioSha256'] and t['id'] != TRACK['id'] for t in catalog['tracks']), 'Duplicate recording'
    old = next((t for t in catalog['tracks'] if t['id'] == TRACK['id']), None)
    assert old is None or old == TRACK, 'Existing shiur differs'
    if old is None:
        catalog['tracks'].append(TRACK)
    prior_order = list(catalog['additionOrder'])
    additional = json.loads((root/'audio/sefer-extra-tracks.json').read_text()).get('tracks',[])
    legacy = json.loads((root/'audio/shiurim-transcripts.json').read_text())
    seen = set(prior_order)
    for t in legacy + catalog['tracks'] + additional:
        if t['id'] not in seen and t['id'] != TRACK['id']:
            catalog['additionOrder'].append(t['id'])
            seen.add(t['id'])
    if TRACK['id'] not in catalog['additionOrder']:
        catalog['additionOrder'].append(TRACK['id'])
    for ref in ENTRY['refs']:
        ids = links.setdefault(ref, [])
        if TRACK['id'] not in ids:
            ids.append(TRACK['id'])
    for kind in DOC_KINDS:
        src = Path('dist/library') / TRACK[kind]
        assert release.base.digest(src) == TRACK[kind + 'Sha256'], 'Document differs'
        dest = root / TRACK[kind]; dest.parent.mkdir(parents=True, exist_ok=True)
        assert not dest.exists() or base.digest(dest) == TRACK[kind+'Sha256'], 'Transcript collision'
        shutil.copyfile(src, dest)
    (root / 'audio/catalog.json').write_text(json.dumps(catalog, indent=2) + '\n')
    release.base.write_json(root / 'audio/sefer-shiurim.json', links)
    lib = root
    data = lib / 'blog-data.json'
    blog = json.loads(data.read_text())
    prior = [x for x in blog['posts'] if x.get('id') == post['id'] or x.get('slug') == post['slug'] or x.get('title') == post['title']]
    assert not prior or prior == [post], 'Review existing article before changing it'
    if not prior:
        blog['posts'].insert(0, post)
        blog['updatedAt'] = '2026-12-31T19:48:00-05:00'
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
    root = release.ROOT / 'library'
    before = json.loads(Path('gutnicki-shemos-original.json').read_text())
    after = json.loads((root / 'audio/catalog.json').read_text())
    keep = lambda c: [t for t in c['tracks'] if t['id'] != TRACK['id']]
    assert keep(after) == keep(before['catalog'])
    assert after.get('collections') == before['catalog'].get('collections')
    assert after['additionOrder'][-1] == TRACK['id']
    prior = before['catalog']['additionOrder']
    assert after['additionOrder'][:len(prior)] == prior
    assert len(after['additionOrder']) == len(set(after['additionOrder']))
    links = json.loads((root / 'audio/sefer-shiurim.json').read_text())
    for ref, ids in before['links'].items():
        assert links[ref][:len(ids)] == ids
    assert {ref for ref, ids in links.items() if TRACK['id'] in ids} == set(ENTRY['refs'])
    for kind in DOC_KINDS:
        assert release.base.digest(root / TRACK[kind]) == TRACK[kind + 'Sha256']
    print('Earlier shiurim, passage links and recent order preserved; all document hashes match the attachments.')


    lib = release.ROOT / 'library'
    assert json.loads((lib / 'blog-data.json').read_text())['posts'][0] == post
    assert (lib / 'blog/index.html').read_text().count('id="shemos-feature-title"') == 1
    assert (lib / 'index.html').read_text().count('id="weekly-shemos-title"') == 1
    assert (lib / 'index.html').read_text().count('id="shemos-weekly"') == 1
    assert next(t for t in json.loads((lib / 'audio/catalog.json').read_text())['tracks'] if t['id']==track['id'])['illustratedEssay']==track['illustratedEssay']
    for item in manifest['files']:
        assert base.digest(release.ROOT/item['path']) == item['sha256']
    assert (lib/url/'index.html').is_file() and (lib/pdf).is_file()
    for name in ['index.html','sw.js']:
        assert 'audio-library.js?v='+mark in (lib/name).read_text()
    print('Verified the illustrated PDF, article, images and Reader cache versions.')


def published():
    report = json.loads(release.REPORT.read_text())
    for name, digest in report['expected'].items():
        for attempt in range(10):
            try:
                assert release.base.live_digest(name) == digest, 'Live content differs: ' + name
                break
            except (AssertionError, OSError):
                if attempt == 9:
                    raise
                time.sleep(8)
    request = urllib.request.Request(TRACK['audio'], headers={'Range': 'bytes=0-1023', 'User-Agent': 'akiva-audio-check'})
    with urllib.request.urlopen(request, timeout=30) as response:
        assert response.status == 206
        assert response.headers['Content-Range'] == f"bytes 0-1023/{TRACK['audioBytes']}"
        assert response.headers['Content-Type'].split(';')[0] == 'audio/mp4'
    print('Live documents, passage links, recent list and original audio seeking verified.')


if __name__ == '__main__':
    mode = sys.argv[1]
    if mode == 'restore': release.restore(sys.argv[2])
    else: {'upload': upload, 'apply': apply, 'verify': verify, 'metadata': release.metadata,
           'guard': release.guard, 'published': published}[mode]()
