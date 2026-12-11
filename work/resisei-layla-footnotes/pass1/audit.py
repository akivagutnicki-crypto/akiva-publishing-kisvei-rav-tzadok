import zipfile,re,sys,collections
from lxml import etree
W='http://schemas.openxmlformats.org/wordprocessingml/2006/main';q=lambda t:'{%s}%s'%(W,t)
z=zipfile.ZipFile(sys.argv[1])
F={f.get(q('id')):''.join(f.itertext()).strip() for f in etree.fromstring(z.read('word/footnotes.xml')).findall(q('footnote'))}
d=etree.fromstring(z.read('word/document.xml'))
P=[p for p in d.find(q('body')).iter(q('p')) if p.getparent().tag==q('body')]
siman=0;n=0;rows=collections.defaultdict(lambda:collections.Counter());seen={}
for i,p in enumerate(P):
    t=''.join(p.itertext())
    m=re.match(r'RESISEI LAYLASIMAN (\d+)',t)
    if m: siman=int(m.group(1))
    if not siman: continue
    s=''
    for el in p.iter(q('t'),q('footnoteReference')):
        if el.tag==q('t'): s+=el.text or ''
        else:
            n+=1; fid=el.get(q('id')); s+='\x00'
            body=F[fid]
            k=body[:200]
            if len(body)>40 and k in seen: rows[siman]['repeat']+=1
            else: seen.setdefault(k,n)
            if re.match(r'^[^—“"]{3,60} “',body): rows[siman]['oldstyle']+=1
            rows[siman]['notes']+=1
    rows[siman]['adjacent']+=len(re.findall(r'\x00\s*\x00',s))
    rows[siman]['midcite']+=len(re.findall(r'\([^()\x00]{0,25}\x00[^()]{0,6}\)',s))
    for kw,lab in (('וְשָׁמַעְתִּי','heard'),('וְקִבַּלְתִּי','heard'),('לְהַאֲרִיךְ','elsewhere'),('כְּמוֹ שֶׁכָּתַבְתִּי','elsewhere'),('כְּמוֹ שֶׁכָּתוּב בְּמָקוֹם אַחֵר','elsewhere')):
        for mm in re.finditer(kw,s):
            win=s[mm.end():mm.end()+60]
            rows[siman][lab+('-noted' if '\x00' in win else '-NOTE?')]+=1
for k in sorted(rows): print(k,dict(rows[k]))
