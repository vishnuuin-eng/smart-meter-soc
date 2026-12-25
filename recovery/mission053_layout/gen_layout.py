#!/usr/bin/env python3
"""Mission053 unit-finger analog layout generator (GF180MCU, klayout.db).
Assumptions labelled in checkpoint: mission044/048/049/052 checkpoints were
not found on disk; block definitions reconstructed from MEMORY.md missions
036-039 (FC-mid OTA) + task names (I_merge_GH, comparator, bandgap casc22,
bias-gen). Production HOLD."""
import json, os
import klayout.db as db

OUT = os.path.dirname(os.path.abspath(__file__))
L = {"comp":(22,0),"nwell":(21,0),"dualgate":(55,0),"poly2":(30,0),
     "nplus":(32,0),"pplus":(31,0),"contact":(33,0),"metal1":(34,0),
     "via1":(35,0),"metal2":(36,0),"via2":(38,0),"metal3":(42,0),
     "metal2_label":(36,10),"metal3_label":(42,10),"pr_bndry":(0,0),
     "guard_ring_mk":(167,5)}
PITCH=2.6; WUNIT=4.0; ISLAND=2.0
rects=[]  # for SVG: (block, layer, x1,y1,x2,y2)
nets_rail={}  # (block,net)->rail length um (M2) for cap-PEX

def abba(n, a, b):
    seq=[]; pat=[a,b,b,a]
    for i in range(n): seq.append(pat[i%4])
    return seq

# Row: dict(name,typ,L,source, fingers=[(gate,drain),...])
def row(name,typ,Lch,source,pairs): return dict(name=name,typ=typ,L=Lch,source=source,fingers=pairs)
def pairs_abba(n,gate_a,gate_b,drain_a,drain_b):
    g=abba(n,gate_a,gate_b); d=abba(n,drain_a,drain_b); return list(zip(g,d))
def pairs_same(n,gate,drain): return [(gate,drain)]*n

BLOCKS = {
"OTA_I_merge_GH":[
 row("pmir","p",0.6,"vdd",pairs_abba(8,"vb_p","vb_p","pc_sl","pc_sr")),
 row("pcas","p",0.6,("pc_sl","pc_sr"),pairs_abba(16,"vbc_p","vbc_p","out","out_d")), # src approx: see note
 row("in","n",1.0,"tail_n",pairs_abba(10,"in_p","in_n","fold_l","fold_r")),
 row("fold","n",0.8,"vss",pairs_abba(8,"vb_n","vb_n","fold_l","fold_r")),
 row("ncasc","n",0.6,("fold_l","fold_r"),pairs_abba(6,"vbc_n","vbc_n","out","out_d")),
 row("aux_gh","n",0.8,"vss",pairs_abba(4,"aux_gh","aux_gh","fold_l","fold_r")),
 row("tail","n",0.8,"vss",pairs_same(6,"vb_tail","tail_n")),
],
"COMPARATOR":[
 row("pload","p",0.6,"vdd",pairs_abba(8,"vb_cmp","vb_cmp","cmp_l","cmp_r")),
 row("in","n",1.0,"tail_c",pairs_abba(8,"in_p","in_n","cmp_l","cmp_r")),
 row("latch_p","p",0.5,"vdd",pairs_abba(8,"cmp_r","cmp_l","cmp_l","cmp_r")),
 row("latch_n","n",0.5,"vss",pairs_abba(8,"cmp_r","cmp_l","cmp_l","cmp_r")),
 row("tail","n",0.8,"vss",pairs_same(4,"vb_tail","tail_c")),
],
"BANDGAP_casc22":[
 row("pmir22","p",1.0,"vdd",pairs_abba(22,"vb_bg","vb_bg","bg_pc_l","bg_pc_r")),
 row("pcas22","p",0.6,("bg_pc_l","bg_pc_r"),pairs_abba(22,"vbc_bg","vbc_bg","bg_out","bg_d")),
 row("ncas22","n",0.6,("bg_nc_l","bg_nc_r"),pairs_abba(22,"vbc_bgn","vbc_bgn","bg_out","bg_d")),
 row("nmir22","n",1.0,"vss",pairs_abba(22,"vb_bgn","vb_bgn","bg_nc_l","bg_nc_r")),
 row("startup","n",0.5,"vss",pairs_same(4,"startup_en","vb_bg")),
],
"BIASGEN_unitfinger":[
 row("pmir","p",1.0,"vdd",[( "vbias",d) for d in
     ["ib_ref","ib1","ib2","ib4","ib4","ib2","ib1","ib_ref",
      "ib_ref","ib1","ib2","ib4","ib4","ib2","ib1","ib_ref"]]),
 row("pcas","p",0.6,["ib_ref","ib1","ib2","ib4"]*4,[("vbc_bias",d) for d in
     ["ib_ref_c","ib1_c","ib2_c","ib4_c"]*4]),
 row("nmir","n",1.0,"vss",pairs_abba(8,"vbias_n","vbias_n","ibn_l","ibn_r")),
],
}
# NOTE pcas/ncasc/bias pcas source rail is single net in layout (left branch);
# right-branch source separation is a retained LVS/schematic mismatch risk,
# recorded honestly in checkpoint (aux routing slice, not closed).

