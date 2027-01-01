#!/usr/bin/env python3
"""Mission170 cautious density-fill candidate at assembly level.
Adapted Mission141 policy; routing frozen so routed metal is keepout,
no routing reserve/BLK. Dummy datatype4 only, top cell only.
Usage: fill167.py in.gds out.gds [capmk_dcomp_keepout_um]"""
import json, re, sys
import klayout.db as db
src, out = sys.argv[1], sys.argv[2]
CAPKO = float(sys.argv[3]) if len(sys.argv)>3 else 3.0
ly=db.Layout(); ly.read(src); top=ly.top_cell(); top.name="ANALOG170F"
LAY=dict(COMP=(22,0),NWELL=(21,0),LVPWELL=(204,0),POLY=(30,0),RES_MK=(110,5),
 CAP_MK=(117,5),DIODE_MK=(115,5),BJT_MK=(127,5),LVS_BJT=(118,5),FUSE=(75,0),
 M1=(34,0),M2=(36,0),M3=(42,0),M4=(46,0),M5=(81,0),
 DCOMP=(22,4),DPOLY=(30,4),DM1=(34,4),DM2=(36,4),DM3=(42,4),DM4=(46,4),DM5=(81,4))
def region(name):
    li=ly.find_layer(*LAY[name])
    if li is None: return db.Region()
    r=db.Region(); r.insert(top.begin_shapes_rec(li)); return r.merged()
def sized(r,um): return r.sized(int(round(um*1000))) if not r.is_empty() else r
R={n:region(n) for n in LAY}
bb=top.bbox(); area=bb.width()*bb.height()/1e6
frame=db.Region(db.Box(3000,2000,2445500,842200))
CLOCK_RE=re.compile(r'(CLK|PHI|CHBR|CHN|CHI|CHV|_CH|CH_|BG_ck|BG_ph|BG_bch|BG_sch|COMP_CLK)',re.I)
SENS_RE=re.compile(r'(VREF|VCM|VIN|INP|_PAD|NB_|PB_|POR_|BO_VALID|BG_ib|BG_ic)',re.I)
lab=db.Region(); nclk=nsens=0
for li in ly.layer_indexes():
    if ly.get_info(li).datatype!=10: continue
    for s in top.each_shape(li):
        if not s.is_text(): continue
        nm=s.text.string; rad=None
        if CLOCK_RE.search(nm): rad=10.0; nclk+=1
        elif SENS_RE.search(nm): rad=7.0; nsens+=1
        if rad:
            p=s.text.trans.disp; r=int(rad*1000)
            lab.insert(db.Box(p.x-r,p.y-r,p.x+r,p.y+r))
lab=lab.merged()
clockzone=db.Region(db.Box(1027100,310100,1465000,432600))
# Mission169 CLK bias generator keepout (all dummy layers)
lab.insert(db.Box(1039000,310300,1130000,332000)); lab=lab.merged()
def tiles(allowed,tile,pitch,skew,origin,tag):
    fc=ly.create_cell(f"F170_T_{tag}"); li=ly.layer(999,0); t=int(tile*1000)
    fc.shapes(li).insert(db.Box(0,0,t,t))
    holder=ly.create_cell(f"F170_H_{tag}")
    holder.fill_region(allowed,fc.cell_index(),db.Box(0,0,t,t),
        db.Vector(int(pitch*1000),int(skew*1000)),db.Vector(int(skew*1000),int(pitch*1000)),
        db.Point(int(origin[0]*1000),int(origin[1]*1000)))
    pts=sorted([(i.trans.disp.x/1000,i.trans.disp.y/1000) for i in holder.each_inst()],key=lambda q:(q[1],q[0]))
    ly.delete_cell(holder.cell_index()); ly.delete_cell(fc.cell_index()); return pts
def insert(layer,pts,tile):
    li=ly.layer(*LAY[layer]); t=int(tile*1000)
    for x,y in pts:
        xi,yi=int(round(x*1000)),int(round(y*1000))
        top.shapes(li).insert(db.Box(xi,yi,xi+t,yi+t))
