#!/usr/bin/env python3
"""Verify MANIFEST.json: sha256+size per relative path. Exit 1 on mismatch."""
import json,hashlib,os,sys
root=os.path.dirname(os.path.abspath(__file__)); base=os.path.join(root,'..','..')
m=json.load(open(os.path.join(root,'MANIFEST.json'))); bad=0
for e in m['files']:
    p=os.path.join(base,e['path'])
    if not os.path.isfile(p): print('MISSING',e['path']); bad+=1; continue
    h=hashlib.sha256(open(p,'rb').read()).hexdigest()
    if h!=e['sha256'] or os.path.getsize(p)!=e['size']: print('MISMATCH',e['path']); bad+=1
print(f"{len(m['files'])-bad}/{len(m['files'])} OK revision={m['source_revision']}")
sys.exit(1 if bad else 0)
