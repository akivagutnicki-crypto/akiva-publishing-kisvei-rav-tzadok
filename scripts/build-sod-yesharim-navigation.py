#!/usr/bin/env python3
"""Build editorial maamar navigation from the existing Sod Yesharim headings."""
import gzip, importlib.util, json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
ED = ROOT / 'sources/akiva/emes-yesharim-editions'
OUT = ROOT / 'incoming/sod-yesharim-navigation'

def hebrew_number(n):
    """Maamar number in Hebrew letters (1 → א, 15 → טו), as the Reader shows it."""
    out = ''
    for v, l in ((400, 'ת'), (300, 'ש'), (200, 'ר'), (100, 'ק')):
        while n >= v: out += l; n -= v
    if n in (15, 16): return out + ('טו' if n == 15 else 'טז')
    return out + (' יכלמנסעפצ'[n // 10].strip() if n >= 10 else '') + (' אבגדהוזחט'[n % 10].strip() if n % 10 else '')

def build():
    heads = json.loads((ED / 'sod-yesharim-headings.json').read_text())
    sections = []
    for part in (1, 2):
        sections += json.load(gzip.open(ED / f'Sod_Yesharim.part{part}.json.gz'))
    result = []
    for section in sections:
        key = section['key']; rows = heads[key]
        paras = [it for it in section['items'] if 'p' in it]
        assert {str(p['n']) for p in paras} == set(rows), 'Heading coverage differs: ' + key
        groups = []
        for para in paras:
            n = para['n']; heading = rows[str(n)]
            if not groups or heading['maamar'] != groups[-1]['number']:
                assert heading['headline'], 'Maamar has no headline'
                assert heading['maamar'] == len(groups) + 1, 'Maamar numbering is not contiguous'
                groups.append({'number': heading['maamar'], 'title': heading['headline'], 'start': n, 'end': n, 'paragraphs': []})
            groups[-1]['end'] = n
            groups[-1]['paragraphs'].append({'n': n, 'os': len(groups[-1]['paragraphs']) + 1,
                                             'title': heading.get('sub') or heading['headline']})
        result.append({'key': key, 'ref': 'Sod Yesharim, ' + key, 'en': section['en'], 'he': section['he'], 'paragraphs': len(paras), 'maamarim': groups})
    return {'version': 'sod-yesharim-maamarim-2026120602', 'book': 'Sod Yesharim', 'editorial': True,
            'sections': result, 'counts': {'sections': len(result), 'maamarim': sum(len(s['maamarim']) for s in result), 'paragraphs': sum(s['paragraphs'] for s in result)}}

def index_entries(nav):
    spec = importlib.util.spec_from_file_location('headings', ROOT / 'scripts/sod-yesharim/build_headings.py')
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    topic_match = module.topic_matcher(); entries = []
    for si, section in enumerate(nav['sections']):
        def add(text, label, paragraph, maamar, kind):
            topics = topic_match(text) or [None]
            for ti, topic in enumerate(topics):
                entry = {'id': f'ax-sy-nav-{si}-{maamar["number"]}-{paragraph}-{kind}-{ti}', 'v': 'axj', 'c': 'ir', 'p': 0, 'ax': 1, 'x': 't', 'hd': 1,
                         'r': [['Sod Yesharim', section['ref'] + ':' + str(paragraph)]], 't': 'Sod Yesharim, ' + label + ': ' + text,
                         'e': 'Editorial ' + ('maamar heading' if kind == 'maamar' else 'paragraph subheading'),
                         'sy': {'section': section['ref'], 'maamar': maamar['number'], 'start': maamar['start'], 'end': maamar['end'], 'kind': kind}}
                if topic is None: entry['Th'] = 'כותרות הספר — headings of the sefer'
                else: entry['T'] = topic
                entries.append(entry)
        for maamar in section['maamarim']:
            prefix = section['en'] + ' — Maamar ' + hebrew_number(maamar['number'])
            add(maamar['title'], prefix, maamar['start'], maamar, 'maamar')
            for paragraph in maamar['paragraphs']:
                add(paragraph['title'], prefix + ', Ois ' + str(paragraph['os']), paragraph['n'], maamar, 'sub')
    return entries

if __name__ == '__main__':
    nav = build(); entries = index_entries(nav); OUT.mkdir(exist_ok=True, parents=True)
    (OUT / 'navigation.json').write_text(json.dumps(nav, ensure_ascii=False, separators=(',', ':')))
    (ROOT / 'sources/mafteach/sod-yesharim-navigation.json').write_text(json.dumps(entries, ensure_ascii=False, separators=(',', ':')))
    print(json.dumps(nav['counts']), 'Mafteach entries:', len(entries))
