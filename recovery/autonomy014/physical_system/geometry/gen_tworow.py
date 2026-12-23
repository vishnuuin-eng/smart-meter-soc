#!/usr/bin/env python3
"""MISSION005 two-row compact cascode 1:4, reuse mission004 generator style.
23 cols x 2 rows, pitch 4.6um, row0 normal, row1 upsidedown (flipped),
shared 6 metal3 buses between rows (y13..19). Rotational pair symmetry:
slot (col,row) and (22-col,1-row) same type => every type centroid =
grid centre exactly. GEN centre row0, extra dummy centre row1 (D=5, 46 dev).
Spacing fixes vs single-row foundry M1.2a/M2.2a: stub pads 0.44/0.40 wide,
gate strap x+1.35..2.05, drain strap x+0.40..1.00, source x+2.35..2.90
(cover PCell contact-frame pieces, gaps >=0.25um)."""
import json,os,sys
PAIRS=["D","BO","CO","BO","CO","BR","BO","CO","CR","BO","CO",
       "BO","CO","BR","BO","CO","CR","BO","CO","BO","CO","D"]
assert len(PAIRS)==22
from collections import Counter
assert Counter(PAIRS)=={"D":2,"BO":8,"CO":8,"BR":2,"CR":2},Counter(PAIRS)
# grid[row][col]
grid=[[None]*23,[None]*23]
grid[0][11]="GEN"; grid[1][11]="D"
for i,k in enumerate(PAIRS):
    col=i if i<11 else i+1
    grid[0][col]=k; grid[1][22-col]=k
COUNTS=dict(Counter(c for r in grid for c in r))
assert COUNTS=={"BR":4,"BO":16,"CR":4,"CO":16,"GEN":1,"D":5},COUNTS
PITCH=float(sys.argv[2]) if len(sys.argv)>2 else 4.6
BUS={"VSS":13.0,"MIDR":14.2,"MIDO":15.4,"TOP":16.6,"VB":17.8,"OUT":19.0}
NETS={"BR":("MIDR","TOP","VSS"),"BO":("MIDO","TOP","VSS"),"CR":("TOP","VB","MIDR"),
      "CO":("OUT","VB","MIDO"),"GEN":("VB","VB","VSS"),"D":("VSS","VSS","VSS")}
XMAX=22*PITCH+5.0
def lam(v):
    n=round(v*20); assert abs(n/20-v)<1e-9,v; return n
class Gen:
    def __init__(self): self.tcl=[];self.rects=[]
    def paint(self,layer,x0,y0,x1,y1,net="",tag=""):
        if y0>y1: y0,y1=y1,y0
        self.tcl += [f"box {lam(x0)} {lam(y0)} {lam(x1)} {lam(y1)}",f"paint {layer}"]
        self.rects.append(dict(layer=layer,x0=x0,y0=y0,x1=x1,y1=y1,net=net,tag=tag))
    def stub(self,cx,row,net,tag,kind='g'):
        by=BUS[net]
        # drain/source pads offset away from gate frame strips (M1.2a v2)
        px0,px1=(cx-0.20,cx+0.15) if kind=='d' else (cx-0.15,cx+0.20) if kind=='s' else (cx-0.20,cx+0.20)
        if kind in 'ds':
            if row==0: pad_y0,pad_y1,via_y=10.15,10.65,10.4; m2_y0,m2_y1=10.15,by+0.3
            else: pad_y0,pad_y1,via_y=21.35,21.85,21.6; m2_y0,m2_y1=by-0.3,21.85
        elif kind=='guard':
            if row==0: pad_y0,pad_y1,via_y=10.75,11.15,10.95; m2_y0,m2_y1=10.75,by+0.3
            else: pad_y0,pad_y1,via_y=20.85,21.25,21.05; m2_y0,m2_y1=by-0.3,21.25
        else:
            if row==0: pad_y0,pad_y1,via_y=10.75,11.15,10.95; m2_y0,m2_y1=10.75,by+0.3
            else: pad_y0,pad_y1,via_y=20.85,21.25,21.05; m2_y0,m2_y1=by-0.3,21.4
        self.paint("metal1",px0,pad_y0,px1,pad_y1,net,tag+"_m1pad")
        self.paint("m2c",cx-0.15,via_y-0.15,cx+0.15,via_y+0.15,net,tag+"_via1")
        if row==0:
            self.paint("metal2",cx-0.2,m2_y0,cx+0.2,m2_y1,net,tag)
            self.paint("metal2",cx-0.2,by-0.3,cx+0.2,by+0.3,net,tag+"_pad")
            self.paint("m3c",cx-0.15,by-0.15,cx+0.15,by+0.15,net,tag+"_via")
        else:  # row1 on metal4: same-x metal2 tracks would short row0 stubs
            self.paint("metal2",cx-0.2,pad_y0,cx+0.2,pad_y1,net,tag+"_m2pad")
            self.paint("m3c",cx-0.15,via_y-0.15,cx+0.15,via_y+0.15,net,tag+"_via2")
            self.paint("metal3",cx-0.2,pad_y0,cx+0.2,pad_y1,net,tag+"_m3pad")
            self.paint("via3",cx-0.15,via_y-0.15,cx+0.15,via_y+0.15,net,tag+"_via3")
            self.paint("metal4",cx-0.2,by-0.3,cx+0.2,pad_y1,net,tag)
            self.paint("metal4",cx-0.2,by-0.3,cx+0.2,by+0.3,net,tag+"_pad")
            self.paint("via3",cx-0.15,by-0.15,cx+0.15,by+0.15,net,tag+"_via")
