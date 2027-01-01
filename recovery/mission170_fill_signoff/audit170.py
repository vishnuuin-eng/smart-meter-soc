#!/usr/bin/env python3
"""Mission170 audits: dummy coupling proximity, EM/IR estimate, die density residual, DCF.1a locations."""
import json, re, collections
import klayout.db as db
ly=db.Layout(); ly.read("analog170_fill.gds"); top=ly.top_cell()
def region(l,d):
    li=ly.find_layer(l,d)
    if li is None: return db.Region()
    r=db.Region(); r.insert(top.begin_shapes_rec(li)); return r.merged()
geom=json.load(open("../mission163_rebuild_lvs/geometry163.json"))
LAY={0:46,1:81,2:42}
def net_region(net):
    out={}
    for gl,g in LAY.items():
        r=db.Region()
        for x in geom["rects"]:
            n="AVDD" if x["net"]=="AVDD_AFE" else x["net"]
            if n==net and x["layer"]==gl:
                r.insert(db.Box(int(x["x1"]*1000),int(x["y1"]*1000),int(x["x2"]*1000),int(x["y2"]*1000)))
        out[g]=r.merged()
    return out
res={}
# dummy coupling: dummy metal area within sized band of VREF/VCM route rects, per dummy layer
for net in ("VREF","VCM"):
    nr=net_region(net); res[net]={}
    for dl in (34,36,42,46,81):
        dum=region(dl,4); entry={}
        for band in (2.0,5.0):
            zone=db.Region()
            for g,r in nr.items(): zone+=r.sized(int(band*1000))
            entry[f"dummy_area_within_{band}um"]=round((dum&zone.merged()).area()/1e6,1)
        # adjacent-layer overlap with this net
        ov=0
        for g,r in nr.items():
            if abs([34,36,42,46,81].index(dl)-[34,36,42,46,81].index(g))==1:
                ov+=(dum&r).area()/1e6
        entry["adjacent_overlap_um2"]=round(ov,2)
        res[net][f"DM{dl}"]=entry
# clock label proximity: dummy metal tiles within 10um of clock labels (keepout should give 0 in frame)
clk=re.compile(r'(CLK|PHI|CHBR|CHN|CHI|CHV)',re.I)
pts=[]
for li in ly.layer_indexes():
    if ly.get_info(li).datatype!=10: continue
    for s in top.each_shape(li):
        if s.is_text() and clk.search(s.text.string):
            p=s.text.trans.disp; pts.append((p.x,p.y))
zone=db.Region()
for x,y in pts: zone.insert(db.Box(x-10000,y-10000,x+10000,y+10000))
res["clock_labels"]=len(pts)
res["dummy_metal_area_within_10um_clock_labels"]={f"DM{dl}":round((region(dl,4)&zone.merged()).area()/1e6,1) for dl in (34,36,42,46,81)}
# EM/IR estimate: supply trunks 1.0um wide; currents [E]
# sheet R estimates GF180: M3/M4 ~0.08, M5(11K) ~0.03 ohm/sq [E, foundry table owed]
I_total=1.45+0.257+0.05+0.02  # mA AFE+BG+CLK+BIAS/POR
segs=[("AVDD south M3 x187-1434 w1.0",1246,1.0,0.08),("AVDD south M5 x1434-2436 w1.0",1003,1.0,0.03),
      ("AVSS south M5 x1440-2438 w1.0",998,1.0,0.03),("AVDD riser M4 x1429 y28-325 w1.0",298,1.0,0.08)]
res["em_ir"]={"I_total_mA_est":round(I_total,3),
 "segments":[{"name":n,"R_ohm_est":round(l/w*rs,1),"IR_mV_at_full_I_est":round(l/w*rs*I_total,2),
              "J_mA_per_um_width":round(I_total/w,2)} for n,l,w,rs in segs],
 "note":"single-end feed worst case; multi-pad feed divides current; sheet-R/EM limits foundry-table owed"}
# die density residual
cov=dict(COMP=30.49,POLY=15.5,M1=9.46,M2=7.36,M3=11.13,M4=20.8,M5=18.6)
target=dict(COMP=25,POLY=14,M1=30,M2=30,M3=30,M4=30,M5=30)
A_env=2.107718; A_die=10.89; A_rest=A_die-A_env
res["die_density"]={k:{"assembly_pct":cov[k],"deck_target_pct":target[k],
  "rest_of_die_avg_needed_pct":round((target[k]*A_die-cov[k]*A_env)/A_rest,1)} for k in cov}
# DCF.1a locations from lyrdb
txt=open("drc170fill.lyrdb").read(); locs=[]
for it in re.findall(r"<item>(.*?)</item>",txt,re.S):
    if "DCF.1a" not in it: continue
    v=re.search(r"<value>([^<]+)</value>",it)
    nums=[float(x) for x in re.findall(r"-?\d+\.\d+",v.group(1))] if v else []
    if len(nums)>=2: locs.append((round(nums[0],0),round(nums[1],0)))
res["dcf1a_count"]=len(locs); res["dcf1a_first_points"]=locs[:39]
print(json.dumps(res,indent=1)); open("audit170.json","w").write(json.dumps(res,indent=1))
