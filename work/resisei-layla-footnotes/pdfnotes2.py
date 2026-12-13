import fitz,sys,re
d=fitz.open(sys.argv[1]); mp={}; npg={}
for i,p in enumerate(d):
    for b in p.get_text('dict')['blocks']:
        for l in b.get('lines',[]):
            for s in l['spans']:
                t=s['text'].strip()
                if not t.isdigit(): continue
                if 5.2<s['size']<5.8:
                    # merged adjacent markers like 6061: split by expected sequence later
                    mp.setdefault(t,i+1)
                elif 4.6<s['size']<5.2: npg.setdefault(int(t),i+1)
# expand merged markers
M={}
for t,pg in mp.items():
    n=int(t)
    if n<=1000: M[n]=pg
    else:
        for k in (2,3):
            a,b=int(t[:k]),int(t[k:])
            if b==a+1: M[a]=pg;M[b]=pg;break
N=max(npg); miss=[n for n in range(1,N+1) if n not in M]
print(sys.argv[1],'notes',N,'markers found',len(M),'missing markers',miss)
late=[(n,M[n],npg[n]) for n in sorted(M) if n in npg and npg[n]!=M[n]]
print('note starts on a different page from its marker:',late)
