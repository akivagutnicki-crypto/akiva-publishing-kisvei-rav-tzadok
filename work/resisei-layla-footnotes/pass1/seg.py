import re,sys
t=open(sys.argv[1]).read(); blocks=re.split(r'\n(?=N\d+ id)',t)
want={}
for a in sys.argv[2:]:
    k,v=a.split('=',1); want.setdefault(k,[]).append(v)
for b in blocks:
    k=b.split()[0]
    if k in want:
        for line in b.split('\n')[1:]:
            l=line.strip()
            if any(l.startswith(w) for w in want[k]): print(k,l,'\n')
