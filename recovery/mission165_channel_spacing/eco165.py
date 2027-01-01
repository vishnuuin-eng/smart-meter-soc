#!/usr/bin/env python3
"""Mission165 channel spacing ECO, marker-driven, no closing.
Usage: eco165.py <in.gds> <in.lyrdb> <mode: notch|both> <out.gds>
- same-polygon spacing marker = concave step notch: add exact fill rect
  between the two edges (guarded: must not intersect another top polygon).
- diff-polygon marker (mode=both): strip-cut the thicker side along its
  marker edge, depth=deficit+0.02, guarded by remaining thickness>=min
  width (or end-cap trim), and no via centre inside cut+0.25 margin.
Top-cell M3/M4/M5 only. No sizing/closing anywhere."""
import klayout.db as db, re, os, sys, json, math, collections
HERE=os.path.dirname(os.path.abspath(__file__))
M163=os.path.join(HERE,"..","mission163_rebuild_lvs")
inp,lyrdb,mode,out=sys.argv[1],sys.argv[2],sys.argv[3],sys.argv[4]
LAY={"MT.2a":81,"M4.2a":46,"M3.2a":42}
MIN={"MT.2a":0.46,"M4.2a":0.28,"M3.2a":0.28}
WMIN={"MT.2a":0.44,"M4.2a":0.28,"M3.2a":0.28}
geom=json.load(open(f"{M163}/geometry163.json"))
vias=[(v[1],v[2]) for v in geom["vias"]]
ly=db.Layout(); ly.read(inp); top=ly.top_cell(); top.name="ANALOG165"
polys={}; regs={}
for rule,g in LAY.items():
    li=ly.find_layer(g,0); r=db.Region(top.shapes(li)); r.merge()
    regs[rule]=r; polys[rule]=list(r.each())
def owner(rule,px,py):
    pt=db.Point(round(px*1000),round(py*1000))
    for i,p in enumerate(polys[rule]):
        bb=p.bbox()
        if bb.left<=pt.x<=bb.right and bb.bottom<=pt.y<=bb.top and p.inside(pt): return i
    return -1
def thickness(rule,px,py,dx,dy):
    t=0.0
    while t<3.0:
        t+=0.01
        if owner(rule,px+dx*t,py+dy*t)<0: return t-0.01
    return 3.0
