"""Read-only: find the reader code that builds the maamar contents and the Maamar picker, and print it."""
import sys, re, pathlib
S = pathlib.Path(sys.argv[1]) / 'library'
for f in sorted(S.glob('*.js')) + sorted(S.glob('*.html')):
    t = f.read_text(encoding='utf-8', errors='replace')
    for pat in ('Choose maamar', 'maamarim', 'Editorial headings'):
        for m in re.finditer(re.escape(pat), t):
            print(f'== {f.name} @{m.start()} [{pat}]'); print(t[max(0, m.start() - 1500): m.start() + 600]); print()
            break
