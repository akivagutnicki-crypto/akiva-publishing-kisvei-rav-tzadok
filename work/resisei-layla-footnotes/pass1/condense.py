# -*- coding: utf-8 -*-
import sys,re
sys.path.insert(0,'/home/claude/rl')
from fixlib import Doc,q
src,dst,lo,hi=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4])
D=Doc(src)
STOP=set('which there their these those would could should about after before being every other through where while shall unto great things thing world person because himself themselves blessed holy said says written stated even also only like them they this that with from have what when into upon your more than will were been said rabbi'.split())
RT=('Rav Tzadok','Mei HaShiloach','Beis Yaakov','Sod Yesharim','Tiferes Yosef',"Ne'os Deshe",'Pri Tzaddik','Toras Emes','Imrei Emes','Sha\'ar HaEmunah')
MEF=('Maharsha','Maharal','Tosafos','Radak','Malbim','Metzudas','Ramban','Pnei Moshe','Rashbam','Ibn Ezra')
def words(s): return {w for w in re.findall(r'[a-z]{5,}',s.lower()) if w not in STOP}
CTX=set()
def trim(t,n):
    t=t.strip(); w=t.split()
    if len(w)<=n: return t
    sents=[x for x in re.split(r'(?<=[.;!?”])\s+',t) if x]
    if len(sents)==1:
        out=' '.join(w[:n]).rstrip(',;:')+' …'
    else:
        sc=[(len(words(x)&CTX)+(0.5 if i==0 else 0),i) for i,x in enumerate(sents)]
        pick=set(); tot=0
        for v,i in sorted(sc,key=lambda z:(-z[0],z[1])):
            k=len(sents[i].split())
            if tot+k>n: continue
            pick.add(i); tot+=k
        if not pick: return ' '.join(w[:n]).rstrip(',;:')+' …'
        out=''; prev=-1
        for i in sorted(pick):
            out+=(' … ' if prev>=0 and i!=prev+1 else (' ' if prev>=0 else ''))+sents[i]; prev=i
        if max(pick)<len(sents)-1: out+=' …'
    if out.count('“')>out.count('”'): out=out.rstrip(' …')+' …”'
    if out.count('”')>out.count('“'): out='“'+out
    out=out.strip()
    if out and out[0].islower(): out='… '+out
    return out
def segs(f):
    S=[]
    for r in f.iter(q('r')):
        tx=''.join(x.text or '' for x in r.findall(q('t')))
        if not tx: continue
        b=r.find(q('rPr')+'/'+q('b')) is not None
        if b: S.append([tx.strip(),''])
        elif S: S[-1][1]+=tx
        else: S.append(['',tx])
    return [(l,t.strip()) for l,t in S if l or t.strip()]
siman=0; changed=0; log=[]
for p in D.P:
    tt=''.join(p.itertext()); m=re.match(r'RESISEI LAYLASIMAN (\d+)',tt)
    if m: siman=int(m.group(1))
    if not (lo<=siman<=hi): continue
    s=''; pos={}
    for el in p.iter(q('t'),q('footnoteReference')):
        if el.tag==q('t'): s+=el.text or ''
        else: pos[el.get(q('id'))]=len(s)
    eng=re.sub(r'[֐-׿]+','',s)
    for fid,ps in pos.items():
        f=D.note(fid); S=segs(f); body=' '.join(l+' '+t for l,t in S)
        if len(body.split())<=170 or 'See note' in body: continue
        ctx=words(re.sub(r'[֐-׿]+','',s[max(0,ps-700):ps+500]))
        sc=lambda t: len(words(t)&ctx)
        lab0,t0=S[0]; main=trim(t0,90); out=[(lab0 if lab0 else '',True)]
        rest=S[1:]
        rashi=[x for x in rest if x[0].startswith('Rashi')]
        if rashi:
            r=trim(rashi[0][1],45)
            if len(r.split())<=50: main=main.rstrip()+' (Rashi: '+r.rstrip('.')+').'
        out.append((main+' ',False)); budget=170-len(main.split())
        rts=sorted([x for x in rest if x[0].startswith(RT)],key=lambda x:-sc(x[1]))
        mef=sorted([x for x in rest if x[0].startswith(MEF)],key=lambda x:-sc(x[1]))
        kept=0
        for x in rts[:2]:
            if budget<40 or (kept==1 and sc(x[1])<5): break
            t=trim(x[1],min(65,budget-10)); out+=[(x[0].rstrip()+' ',True),(t+' ',False)]; budget-=len(t.split()); kept+=1
        if mef and (not kept or sc(mef[0][1])>=5) and budget>=35:
            t=trim(mef[0][1],min(50,budget)); out+= [(mef[0][0].rstrip()+' ',True),(t+' ',False)]; budget-=len(t.split())
        out[-1]=(out[-1][0].rstrip(),out[-1][1])
        D.fill(f,[o for o in out if o[0]]); changed+=1
        log.append((siman,len(body.split()),len(' '.join(o[0] for o in out).split())))
D.save(dst); print('condensed',changed); print(log[:40])
