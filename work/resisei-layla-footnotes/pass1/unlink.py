import sys,zipfile
from lxml import etree
W='http://schemas.openxmlformats.org/wordprocessingml/2006/main';q=lambda t:'{%s}%s'%(W,t)
src,dst=sys.argv[1:3]; z=zipfile.ZipFile(src); out=zipfile.ZipFile(dst,'w',zipfile.ZIP_DEFLATED); n=0
for it in z.infolist():
    d=z.read(it.filename)
    if it.filename in ('word/document.xml','word/footnotes.xml'):
        x=etree.fromstring(d)
        for h in list(x.iter(q('hyperlink'))):
            par=h.getparent(); i=par.index(h)
            for ch in list(h): par.insert(i,ch); i+=1
            par.remove(h); n+=1
        for rs in list(x.iter(q('rStyle'))):
            if rs.get(q('val'))=='Hyperlink': rs.getparent().remove(rs)
        d=etree.tostring(x,xml_declaration=True,encoding='UTF-8',standalone=True)
    out.writestr(it,d)
out.close(); print('unlinked',n)
