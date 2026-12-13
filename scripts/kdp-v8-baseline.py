#!/usr/bin/env python3
"""Print the run and artifact of the current live Reader publication (read-only)."""
import importlib.util, os, sys
from pathlib import Path
sys.argv = ['x', 'none']
src = Path(__file__).with_name('mafteach-release.py').read_text()
src = src[:src.index("\nmode = sys.argv[1]")]
ns = {'__file__': str(Path(__file__).with_name('mafteach-release.py')), '__name__': 'mafteach_lib'}
exec(compile(src, 'mafteach-release.py', 'exec'), ns)
pub = ns['latest_publication']()
print(pub)
with open(os.environ['GITHUB_OUTPUT'], 'a') as o:
    o.write(f"artifact={pub['artifactId']}\nrun={pub['runId']}\n")