def centroids():
    out={}
    for k in COUNTS:
        pts=[(c*PITCH+1.7, 5.75 if r==0 else 26.25) for r in range(2) for c in range(23) if grid[r][c]==k]
        out[k]=dict(n=len(pts),cx=sum(p[0] for p in pts)/len(pts),cy=sum(p[1] for p in pts)/len(pts))
    return out
def build():
    g=Gen(); t=g.tcl; cell="ws_cascode_2row"
    t.append(f"load {cell}")
    for r in range(2):
        for c in range(23):
            x=c*PITCH; y=0 if r==0 else 20.5
            t.append(f"box {lam(x)} {lam(y)} {lam(x)+10} {lam(y)+10}")
            t.append(f"magic::gencell gf180mcu::nfet_03v3 u{r}_{c}_{grid[r][c]} -spice w 10u l 1.5u m 1 nf 1 doports 0")
            if r==1:
                t.append(f"select cell u{r}_{c}_{grid[r][c]}"); t.append("upsidedown")
    t += ["select top cell","expand"]
    for net,by in BUS.items(): g.paint("metal3",-2.0,by-0.3,XMAX,by+0.3,net,"bus")
    for r in range(2):
        for c in range(23):
            kind=grid[r][c]; x=c*PITCH; dn,gn,sn=NETS[kind]
            sy0,sy1=(0.85,10.65) if r==0 else (21.35,31.15)
            gy0,gy1=(10.9,11.15) if r==0 else (20.85,21.1)
            g.paint("metal1",x+0.40,sy0,x+1.00,sy1,dn,f"u{r}_{c}_dstrap")
            g.paint("metal1",x+2.35,sy0,x+2.90,sy1,sn,f"u{r}_{c}_sstrap")
            g.paint("metal1",x+1.50,gy0,x+1.90,gy1,gn,f"u{r}_{c}_gstrap")
            g.stub(x+0.70,r,dn,f"u{r}_{c}_dstub","d")
            g.stub(x+1.70,r,gn,f"u{r}_{c}_gstub")
            g.stub(x+2.70,r,sn,f"u{r}_{c}_sstub","s")
            g.stub(x+3.40,r,"VSS",f"u{r}_{c}_guard","guard")
    for net in ["TOP","OUT","VB","VSS"]:
        t += [f"box {lam(-1.5)} {lam(BUS[net])} {lam(-1.5)} {lam(BUS[net])}",f"label {net}","port make"]
    for net in ["MIDR","MIDO"]:
        t += [f"box {lam(-1.5)} {lam(BUS[net])} {lam(-1.5)} {lam(BUS[net])}",f"label {net}"]
    t += ["select top cell","expand","drc check","drc count",'puts "RESULT 2row DRC_DONE"',
          "foreach c [cellname list allcells] { if {[string match nfet_* $c]} { load $c; save } }",
          f"load {cell}","save",f"load {cell}","select top cell","expand","extract all",
          "ext2spice lvs",f"ext2spice -o {cell}_hier.spice",f"flatten {cell}_flat",
          f"load {cell}_flat","select top cell","expand","drc check","drc count",
          'puts "RESULT 2row FLAT_DRC_DONE"',"save",f"gds write {cell}.gds","extract all",
          f"ext2spice -o {cell}_pex.spice","ext2spice lvs",f"ext2spice -o {cell}_lvs.spice",
          'puts "RESULT 2row DONE"',"quit -noprompt"]
    bbox=[-2.0,-0.3,XMAX,32.6]
    model=dict(cell=cell,grid=grid,pitch_um=PITCH,counts=COUNTS,buses=BUS,rects=g.rects,
               centroids=centroids(),bbox_um=bbox,bbox_area_um2=(bbox[2]-bbox[0])*(bbox[3]-bbox[1]))
    return "\n".join(t)+"\n",model
def schematic():
    lines=["* MISSION005 two-row golden ws cascode 1:4 (D=5)",".subckt ws_cascode_2row TOP OUT VB VSS"]
    for k in ["BR","BO","CR","CO","GEN","D"]:
        dn,gn,sn=NETS[k]
        for i in range(1,COUNTS[k]+1): lines.append(f"X{k}{i} {dn} {gn} {sn} VSS nfet_03v3 w=10u l=1.5u m=1 par=1")
    lines.append(".ends"); return "\n".join(lines)+"\n"
if __name__=="__main__":
    out=sys.argv[1]; os.makedirs(out,exist_ok=True)
    tcl,model=build()
    open(os.path.join(out,"gen_2row.tcl"),"w").write(tcl)
    json.dump(model,open(os.path.join(out,"model_2row.json"),"w"),indent=1)
    open(os.path.join(out,"schematic_2row.spice"),"w").write(schematic())
    print("2row pitch",PITCH,"bbox",model["bbox_um"],"area",round(model["bbox_area_um2"],1),"centroids",model["centroids"])
