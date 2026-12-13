import json,re,sys
strip=lambda s:re.sub('[֑-ׇ״׳"\'`]','',s)
G=dict(zip('אבגדהוזחטיכלמנסעפצקרשת',[1,2,3,4,5,6,7,8,9,10,20,30,40,50,60,70,80,90,100,200,300,400]));G.update({'ך':20,'ם':40,'ן':50,'ף':80,'ץ':90})
gem=lambda w:sum(G.get(c,0) for c in w)
T={'בראשית':['Genesis','Bereishis','Bereshit'],'שמות':['Exodus','Shemos','Shemot'],'ויקרא':['Leviticus','Vayikra'],'במדבר':['Numbers','Bamidbar'],'דברים':['Deuteronomy','Devarim'],'יהושע':['Joshua','Yehoshua'],'שופטים':['Judges','Shoftim'],'שמואל א':['I Samuel','I Shmuel','1 Samuel','Shmuel'],'שמואל ב':['II Samuel','II Shmuel','2 Samuel','Shmuel'],'מלכים א':['I Kings','1 Kings','Melachim'],'מלכים ב':['II Kings','2 Kings','Melachim'],'ישעיה':['Isaiah','Yeshayahu','Yeshayah'],'ירמיה':['Jeremiah','Yirmiyahu'],'יחזקאל':['Ezekiel','Yechezkel'],'הושע':['Hosea','Hoshea'],'יואל':['Joel'],'עמוס':['Amos'],'עובדיה':['Obadiah'],'יונה':['Jonah'],'מיכה':['Micah'],'נחום':['Nahum'],'חבקוק':['Habakkuk'],'צפניה':['Zephaniah'],'חגי':['Haggai'],'זכריה':['Zechariah'],'מלאכי':['Malachi'],'תהלים':['Psalms','Tehillim','Psalm'],'משלי':['Proverbs','Mishlei'],'איוב':['Job','Iyov'],'שיר השירים':['Song of Songs','Shir HaShirim'],'רות':['Ruth'],'איכה':['Lamentations','Eichah'],'קהלת':['Ecclesiastes','Koheles','Kohelet'],'אסתר':['Esther'],'דניאל':['Daniel'],'עזרא':['Ezra'],'נחמיה':['Nehemiah'],'דברי הימים':['Chronicles','Divrei HaYamim']}
L=json.load(open(sys.argv[1]))
for x in L:
    pre,post=strip(x['pre']),strip(x['post'])
    m=re.match(r'\s*\(([^)]*)\)?',post) if re.match(r'\s*\((?=[^)]*[א-ת])',post) else None
    c=m.group(1) if m else None
    if not c:
        m=re.search(r'\(([^()]*)\)\S{0,2}\s*$',pre); c=m.group(1) if m else None
    if not c: continue
    for h,en in T.items():
        mm=re.match(h+r'\s+([א-ת]{1,3})\s*[:,]\s*([א-ת]{1,3})',c.strip())
        if mm:
            ch,v=gem(mm.group(1)),gem(mm.group(2)); lead=x['note'][:90]
            ok=any(e in lead for e in en) and re.search(r'\b%d:%d\b'%(ch,v),lead)
            if not ok: print(x['n'],'P%d'%x['P'],'CITE:',en[0],'%d:%d'%(ch,v),'|',c[:30],'::',lead)
            break
