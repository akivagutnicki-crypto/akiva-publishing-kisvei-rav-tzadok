#!/usr/bin/env python3
"""Repackage the deployed Reader. Preserve unrelated files, editions and audio."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import sys
import time
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from zoneinfo import ZoneInfo

spec = importlib.util.spec_from_file_location('preserve', Path(__file__).with_name('audio-library-release.py'))
release = importlib.util.module_from_spec(spec)
spec.loader.exec_module(release)
base = release.base
release.ROOT = ROOT = Path('.reader-zips-site')
release.META = Path('reader-zips-publication.json')
release.STATE = Path('reader-zips-baseline.json')
release.REPORT = Path('reader-zips-verification.json')
release.GUARDS += ['library/data/files.json', 'library/downloads/index.json', 'library/audio/catalog.json',
                   'library/downloads/collections/index.json', 'library/downloads/halacha/index.json']
LIB = ROOT / 'library'
DATA = LIB / 'data'
DL = LIB / 'downloads'
FRESH = Path('fresh-sefaria')
TAG = 'reader-zips-' + os.environ.get('GITHUB_RUN_ID', 'test')
ASSET = f'https://github.com/{base.REPO}/releases/download/{TAG}/'
BUNDLES = ['Akiva-Reader-All-ZIPs.zip', 'Akiva-Reader-Sefarim.zip']
DOC = re.compile(r'downloads/[A-Za-z0-9_.-]+\.(?:docx|pdf)', re.I)
README = """Akiva Publishing · Rav Tzadok Library
https://akivagutnicki-crypto.github.io/akiva-publishing-kisvei-rav-tzadok/library/

Extract the ZIP first. The data folder contains Reader JSON with the Hebrew text,
available English and interlinear translations, notes, links, contents and parallels.
See data/catalog.json for the titles and each book's toc.json for its sections.
The downloads folder contains the available Word and PDF editions.
To read offline in the app, use the Reader's offline controls. Shiur recordings
and external source collections are available separately.

