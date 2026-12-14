#!/usr/bin/env python3
"""Read-only dry run of scripts/kdp-v8-notes.py on the live Reader."""
import importlib.util, sys
from pathlib import Path
spec = importlib.util.spec_from_file_location('k', Path(__file__).with_name('kdp-v8-notes.py'))
k = importlib.util.module_from_spec(spec); spec.loader.exec_module(k)
k.run(Path(sys.argv[1]), dry=True)
