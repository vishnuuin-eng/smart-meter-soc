import json, collections
g=json.load(open("geometry143.json"))
segs=[]  # net,layer,x1,y1,x2,y2,w  (layer1=M5,0=M4)
for s in g["stubs"]:
    segs.append((s["net"],s.get("layer",1),s["x1"],s["y1"],s["x2"],s["y2"],s["w"]))
    if s.get("via"): segs.append((s["net"],2,s["via"][0],s["via"][1],s["via"][0],s["via"][1],0.5))
for nm,v in g["routed"].items():
    for layer,pts in v["paths"]:
        # simplify collinear
        sp=[pts[0]]
        for a,b,c in zip(pts,pts[1:],pts[2:]):
            if not ((a[0]==b[0]==c[0]) or (a[1]==b[1]==c[1])): sp.append(b)
        sp.append(pts[-1])
        for a,b in zip(sp,sp[1:]):
            if a!=b: segs.append((nm,layer,a[0],a[1],b[0],b[1],v["w"]))
    for x,y in v["vias"]: segs.append((nm,2,x,y,x,y,0.5))
for s in g["shields"]:
    segs.append(("SHIELD",s[4],s[0],s[1],s[2],s[3],0.6))
def box(s):
    nm,L,x1,y1,x2,y2,w=s
    if x1==x2: return (x1-w/2,min(y1,y2)- (w/2 if y1==y2 else 0),x1+w/2,max(y1,y2)+(w/2 if y1==y2 else 0))
    return (min(x1,x2),y1-w/2,max(x1,x2),y1+w/2)
boxes=[box(s) for s in segs]
grid=collections.defaultdict(list)
for i,(x1,y1,x2,y2) in enumerate(boxes):
    for gx in range(int(x1//20),int(x2//20)+1):
        for gy in range(int(y1//20),int(y2//20)+1): grid[(gx,gy)].append(i)
pairs=set()
for idxs in grid.values():
    for a in idxs:
        for b in idxs:
            if a<b: pairs.add((a,b))
shorts=collections.Counter(); examples={}
for a,b in pairs:
    na,La=segs[a][0],segs[a][1]; nb,Lb=segs[b][0],segs[b][1]
    if na==nb: continue
    if La!=Lb and 2 not in (La,Lb): continue
    x1,y1,x2,y2=boxes[a]; u1,v1,u2,v2=boxes[b]
    if x1<u2 and u1<x2 and y1<v2 and v1<y2:
        key=tuple(sorted((na,nb))); shorts[key]+=1
        examples.setdefault(key,(round(max(x1,u1),1),round(max(y1,v1),1),La,Lb))
print("short net pairs",len(shorts),"overlap events",sum(shorts.values()))
for k,v in shorts.most_common(60): print(v,k,examples[k])
json.dump({str(k):v for k,v in shorts.items()},open("short_pairs.json","w"),indent=1)
