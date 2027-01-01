#!/usr/bin/env python3
"""Mission160 manual ECO: A* connect 3 open terminals on Mission159 geometry.
Obstacles = block bboxes + other-net top rects expanded by lw/2+clearance.
Shields (AVSS) may be crossed only if recorded/removed (shield-gap editing).
Output eco160.json with rects/vias/removed_shields."""
import json, os, heapq, math
import numpy as np
HERE=os.path.dirname(os.path.abspath(__file__))
M159=os.path.join(HERE,"..","mission159_analog_assembly")
g=json.load(open(f"{M159}/geometry159.json")); route=json.load(open(f"{M159}/route159.json"))
rects=[dict(r) for r in g["rects"]]; placements=route["placements"]
PITCH=0.4; X0,Y0=-30.0,-30.0; NX=int((2580-X0)/PITCH); NY=int((900-Y0)/PITCH)
def cell(x,y): return (int(round((x-X0)/PITCH)),int(round((y-Y0)/PITCH)))
def xy(c): return (X0+c[0]*PITCH,Y0+c[1]*PITCH)
def mark(blocked,L,x1,y1,x2,y2,exp):
    cx1=max(0,math.ceil((x1-exp-X0)/PITCH-1e-9)); cx2=min(NX-1,math.floor((x2+exp-X0)/PITCH+1e-9))
    cy1=max(0,math.ceil((y1-exp-Y0)/PITCH-1e-9)); cy2=min(NY-1,math.floor((y2+exp-Y0)/PITCH+1e-9))
    if cx2>=cx1 and cy2>=cy1: blocked[L][cy1:cy2+1,cx1:cx2+1]=True

def astar(net,widths,clears,starts,goals,allow_shield_cross=False):
    blocked=[np.zeros((NY,NX),bool) for _ in range(3)]
    shieldmask=[np.zeros((NY,NX),bool) for _ in range(3)]
    for bb in placements.values():
        for L in range(3): mark(blocked,L,bb[0],bb[1],bb[2],bb[3],widths[L]/2+clears[L])
    for r in rects:
        if r["net"]==net: continue
        ee=widths[r["layer"]]/2+clears[r["layer"]]
        if allow_shield_cross and r.get("kind")=="shield":
            mark(shieldmask,r["layer"],r["x1"],r["y1"],r["x2"],r["y2"],ee)
        else:
            mark(blocked,r["layer"],r["x1"],r["y1"],r["x2"],r["y2"],ee)
    # via-pad landing mask: M4 pad 0.56 at any layer transition must clear other-net M4
    viablocked=np.zeros((NY,NX),bool)
    for r in rects:
        if r["net"]==net or r["layer"]!=0: continue
        mark([viablocked],0,r["x1"],r["y1"],r["x2"],r["y2"],0.28+0.32)
    goalset=set()
    for (x,y,L) in goals:
        c=cell(x,y); goalset.add((c[0],c[1],L))
    for (x,y,L) in starts+goals:  # unblock terminal cells
        c=cell(x,y); blocked[L][max(0,c[1]-1):c[1]+2,max(0,c[0]-1):c[0]+2]=False
    # heuristic target: nearest goal approx via centroid of goal bbox
    gx=[g_[0] for g_ in goalset]; gy=[g_[1] for g_ in goalset]
    def h(cx,cy):
        dx=max(min(gx)-cx,0,cx-max(gx)); dy=max(min(gy)-cy,0,cy-max(gy)); return dx+dy
    openh=[]; came={}; gs={}
    for (x,y,L) in starts:
        c=cell(x,y); s=(c[0],c[1],L); gs[s]=0; heapq.heappush(openh,(h(c[0],c[1]),0,s))
    lcost=[1.2,1.0,1.4]; found=None; exp=0
    while openh:
        f,gc,u=heapq.heappop(openh)
        if gc>gs.get(u,1e18): continue
        exp+=1
        if u in goalset: found=u; break
        if exp>3000000: break
        cx,cy,L=u
        for dx,dy,dL,cost in [(1,0,L,lcost[L]),(-1,0,L,lcost[L]),(0,1,L,lcost[L]),(0,-1,L,lcost[L]),
                              (0,0,(L+1)%3,8),(0,0,(L+2)%3,8)]:
            v=(cx+dx,cy+dy,dL)
            if not(0<=v[0]<NX and 0<=v[1]<NY): continue
            if blocked[dL][v[1],v[0]]: continue
            if dL!=L and viablocked[v[1],v[0]]: continue
            c2=cost+(60 if shieldmask[dL][v[1],v[0]] else 0)
            ng=gc+c2
            if ng<gs.get(v,1e18):
                gs[v]=ng; came[v]=u
                heapq.heappush(openh,(ng+h(v[0],v[1]),ng,v))
    print(net,"expansions",exp,"found",found)
    if not found: return None
    path=[found]
    while path[-1] in came: path.append(came[path[-1]])
    path.reverse()
    # simplify collinear
    pts=[]
    for (cx,cy,L) in path:
        x,y=xy((cx,cy))
        if pts and pts[-1][2]==L and len(pts)>=2 and pts[-2][2]==L and \
           (pts[-1][0]-pts[-2][0])*(y-pts[-1][1])==(pts[-1][1]-pts[-2][1])*(x-pts[-1][0]):
            pts[-1]=(x,y,L)
        else: pts.append((x,y,L))
    return pts

