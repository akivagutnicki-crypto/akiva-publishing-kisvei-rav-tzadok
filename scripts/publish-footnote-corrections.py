#!/usr/bin/env python3
"""Apply the reviewed footnote and reference corrections of 22 December 2026 to a complete Pages artifact.

Machshavos Charutz and Poked Akarim: 218 corrected notes and the corrected references printed in the text.
Yisrael Kedoshim 3:2: Mahari B. is R. Yeshayah Berlin (text and note 29).
Nothing is re-placed or rebuilt: each note keeps its number, id and Hebrew word. Only the named notes, phrases,
their MCP copies, search index, offline copies and cache revisions change; every other file must stay byte for byte.
usage: publish-footnote-corrections.py apply|verify SITE
"""
import copy, gzip, importlib.util, json, re, subprocess, sys, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location('kometz_release', ROOT / 'scripts/publish-kometz-ii70-72.py')
K = importlib.util.module_from_spec(spec); spec.loader.exec_module(K)
PAYLOAD = json.loads(gzip.decompress((ROOT / 'sources/akiva/footnote-corrections/20261222.json.gz').read_bytes()))
REV = PAYLOAD['revision']
BOOKS = sorted(PAYLOAD['notes'])
REPORT = K.REPORT = 'library/' + REV + '.json'
need, read, write, plain = K.require, K.read, K.write, K.plain
quotes = str.maketrans('“”’‘', '""\'\'')


def swap(text, old, new):
    """Replace old once; the reader may use curly quotation marks where the correction has straight ones."""
    at = text.translate(quotes).find(old.translate(quotes))
    need(at >= 0 and text.translate(quotes).count(old.translate(quotes)) == 1, 'Phrase does not match exactly once: ' + old)
    kept = text[at:at + len(old)]
    # keep the reader's own quotation marks
    same = 0
    while same < min(len(old), len(new)) and old[same] == new[same]: same += 1
    out = kept[:same] + new[same:]
    if kept != old:
        need(len([c for c in kept if c in '“”']) == len([c for c in new if c == '"']), 'Quotation marks differ: ' + old)
        marks = iter([c for c in kept if c in '“”']); out = ''.join(next(marks) if c in '"“”' else c for c in out)
    return text[:at] + out + text[at + len(old):], at, at + len(old), at + len(out)


def sections_of(site, slug):
    """(section id, section ref) for each text file; a two-level leaf is stored as one file per chapter."""
    for leaf in K.leaves(read(site / 'library/data' / slug / 'toc.json')['toc']):
        if (site / 'library/data' / slug / f"{leaf['id']}.json").is_file(): yield str(leaf['id']), leaf['ref']
        else:
            for k in range(1, len(leaf['shape']) + 1): yield f"{leaf['id']}-{k}", f"{leaf['ref']} {k}"


def change_sections(site):
    """Return {(slug, id): items} after the corrections, and the touched paragraph refs."""
    sections, refs = {}, {}
    data = site / 'library/data'
    for slug in BOOKS:
        for ident, ref in sections_of(site, slug): sections[slug, ident] = read(data / slug / (ident + '.json')); refs[slug, ident] = ref
    before = copy.deepcopy(sections); touched = set()
    for b in PAYLOAD['body']:
        rows = [r for r in K.units(sections[b['book'], b['id']]) if r['n'] == b['n']]
        need(len(rows) == 1, 'Row not found: ' + repr(b)); row = rows[0]; pair = row['p'][b['phrase']]
        need('<' not in pair[b['side']] and '&' not in pair[b['side']], 'Unexpected markup: ' + b['old'])
        pair[b['side']], start, end, stop = swap(pair[b['side']], b['old'], b['new'])
        side = 'he' if b['side'] == 0 else 'en'; value = pair[b['side']]
        for note in row.get('footnotes', []):
            if note['phraseIndex'] != b['phrase']: continue
            at = note[side + 'CharOffset']
            need(at <= start or at >= end, 'A note stands inside the corrected words: ' + note['sourceId'])
            if at >= end: at += stop - end
            note[side + 'CharOffset'] = at; note[side + 'AnchorPrefix'] = value[:at]
            if side == 'he': note['heWord'] = len(re.findall(r'\S+', value[:at]))
        touched.add((b['book'], b['id'], b['n']))
    for slug, wanted in PAYLOAD['notes'].items():
        found = set()
        for (s, ident), items in sections.items():
            if s != slug: continue
            for row in K.units(items):
                for note in row.get('footnotes', []):
                    new = wanted.get(str(note['provenance']['printedNumber']))
                    if not new: continue
                    note['paragraphs'] = copy.deepcopy(new['paragraphs']); note['sources'] = copy.deepcopy(new['sources'])
                    note['provenance']['corrected'] = REV
                    found.add(str(note['provenance']['printedNumber'])); touched.add((slug, ident, row['n']))
        need(found == set(wanted), 'Notes not found: ' + repr(set(wanted) - found))
    for (slug, ident, n) in touched:
        row = next(r for r in K.units(sections[slug, ident]) if r['n'] == n)
        for note in row.get('footnotes', []):
            he, en = map(plain, row['p'][note['phraseIndex']])
            need(he[:note['heCharOffset']] == note['heAnchorPrefix'] and note['heCharOffset'] > 0, 'Hebrew anchor differs: ' + note['sourceId'])
            need(en[:note['enCharOffset']] == note['enAnchorPrefix'], 'English anchor differs: ' + note['sourceId'])
            need(note['paragraphs'] and all(p['text'] == ''.join(r['text'] for r in p['rich']) for p in note['paragraphs']), 'Note text differs: ' + note['sourceId'])
    changed = {k: v for k, v in sections.items() if v != before[k]}
    return changed, {(s, i, n): refs[s, i] + ':' + str(n) for s, i, n in touched}


