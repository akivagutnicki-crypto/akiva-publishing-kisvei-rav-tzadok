import sys, re
s = open(sys.argv[1] + '/library/index.html').read()
for k in ['data-pref="layout"', '.segment-annotations-label{', "if (fn && fn.classList.contains('footnote'))", 'function closeOpenFootnotes', "prefs.layout = 'inter'", 'class="ph-en" lang="en"', 'data-v="flow"', 'openNoteDialog']:
    idx = [m.start() for m in re.finditer(re.escape(k), s)]
    print('##', k, len(idx))
    for i in idx[:2]: print(repr(s[max(0, i-150):i+350]))
