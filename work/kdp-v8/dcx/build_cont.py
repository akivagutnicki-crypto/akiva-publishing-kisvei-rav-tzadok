# Append Divrei Chalomos os 20-27 + epilogue (library interlinear) to the Word edition, with placeholder footnotes
# whose text is supplied by hand in specs/dc_more.py. Structure only: no note text is written here.
import json,glob,re,zipfile,shutil,sys,html
from lxml import etree
A='/home/claude/akiva-publishing-kisvei-rav-tzadok/sources/akiva/'
src,out=sys.argv[1],sys.argv[2]
W='http://schemas.openxmlformats.org/wordprocessingml/2006/main'; q=lambda t:'{%s}%s'%(W,t)
S=json.load(open(A+'Divrei_Chalomot.json'))['sections']
ov={}
for f in sorted(glob.glob(A+'overlays/divrei-chalomot/notes-*.json')):
    for s in json.load(open(f)):
        for it in s['items']:
            for fn in it['footnotes']: ov.setdefault((s['sectionIndex'],it['itemIndex'],fn['phraseIndex']),[]).append(fn)
strip=lambda s: html.unescape(re.sub(r'<[^>]+>','',s))
# the book's Ashkenazi spellings for the library English (spelling only)
SP={'Shabbat':'Shabbos','Parashat':'Parashas','Jacob':'Yaakov','Moses':'Moshe','Abraham':'Avraham','Isaac':'Yitzchak','Joseph':'Yosef','Joshua':'Yehoshua',
 'Aaron':'Aharon','Judah':'Yehudah','Esau':'Esav','Berakhot':'Berachos','Ketubot':'Kesubos','Yevamot':'Yevamos','mitzvot':'mitzvos','Mitzvot':'Mitzvos','Chalomot':'Chalomos',
 'Lailah':'Layla','Laila':'Layla','Bava Batra':'Bava Basra','Makkot':'Makkos','Shemot':'Shemos','Bereshit':'Bereishis','Genesis':'Bereishis','Exodus':'Shemos','Leviticus':'Vayikra',
 'Numbers':'Bamidbar','Deuteronomy':'Devarim','Isaiah':'Yeshayah','Psalms':'Tehillim','Psalm':'Tehillim','Proverbs':'Mishlei','Ecclesiastes':'Koheles','Ezekiel':'Yechezkel',
 'Jeremiah':'Yirmeyah','Judges':'Shoftim','Samuel':'Shmuel','Elijah':'Eliyahu','Solomon':'Shlomo','Tosafot':'Tosafos','Sukkot':'Sukkos','Shavuot':'Shavuos','Taanit':'Taanis',
 'Ta\'anit':'Taanis','Kohen Gadol':'Kohen Gadol','Rebecca':'Rivkah','Sarah':'Sarah','Noah':'Noach','Moab':'Moav','Hezekiah':'Chizkiyahu','Chanukkah':'Chanukah','Hanukkah':'Chanukah',
 'Beshalach':'Beshalach','Vayishlach':'Vayishlach','Haftarot':'Haftaros','haftarot':'haftaros','Ebal':'Eival','Gerizim':'Gerizim','Sisera':'Sisera','Jabin':'Yavin','Hazor':'Chatzor','Deborah':'Devorah','Jael':'Yael','Barak':'Barak','Tiferet':'Tiferes','Malkhut':'Malchus','Chokhmah':'Chochmah','Da\'at':'Daas','Kiddushin':'Kiddushin','Hasmonean':'Chashmonai'}
_sp=re.compile(r'\b('+'|'.join(sorted(map(re.escape,SP),key=len,reverse=True))+r')\b')
spell=lambda e:_sp.sub(lambda m:SP[m.group(1)],e)
HEB={20:'כ',21:'כא',22:'כב',23:'כג',24:'כד',25:'כה',26:'כו',27:'כז'}
z=zipfile.ZipFile(src); doc=etree.fromstring(z.read('word/document.xml')); fnx=etree.fromstring(z.read('word/footnotes.xml'))
body=doc.find(q('body')); P=body.findall(q('p'))
tmplH=P[64]; tmplB=P[65]
def rpr(rtl,bold=False,size=19):
    return ('<w:rPr xmlns:w="%s"><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman" w:eastAsia="Times New Roman" w:hint="%s"/>'%(W,'cs' if rtl else 'default')+
            ('<w:b/>' if bold else '<w:b w:val="0"/>')+'<w:sz w:val="%d"/><w:szCs w:val="%d"/><w:rtl w:val="%d"/><w:bCs w:val="%d"/><w:lang w:val="en-US" w:bidi="he-IL"/></w:rPr>'%(size,size,1 if rtl else 0,1 if bold else 0))
