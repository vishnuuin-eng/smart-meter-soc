import klayout.db as db, collections, json, sys
ly=db.Layout(); ly.read("analog143_routed.gds"); top=ly.cell("ANALOG143")
shapes=[]
for L in (46,81,41):
    li=ly.layer(L,0)
    for sh in top.shapes(li):
        b=sh.bbox(); shapes.append((L,b.left/1000,b.bottom/1000,b.right/1000,b.top/1000))
parent=list(range(len(shapes)))
def find(a):
    while parent[a]!=a: parent[a]=parent[parent[a]]; a=parent[a]
    return a
grid=collections.defaultdict(list)
for i,(L,x1,y1,x2,y2) in enumerate(shapes):
    for gx in range(int(x1//10),int(x2//10)+1):
        for gy in range(int(y1//10),int(y2//10)+1): grid[(gx,gy)].append(i)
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
labels=[]; li=ly.layer(81,10)
for sh in top.shapes(li):
    if sh.is_text(): labels.append((sh.text_string,sh.text_trans.disp.x/1000,sh.text_trans.disp.y/1000))
comp=collections.defaultdict(list)
for name,x,y in labels:
    hit=None
    for i,(L,x1,y1,x2,y2) in enumerate(shapes):
        if L==81 and x1-0.01<=x<=x2+0.01 and y1-0.01<=y<=y2+0.01: hit=i;break
    comp[find(hit) if hit is not None else -1].append(name)
multi=[v for v in comp.values() if len(v)>1]
print("top shapes",len(shapes),"components",len(set(find(i) for i in range(len(shapes)))))
print("multi-label components (shorts):",len(multi))
for v in sorted(multi,key=len,reverse=True): print(len(v),v)
json.dump(multi,open("top_shorts.json","w"),indent=1)