def mcp_notes(row):
    return [[str(n['number']), '\n'.join(plain(x['text']) for x in n['paragraphs']), n['phraseIndex'], 'h', n['heCharOffset']] for n in row.get('footnotes', [])]


def move_connections(site):
    """The paragraph's list of sources follows its corrected references."""
    cats = K.category_map({c['new'] for c in PAYLOAD['connections']}); data = site / 'library/data'; cited_dir = data / 'cited'; done = set()
    bookof = lambda ref: re.sub(r'\s+\d[\dab:\-–]*$', '', ref)
    cited = read(site / 'mcp-data/cited.json')
    for c in PAYLOAD['connections']:
        slug = K.slugify(c['owner'].rsplit(' ', 1)[0]); path = data / slug / 'links.json'; links = read(path)
        rows = links[c['owner'].rsplit(':', 1)[0]]; hit = [r for r in rows if r['a'] == c['owner'] and r['r'] == c['old']]
        need(len(hit) == 1, 'Connection not found: ' + repr(c))
        if any(r['a'] == c['owner'] and r['r'] == c['new'] for r in rows): rows.remove(hit[0])
        else: hit[0].update(r=c['new'], c=cats[c['new']])
        write(path, links); done.add(path)
        for table, file in [(cited, None)] + [(None, cited_dir / (K.slugify(bookof(x)) + '.json')) for x in dict.fromkeys((c['old'], c['new']))]:
            t = cited if table is not None else read(file)
            if c['owner'] in t.get(c['old'], []) :
                t[c['old']].remove(c['owner'])
                if not t[c['old']]: del t[c['old']]
            if table is not None or file.stem == K.slugify(bookof(c['new'])):
                if c['owner'] not in t.setdefault(c['new'], []): t[c['new']].append(c['owner'])
            if file: write(file, t); done.add(file)
        path = site / 'mcp-data/text' / (slug + '.json'); doc = read(path)
        for para in [p for p in doc['paras'] if p['r'] == c['owner']]:
            have = {r for r, *_ in para['c']}
            para['c'] = [[c['new'], cats[c['new']]] if r[0] == c['old'] else r for r in para['c'] if not (r[0] == c['old'] and c['new'] in have)]
            if c['old'] in para.get('a', {}):
                place = para['a'].pop(c['old']); para['a'].setdefault(c['new'], place)
        write(path, doc)
    write(site / 'mcp-data/cited.json', cited)
    return {p.relative_to(site).as_posix() for p in done} | {'mcp-data/cited.json'}


def patch_cache(site):
    page = site / 'library/index.html'; text = page.read_text(); anchor = 'const editionDataUrl = url => '
    need(text.count(anchor) == 1 and REV not in text, 'Unexpected reader cache function')
    test = ' || '.join([f"url.startsWith('data/{s}/')" for s in BOOKS] + ["url.startsWith('data/cited/')", "url === 'data/files.json'"])
    page.write_text(text.replace(anchor, anchor + f"({test}) ? url + (url.includes('?') ? '&' : '?') + 'edition={REV}' : ", 1))
    sw = site / 'library/sw.js'; text = sw.read_text(); text, n = re.subn(r'const SHELL = `([^`]*)`;', lambda m: 'const SHELL = `' + m[1] + '-' + REV + '`;', text, count=1)
    need(n == 1, 'Unexpected service worker'); sw.write_text(text)
    return {'library/index.html', 'library/sw.js'}


def fix_documents(site):
    names = {}
    for d in PAYLOAD['documents']: names.setdefault(d['file'], []).append(d)
    for name, fixes in names.items():
        path = site / 'library/downloads' / name; temp = path.with_suffix('.tmp'); parts = {}
        with zipfile.ZipFile(path) as z:
            for d in fixes:
                x = parts.setdefault(d['member'], z.read(d['member']).decode())
                need(x.count(d['old']) == d['count'], 'Word download differs: ' + name + ': ' + d['old']); parts[d['member']] = x.replace(d['old'], d['new'])
            with zipfile.ZipFile(temp, 'w', zipfile.ZIP_DEFLATED) as out:
                for info in z.infolist(): out.writestr(copy.copy(info), parts[info.filename].encode() if info.filename in parts else z.read(info))
        temp.replace(path)
    return {'library/downloads/' + n for n in names}