def run(text,rtl,bold=False):
    r=etree.SubElement(etree.Element(q('dummy')),q('r')); r.append(etree.fromstring(rpr(rtl,bold)))
    t=etree.SubElement(r,q('t')); t.text=text; t.set('{http://www.w3.org/XML/1998/namespace}space','preserve'); return r
def fref(i):
    r=etree.fromstring('<w:r xmlns:w="%s"><w:rPr><w:rStyle w:val="FootnoteReference"/><w:vertAlign w:val="superscript"/></w:rPr><w:footnoteReference w:id="%d"/></w:r>'%(W,i)); return r
def footnote(i,txt):
    return etree.fromstring('<w:footnote xmlns:w="%s" w:id="%d"><w:p><w:pPr><w:pStyle w:val="FootnoteText"/><w:jc w:val="both"/></w:pPr><w:r><w:rPr><w:rStyle w:val="FootnoteReference"/><w:vertAlign w:val="superscript"/></w:rPr><w:footnoteRef/></w:r><w:r><w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/><w:sz w:val="18"/><w:szCs w:val="20"/></w:rPr><w:t xml:space="preserve"> %s</w:t></w:r></w:p></w:footnote>'%(W,i,html.escape(txt)))
def heading(text):
    p=etree.fromstring(etree.tostring(tmplH)); 
    for b in p.findall(q('bookmarkStart'))+p.findall(q('bookmarkEnd')): p.remove(b)
    p.find('.//'+q('t')).text=text; return p
new=[]; ids=[]
for si in range(19,28):
    s=S[si]; new.append(heading('[%s]'%HEB[s['n']] if 'n' in s else 'חֲתִימַת הַקֻּנְטְרֵס'))
    for ii,it in enumerate(s['items']):
        p=etree.Element(q('p')); p.append(etree.fromstring('<w:pPr xmlns:w="%s"><w:bidi w:val="0"/><w:jc w:val="both"/></w:pPr>'%W))
        p.append(run('‎',False))
        for pi,(he,en) in enumerate(it['p']):
            he=strip(he).strip(); en=spell(strip(en).strip())
            notes=ov.get((si,ii,pi),[]); cut=[]
            for fn in notes:
                pre=strip(fn['heAnchorPrefix']).strip(); k=he.find(pre)
                cut.append((k+len(pre) if k>=0 else len(he), 1000+fn['number']))
            pos=0
            for c,i in sorted(cut):
                if he[pos:c]: p.append(run(he[pos:c],True))
                p.append(fref(i)); ids.append((i,fn_txt:=None)); pos=c
            if he[pos:]: p.append(run(he[pos:],True))
            p.append(run(' ‪'+en+'‬‎',False))
            p.append(run(' —',False)); p.append(run('  ',False))
        new.append(p)
# replace the "Continuation begins" paragraph with the new os
anchor=P[66]; idx=list(body).index(anchor)
for k,el in enumerate(new): body.insert(idx+k,el)
body.remove(anchor)
allf={}
for f in sorted(glob.glob(A+'overlays/divrei-chalomot/notes-*.json')):
    for s in json.load(open(f)):
        if s['sectionIndex']<19: continue
        for it in s['items']:
            for fn in it['footnotes']: allf[1000+fn['number']]=fn
for i,_ in ids: fnx.append(footnote(i,'PLACEHOLDER DC-%04d'%(i-1000)))
shutil.copy(src,out)
zin=zipfile.ZipFile(src); zout=zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED)
for it in zin.infolist():
    data=zin.read(it.filename)
    if it.filename=='word/document.xml': data=etree.tostring(doc,xml_declaration=True,encoding='UTF-8',standalone=True)
    if it.filename=='word/footnotes.xml': data=etree.tostring(fnx,xml_declaration=True,encoding='UTF-8',standalone=True)
    zout.writestr(it,data)
zout.close(); print('os added',len(new),'notes',len(ids), 'unplaced', [i for i,(c,_) in []])
