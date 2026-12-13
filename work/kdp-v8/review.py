import zipfile,sys,re
from lxml import etree
sys.path.insert(0,'/tmp/claude-0/v8'); from fn import notes
W='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
src=sys.argv[1]; N=notes(src)
z=zipfile.ZipFile(src); d=etree.fromstring(z.read('word/document.xml'))
ctx={}
for p in d.iter(W+'p'):
    rs=list(p.iter(W+'r')); T=[''.join(t.text or '' for t in r.iter(W+'t')) for r in rs]
    for i,r in enumerate(rs):
        f=r.find(W+'footnoteReference')
        if f is None: continue
        pre=re.sub(r'[֑-ׇ‎‏‪-‮]','',''.join(T[max(0,i-3):i]))[-260:]
        ctx[int(f.get(W+'id'))]=pre
mode=sys.argv[2] if len(sys.argv)>2 else 'par'
for k in sorted(N):
    n=N[k]
    if mode=='par' and not re.match(r'\s*(Parallels|Compare:)',n): continue
    print('##',k,'| CTX:',ctx.get(k,'?').strip())
    # split entries
    for e in re.split(r'(?<=”)[.;]\s*|(?<=…”)\.\s*',n):
        if e.strip(): print('   -',e.strip()[:330])
