#!/usr/bin/env python3
"""Print the newest github-pages artifact and its run (read-only)."""
import json, os, urllib.request
REPO = 'akivagutnicki-crypto/akiva-publishing-kisvei-rav-tzadok'
def api(route):
    h = {'Accept': 'application/vnd.github+json', 'Authorization': 'Bearer ' + os.environ['GITHUB_TOKEN']}
    with urllib.request.urlopen(urllib.request.Request('https://api.github.com/repos/' + REPO + route, headers=h), timeout=60) as r: return json.load(r)
arts = [a for a in api('/actions/artifacts?name=github-pages&per_page=20')['artifacts'] if not a['expired']]
a = max(arts, key=lambda a: a['created_at'])
print(a['id'], a['created_at'], a['workflow_run']['id'])
with open(os.environ['GITHUB_OUTPUT'], 'a') as o: o.write(f"artifact={a['id']}\nrun={a['workflow_run']['id']}\n")
