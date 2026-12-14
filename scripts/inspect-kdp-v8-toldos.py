#!/usr/bin/env python3
"""Read-only dry run of scripts/toldos-unger.py on the live site."""
import subprocess, sys
print(subprocess.run([sys.executable, 'scripts/toldos-unger.py', sys.argv[1], '--dry-run'], capture_output=True, text=True).stdout[-4000:])