def coverage():
    cov={}
    for nm,ls in dict(COMP=['COMP','DCOMP'],POLY=['POLY','DPOLY'],M1=['M1','DM1'],
      M2=['M2','DM2'],M3=['M3','DM3'],M4=['M4','DM4'],M5=['M5','DM5']).items():
        cov[nm]=round(100*sum(region(l).area() for l in ls)/1e6/area,2)
    return cov
info=dict(bbox_um=[bb.left/1000,bb.bottom/1000,bb.right/1000,bb.top/1000],area_um2=round(area),
 cov_before=coverage(),clock_labels=nclk,sens_labels=nsens,capmk_dcomp_keepout=CAPKO,fill={})
# DCOMP all
ko=db.Region()
for n,um in [('COMP',4.0),('POLY',2.0),('RES_MK',4.0),('CAP_MK',CAPKO),
             ('DIODE_MK',3.0),('BJT_MK',3.0),('LVS_BJT',3.0)]:
    if um>0: ko+=sized(R[n],um)
for n in ('NWELL','LVPWELL'):
    if not R[n].is_empty(): ko+=sized(R[n],2.0)-sized(R[n],-2.0)
allowed=frame-ko.merged()-lab
comp_pts=tiles(allowed,4.0,6.8,1.45,(3,2),'C'); insert('DCOMP',comp_pts,4.0)
info['fill']['DCOMP']=len(comp_pts)
# DPOLY covering DCOMP subset, subsample to 15.5%
ko=db.Region()
for n,um in [('COMP',4.5),('POLY',6.5),('RES_MK',21.0),('CAP_MK',6.0),('M1',3.0),('M2',3.0)]:
    ko+=sized(R[n],um)
for n in ('NWELL','LVPWELL'):
    if not R[n].is_empty(): ko+=sized(R[n],2.0)-sized(R[n],-2.0)
ko=ko.merged()+lab
cand=[]
for x,y in comp_pts:
    px,py=x-1,y-1
    if px<3 or py<2 or px+6>2445.5 or py+6>842.2: continue
    tr=db.Region(db.Box(int(px*1000),int(py*1000),int((px+6)*1000),int((py+6)*1000)))
    if (tr&ko).is_empty(): cand.append((px,py))
spaced=[]
for p in cand:
    if all(abs(p[0]-q[0])>=7.2 or abs(p[1]-q[1])>=7.2 for q in spaced): spaced.append(p)
need=0.155*area-info['cov_before']['POLY']/100*area
n=min(len(spaced),max(0,int(need/36)+1))
poly_pts=[spaced[int(i*len(spaced)/n)] for i in range(n)] if n and n<len(spaced) else spaced[:n]
insert('DPOLY',poly_pts,6.0); info['fill']['DPOLY']=dict(tiles=len(poly_pts),candidates=len(spaced))
# DM1-5 all tiles, clock zone stricter
metals=['M1','M2','M3','M4','M5']
for i,m in enumerate(metals):
    def mko(same,adj):
        k=sized(R[m],same)
        if i>0: k+=sized(R[metals[i-1]],adj)
        if i<4: k+=sized(R[metals[i+1]],adj)
        if m=='M1': k+=sized(R['POLY'],1.5)
        k+=sized(R['FUSE'],6.0)+sized(R['CAP_MK'],2.0)+sized(R['RES_MK'],2.0)
        return k.merged()
    allowed=frame-mko(2.5,0.5)-(clockzone&mko(3.5,1.0))-lab
    pts=tiles(allowed,2.6,4.2,0.9,(3+0.9*i,2+0.9*i),m)
    insert('D'+m,pts,2.6); info['fill']['D'+m]=len(pts)
info['cov_after']=coverage()
ov={}
for i,m in enumerate(metals):
    f=region('D'+m); tot=0.0
    for j in (i-1,i+1):
        if 0<=j<5: tot+=(f&R[metals[j]]).area()/1e6
    ov[m]=round(tot,2)
info['adjacent_overlap_um2']=ov
ly.write(out); print(json.dumps(info,indent=1))
open(out+'.json','w').write(json.dumps(info,indent=1))
