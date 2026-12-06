#!/usr/bin/env python3
from pathlib import Path
VERSION = 'sod-yesharim-maamarim-2026120602'

def patch(text):
    if 'sod-yesharim-navigation.js' not in text:
        assert text.count('</head>') == 1
        text = text.replace('</head>', '<link rel="stylesheet" href="sod-yesharim-navigation.css?v=' + VERSION + '">\n<script src="sod-yesharim-navigation.js?v=' + VERSION + '"></script>\n</head>')
    changes = [
        ('function renderLocalNode(node, isRoot) {', 'function renderLocalNode(node, isRoot) {\n  if (window.AkivaSodYesharim?.hasContents(node)) return window.AkivaSodYesharim.renderContents(node, isRoot);'),
        ('    R.book = first.book;', '    if (window.AkivaSodYesharim) first = await window.AkivaSodYesharim.prepare(first, ref, jump, highlight);\n    R.book = first.book;'),
        ('    updateTitle(first.sectionRef);\n    setupInfinite();', '    updateTitle(first.sectionRef);\n    if (first.syMaamar) window.AkivaSodYesharim.mount(first);\n    else setupInfinite();'),
        ('  document.title = `${d?.displayTitle || ref} · Rav Tzadok Library`;', '  document.title = `${d?.displayTitle || ref} · Rav Tzadok Library`;\n  window.AkivaSodYesharim?.updateNavigation(d);'),
    ]
    for old, new in changes:
        if new in text: continue
        assert text.count(old) == 1, 'Reader integration anchor changed: ' + old[:70]
        text = text.replace(old, new)
    return text

def patch_audio(text):
    old = "const list = (map[host.dataset.ref] || []).map(id => byId.get(id)).filter(Boolean);"
    new = old[:-1] + ".filter(t => window.AkivaSodYesharim?.includeShiur(t, section.dataset) !== false);"
    if new in text: return text
    assert text.count(old) == 1
    return text.replace(old, new)

if __name__ == '__main__':
    import sys
    p = Path(sys.argv[1]); p.write_text(patch(p.read_text()))
