import json,re,collections,sys
sys.argv=['x']; exec(open('topics.py').read().split("if __name__")[0])
R='/home/claude/akiva-publishing-kisvei-rav-tzadok/'
I={t['id']:t for t in json.load(open('/home/claude/mft2/all.json'))}
M=json.load(open(R+'dist/library/audio/sefer-shiurim.json'))
EX={o['id']:o for o in json.load(open('/home/claude/mft2/extract_all.json'))}
ST=json.load(open('stories.json'))
assert all(s['shiur'] in I for s in ST),[s['shiur'] for s in ST if s['shiur'] not in I]
NEWIDS={t['id'] for t in json.load(open(R+'dist/library/audio/shiurim-transcripts.json'))}
taught=collections.defaultdict(list)
for ref,ids in M.items():
    for i in ids:
        if ref not in taught[i]: taught[i].append(ref)
for i,L in json.load(open('/home/claude/mft2/passages.json'))['P'].items():
    for ref in L:
        if ref not in taught[i]: taught[i].append(ref)
def match2(h):
    L_=lat(h); H=heb(h); hits=collections.Counter()
    for k,ids in V.items():
        if ' '+k+' ' in L_:
            for i in ids: hits[i]+=len(k)
    for k,ids in HV.items():
        if ' '+k+' ' in H:
            for i in ids: hits[i]+=len(k)*2
    if not hits: return []
    top=hits.most_common(1)[0][1]
    return [i for i,s in hits.most_common(3) if s>=0.6*top]
OUT=[]
for i,t in I.items():
    ex=EX[i]
    heads=[h for h in ex['heads'] if not re.match(r'(Introduction|Opening|Closing)\b',h) and h.strip()!=t['title']]
    notes=[]; seen=set()
    for n in ex['notes']:
        for r in n['refs']:
            if r in seen: continue
            seen.add(r)
            q=re.sub(r'^Source( of the quoted words)?:\s*','',n['text']); q=re.sub(r'\s*\((Oz Vehadar|AI)[^)]*\)\.?','',q)
            notes.append(dict(ref=r,text=q[:240],head=n['head']))
    OUT.append(dict(part='sh' if i in NEWIDS else ('shc' if 'Haber' in t['speaker'] else 'shb'),id=i,title=t['title'],speaker=t['speaker'],series=t['series'],pdf=t['pdf'],docx=t['docx'],audio=t.get('audio'),
        passages=taught.get(i,[]),
        topics=[dict(head=h,terms=match2(h)) for h in heads],
        notes=notes,
        stories=[s for s in ST if s['shiur']==i]))
json.dump(dict(version='2026-12-01',note='Akiva Publishing shiur transcripts: the passages each shiur teaches (matched word by word to the reader text), its section headings filed under Mafteach topics, the verified sources of its footnotes, and (Rabbi Lieff) its stories. Rabbi Zakutinsky\'s shiurim are not linked to passages. Not lines of the printed index.',shiurim=OUT),open(R+'sources/mafteach/shiurim.json','w'),ensure_ascii=False,separators=(',',':'))
print(len(OUT),sum(len(o['passages']) for o in OUT),sum(len(o['topics']) for o in OUT),sum(sum(1 for x in o['topics'] if x['terms']) for o in OUT),sum(len(o['notes']) for o in OUT),sum(len(o['stories']) for o in OUT))
