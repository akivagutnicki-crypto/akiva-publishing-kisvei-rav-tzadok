# -*- coding: utf-8 -*-
import sys,re,copy,zipfile
sys.path.insert(0,'/home/claude/rl')
from fixlib import Doc,q,XS
from lxml import etree
src,dst,skip=sys.argv[1],sys.argv[2],set(int(x) for x in sys.argv[3].split(',') if x) if len(sys.argv)>3 else set()
D=Doc(src)
def textruns(p): return [r for r in p.iter(q('r')) if r.find(q('t')) is not None and r.find(q('footnoteReference')) is None]
def rt(r): return ''.join(t.text or '' for t in r.findall(q('t')))
def insert_at(p,off,fid):
    acc=0
    for r in textruns(p):
        t=rt(r)
        if acc<off<=acc+len(t):
            k=off-acc; ts=r.findall(q('t'))
            for x in ts[1:]: r.remove(x)
            ts[0].text=t[:k]; ts[0].set(XS,'preserve'); nr=D.ref_run(fid); r.addnext(nr)
            if t[k:]: r2=copy.deepcopy(r); r2.find(q('t')).text=t[k:]; nr.addnext(r2)
            return True
        acc+=len(t)
    return False
siman=0; moved=0; log=[]
for p in D.P:
    t=''.join(p.itertext()); m=re.match(r'RESISEI LAYLASIMAN (\d+)',t)
    if m: siman=int(m.group(1))
    if not siman or siman in skip: continue
    while True:
        # rebuild marker string
        s='';refs=[]
        for el in p.iter(q('t'),q('footnoteReference')):
            if el.tag==q('t'): s+=el.text or ''
            else: refs.append((len(s),el.get(q('id'))))
        done=True
        for pos,fid in refs:
            # inside a parenthesis?
            o=s.rfind('(',0,pos); c=s.rfind(')',0,pos)
            if o<0 or c>o or pos-o>40: continue
            close=s.find(')',pos)
            if close<0 or close-pos>12: continue
            target=close+1
            rest=s[target:target+8]
            mq=re.match(r'\s*:?\s*"',rest)
            if mq:
                qs=target+mq.end(); qe=s.find('"',qs)
                if 0<qe-qs<260 and not any(qs<=pp<=qe for pp,_ in refs if pp!=pos): target=qe+1
            D.detach(fid); insert_at(p,target,fid); moved+=1; log.append((siman,fid)); done=False; break
        if done: break
print('moved',moved)
# old-style short notes -> bold ref — quote
fix=0
for f in D.fns.findall(q('footnote')):
    if int(f.get(q('id')))<=0: continue
    body=''.join(f.itertext()).strip()
    m=re.match(r'^([^—“"]{3,60}?) (“.*”)(.*)$',body,re.S)
    if not m: continue
    ref,quote,tail=m.group(1).strip(),m.group(2),m.group(3).strip()
    tail=re.split(r'(?<=[.;])\s+(?=Rav Tzadok|This |The |Tzidkas|Takanas|After |He |It )',tail)[0] if not re.match(r'^(Rav Tzadok|This |The )',tail) else tail
    keep=quote if re.match(r'^(Rav Tzadok|This |The |Tzidkas|Takanas|After |He |It |In his|Pri Tzaddik)',tail) or not tail else quote+(' ' if not tail[0] in ';,.' else '')+tail
    D.fill(f,[(ref.rstrip(' —')+' — ',True),(keep,False)]); fix+=1
print('restyled',fix)
D.save(dst)
