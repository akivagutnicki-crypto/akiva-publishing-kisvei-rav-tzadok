#!/usr/bin/env python3
"""Add newly published shiurim to sources/mafteach/shiurim.json without rebuilding the rest.

usage: add_shiurim.py <spec.json>
spec: {"shiurim": [{"manifest": <incoming manifest>, "id": <track id>, "notes": [[ref, label, para|null], ...],
                    "stories": [{"para", "title", "he", "summary", "people"}]}]}
Passages come from the release manifest's refs; section headings (bold short paragraphs of the Word transcript, the
"Sources Cited" and "Accuracy Report" sections left out) are filed under glossary topics by matching their Hebrew and
English words to the glossary's names; each note's text is its label and the quoted words of that source box."""
import json, re, sys, unicodedata
from pathlib import Path
from docx import Document
R = Path(__file__).resolve().parents[2]
SH = R / 'sources/mafteach/shiurim.json'
GL = json.load(open(R / 'sources/mafteach/glossary.json'))['terms']
NIK = re.compile(r'[֑-ׇ‎‏‪-‮׳״"\'׳״]')
STOP = {'life', 'living', 'beginning', 'fruit', 'the righteous', 'danger', 'light', 'great', 'world', 'people', 'israel',
        'torah', 'man', 'person', 'word', 'words', 'king', 'day', 'days', 'heaven', 'name', 'two', 'three', 'eight'}
HSTOP = {'חי', 'חיים', 'צדיק', 'פרי', 'אין', 'תורה', 'ישראל', 'אור', 'עולם', 'אדם', 'שם', 'יום'}


def heb(s): return ' ' + re.sub(r'[^א-ת]+', ' ', NIK.sub('', s)) + ' '
def lat(s):
    s = unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode().lower()
    return ' ' + re.sub(r'[^a-z]+', ' ', s) + ' '


V, HV = {}, {}
for t in GL:
    for k in [t.get('en', '')] + t.get('en_alt', []) + t.get('ashk', []) + t.get('sef', []):
        k = lat(k).strip()
        if len(k) >= 5 and k not in STOP: V.setdefault(k, set()).add(t['id'])
    k = heb(t.get('he', '')).strip()
    if len(k.replace(' ', '')) >= 3 and k not in HSTOP: HV.setdefault(k, set()).add(t['id'])


def terms(head):
    L, H, hits = lat(head), heb(head), {}
    for k, ids in V.items():
        if ' ' + k + ' ' in L:
            for i in ids: hits[i] = hits.get(i, 0) + len(k)
    for k, ids in HV.items():
        if ' ' + k + ' ' in H:
            for i in ids: hits[i] = hits.get(i, 0) + 2 * len(k)
    if not hits: return []
    top = max(hits.values())
    return [i for i, s in sorted(hits.items(), key=lambda x: -x[1])[:3] if s >= 0.6 * top]


def main():
    spec = json.load(open(sys.argv[1]))
    data = json.load(open(SH)); have = {s['id'] for s in data['shiurim']}
    for s in spec['shiurim']:
        e = next(x for x in json.load(open(R / s['manifest']))['entries'] if x['track']['id'] == s['id'])
        t = e['track']
        if t['id'] in have: print('already indexed:', t['id']); continue
        doc = Document(str(R / 'dist/library' / t['docx'])); P = doc.paragraphs
        heads, stop = [], False
        for i, p in enumerate(P[1:], 1):
            x = re.sub(r'\s+', ' ', p.text).strip()
            if not x: continue
            bold = p.runs and all(r.bold for r in p.runs if r.text.strip())
            if bold and len(x) < 130:
                if x.startswith(('Sources Cited', 'Accuracy Report')): stop = True
                if stop or x.startswith('Source —') or re.match(r'(Opening|Closing)\b', x) or ' · ' in x or re.match(r'^[א-ת֑-ׇ ״׳()+=0-9]+$', x): continue
                heads.append(x)
        head_at = {}
        cur = ''
        for i, p in enumerate(P):
            x = re.sub(r'\s+', ' ', p.text).strip()
            if x in heads: cur = x
            head_at[i] = cur
        notes, seen = [], set()
        for ref, label, para in s['notes']:
            if ref in seen: continue
            seen.add(ref)
            q = re.sub(r'\s+', ' ', P[para].text).strip() if para is not None else ''
            q = re.sub(r'^[^:]{0,60}:\s*', '', q)[:180] if q else ''
            notes.append(dict(ref=ref, text=label + (' — “' + q + '”' if q else ''), head=head_at.get(para, '') if para is not None else ''))
        stories = [dict(shiur=t['id'], **st) for st in s.get('stories', [])]
        data['shiurim'].append(dict(part='sh', id=t['id'], title=t['title'], speaker=t['speaker'], series=t['series'],
                                    pdf=t['pdf'], docx=t['docx'], audio=t['id'] + '.mp3', passages=e['refs'],
                                    topics=[dict(head=h, terms=terms(h)) for h in heads], notes=notes, stories=stories))
        print(t['id'][:70], '| headings', len(heads), 'filed', sum(1 for h in heads if terms(h)), '| notes', len(notes), '| stories', len(stories))
    data['version'] = spec.get('version', data['version'])
    json.dump(data, open(SH, 'w'), ensure_ascii=False, separators=(',', ':'))
    print('shiurim now', len(data['shiurim']))


if __name__ == '__main__':
    main()
