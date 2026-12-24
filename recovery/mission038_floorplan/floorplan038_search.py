import random, json
random.seed(3)
def blocks(cap_w):
    b=[("CAPh",cap_w,624/cap_w,1),("TAILs",17.2,12,0),("PMIR",21.8,12,0)]
    for i in range(4): b.append((f"PCASC{i+1}",25.8,12,0))
    for i in range(2): b.append((f"INP{i+1}",26.4,12,1))
    b+=[("CHOPq1",14.2,12,1),("CHOPq2",14.2,12,1),("TRIMq1",12.0,12,2),("TRIMq2",12.0,12,2),
        ("BIAS",21.3,12,0),("NCASC",23.2,12,2)]
    for i in range(4): b.append((f"FOLD{i+1}",20.6,12,2))
    return b
exec(open('/tmp/fp038/search2.py').read().split('def blocks')[0].split('random.seed(7)')[1].join(['','']) if False else open('/tmp/fp038/search2.py').read().split('for hm')[0].split('def pack')[1].join(['def pack','']))
for sx,sy,label in [(1.5,3,"strict"),(1.0,2,"target"),(1.5,2,"mid")]:
    best=None
    for cap_w in [36,32,28,24,20,18]:
      for W2 in range(64,84,2):
        base=blocks(cap_w); seg=2*sum(w*h for _,w,h,_ in base)
        for t in range(3000):
            bl=[]
            for z in range(3):
                zz=[b for b in base if b[3]==z]; random.shuffle(zz); bl+=zz
            r=pack(bl,W2,sx,sy)
            if not r: continue
            placed,H=r; W=2*W2+2; area=W*H; empty=100*(1-seg/area)
            if best is None or area<best[1]: best=(empty,area,W,H,cap_w,placed,seg)
    print(label,f"empty {best[0]:.1f}% area {best[1]:.0f} {best[2]}x{best[3]:.1f} capw {best[4]} seg {best[6]:.0f}")
    for p in sorted(best[5],key=lambda p:(p[2],p[1])): print(" ",p)
    json.dump({"label":label,"empty":best[0],"area":best[1],"W":best[2],"H":best[3],"cap_w":best[4],"placed_half":best[5],"seg":best[6],"sx":sx,"sy":sy},open(f"/tmp/fp038/h12_{label}.json","w"))
