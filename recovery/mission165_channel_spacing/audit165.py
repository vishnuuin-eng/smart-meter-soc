#!/usr/bin/env python3
"""Audit Mission164 channel spacing markers: gap, deficit, local thickness
of top-cell polygon on each side, inside-block vs channel."""
import klayout.db as db, re, os, json, collections, math
HERE=os.path.dirname(os.path.abspath(__file__))
M164=os.path.join(HERE,"..","mission164_antenna_spacing")
M163=os.path.join(HERE,"..","mission163_rebuild_lvs")
route=json.load(open(f"{M163}/route163.json")); placements=route["placements"]
ly=db.Layout(); ly.read(f"{M164}/analog164_routed.gds"); top=ly.top_cell()
LAY={"MT.2a":81,"M4.2a":46,"M3.2a":42}
MIN={"MT.2a":0.46,"M4.2a":0.28,"M3.2a":0.28}
WMIN={"MT.2a":0.44,"M4.2a":0.28,"M3.2a":0.28}
regs={}
for rule,g in LAY.items():
    li=ly.find_layer(g,0); r=db.Region(top.shapes(li)); r.merge(); regs[rule]=list(r.each())
def inside(polys,px,py):
    pt=db.Point(round(px*1000),round(py*1000))
    return any(p.bbox().left<=pt.x<=p.bbox().right and p.bbox().bottom<=pt.y<=p.bbox().top and p.inside(pt) for p in polys)
txt=open(f"{M164}/drc164.lyrdb").read()
items=re.findall(r"<item>(.*?)</item>",txt,re.S)
def parse(it):
    m=re.search(r"edge-pair: \((-?[\d.]+),(-?[\d.]+);(-?[\d.]+),(-?[\d.]+)\)\|\((-?[\d.]+),(-?[\d.]+);(-?[\d.]+),(-?[\d.]+)\)",it)
    return [float(x) for x in m.groups()] if m else None
def thickness(reg,px,py,dx,dy):
    # march from point (just inside shape) along (dx,dy) until exit; step 0.01
    t=0.0
    while t<3.0:
        t+=0.01
        if not inside(reg,px+dx*t,py+dy*t):
            return t-0.01
    return 3.0
rows=[]
for it in items:
    cat=re.search(r"<category>'([^']+)'</category>",it)
    if not cat or cat.group(1) not in LAY: continue
    rule=cat.group(1); v=parse(it)
    if not v: continue
    x1,y1,x2,y2,x3,y3,x4,y4=v
    # closest points approx: midpoints
    mx1,my1=(x1+x2)/2,(y1+y2)/2; mx2,my2=(x3+x4)/2,(y3+y4)/2
    # true min distance between segments (sampled)
    best=1e9; bp=None
    for i in range(21):
        ax,ay=x1+(x2-x1)*i/20,y1+(y2-y1)*i/20
        for j in range(21):
            bx,by=x3+(x4-x3)*j/20,y3+(y4-y3)*j/20
            d=math.hypot(ax-bx,ay-by)
            if d<best: best=d; bp=(ax,ay,bx,by)
    ax,ay,bx,by=bp
    if best<1e-6: continue
    ux,uy=(bx-ax)/best,(by-ay)/best
    reg=regs[rule]
    # side A interior is opposite direction from B; sample offset 0.02 inside
    tA=thickness(reg,ax-ux*0.02,ay-uy*0.02,-ux,-uy) if inside(reg,ax-ux*0.02,ay-uy*0.02) else -1
    tB=thickness(reg,bx+ux*0.02,by+uy*0.02,ux,uy) if inside(reg,bx+ux*0.02,by+uy*0.02) else -1
    inblk=any(bb[0]<=(ax+bx)/2<=bb[2] and bb[1]<=(ay+by)/2<=bb[3] for bb in placements.values())
    deficit=MIN[rule]-best
    # shavable if a top side thickness >= WMIN+deficit+0.01
    shave = (tA>=WMIN[rule]+deficit+0.005) or (tB>=WMIN[rule]+deficit+0.005)
    rows.append(dict(rule=rule,x=round((ax+bx)/2,2),y=round((ay+by)/2,2),
        gap=round(best,3),deficit=round(deficit,3),tA=round(tA,2),tB=round(tB,2),
        loc="inside" if inblk else "channel",shavable=bool(shave),
        ax=round(ax,3),ay=round(ay,3),bx=round(bx,3),by=round(by,3)))
json.dump(rows,open(f"{HERE}/audit165.json","w"),indent=1)
for rule in LAY:
    r=[x for x in rows if x["rule"]==rule]
    print(rule,len(r),"channel",sum(x["loc"]=="channel" for x in r),
          "shavable",sum(x["shavable"] for x in r),
          "gap hist",collections.Counter(round(x["gap"],2) for x in r).most_common())
    print("  tA/tB pairs",collections.Counter((x["tA"],x["tB"]) for x in r).most_common(8))
print("total",len(rows),"shavable",sum(x["shavable"] for x in rows))
for x in rows:
    if not x["shavable"]: print("NOSHAVE",x)

# same-polygon classification
print("=== same vs diff polygon ===")
for rule,g in LAY.items():
    li=ly.find_layer(g,0); reg=db.Region(top.shapes(li)); reg.merge(); polys=list(reg.each())
    def owner(px,py,dx,dy):
        # point offset inside
        qx,qy=px+dx*0.03,py+dy*0.03
        pt=db.Point(round(qx*1000),round(qy*1000))
        for i,p in enumerate(polys):
            bb=p.bbox()
            if bb.left<=pt.x<=bb.right and bb.bottom<=pt.y<=bb.top and p.inside(pt): return i
        return -1
    cnt=collections.Counter()
    for r in rows:
        if r["rule"]!=rule: continue
        ax,ay,bx,by=r["ax"],r["ay"],r["bx"],r["by"]
        d=math.hypot(bx-ax,by-ay); ux,uy=(bx-ax)/d,(by-ay)/d
        oa=owner(ax,ay,-ux,-uy); ob=owner(bx,by,ux,uy)
        cnt[("same" if oa==ob and oa>=0 else "diff" if oa>=0 and ob>=0 else "block/other")]+=1
        r["owner"]="same" if oa==ob and oa>=0 else "diff" if oa>=0 and ob>=0 else "other"
    print(rule,cnt)
json.dump(rows,open(f"{HERE}/audit165.json","w"),indent=1)