Hebrew texts retain their original licenses as recorded in each toc.json.
Translations and vocalized editions © Akiva Publishing. All rights reserved.
"""


def read(path):
    return json.loads(path.read_bytes())


def encoded(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(',', ':')).encode()


def document_names(path):
    if not path.exists():
        return set()
    with zipfile.ZipFile(path) as z:
        return {n for n in z.namelist() if DOC.fullmatch(n)}


def make_archive(target, names, docs, special, title):
    assert all(DOC.fullmatch(d) and (LIB / d).is_file() for d in docs), (title, docs)
    target.parent.mkdir(exist_ok=True)
    special = {'README.txt': (title + '\n' + README).encode(), **special}
    members = [*special, *sorted(names), *sorted(docs)]
    assert len(members) == len(set(members))
    with zipfile.ZipFile(target, 'w', compression=zipfile.ZIP_DEFLATED) as archive:
        for name in members:
            body = special[name] if name in special else (LIB / name).read_bytes()
            entry = zipfile.ZipInfo(name)
            entry.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(entry, body, compresslevel=6)
    # Reopen and compare every member to the published source. zipfile also checks CRC.
    with zipfile.ZipFile(target) as archive:
        assert archive.namelist() == members
        for name in members:
            expected = special[name] if name in special else (LIB / name).read_bytes()
            assert archive.read(name) == expected, name
    return dict(file=target.relative_to(LIB).as_posix(), bytes=target.stat().st_size,
                dataFiles=sum(m.startswith('data/') for m in members), documents=len(docs))


def rebuild():
    catalog = read(DATA / 'catalog.json')
    slugs = {b['slug'] for b in catalog}
    old = read(DL / 'index.json')
    old_slugs = {b['slug'] for b in old['books']}
    assert len(slugs) == len(catalog) and old_slugs <= slugs and 'mei-hashiloach' in slugs
    print('Catalog:', len(catalog), 'previous:', len(old_slugs), 'new:', sorted(slugs - old_slugs))
    files = sorted(p.relative_to(DATA).as_posix() for p in DATA.rglob('*') if p.is_file() and p != DATA / 'files.json')
    h = hashlib.sha256()
    size = 0
    for name in files:
        body = (DATA / name).read_bytes()
        h.update(name.encode() + b'\0')
        h.update(body)
        size += len(body)
    manifest = dict(version=h.hexdigest()[:16], bytes=size, files=files)
    if read(DATA / 'files.json') != manifest:
        (DATA / 'files.json').write_bytes(encoded(manifest))
    all_names = {'data/' + f for f in files}
    docs = {'downloads/' + p.name for p in DL.iterdir() if p.is_file() and DOC.fullmatch('downloads/' + p.name)}
    books = []
    for b in catalog:
        slug = b['slug']
        assert re.fullmatch('[a-z0-9-]+', slug)
        dest = DL / 'books' / (slug + '.zip')
        own = {n for n in all_names if n.startswith('data/' + slug + '/')}
        assert f'data/{slug}/toc.json' in own
        special = {'data/catalog.json': encoded([b])}
        for group in ('cited', 'parallels'):
            index = f'data/{group}/{slug}.json'
            if index in all_names:
                own.add(index)
                special[f'data/{group}/index.json'] = encoded([slug])
                if group == 'parallels' and 'data/parallels/words.json' in all_names:
                    own.add('data/parallels/words.json')
        editions = document_names(dest) | {d['file'] for d in (b.get('downloads') or [])}
        assert editions <= docs, (slug, editions - docs)
        entry = {k: b.get(k, '') for k in ('title', 'he', 'slug')}
        entry.update(make_archive(dest, own, editions, special, b['title']))
        books.append(entry)
        print(slug, entry['dataFiles'], 'data files,', len(editions), 'editions,', entry['bytes'], 'bytes')
    library = make_archive(DL / 'rav-tzadok-library.zip', all_names | {'data/files.json'}, docs, {}, 'Complete library')
    result = dict(version=manifest['version'], library=library, books=books)
    (DL / 'index.json').write_bytes(encoded(result))
    print('Library:', library, 'version:', result['version'])


def sources():
    if not (FRESH / 'index.json').exists():
        assert not os.environ.get('SOURCE_RUN'), 'Source candidate missing'
        return
    index = read(FRESH / 'index.json')
    current = read(DL / 'collections/index.json')
    halacha = read(DL / 'halacha/index.json')
    pack = halacha['packs'][0]
    assert set(index['collections']) == set(current['collections']) | {'halakhah'}
    assert index['sourceDate'][:10] >= current['sourceDate'][:10]
    for key, row in index['collections'].items():
        name = key + '-with-meforshim.zip'
        src = FRESH / name
        assert row['file'] == 'downloads/collections/' + name and src.is_file() and not src.is_symlink()
        assert row['sha256'] == base.digest(src) and src.stat().st_size == row['bytes']
        with zipfile.ZipFile(src) as z:
            meta = json.loads(z.read('manifest.json'))
            new_titles = {b['title'] for b in meta['books']}
            assert len(new_titles) == row['books'] and meta['id'] == key
        if key == 'halakhah':
            assert pack['file'] == name and row['books'] >= pack['works'] and row['versions'] >= pack['versions']
            pack.update(works=row['books'], commentaries=row['commentaries'], versions=row['versions'],
                        bytes=row['bytes'], sha256=row['sha256'], sourceDate=index['sourceDate'])
        else:
            dest = DL / 'collections' / name
            with zipfile.ZipFile(dest) as z:
                previous = json.loads(z.read('manifest.json'))
            assert meta['complete'] and not meta['missing']
            removed = {b['title'] for b in previous['books']} - new_titles
            assert not removed, (key, 'lost works', sorted(removed))
            assert row['versions'] >= current['collections'][key]['versions']
            shutil.copyfile(src, dest)
        print(key, row['books'], 'works,', row['versions'], 'editions,', row.get('missing', 0), 'unavailable files')
    index['collections'].pop('halakhah')
    (DL / 'collections/index.json').write_bytes(encoded(index))
    (DL / 'halacha/index.json').write_bytes(encoded(halacha))


def patch_page():
    # Date the fixed bundles so later single-book releases do not imply a new snapshot.
    date = datetime.now(ZoneInfo('America/Indiana/Indianapolis')).strftime('%B %-d, %Y')
    count = len(read(DL / 'index.json')['books'])
    page = LIB / 'index.html'
    html = page.read_text()
    html = re.sub(r' *<!-- zip-bundles -->.*?<!-- /zip-bundles -->\n', '', html, flags=re.S)
    anchor = '    <section class="app-card corpus-downloads" aria-label="Torah collections with meforshim">'
    assert html.count(anchor) == 1
    sizes = [(Path('out') / name).stat().st_size for name in BUNDLES]
    extra = f"""    <!-- zip-bundles -->
    <section class="app-card" aria-label="ZIP bundles">
      <h2>Download multiple ZIPs</h2>
      <p>Snapshot from {date}. Unzip once to get the individual archives. Shiur recordings are separate.</p>
      <p><a class="btn" href="{ASSET + BUNDLES[1]}" download>All {count} individual sefarim · {sizes[1]/1048576:.0f} MB ↓</a></p>
      <p><a class="btn" href="{ASSET + BUNDLES[0]}" download>All {count+8} ZIPs · {sizes[0]/1073741824:.2f} GB ↓</a></p>
      <p>The larger download includes the complete library, all {count} sefer ZIPs and the seven source collections.</p>
    </section>
    <!-- /zip-bundles -->