class Builder:
    def __init__(self,layout,cell,block):
        self.ly=layout; self.cell=cell; self.block=block
        self.li={k:layout.layer(*v) for k,v in L.items()}
    def box(self,layer,x1,y1,x2,y2):
        self.cell.shapes(self.li[layer]).insert(db.Box(int(round(x1*1000)),int(round(y1*1000)),int(round(x2*1000)),int(round(y2*1000))))
        rects.append((self.block,layer,x1,y1,x2,y2))
    def text(self,layer,s,x,y):
        self.cell.shapes(self.li[layer]).insert(db.Text(s,int(round(x*1000)),int(round(y*1000))))
    def contact(self,x,y,pad="metal1"):
        self.box("contact",x-0.13,y-0.13,x+0.13,y+0.13)
        self.box(pad,x-0.25,y-0.25,x+0.25,y+0.25)
    def via(self,x,y,vl,lo,hi):
        self.box(vl,x-0.14,y-0.14,x+0.14,y+0.14)
        self.box(lo,x-0.27,y-0.27,x+0.27,y+0.27)
        self.box(hi,x-0.27,y-0.27,x+0.27,y+0.27)

def build_block(layout,name,rows):
    cell=layout.create_cell(name); b=Builder(layout,cell,name)
    maxn=max(len(r["fingers"]) for r in rows)
    # collect nets for M3 stitch trunks (inter-row connectivity)
    def src_list(r):
        src=r["source"]
        if isinstance(src,tuple): return abba(len(r["fingers"]),src[0],src[1])
        if isinstance(src,list): return src
        return [src]*len(r["fingers"])
    allnets=[]
    for r in rows:
        for net in src_list(r)+[g for g,_ in r["fingers"]]+[d for _,d in r["fingers"]]:
            if net not in allnets: allnets.append(net)
    finger_w=(maxn+1)*PITCH+6.0
    trunk_x={net:finger_w+1.0+0.9*i for i,net in enumerate(allnets)}
    width=finger_w+2.0+0.9*len(allnets)
    y=5.0; row_info=[]
    for r in rows:
        n=len(r["fingers"]); x0=3.0+PITCH  # first finger centre (dummy at 3.0)
        # rails: source below, drains then gates above
        drain_nets=sorted(set(d for _,d in r["fingers"]))
        gate_nets=sorted(set(g for g,_ in r["fingers"]))
        slist=src_list(r); src_nets=sorted(set(slist))
        src_y={net:y-1.6-0.9*i for i,net in enumerate(src_nets)}
        drain_y={net:y+WUNIT+1.6+0.9*i for i,net in enumerate(drain_nets)}
        gate_y={net:y+WUNIT+1.6+0.9*(len(drain_nets)+i) for i,net in enumerate(gate_nets)}
        dummy_y=y+WUNIT+1.6+0.9*(len(drain_nets)+len(gate_nets))
        top=dummy_y+0.8
        # well / implant
        if r["typ"]=="p":
            b.box("nwell",x0-2.6,y-1.0,x0+(n-1)*PITCH+2.6,y+WUNIT+1.0)
            b.box("pplus",x0-1.7,y-0.35,x0+(n-1)*PITCH+1.7,y+WUNIT+0.35)
        else:
            b.box("nplus",x0-1.7,y-0.35,x0+(n-1)*PITCH+1.7,y+WUNIT+0.35)
        b.box("dualgate",x0-1.7,y-0.35,x0+(n-1)*PITCH+1.7,y+WUNIT+0.35)
        # rails M2 + labels
        rail_x1,x2r=x0-PITCH-1.4,x0+(n-1)*PITCH+1.6
        for net,ry in list(src_y.items())+list(drain_y.items())+list(gate_y.items())+[(slist[0],dummy_y)]:
            xe=trunk_x[net]+0.4
            b.box("metal2",rail_x1,ry-0.2,xe,ry+0.2)
            b.text("metal2_label",net,rail_x1+0.3,ry)
            b.via(trunk_x[net],ry,"via2","metal2","metal3")
            nets_rail[(name,net)]=nets_rail.get((name,net),0)+(xe-rail_x1)
        # fingers + dummies
        allf=[(None,None)]+r["fingers"]+[(None,None)]
        for i,(gate,drain) in enumerate(allf):
            cx=x0+(i-1)*PITCH; dummy = gate is None
            b.box("comp",cx-ISLAND/2,y,cx+ISLAND/2,y+WUNIT)
            b.box("poly2",cx-r["L"]/2,y-0.6,cx+r["L"]/2,y+WUNIT+0.6)
            # S contact left, D right
            b.contact(cx-0.7,y+WUNIT/2); b.contact(cx+0.7,y+WUNIT/2)
            sy = src_y[slist[0]] if dummy else src_y[slist[i-1]]
            b.box("metal1",cx-0.7-0.17,sy,cx-0.7+0.17,y+WUNIT/2)
            b.via(cx-0.7,sy,"via1","metal1","metal2")
            dy = sy if dummy else drain_y[drain]
            # D stub up (dummy: tie drain to source rail via stub down instead)
            if dummy:
                b.box("metal1",cx+0.7-0.17,sy,cx+0.7+0.17,y+WUNIT/2)
                b.via(cx+0.7,sy,"via1","metal1","metal2")
                gy=sy
            else:
                b.box("metal1",cx+0.7-0.17,y+WUNIT/2,cx+0.7+0.17,dy)
                b.via(cx+0.7,dy,"via1","metal1","metal2")
                gy=gate_y[gate]
            # gate contact on poly extension + stub
            b.contact(cx,y+WUNIT+0.3)
            if dummy:
                b.box("metal1",cx-0.17,y+WUNIT+0.3,cx+0.17,dummy_y)
                b.via(cx,dummy_y,"via1","metal1","metal2")
            else:
                b.box("metal1",cx-0.17,y+WUNIT+0.3,cx+0.17,gy)
                b.via(cx,gy,"via1","metal1","metal2")
        row_info.append(dict(row=r["name"],typ=r["typ"],L=r["L"],fingers=n,
                             W_total_um=n*WUNIT,y=y,top=top))
        y=top+5.2
    height=y+2.0
    # guard ring (comp+nplus+M1, tied vss label)
    gx1,gy1,gx2,gy2=0.8,0.8,width-0.8,height-0.8
    b.box("guard_ring_mk",gx1,gy1,gx2,gy2)
    for (x1,y1,x2,y2) in [(gx1,gy1,gx2,gy1+0.6),(gx1,gy2-0.6,gx2,gy2),
                          (gx1,gy1,gx1+0.6,gy2),(gx2-0.6,gy1,gx2,gy2)]:
        b.box("comp",x1,y1,x2,y2); b.box("nplus",x1-0.2,y1-0.2,x2+0.2,y2+0.2)
        b.box("metal1",x1,y1,x2,y2)
    x=gx1+1.0
    while x<gx2-0.5:
        b.box("contact",x-0.13,gy1+0.17,x+0.13,gy1+0.43)
        b.box("contact",x-0.13,gy2-0.43,x+0.13,gy2-0.17); x+=1.2
    b.text("metal2_label","vss",gx1+0.3,gy1+0.3)
    b.box("pr_bndry",0,0,width,height)
    aux_top={"vdd":height-1.8,"vss":height-3.0,"aux_gh":height-1.8}
    for net,tx in trunk_x.items():
        top_y=aux_top[net] if (name=="OTA_I_merge_GH" and net=="aux_gh") else height-3.8
        b.box("metal3",tx-0.2,2.0,tx+0.2,top_y)
        b.text("metal3_label",net,tx,height-4.2)
    # aux M3 trunks (OTA: G/H merge bridge; others: supply trunks)
    ty=height-1.8
    if name=="OTA_I_merge_GH":
        for i,net in enumerate(["aux_G","aux_H"]):
            yy=ty-1.2*i
            b.box("metal3",2.0,yy-0.25,width-2.0,yy+0.25)
            b.text("metal3_label","aux_gh",2.3,yy)
            nets_rail[(name,"aux_gh")]=nets_rail.get((name,"aux_gh"),0)+(width-4.0)
        # merge bridge joining G and H trunks (the I_merge_GH slice)
        b.box("metal3",width/2-0.4,ty-1.2,width/2+0.4,ty)
        b.via(width/2,ty,"via2","metal2","metal3")
        b.box("metal2",width/2-0.2,ty-0.2,width/2+0.2,ty+0.2)
    else:
        pass  # vdd/vss stitch trunks are the supply trunks
    return cell,dict(block=name,width_um=width,height_um=height,
                     area_um2=width*height,rows=row_info)

