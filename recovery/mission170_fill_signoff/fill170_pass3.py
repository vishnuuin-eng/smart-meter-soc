#!/usr/bin/env python3
"""Pass3: second offset DCOMP grid, deck-minimum keepouts, expanded frame."""
import json,re,sys
import klayout.db as db
src,out=sys.argv[1],sys.argv[2]
ly=db.Layout(); ly.read(src); top=ly.top_cell()
LAY=dict(COMP=(22,0),NWELL=(21,0),LVPWELL=(204,0),POLY=(30,0),RES_MK=(110,5),
 DIODE_MK=(115,5),BJT_MK=(127,5),LVS_BJT=(118,5),DCOMP=(22,4))
def region(name):
    li=ly.find_layer(*LAY[name])
    if li is None: return db.Region()
    r=db.Region(); r.insert(top.begin_shapes_rec(li)); return r.merged()
def sized(r,um): return r.sized(int(round(um*1000))) if not r.is_empty() else r
R={n:region(n) for n in LAY}
CLOCK_RE=re.compile(r'(CLK|PHI|CHBR|CHN|CHI|CHV|_CH|CH_|BG_ck|BG_ph|BG_bch|BG_sch|COMP_CLK)',re.I)
SENS_RE=re.compile(r'(VREF|VCM|VIN|INP|_PAD|NB_|PB_|POR_|BO_VALID|BG_ib|BG_ic)',re.I)
lab=db.Region()
for li in ly.layer_indexes():
    if ly.get_info(li).datatype!=10: continue
    for s in top.each_shape(li):
        if not s.is_text(): continue
        nm=s.text.string; rad=10.0 if CLOCK_RE.search(nm) else 7.0 if SENS_RE.search(nm) else None
        if rad:
            p=s.text.trans.disp; r=int(rad*1000); lab.insert(db.Box(p.x-r,p.y-r,p.x+r,p.y+r))
lab.insert(db.Box(1039000,310300,1130000,332000))
ko=db.Region()
for n,um in [('COMP',3.5),('POLY',1.5),('RES_MK',3.5),('DIODE_MK',1.5),('BJT_MK',1.5),('LVS_BJT',1.5),('DCOMP',1.9)]:
    ko+=sized(R[n],um)
for n in ('NWELL','LVPWELL'):
    if not R[n].is_empty(): ko+=sized(R[n],1.5)-sized(R[n],-1.5)
frame=db.Region(db.Box(500,-14000,2448000,844700))
allowed=frame-ko.merged()-lab.merged()
fc=ly.create_cell("F170_T3"); li=ly.layer(999,0); fc.shapes(li).insert(db.Box(0,0,4000,4000))
holder=ly.create_cell("F170_H3")
holder.fill_region(allowed,fc.cell_index(),db.Box(0,0,4000,4000),
 db.Vector(6800,1450),db.Vector(1450,6800),db.Point(6400,5400))
pts=[(i.trans.disp.x,i.trans.disp.y) for i in holder.each_inst()]
ly.delete_cell(holder.cell_index()); ly.delete_cell(fc.cell_index())
li=ly.layer(22,4)
for x,y in pts: top.shapes(li).insert(db.Box(x,y,x+4000,y+4000))
bb=top.bbox(); area=bb.width()*bb.height()/1e6
comp=region('COMP').area()/1e6+region('DCOMP').area()/1e6
print(json.dumps(dict(pass3_dcomp_tiles=len(pts),comp_pct=round(100*comp/area,2))))
ly.write(out)
