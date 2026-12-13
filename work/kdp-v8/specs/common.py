import re
V={'א':1,'ב':2,'ג':3,'ד':4,'ה':5,'ו':6,'ז':7,'ח':8,'ט':9,'י':10,'כ':20,'ל':30,'מ':40,'נ':50,'ס':60,'ע':70,'פ':80,'צ':90,'ק':100,'ר':200,'ש':300,'ת':400,'ך':20,'ם':40,'ן':50,'ף':80,'ץ':90}
def num(h): return sum(V.get(c,0) for c in re.sub(r'[^א-ת]','',re.sub(r'[֑-ׇ]','',h)))
def heb(n):
    out=''
    for v,c in sorted(((v,c) for c,v in V.items() if c not in 'ךםןףץ'),reverse=True):
        while n>=v:
            if n in (15,16): out+='ט'+('ו' if n==15 else 'ז'); n=0; break
            out+=c; n-=v
    return out
def gersh(h): return h[:-1]+'״'+h[-1] if len(h)>1 else h+'׳'
def os_label(n, noun='Os'): return f'{noun} {n}   אוֹת {gersh(heb(n))}'