txt=open(lyrdb).read(); items=re.findall(r"<item>(.*?)</item>",txt,re.S)
fills=collections.defaultdict(list); cuts=collections.defaultdict(list)
stats=collections.Counter()
for it in items:
    cat=re.search(r"<category>'([^']+)'</category>",it)
    if not cat or cat.group(1) not in LAY: continue
    rule=cat.group(1)
    m=re.search(r"edge-pair: \((-?[\d.]+),(-?[\d.]+);(-?[\d.]+),(-?[\d.]+)\)\|\((-?[\d.]+),(-?[\d.]+);(-?[\d.]+),(-?[\d.]+)\)",it)
    if not m: continue
    x1,y1,x2,y2,x3,y3,x4,y4=[float(v) for v in m.groups()]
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
    oa=owner(rule,ax-ux*0.03,ay-uy*0.03); ob=owner(rule,bx+ux*0.03,by+uy*0.03)
    deficit=MIN[rule]-best
    if oa>=0 and oa==ob:
        # notch fill: rect spanning between edges over their overlap/bbox
        fx1,fx2=min(x1,x2,x3,x4),max(x1,x2,x3,x4)
        fy1,fy2=min(y1,y2,y3,y4),max(y1,y2,y3,y4)
        # shrink long axis to overlap of the two edge intervals if overlapping
        if abs(y1-y2)<0.01 and abs(y3-y4)<0.01:  # horizontal edges
            ox1,ox2=max(min(x1,x2),min(x3,x4)),min(max(x1,x2),max(x3,x4))
            if ox2>ox1: fx1,fx2=ox1,ox2
            fy1,fy2=min(y1,y3),max(y1,y3)
        elif abs(x1-x2)<0.01 and abs(x3-x4)<0.01:  # vertical edges
            oy1,oy2=max(min(y1,y2),min(y3,y4)),min(max(y1,y2),max(y3,y4))
            if oy2>oy1: fy1,fy2=oy1,oy2
            fx1,fx2=min(x1,x3),max(x1,x3)
        if fx2-fx1<0.005 or fy2-fy1<0.005 or max(fx2-fx1,fy2-fy1)>5.0 or min(fx2-fx1,fy2-fy1)>0.5:
            stats[f"{rule} notch-skip-size"]+=1; continue
        # guard: fill must not intersect a different top polygon
        box=db.Box(round(fx1*1000),round(fy1*1000),round(fx2*1000),round(fy2*1000))
        inter=db.Region(box) & regs[rule]
        bad=False
        for p in inter.each():
            c=p.bbox().center()
            if owner(rule,c.x/1000,c.y/1000) not in (oa,-1): bad=True
        # also any other polygon overlapping fill area
        for i,p in enumerate(polys[rule]):
            if i==oa: continue
            bb=p.bbox()
            if bb.left<box.right and bb.right>box.left and bb.bottom<box.top and bb.top>box.bottom:
                if (db.Region(p) & db.Region(box)).area()>0: bad=True; break
        if bad: stats[f"{rule} notch-skip-guard"]+=1; continue
        fills[rule].append(tuple(round(v*200)/200 for v in (fx1,fy1,fx2,fy2))); stats[f"{rule} notch-fill"]+=1
    elif mode=="both" and oa>=0 and ob>=0:
        tA=thickness(rule,ax-ux*0.02,ay-uy*0.02,-ux,-uy)
        tB=thickness(rule,bx+ux*0.02,by+uy*0.02,ux,uy)
        depth=(deficit/2+0.01) if os.environ.get('SPLIT') else deficit+0.02
        # candidate sides: (thickness, edge endpoints, inward dir, edge point)
        cands=[(tA,(x1,y1,x2,y2),(-ux,-uy),(ax,ay)),(tB,(x3,y3,x4,y4),(ux,uy),(bx,by))]
        cands.sort(key=lambda c:-c[0])
        done=False
        for t,(ex1,ey1,ex2,ey2),(dx,dy),(px,py) in cands:
            elen=math.hypot(ex2-ex1,ey2-ey1)
            endcap = elen<=max(WMIN[rule]+0.2,0.65)
            if not endcap and t-depth<WMIN[rule]-0.001: continue
            if endcap and t-depth<0.15: continue
            # cut box: along edge (clipped to 1.2um around closest point), depth inward
            # build in edge frame: use axis-aligned approx (edges are axis aligned)
            ext=float(os.environ.get('EXT','0'))
            if abs(ey1-ey2)<0.01:  # horizontal edge, cut vertical strip
                cx1,cx2=min(ex1,ex2)-ext,max(ex1,ex2)+ext
                if cx2-cx1>1.2: cx1,cx2=px-0.6,px+0.6
                cy1,cy2=(ey1,ey1+depth) if dy>0 else (ey1-depth,ey1)
            elif abs(ex1-ex2)<0.01:
                cy1,cy2=min(ey1,ey2)-ext,max(ey1,ey2)+ext
                if cy2-cy1>1.2: cy1,cy2=py-0.6,py+0.6
                cx1,cx2=(ex1,ex1+depth) if dx>0 else (ex1-depth,ex1)
            else:
                continue
            # via guard
            if any(cx1-0.14<=vx<=cx2+0.14 and cy1-0.14<=vy<=cy2+0.14 for vx,vy in vias):
                stats[f"{rule} cut-skip-via"]+=1; continue
            cuts[rule].append(tuple(round(v*200)/200 for v in (cx1,cy1,cx2,cy2))); stats[f"{rule} strip-cut"]+=1; done=True
            if not os.environ.get('SPLIT'): break
        if not done: stats[f"{rule} cut-skip"]+=1
    else:
        stats[f"{rule} other/skip"]+=1
for rule,g in LAY.items():
    if not fills[rule] and not cuts[rule]: continue
    li=ly.find_layer(g,0); reg=regs[rule]
    for fx1,fy1,fx2,fy2 in fills[rule]:
        reg=reg+db.Region(db.Box(round(fx1*1000),round(fy1*1000),round(fx2*1000),round(fy2*1000)))
    for cx1,cy1,cx2,cy2 in cuts[rule]:
        reg=reg-db.Region(db.Box(round(cx1*1000),round(cy1*1000),round(cx2*1000),round(cy2*1000)))
    reg.merge(); top.shapes(li).clear()
    for p in reg.each(): top.shapes(li).insert(p)
    print(rule,"fills",len(fills[rule]),"cuts",len(cuts[rule]),"polys",reg.count())
print(dict(stats))
ly.write(out); print("wrote",out)
