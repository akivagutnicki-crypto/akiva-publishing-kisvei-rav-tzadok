# removes hyperlinks from a KDP manuscript (KDP interiors carry no links); text and formatting kept
import zipfile,shutil,sys
from lxml import etree
W='http://schemas.openxmlformats.org/wordprocessingml/2006/main';q=lambda t:'{%s}%s'%(W,t)
f=sys.argv[1]; z=zipfile.ZipFile(f); files=[(i.filename,z.read(i.filename)) for i in z.infolist()]
out=zipfile.ZipFile(f+'.tmp','w',zipfile.ZIP_DEFLATED); n=0
for name,data in files:
    if name in ('word/document.xml','word/footnotes.xml'):
        x=etree.fromstring(data)
        for h in list(x.iter(q('hyperlink'))):
            par=h.getparent(); i=par.index(h)
            for c in list(h): par.insert(i,c); i+=1
            par.remove(h); n+=1
        data=etree.tostring(x,xml_declaration=True,encoding='UTF-8',standalone=True)
    out.writestr(name,data)
out.close(); shutil.move(f+'.tmp',f); print(f,'unwrapped',n)
