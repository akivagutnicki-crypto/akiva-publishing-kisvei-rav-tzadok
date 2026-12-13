import fitz,sys,collections
d=fitz.open(sys.argv[1]); occ=collections.defaultdict(list)
for i,p in enumerate(d):
    for b in p.get_text('dict')['blocks']:
        for l in b.get('lines',[]):
            for s in l['spans']:
                t=s['text'].strip()
                if t.isdigit() and 4.6<s['size']<5.8: occ[int(t)].append(i+1)
N=max(occ); bad=[]
for n in range(1,N+1):
    pg=occ.get(n,[])
    if not pg: bad.append((n,'absent')); continue
    first=min(pg)
    if pg.count(first)<2: bad.append((n,'alone on p%d'%first,sorted(pg)))
print(sys.argv[1].split('/')[-1],'notes',N,'problems',len(bad)); print(bad[:40])
