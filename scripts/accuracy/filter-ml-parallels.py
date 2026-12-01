#!/usr/bin/env python3
"""Keep a machine-suggested parallel only with real shared evidence: three or more shared rare words, a shared exact source
(a verse, a daf, a midrash siman), shared words together with a shared source work, or a very strong score.
Usage: python3 scripts/accuracy/filter-ml-parallels.py dist/library"""
import json,glob,collections,re,sys
DIST=sys.argv[1] if len(sys.argv)>1 else 'dist/library'
R=collections.Counter()
for f in sorted(glob.glob(DIST+'/ml-parallels/*.json')):
    if f.endswith('index.json'): continue
    d=json.load(open(f)); ch=False
    for A,L in d.get('passages',{}).items():
        k=[]
        for x in L:
            ref,score,tier,srcs,words=x[:5]
            exact=[s for s in srcs if re.search(r'\d+:\d+$|\d+[ab]$',s)]
            ok=len(words)>=3 or bool(exact) or (len(words)>=1 and bool(srcs)) or score>=0.75
            R[('kept ' if ok else 'dropped ')+tier]+=1
            if ok: k.append(x)
        if len(k)!=len(L): d['passages'][A]=k; ch=True
    if ch: json.dump(d,open(f,'w'),ensure_ascii=False,separators=(',',':'))
print(dict(R))
