# usage: anchor.py src.docx picks.py [picks.py...] -> writes ADD list (python) for the sections found in that docx
import sys,zipfile,re,json,collections,importlib.util
from lxml import etree
W='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
T=json.load(open('/tmp/claude-0/v8/par/text.json'))
src=sys.argv[1]; out=sys.argv[2]; P={}
for f in sys.argv[3:]:
    g={}; exec(open(f).read(),g); P.update(g['P'])
nik=lambda s: ''.join(ch for ch in s if not ('֑'<=ch<='ׇ' and ch not in '־׀׃׆'))
N=lambda s: re.sub(r'[^א-ת ]','',re.sub('[ךםןףץ]',lambda m:'כמנפצ'['ךםןףץ'.index(m.group())],nik(s))).replace('ו','').replace('י','')
d=etree.fromstring(zipfile.ZipFile(src).read('word/document.xml'))
paras=[]
for p in d.iter(W+'p'):
    runs=[]
    for r in p.iter(W+'r'):
        t=''.join(x.text or '' for x in r.iter(W+'t')); fn=r.find(W+'footnoteReference') is not None
        runs.append((t,fn))
    paras.append(runs)
alltext=[nik(t) for rs in paras for t,_ in rs]
def count(s): return sum(x.count(s) for x in alltext)
PW=[set(N(''.join(t for t,_ in rs)).split()) for rs in paras]
ADD=[]; miss=[]
def heb(t): 
    parts=t.split('||'); h=[x for x in parts if len(re.findall('[א-ת]',x))>len(x)*0.3]
    return h[0] if h else t
PRE=tuple(__import__('os').environ.get('PRE','').split('|'))
for sec,notes in P.items():
    if PRE!=('',) and not sec.startswith(PRE): continue
    first=sorted([r for r in T if re.sub(r':\d+$','',r)==sec], key=lambda r:int(r.split(':')[-1]))
    if not first: miss.append(sec); continue
    ws=[w for w in N(heb(T[first[0]])).split() if len(w)>=3][:40]
    if len(ws)<4: miss.append(sec); continue
    PN=[N(''.join(t for t,_ in rs)) for rs in paras]
    seq=' '.join(N(heb(T[first[0]])).split()[:5]); hit=[i for i,pn in enumerate(PN) if seq and seq in ' '.join(pn.split())]
    if hit: s,i=1.0,hit[0]
    else:
        sc=[(sum(1 for w in ws if w in pw)/len(ws),i) for i,pw in enumerate(PW)]
        s,i=max(sc)
    if s<float(__import__('os').environ.get('TH','0.5')): miss.append((sec,round(s,2))); continue
    rs=paras[i]; anc=None
    for k,(t,fn) in enumerate(rs):
        st=nik(t).strip()
        if len(re.findall(r'[א-ת]+',st))>=3 and not re.search('[A-Za-z]',st):
            cand=st
            while count(cand)>1 and len(cand)<200 and k+1<len(rs): break
            if count(cand)==1: anc=cand; break
    if not anc: miss.append((sec,'noanchor')); continue
    for n in notes: ADD.append((anc,n))
open(out,'w').write('ADD = '+repr(ADD)+'\n')
print(src.split('/')[-1],'added',len(ADD),'missing',miss)
