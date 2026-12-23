#!/usr/bin/env python3
"""Mission029: clean unit-finger OTA sizing, flicker/mismatch WL budget,
finger-based cell estimates. Offline arithmetic only, 0 sims.
Labels: [M] from deck, [E] estimate, [P] proposal, [U] unknown."""
import json, math
# name, count, orig W,L,m, clean fingers(m) with Wunit=10, clean L
devs=[
 ("Xmtail tail",1,10,2,8, 8,2),
 ("Xmp1/2 input",2,10,1.8,13, 14,2),
 ("Xmnf1/2 fold",2,11.1803,8.8325,11, 11,8),
 ("Xmnc1/2 ncascode",2,11.1803,4.4721,4, 4,4),
 ("Xmpref/out pmirror",2,11.1803,2.2361,6, 6,2),
 ("Xmpc1/2 pcascode",2,11.1803,4.4721,24, 24,4),
]
rows=[]; tot_o=tot_c=0
for name,n,w,l,m,cm,cl in devs:
    ow, cw = w*m, 10*cm
    o_wl, c_wl = ow*l, cw*cl
    tot_o+=n*o_wl; tot_c+=n*c_wl
    rows.append(dict(name=name,count=n,orig_W=round(ow,1),orig_L=l,orig_WL=round(o_wl,1),
        orig_ratio=round(ow/l,2),clean_fingers=cm,clean_W=cw,clean_L=cl,clean_WL=c_wl,
        clean_ratio=cw/cl,ratio_dev_pct=round(100*(cw/cl)/(ow/l)-100,1),
        flicker_psd_change_dB=round(10*math.log10(o_wl/c_wl),2),
        sigma_change_pct=round(100*(math.sqrt(o_wl/c_wl)-1),1)))
print(f"{'device':22} {'orig W/L':>14} {'clean fingers':>16} {'ratio dev%':>10} {'WL orig->clean':>16} {'flicker dB':>10} {'sigma%':>7}")
for r in rows:
    print(f"{r['name']:22} {r['orig_W']:>6}/{r['orig_L']:<7} {r['clean_fingers']:>3}x10/{r['clean_L']:<8} {r['ratio_dev_pct']:>10} {r['orig_WL']:>7}->{r['clean_WL']:<7} {r['flicker_psd_change_dB']:>10} {r['sigma_change_pct']:>7}")
print("core gate orig",round(tot_o,1),"clean",tot_c)

# Flicker contributor ranking: shares from Policy-C evidence in summary
# input 47-52%, fold 33-37%, mirror 11-12% [M prior]; use midpoints normalised
shares={"input":49.5,"fold":35.0,"mirror_load":11.5,"other_cascode_tail":4.0}
s=sum(shares.values()); shares={k:100*v/s for k,v in shares.items()}
print("\nflicker shares %",{k:round(v,1) for k,v in shares.items()})
# shrink scenarios: halve WL of fold and/or pcascode mirror
def scen(name, fold_factor, mirror_factor):
    tot=shares["input"]+shares["fold"]/fold_factor+shares["mirror_load"]/mirror_factor+shares["other_cascode_tail"]
    print(f"{name}: flicker PSD x{tot/100:.3f} ({10*math.log10(tot/100):+.2f} dB), voltage x{math.sqrt(tot/100):.3f}; "
          f"fold sigma x{1/math.sqrt(fold_factor):.2f}, mirror sigma x{1/math.sqrt(mirror_factor):.2f}")
scen("A clean only (no shrink)",1,1)
scen("B fold fingers 11->6",0.5,1)
scen("C fold 12->6 + pcascode 24->12",0.5,0.5)
scen("D fold 11->3 (pre-x4 size)",0.25,1)
print("If chopping suppresses flicker below white noise, B/C penalty applies only to residual (chop ripple/offset), not in-band flicker [E/U - needs chopped-noise sim, BLOCKED].")

# Finger-based cell estimate [E]: finger pitch_x = L+2.0um (S/D contact+spacing),
# row height = Wunit 10 + 4 (contact/tap rows)=14um, +2 dummy fingers/array,
# guard/tap strip 3um each side. Rows folded to keep width <= ~140um.
def cell(name, fingers_total, L):
    pitch=L+2.0; cols=fingers_total+2
    rows_n=math.ceil(cols*pitch/140); cols_per=math.ceil(cols/rows_n)
    w=cols_per*pitch+6; h=rows_n*14+6
    return dict(name=name,fingers=fingers_total,L=L,pitch=pitch,rows=rows_n,w_um=round(w,1),h_um=h,area_um2=round(w*h))
cells=[cell("input pair ABBA",28,2),cell("fold pair",22,8),cell("ncascode pair",8,4),
       cell("pmirror",12,2),cell("pcascode",48,4),cell("tail",8,2)]
print("\ncell estimates [E pitch=L+2, row h=14, +2 dummies, 3um guard/side]")
tot=0
for c in cells: print(c); tot+=c["area_um2"]
print("OTA core cells total um2",tot," (excl switches/clamps/trim/routing channels)")
json.dump(dict(rows=rows,gate_orig=round(tot_o,1),gate_clean=tot_c,shares=shares,cells=cells,cell_total=tot),
          open(__file__.rsplit('/',1)[0]+"/sizing029.json","w"),indent=1)
