# Ohr Zarua novellae: hand notes (specs/ozn/p1-p4); every machine "Parallels"/"Compare" note is dropped.
import importlib.util, os
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ozn')
NOTES = {}
for f, v in (('p1.py', 'P1'), ('p2.py', 'P2'), ('p3.py', 'P3'), ('p4.py', 'P4')):
    g = {}; exec(open(os.path.join(D, f)).read(), g); NOTES.update(g[v])
PARALLELS = [int(x) for x in open(os.path.join(D, 'parallels.txt')).read().split()]
for k in PARALLELS: NOTES.setdefault(k, None)
