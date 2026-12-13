# Kometz HaMinchah: hand notes in specs/kh/k01-k17.py
import glob
NOTES = {}
for f in sorted(glob.glob('/tmp/claude-0/v8/specs/kh/k*.py')):
    g = {}; exec(open(f).read(), g); NOTES.update(g['B'])
