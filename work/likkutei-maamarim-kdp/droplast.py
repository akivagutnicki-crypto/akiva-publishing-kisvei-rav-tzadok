# Applies a fnpara_drop spec, removing the last matching paragraph when the text occurs more than once (hand-written spec).
import sys,zipfile,runpy,shutil
from lxml import etree
W='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
path,spec=sys.argv[1],sys.argv[2]
z=zipfile.ZipFile(path); files=[(i.filename,z.read(i.filename)) for i in z.infolist()]
fns=etree.fromstring(z.read('word/footnotes.xml'))
N={f.get(W+'id'):f for f in fns.findall(W+'footnote')}
n=0
for e in runpy.run_path(spec)['EDITS']:
    f=N[str(e[1])]
    ps=[p for p in f.findall(W+'p') if ''.join(t.text or '' for t in p.iter(W+'t')).strip().startswith(e[2])]
    assert ps,(e[1],e[2]); p=ps[-1]
    assert p.find('.//'+W+'footnoteRef') is None
    f.remove(p); n+=1
zo=zipfile.ZipFile(path+'.tmp','w',zipfile.ZIP_DEFLATED)
for nm,d in files:
    if nm=='word/footnotes.xml': d=etree.tostring(fns,xml_declaration=True,encoding='UTF-8',standalone=True)
    zo.writestr(nm,d)
zo.close(); shutil.move(path+'.tmp',path); print('dropped',n)
