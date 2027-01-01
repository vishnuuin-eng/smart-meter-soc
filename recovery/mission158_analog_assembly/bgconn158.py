import klayout.db as db, collections, os
HOME=os.path.expanduser("~")
REC=f"{HOME}/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery"
ly=db.Layout(); ly.read(f"{REC}/mission140_bg_shield/bg140_x2.gds"); top=ly.top_cell()
flat=ly.create_cell("F"); flat.insert(db.CellInstArray(top.cell_index(),db.Trans())); flat.flatten(-1,True)
shapes=[]
for L in (46,81,41):
    for s in flat.shapes(ly.layer(L,0)):
        b=s.bbox(); shapes.append((L,b.left/1000,b.bottom/1000,b.right/1000,b.top/1000))
parent=list(range(len(shapes)))
def find(a):
    while parent[a]!=a: parent[a]=parent[parent[a]]; a=parent[a]
    return a
grid=collections.defaultdict(list)
for i,(L,x1,y1,x2,y2) in enumerate(shapes):
    for gx in range(int(x1//20),int(x2//20)+1):
        for gy in range(int(y1//20),int(y2//20)+1): grid[(gx,gy)].append(i)
pairs=set()
for idxs in grid.values():
    for a in idxs:
        for b in idxs:
            if a<b: pairs.add((a,b))
for a,b in pairs:
    La,x1,y1,x2,y2=shapes[a]; Lb,u1,v1,u2,v2=shapes[b]
    if La!=Lb and 41 not in (La,Lb): continue
    if x1<=u2 and u1<=x2 and y1<=v2 and v1<=y2:
        ra,rb=find(a),find(b)
        if ra!=rb: parent[ra]=rb
for name,(px,py) in {"vdd":(4.3,807.345),"vss":(2.6,807.345),"vout":(499.11,2.0),"vbuf":(497.27,2.0)}.items():
    hit=[i for i,(L,x1,y1,x2,y2) in enumerate(shapes) if L==81 and x1<=px<=x2 and y1<=py<=y2]
    print(name,"hit",hit)
    if hit:
        comp=[shapes[i] for i in range(len(shapes)) if find(i)==find(hit[0])]
        print(" comp shapes",len(comp))
        west=[s for s in comp if s[1]<30]
        for s in sorted(west)[:30]: print("  west",s)
        south=[s for s in comp if s[2]<10]
        for s in sorted(south)[:20]: print("  south",s)
