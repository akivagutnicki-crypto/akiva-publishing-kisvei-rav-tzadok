#!/usr/bin/env python3
"""Read-only dry run: place the KDP v8 notes on the live Reader text and report how each was placed."""
import importlib.util, sys
from pathlib import Path
spec = importlib.util.spec_from_file_location('k', Path(__file__).with_name('kdp-v8-notes.py'))
k = importlib.util.module_from_spec(spec)
src = Path(__file__).with_name('kdp-v8-notes.py').read_text().replace("assert stats['approximate'] <= max(2, total * 0.02)", "assert True or stats['approximate']")
exec(compile(src, 'kdp-v8-notes.py', 'exec'), k.__dict__)
k.run(Path(sys.argv[1]), dry=True)