def apply(site):
    site = Path(site).resolve()
    if (site / REPORT).exists(): verify(site); print('already applied'); return
    before = K.inventory(site); restored = K.restore_declared_dotfiles(site)
    changed, refs = change_sections(site); allowed = set(restored)
    for (slug, ident), items in changed.items():
        name = f'library/data/{slug}/{ident}.json'; write(site / name, items); allowed.add(name)
    for slug in BOOKS:
        path = site / 'mcp-data/text' / (slug + '.json'); doc = read(path); need('paras' in doc, 'Book text is in parts: ' + slug)
        rows = {ref: next(r for r in K.units(changed[s, i]) if r['n'] == n) for (s, i, n), ref in refs.items() if s == slug}
        for ref, row in rows.items():
            paras = [p for p in doc['paras'] if p['r'] == ref]; need(len(paras) == 1, 'Ambiguous MCP paragraph: ' + ref)
            paras[0]['p'] = [[plain(a), plain(b)] for a, b in row['p']]
            if row.get('footnotes'): paras[0]['f'] = mcp_notes(row)
        write(path, doc); allowed.add('mcp-data/text/' + slug + '.json')
    allowed |= move_connections(site)
    for slug in BOOKS: subprocess.run(['node', str(ROOT / 'scripts/build-mcp-search-index.mjs'), str(site / 'mcp-data'), slug], check=True)
    allowed |= patch_cache(site) | fix_documents(site)
    manifest = K.refresh_manifest(site); allowed.add('library/data/files.json')
    # offline copies: the changed data files, and the corrected Word downloads
    lib = site / 'library'; downloads = lib / 'downloads'
    updates = {p.relative_to(lib).as_posix(): p for p in (lib / 'data').rglob('*') if p.is_file() and before.get(p.relative_to(site).as_posix()) != K.digest(p)}
    for d in PAYLOAD['documents']: updates['downloads/' + d['file']] = downloads / d['file']
    index = read(downloads / 'index.json'); index['version'] = manifest['version']
    K.rewrite_zip(downloads / 'rav-tzadok-library.zip', updates, complete=False); allowed.add('library/downloads/rav-tzadok-library.zip')
    index['library']['bytes'] = (downloads / 'rav-tzadok-library.zip').stat().st_size
    for slug in BOOKS:
        file = downloads / 'books' / (slug + '.zip'); K.SLUG = slug
        K.rewrite_zip(file, {n: p for n, p in updates.items() if K.book_zip_member(n) or n.startswith('downloads/')}, complete=False); allowed.add('library/downloads/books/' + slug + '.zip')
        next(b for b in index['books'] if b['slug'] == slug)['bytes'] = file.stat().st_size
    write(downloads / 'index.json', index); allowed.add('library/downloads/index.json')
    after = K.inventory(site); diff = sorted(n for n in after if before.get(n) != after[n]); gone = sorted(set(before) - set(after))
    search = lambda n: any(n.startswith(f'mcp-data/search/{s}.') or n.startswith(f'mcp-data/text-chunks/{s}/') for s in BOOKS) or n.startswith('mcp-data/text-chunks/index') or n.startswith('mcp-data/search/index')
    need(all(n in allowed or search(n) for n in diff), 'Unrelated files changed: ' + repr([n for n in diff if n not in allowed and not search(n)][:20]))
    need(all(search(n) for n in gone), 'Published files were removed: ' + repr(gone[:10]))
    write(site / REPORT, {'revision': REV, 'notes': {s: len(n) for s, n in PAYLOAD['notes'].items()}, 'textCorrections': len(PAYLOAD['body']),
                          'changedFiles': diff, 'removedFiles': gone, 'hashes': {n: after[n] for n in diff}, 'preservedFiles': len(set(before) - set(diff) - set(gone)), 'dataVersion': manifest['version']})
    verify(site); print(json.dumps({'applied': REV, 'changed': len(diff), 'preserved': len(set(before) - set(diff) - set(gone)), 'files': diff}, indent=1))


def verify(site):
    site = Path(site).resolve(); report = read(site / REPORT); seen = 0
    for name, want in report['hashes'].items(): need(K.digest(site / name) == want, 'Published file differs: ' + name)
    for slug in BOOKS:
        paras = {p['r']: p for p in read(site / 'mcp-data/text' / (slug + '.json'))['paras']}
        for ident, ref in sections_of(site, slug):
            for row in K.units(read(site / 'library/data' / slug / (ident + '.json'))):
                para = paras[ref + ':' + str(row['n'])]
                need(para['p'] == [[plain(a), plain(b)] for a, b in row['p']] and para.get('f', []) == mcp_notes(row), 'MCP copy differs: ' + para['r'])
                for note in row.get('footnotes', []):
                    new = PAYLOAD['notes'][slug].get(str(note['provenance']['printedNumber']))
                    if new: need(note['paragraphs'] == new['paragraphs'] and note['sources'] == new['sources'], 'Note differs'); seen += 1
    need(seen == sum(len(n) for n in PAYLOAD['notes'].values()), 'Corrected notes missing')
    print('Verified', seen, 'corrected notes and', len(PAYLOAD['body']), 'text corrections.')


if __name__ == '__main__': {'apply': apply, 'verify': verify}[sys.argv[1]](sys.argv[2])
