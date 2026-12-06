"""Read-only: print the reader code that renders {'h': ...} heading rows (en-head / he-head, § breaks)."""
import sys, re, pathlib
S = pathlib.Path(sys.argv[1]) / 'library'
for f in [S / 'index.html']:
    t = f.read_text(encoding='utf-8', errors='replace')
    for pat in ('en-head', 'he-head', "'§", '"§', '\\u2066', 'u2069', '[\\u200'):
        for i, m in enumerate(re.finditer(re.escape(pat), t)):
            if i >= 3: break
            print(f'== {f.name} @{m.start()} [{pat}]'); print(t[max(0, m.start() - 700): m.start() + 500]); print()
