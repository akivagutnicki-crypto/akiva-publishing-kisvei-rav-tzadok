import zipfile,sys,re
from lxml import etree
sys.path.insert(0,'/tmp/claude-0/v8'); from fn import notes
W='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
src=sys.argv[1]; N=notes(src); lo=int(sys.argv[2]) if len(sys.argv)>2 else 0; hi=int(sys.argv[3]) if len(sys.argv)>3 else 99999
z=zipfile.ZipFile(src); d=etree.fromstring(z.read('word/document.xml'))
ctx={}; order=[]
for p in d.iter(W+'p'):
    rs=list(p.iter(W+'r')); T=[''.join(t.text or '' for t in r.iter(W+'t')) for r in rs]
    for i,r in enumerate(rs):
        f=r.find(W+'footnoteReference')
        if f is None: continue
        pre=re.sub(r'[֑-ׇ‎‏‪-‮]','',''.join(T[max(0,i-3):i]))[-170:]
        post=re.sub(r'[֑-ׇ‎‏‪-‮]','',''.join(T[i+1:i+3]))[:120]
        k=int(f.get(W+'id')); ctx[k]=(pre,post); order.append(k)
def trim(n):
    n=re.sub(r'“([^”]{110})[^”]{30,}”',lambda m:'“'+m.group(1)+'…”',n)
    return n
for k in order[lo:hi]:
    n=N.get(k,'')
    pre,post=ctx[k]
    print('##',k,'|',pre.strip(),'^^',post.strip()[:90])
    print('  ',trim(n)[:1400])
