# Machshavos Charutz and Poked Akarim: hand notes in specs/mc/b01-b13.py
import os, glob
NOTES = {}
for f in sorted(glob.glob('/tmp/claude-0/v8/specs/mc/b*.py')):
    g = {}; exec(open(f).read(), g); NOTES.update(g['B'])

# parallels in Kisvei Rav Tzadok and the Izhbitz-Radzin works: hand-chosen in par/picks
exec(open('/tmp/claude-0/v8/par/add_mc.py').read())