"""
    html = html.replace(anchor, extra + anchor)
    for link in ['downloads/rav-tzadok-library.zip', 'downloads/books/${slug}.zip',
                 'downloads/collections/${id}-with-meforshim.zip', '${esc(book.file)}',
                 'downloads/index.json', 'downloads/collections/index.json']:
        html, n = re.subn(re.escape(link) + r'(?:\?v=[\w-]+)?', link + '?v=' + TAG, html)
        assert n, 'Reader link changed: ' + link
    page.write_text(html)
    sw = LIB / 'sw.js'
    # Keep the cache keyed to the Halacha script actually referenced by this
    # publication, including on deployments where old shell keys were compacted.
    halacha_version, = re.findall(r'src="halacha-zips\.js\?v=([\w-]+)"', html)
    current = sw.read_text()
    marker = TAG
    if '-' + halacha_version not in current:
        marker += '-' + halacha_version
    shell, n = re.subn(r'const SHELL = `(?:reader-zips-\d+-)?', 'const SHELL = `' + marker + '-', current)
    assert n == 1
    sw.write_text(shell)
    if (FRESH / 'index.json').exists():
        path = DL / 'halacha/index.json'
        obj = read(path)
        obj['release'] = TAG
        for pack in obj['packs']:
            assert base.digest(Path('reader-halacha') / pack['file']) == pack['sha256']
            pack['url'] = ASSET + pack['file']
        path.write_bytes(encoded(obj))


def seal():
    patch_page()
    index = read(DL / 'index.json')
    before = read(release.STATE)['files']
    after = base.inventory(ROOT)
    allowed = {'library/index.html', 'library/sw.js', 'library/data/files.json', 'library/downloads/index.json'}
    allowed.update('library/' + item['file'] for item in [index['library'], *index['books']])
    for key in ('tanakh', 'shas', 'yerushalmi', 'midrash'):
        allowed.add(f'library/downloads/collections/{key}-with-meforshim.zip')
    allowed.update({'library/downloads/halacha/index.json', 'library/downloads/collections/index.json'})
    assert before.keys() <= after.keys() and allowed <= after.keys()
    changed = {k for k in after if before.get(k) != after[k]}
    assert changed <= allowed, sorted(changed - allowed)
    assets = {p.name: base.digest(p) for p in Path('out').iterdir() if p.is_file()}
    assert set(assets) == {*BUNDLES, 'SHA256SUMS.txt'}
    if (FRESH / 'index.json').exists():
        assets.update({p['file']: p['sha256'] for p in read(DL / 'halacha/index.json')['packs']})
    expected = {k: after[k] for k in sorted(allowed | set(release.GUARDS))}
    base.write_json(release.REPORT, dict(expected=expected, assets=assets, changed=sorted(changed)))
    print('Checked', len(after), 'paths. Only', len(changed), 'ZIPs, indexes and Reader shell files added or changed.')


def check_release():
    assets = read(release.REPORT)['assets']
    release_data = base.api('/releases/tags/' + TAG)
    files = {a['name']: a for a in release_data['assets']}
    assert set(files) == set(assets)
    for name, checksum in assets.items():
        item = files[name]
        assert item['browser_download_url'] == ASSET + name
        assert item['state'] == 'uploaded' and item['digest'] == 'sha256:' + checksum, name
        print(name, item['size'], checksum)


def published():
    expected = read(release.REPORT)['expected']
    def check(name):
        for attempt in range(10):
            try:
                url = base.PUBLIC + name + '?v=' + TAG + '&check=' + str(time.time_ns())
                with urllib.request.urlopen(url, timeout=180) as response:
                    assert response.status == 200
                    assert hashlib.file_digest(response, 'sha256').hexdigest() == expected[name], name
                return name
            except Exception:
                if attempt == 9:
                    raise
                time.sleep(10)
    with ThreadPoolExecutor(max_workers=5) as pool:
        verified = list(pool.map(check, expected))
    base.write_json('reader-zips-live.json', dict(verified=verified, tag=TAG))
    print(len(verified), 'live files match, including every local ZIP and the preserved Reader catalog.')


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Verification requires Python assertions')
    if sys.argv[1] == 'restore':
        release.restore(sys.argv[2])
    else:
        {'metadata': release.metadata, 'guard': release.guard, 'books': rebuild, 'sources': sources,
         'seal': seal, 'check-release': check_release, 'published': published}[sys.argv[1]]()