def main():
    layout=db.Layout(); layout.dbu=0.001
    infos=[]
    for name,rows in BLOCKS.items():
        _,info=build_block(layout,name,rows); infos.append(info)
        # per-block GDS
        one=db.Layout(); one.dbu=0.001
        build_block(one,name,rows)
        one.write(os.path.join(OUT,name+".gds"))
    layout.write(os.path.join(OUT,"mission053_all.gds"))
    # intended schematic netlist (device counts from rows; bulk vdd/vss)
    with open(os.path.join(OUT,"intended_netlist.spice"),"w") as f:
        f.write("* Mission053 intended devices (unit finger W=4u) - ASSUMED schematic, see checkpoint\n")
        for name,rows in BLOCKS.items():
            f.write(f".subckt {name} vdd vss\n")
            for r in rows:
                src=r["source"]
                slist=(abba(len(r["fingers"]),src[0],src[1]) if isinstance(src,tuple)
                       else src if isinstance(src,list) else [src]*len(r["fingers"]))
                for i,(g,d) in enumerate(r["fingers"]):
                    bulk="vdd" if r["typ"]=="p" else "vss"
                    model="pfet_03v3" if r["typ"]=="p" else "nfet_03v3"
                    f.write(f"X{r['name']}_{i} {d} {g} {slist[i]} {bulk} {model} w=4u l={r['L']}u\n")
            f.write(".ends\n")
    json.dump(dict(blocks=infos,rail_lengths_um={f"{k[0]}:{k[1]}":v for k,v in nets_rail.items()}),
              open(os.path.join(OUT,"layout_info.json"),"w"),indent=1)
    json.dump(rects,open(os.path.join(OUT,"rects.json"),"w"))
    for i in infos: print(i["block"],f"{i['width_um']:.1f}x{i['height_um']:.1f}um",f"{i['area_um2']:.0f}um2")
if __name__=="__main__": main()