def path_to_rects(net,widths,pts):
    out=[]; vias=[]
    for a,b in zip(pts,pts[1:]):
        if a[2]!=b[2]:
            vias.append([net,round(a[0],3),round(a[1],3),"via4" if set((a[2],b[2]))=={0,1} else "via3"])
            for L in (a[2],b[2]):
                w=widths[L]
                out.append(dict(net=net,layer=L,x1=a[0]-max(w,0.56)/2,y1=a[1]-max(w,0.56)/2,
                                x2=a[0]+max(w,0.56)/2,y2=a[1]+max(w,0.56)/2,kind="eco_viapad"))
            continue
        w=widths[a[2]]
        out.append(dict(net=net,layer=a[2],x1=min(a[0],b[0])-w/2,y1=min(a[1],b[1])-w/2,
                        x2=max(a[0],b[0])+w/2,y2=max(a[1],b[1])+w/2,kind="eco_route"))
    return out,vias

eco_rects=[]; eco_vias=[]; removed=[]
# 1) CHI: INT1_I.out stub end -> INT2_I stubjog line y=718.4
pts=astar("CHI_INT1_INT2",[0.36,0.52,0.36],[0.32,0.46,0.32],
          [(621.8,370.4,1)],[(x,718.4,1) for x in range(480,676,4)],
          allow_shield_cross=True)
print("CHI pts",pts)
if pts:
    r,v=path_to_rects("CHI_INT1_INT2",[0.36,0.52,0.36],pts); eco_rects+=r; eco_vias+=v; rects+=r
# 2) AVSS LDO.vss stub -> AVSS tree (route rects)
avss_goals=[]
for r in rects:
    if r["net"]=="AVSS" and r.get("kind")=="route":
        avss_goals.append(((r["x1"]+r["x2"])/2,(r["y1"]+r["y2"])/2,r["layer"]))
for wdt in (1.0,0.8,0.6):
    pts=astar("AVSS",[wdt,wdt,wdt],[0.32,0.46,0.32],
              [(1440.4,y,1) for y in (30,50,70,81)],avss_goals)
    print("AVSS-LDO width",wdt,"pts",pts)
    if pts:
        r,v=path_to_rects("AVSS",[wdt]*3,pts); eco_rects+=r; eco_vias+=v; rects+=r; break
# 3) AVSS east interface relocated x2448 (east of AVDD trunk end 2436.2) -> tree
avss_goals=[]
for r in rects:
    if r["net"]=="AVSS" and r.get("kind") in ("route","eco_route"):
        avss_goals.append(((r["x1"]+r["x2"])/2,(r["y1"]+r["y2"])/2,r["layer"]))
for wdt in (1.0,0.8,0.6):
    pts=astar("AVSS",[wdt,wdt,wdt],[0.32,0.46,0.32],
              [(2448.0,-14.8,1)],avss_goals)
    print("AVSS-east width",wdt,"pts",pts)
    if pts:
        r,v=path_to_rects("AVSS",[wdt]*3,pts); eco_rects+=r; eco_vias+=v; rects+=r; break
# shield conflicts with eco rects (other net)
for sh in [r for r in rects if r.get("kind")=="shield"]:
    if any(e["net"]!="AVSS" and e["layer"]==sh["layer"] and
           min(e["x2"],sh["x2"])-max(e["x1"],sh["x1"])>0 and
           min(e["y2"],sh["y2"])-max(e["y1"],sh["y1"])>0 for e in eco_rects):
        removed.append(sh)
print("eco rects",len(eco_rects),"vias",len(eco_vias),"shields_to_remove",len(removed))
json.dump(dict(eco_rects=eco_rects,eco_vias=eco_vias,removed_shields=removed),
          open(f"{HERE}/eco160.json","w"),indent=1)
