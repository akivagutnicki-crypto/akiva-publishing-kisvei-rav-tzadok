# detection only: parse the Hebrew citation beside each marker and compare with the refs at the head of the note
import json,re,sys
strip=lambda s:re.sub('[֑-ׇ״׳"\'`]','',s)
G=dict(zip('אבגדהוזחטיכלמנסעפצקרשת',[1,2,3,4,5,6,7,8,9,10,20,30,40,50,60,70,80,90,100,200,300,400]))
G.update({'ך':20,'ם':40,'ן':50,'ף':80,'ץ':90})
def gem(w): return sum(G.get(c,0) for c in w)
BAVLI={'ברכות':'Berakhot','שבת':'Shabbat','עירובין':'Eruvin','ערובין':'Eruvin','פסחים':'Pesachim','יומא':'Yoma','סוכה':'Sukkah','סכה':'Sukkah','ביצה':'Beitzah','ראש השנה':'Rosh Hashanah','תענית':'Taanit','מגילה':'Megillah','מגלה':'Megillah','מועד קטן':'Moed Katan','חגיגה':'Chagigah','יבמות':'Yevamot','כתובות':'Ketubot','נדרים':'Nedarim','נזיר':'Nazir','סוטה':'Sotah','גיטין':'Gittin','קידושין':'Kiddushin','קדושין':'Kiddushin','בבא קמא':'Bava Kamma','בבא מציעא':'Bava Metzia','בבא בתרא':'Bava Batra','סנהדרין':'Sanhedrin','מכות':'Makkot','שבועות':'Shevuot','עבודה זרה':'Avodah Zarah','הוריות':'Horayot','זבחים':'Zevachim','מנחות':'Menachot','חולין':'Chullin','חלין':'Chullin','בכורות':'Bekhorot','ערכין':'Arakhin','תמורה':'Temurah','כריתות':'Keritot','מעילה':'Meilah','נדה':'Niddah'}
ALIAS={'Berakhot':['Berachos','Berachot','Brachot'],'Shabbat':['Shabbos'],'Sukkah':['Succah'],'Taanit':['Taanis','Ta\'anit'],'Ketubot':['Kesubos','Ketubos'],'Kiddushin':['Qiddushin'],'Bava Batra':['Bava Basra'],'Makkot':['Makkos'],'Shevuot':['Shevuos'],'Menachot':['Menachos'],'Bekhorot':['Bechoros'],'Keritot':['Kerisus'],'Horayot':['Horayos'],'Yevamot':['Yevamos'],'Avodah Zarah':['Avoda Zara'],'Eruvin':['Eiruvin'],'Megillah':['Megilla'],'Chagigah':['Chagiga'],'Meilah':['Me\'ilah']}
L=json.load(open(sys.argv[1]))
for x in L:
    pre,post=strip(x['pre']),strip(x['post'])
    m=re.match(r'\s*\(([^)]*)\)?',post) if re.match(r'\s*\((?=[^)]*[א-ת])',post) else None
    c=m.group(1) if m else None
    if not c:
        m=re.search(r'\(([^()]*)\)\S{0,2}\s*$',pre); c=m.group(1) if m else None
    if not c: continue
    lead=x['note'][:120]
    for h,e in BAVLI.items():
        mm=re.match(r'(?:מסכת |ב)?'+h+r'\s+(?:דף\s+)?([א-ת]{1,4})\s*(?:עמוד\s*([אב])|([.:]))?',c)
        if mm:
            daf=gem(mm.group(1)); a=mm.group(2) or mm.group(3)
            amud='a' if a in ('א','.') else 'b' if a in ('ב',':') else ''
            names=[e]+ALIAS.get(e,[])
            nm=any(n in lead for n in names)
            dm=re.search(r'\b%d([ab])?\b'%daf,lead)
            okamud= (not amud) or (dm and (not dm.group(1) or dm.group(1)==amud)) or ('%d%s'%(daf,amud) in lead)
            if not nm or not dm or not okamud:
                print(x['n'],x['id'],'P%d'%x['P'],'CITE:',e,'%d%s'%(daf,amud),'|',c[:40],'::',lead[:100])
            break
