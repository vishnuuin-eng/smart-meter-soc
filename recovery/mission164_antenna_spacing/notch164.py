#!/usr/bin/env python3
"""Targeted notch cuts at spacing markers (top shapes only).
Usage: notch164.py <in.gds> <lyrdb> <notch_um> <out.gds> [rules csv]"""
import klayout.db as db, re, sys
inp,lyrdb,notch,out=sys.argv[1],sys.argv[2],float(sys.argv[3]),sys.argv[4]
rules=set(sys.argv[5].split(',')) if len(sys.argv)>5 else {'MT.2a','M4.2a','M3.2a'}
RULE2GDS={'MT.2a':81,'M4.2a':46,'M3.2a':42}
txt=open(lyrdb).read(); items=re.findall(r"<item>(.*?)</item>",txt,re.S)
ly=db.Layout(); ly.read(inp); top=ly.top_cell()
cuts={}
for it in items:
    m=re.search(r"<category>'([^']+)'</category>",it)
    if not m or m.group(1) not in rules: continue
    pts=[(float(a),float(b)) for a,b in re.findall(r"(-?[\d.]+),(-?[\d.]+)",it.split('<values>')[1])]
    if len(pts)<4: continue
    mx,my=(pts[0][0]+pts[1][0])/2,(pts[0][1]+pts[1][1])/2
    cuts.setdefault(RULE2GDS[m.group(1)],[]).append((mx,my))
for gds,pts in cuts.items():
    li=ly.layer(gds,0); reg=db.Region(top.shapes(li))
    for mx,my in pts:
        h=notch/2
        reg=reg-db.Region(db.Box(round((mx-h)*1000),round((my-h)*1000),round((mx+h)*1000),round((my+h)*1000)))
    reg.merge(); top.shapes(li).clear()
    for p in reg.each(): top.shapes(li).insert(p)
    print(gds,'cuts',len(pts))
ly.write(out); print('wrote',out)
