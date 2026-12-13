# usage: find.py docx phrase -> runs (nikkud stripped) containing the phrase, with their count in the doc
import sys,zipfile,re
from lxml import etree
W='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
nik=lambda s: ''.join(ch for ch in s if not ('֑'<=ch<='ׇ' and ch not in '־׀׃׆'))
d=etree.fromstring(zipfile.ZipFile(sys.argv[1]).read('word/document.xml'))
ts=[nik(t.text or '') for t in d.iter(W+'t')]
for t in ts:
    if sys.argv[2] in t: print(repr(t[:120]), sum(x.count(t.strip()) for x in ts))
