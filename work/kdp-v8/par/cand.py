# detection only: embedding + index-heading candidates for parallels to each section of the target books
import json,base64,glob,gzip,re,collections,numpy as np
ED='/home/claude/ed/'
V={}
for f in sorted(glob.glob(ED+'paragraphs-bge-*.jsonl'))+sorted(glob.glob(ED+'paragraphs-upd-*.jsonl')):
    for l in open(f):
        x=json.loads(l); V[x['ref']]=np.frombuffer(base64.b64decode(x['v']),dtype=np.int8).astype(np.float32)
T={}
for f in [ED+'paragraphs.jsonl.gz',ED+'paragraphs-update.jsonl.gz']:
    for l in gzip.open(f,'rt'):
        x=json.loads(l); T[x['ref']]=(x.get('book'),x.get('t') or x.get('he') or '')
refs=[r for r in V if r in T]
EXCL=('Sidrei Taharot','Tiferet Tzvi','Tumat Ohel','Biography','VaYita Eshel','Omed BaPeretz','BeShuvah VaNachat','Gibor BaShtikah','Tekhelet Min HaYam','Yahrzeit Supplement')
def book(r): return T[r][0] or r.split(',')[0]
def sec(r): return re.sub(r':\d+$','',r)
M=np.stack([V[r] for r in refs]); M/=np.linalg.norm(M,axis=1,keepdims=True)
idx={r:i for i,r in enumerate(refs)}
# index headings: section -> set(heading)
H=collections.defaultdict(set); HT={}
for f in [ED+'maflines.jsonl.gz',ED+'maflines-extra.jsonl.gz',ED+'maflines-extra2.jsonl.gz']:
    for l in gzip.open(f,'rt'):
        x=json.loads(l); HT[x['ref']]=x['t']
        for r in x.get('refs',[]): H[r].add(x['ref'])
TARGETS={'kh':'Kometz HaMinchah','oz':'Ohr Zarua LaTzadik','pa':'Poked Akarim','mc':'Machshavot Charutz','ih':'Iggeret HaKodesh','dc':'Divrei Chalomot','lt':'Likkutei Torah on Shabbat','pid':'Peri Tzadik, Pidyon Haben','am':'Peri Tzadik, Kuntres Amalah shel Torah'}
out={}
for key,pre in TARGETS.items():
    S=collections.defaultdict(list)
    for r in refs:
        if r.startswith(pre): S[sec(r)].append(r)
    res={}
    for s,rs in S.items():
        best=collections.defaultdict(lambda:(-1,None,None))
        for r in rs:
            sims=M@M[idx[r]]
            for j in np.argsort(-sims)[:60]:
                c=refs[j]; b=book(c)
                if c.startswith(pre) or any(e in c for e in EXCL): continue
                cs=sec(c)
                if sims[j]>best[cs][0]: best[cs]=(float(sims[j]),r,c)
        # heading bonus
        hs=set().union(*[H.get(x,set()) for x in [s]+[re.sub(r'(\d+):(\d+)$',r'\1',s)]])
        rows=[]
        for cs,(sc,r,c) in best.items():
            shared=hs & (H.get(cs,set())|H.get(re.sub(r':\d+$','',cs),set()))
            rows.append(dict(sec=cs,score=round(sc+0.04*min(len(shared),3),3),sim=round(sc,3),src=r,cand=c,heads=[HT[h] for h in list(shared)[:3]]))
        rows.sort(key=lambda x:-x['score']); res[s]=dict(paras=rs,cands=rows[:8])
    out[key]=res; print(key,len(res))
json.dump(out,open('/tmp/claude-0/v8/par/cands.json','w'),ensure_ascii=False)
json.dump({r:T[r][1] for r in refs},open('/tmp/claude-0/v8/par/text.json','w'),ensure_ascii=False)
