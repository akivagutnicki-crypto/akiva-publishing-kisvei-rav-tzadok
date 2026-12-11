import zipfile,re,sys
from lxml import etree
W='http://schemas.openxmlformats.org/wordprocessingml/2006/main';q=lambda t:'{%s}%s'%(W,t)
z=zipfile.ZipFile(sys.argv[1]); d=etree.fromstring(z.read('word/document.xml'))
P=[p for p in d.find(q('body')).iter(q('p')) if p.getparent().tag==q('body')]
siman=0
for i,p in enumerate(P):
    t=''.join(p.itertext()); m=re.match(r'RESISEI LAYLASIMAN (\d+)',t)
    if m: siman=int(m.group(1))
    if not siman: continue
    s=''
    for el in p.iter(q('t'),q('footnoteReference')):
        s+=(el.text or '') if el.tag==q('t') else '\x00'
    for kw in ('וְשָׁמַעְתִּי','וְקִבַּלְתִּי','לְהַאֲרִיךְ','כְּמוֹ שֶׁכָּתַבְתִּי','כְּמוֹ שֶׁכָּתוּב בְּמָקוֹם אַחֵר'):
        for mm in re.finditer(kw,s):
            if '\x00' in s[mm.end():mm.end()+60]: continue
            print(f'S{siman} P{i} [{kw}] ...'+s[max(0,mm.start()-260):mm.end()+200].replace('\x00','[n]')+'\n')
