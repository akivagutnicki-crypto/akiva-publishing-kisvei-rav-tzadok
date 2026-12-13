#!/usr/bin/env python3
"""Bundle only the Reader's indexed downloads. Run after rebuilding the book ZIPs."""
import hashlib
import json
from pathlib import Path
import re
import runpy
import shutil
import subprocess
import sys
import zipfile

HALACHA = runpy.run_path(str(Path(__file__).with_name('halacha-zips.py')))
RELEASE = f"https://github.com/{HALACHA['REPO']}/releases/download/"
OUT = Path('out')


def sha(stream):
    h = hashlib.sha256()
    while block := stream.read(1024 * 1024):
        h.update(block)
    return h.hexdigest()


def digest(path):
    with path.open('rb') as stream:
        return sha(stream)


def bundle(filename, entries):
    target = OUT / filename
    sums = ''.join(f'{checksum}  {name}\n' for name, (_, _, checksum) in entries.items())
    contents = ('Akiva Publishing  |  Rav Tzadok Library\n\n'
                'Extract this archive first, then open the ZIP for any title below.\n'
                'Each ZIP retains its original source and license information.\n'
                'Shiur recordings are available separately in the Reader.\n\n')
    if 'rav-tzadok-library.zip' in entries:
        contents += ('The complete library and the separate book ZIPs overlap.\n'
                     'Choose the complete library to extract all sefarim at once.\n\n')
    contents += ''.join(f'{title}  —  {name}\n' for name, (_, title, _) in entries.items())
    with zipfile.ZipFile(target, 'w', compression=zipfile.ZIP_STORED) as z:
        z.writestr(zipfile.ZipInfo('CONTENTS.txt'), contents)
        z.writestr(zipfile.ZipInfo('CHECKSUMS.txt'), sums)
        for name, (path, _, _) in entries.items():
            with path.open('rb') as src, z.open(zipfile.ZipInfo(name), 'w') as dst:
                shutil.copyfileobj(src, dst, 1024 * 1024)
    with zipfile.ZipFile(target) as z:
        assert z.namelist() == ['CONTENTS.txt', 'CHECKSUMS.txt', *entries]
        assert z.read('CONTENTS.txt') == contents.encode() and z.read('CHECKSUMS.txt') == sums.encode()
        for name, (_, _, checksum) in entries.items():
            with z.open(name) as stream:
                assert sha(stream) == checksum, name
    assert target.stat().st_size < 2**31, 'Release asset too large'
    print(f'{filename}: verified {len(entries)} nested ZIPs, {target.stat().st_size:,} bytes', flush=True)
    return f'{digest(target)}  {filename}\n'


def main(site, temp):
    if not __debug__:
        raise RuntimeError('Archive verification requires Python assertions')
    downloads = site / 'library/downloads'
    index = json.loads((downloads / 'index.json').read_bytes())
    entries = {}

    def add(name, row, path, *, external=False):
        assert name not in entries and path.is_file() and not path.is_symlink(), name
        assert path.stat().st_size == row['bytes'], name
        checksum = digest(path)
        if external or 'sha256' in row:
            assert checksum == row['sha256'], name
        if not external:
            with zipfile.ZipFile(path) as z:
                assert z.testzip() is None and 'data/catalog.json' in z.namelist(), name
        entries[name] = (path, row.get('title') or 'Complete Reader library', checksum)

    for book in sorted(index['books'], key=lambda b: b['slug']):
        name = 'books/' + book['slug'] + '.zip'
        assert re.fullmatch(r'books/[a-z0-9-]+\.zip', name) and book['file'] == 'downloads/' + name
        add(name, book, downloads / name)
    assert entries
    books = entries.copy()
    library = 'rav-tzadok-library.zip'
    assert index['library']['file'] == 'downloads/' + library
    add(library, index['library'], downloads / library)

    sources = json.loads((downloads / 'collections/index.json').read_bytes())['collections']
    assert set(sources) == {'tanakh', 'shas', 'yerushalmi', 'midrash'}
    for key, row in sorted(sources.items()):
        name = f'collections/{key}-with-meforshim.zip'
        assert row['file'] == 'downloads/' + name
        add(name, row, downloads / name, external=True)
        manifest, _ = HALACHA['check_archive'](downloads / name)
        assert manifest['complete'] and len(manifest['books']) == row['books'], name
        print(f"Verified {name} with {row['books']} works", flush=True)

    listing = json.loads((downloads / 'halacha/index.json').read_bytes())
    assert re.fullmatch(r'halacha-zips-2026-11|reader-zips-[0-9]+', listing['release'])
    prefix = RELEASE + listing['release'] + '/'
    packs = listing['packs']
    assert len(packs) == 3 and {p['file'] for p in packs} == {
        HALACHA['SEFARIA'], HALACHA['TORAHLM'], HALACHA['HALACHIPEDIA']}
    for pack in packs:
        name = pack['file']
        local = Path('fresh-sefaria') / name
        if name == HALACHA['SEFARIA'] and local.is_file():
            assert not local.is_symlink()
            shutil.copyfile(local, temp / name)
        else:
            assert pack['url'] == prefix + name
            subprocess.run(['curl', '-fsSL', '--proto', '=https', '--retry', '4', '--retry-all-errors',
                            '--connect-timeout', '20', '--max-time', '300', '-o', str(temp / name),
                            prefix + name], check=True)
        add('halacha/' + name, pack, temp / name, external=True)
    HALACHA['verify'](temp)
    OUT.mkdir(exist_ok=True)
    sums = bundle('Akiva-Reader-Sefarim.zip', books) + bundle('Akiva-Reader-All-ZIPs.zip', entries)
    (OUT / 'SHA256SUMS.txt').write_text(sums)
    print(sums, flush=True)


if __name__ == '__main__':
    archives = Path("reader-halacha")
    archives.mkdir(exist_ok=True)
    main(Path(sys.argv[1]), archives)
