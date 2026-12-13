# Typography only: inside the quoted span of a "Parallel" paragraph, turn nested double quotes into single quotes.
import sys,zipfile,shutil
from lxml import etree
W='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
path=sys.argv[1]
z=zipfile.ZipFile(path); files=[(i.filename,z.read(i.filename)) for i in z.infolist()]
x=etree.fromstring(z.read('word/footnotes.xml')); n=0; bad=[]
for fn in x.findall(W+'footnote'):
  for p in fn.findall(W+'p'):
    ts=list(p.iter(W+'t'))
    if not ts or not ''.join(t.text or '' for t in ts).startswith('Parallel'): continue
    for t in ts:
      s=t.text or ''
      if s.startswith(' — “'):
        out=list(s); d=1; i=4; end=None
        while i<len(s):
          c=s[i]
          if c=='“': d+=1; out[i]='‘'
          elif c=='”':
            d-=1
            if d==0: end=i; break
            out[i]='’'
          i+=1
        if end is None: bad.append(fn.get(W+'id')); continue
        new=''.join(out)
        if new!=s: t.text=new; n+=1
        break
zo=zipfile.ZipFile(path+'.tmp','w',zipfile.ZIP_DEFLATED)
for nm,dd in files:
  if nm=='word/footnotes.xml': dd=etree.tostring(x,xml_declaration=True,encoding='UTF-8',standalone=True)
  zo.writestr(nm,dd)
zo.close(); shutil.move(path+'.tmp',path); print(path.split('/')[-1],'fixed',n,'unbalanced',bad)
