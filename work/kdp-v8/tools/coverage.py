# usage: coverage.py <library prefix> <book.docx> : % of each library paragraph's 3-word runs found in the book (detect only)
import json,re,zipfile,sys
t=json.load(open('/tmp/claude-0/v8/par/text.json'))
norm=lambda s: re.sub(r'[^א-ת ]','',re.sub(r'[֑-ׇ]','',s.replace('ײ','יי').replace('װ','וו')))
x=zipfile.ZipFile(sys.argv[2]).read('word/document.xml').decode()
D2=norm(re.sub('<[^>]+>',' ',x)).replace(' ','').replace('י','').replace('ו','')
nv=lambda s: s.replace('י','').replace('ו','')
def key(k): return [int(a) if a.isdigit() else a for a in re.split(r'(\d+)',k)]
for k in sorted([k for k in t if k.startswith(sys.argv[1])],key=key):
    v=str(t[k]); h=max(v.split('||'),key=lambda p: len(re.findall('[א-ת]',p))); w=norm(h).split()
    if len(w)<4: continue
    tri=[nv(''.join(w[i:i+3])) for i in range(len(w)-2)]
    p=sum(1 for g in tri if g in D2)/len(tri)
    if p<float(sys.argv[3] if len(sys.argv)>3 else .8): print('%3d%%'%(p*100),k,'|',' '.join(w[:10]))
