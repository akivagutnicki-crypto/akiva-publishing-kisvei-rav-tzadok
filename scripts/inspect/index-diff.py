import sys, difflib
live = open(sys.argv[1] + '/library/index.html').read().splitlines()
repo = open('dist/library/index.html').read().splitlines()
print('live', len(live), 'repo', len(repo))
for l in list(difflib.unified_diff(live, repo, 'live', 'repo', n=0))[:120]: print(l[:220])
