#!/usr/bin/env python3
"""Mission053 verification: DRC subset (klayout.db Region checks),
density, LayoutToNetlist extraction (LVS-lite), cap-PEX estimate, SVG.
Foundry Ruby DRC/LVS decks NOT_RUN: klayout binary needs libQt5Core.so.5
(absent after VM reset); recorded honestly, not claimed as foundry pass."""
import json, os, collections
import klayout.db as db
OUT=os.path.dirname(os.path.abspath(__file__))
LAYERS={"comp":(22,0),"poly2":(30,0),"contact":(33,0),"metal1":(34,0),
        "via1":(35,0),"metal2":(36,0),"via2":(38,0),"metal3":(42,0),
        "nwell":(21,0),"nplus":(32,0),"pplus":(31,0)}
# assumed GF180 subset rules (um): width, space
RULES={"comp":(0.22,0.28),"poly2":(0.18,0.24),"contact":(0.22,0.25),
       "metal1":(0.23,0.23),"via1":(0.26,0.26),"metal2":(0.28,0.28),
       "via2":(0.26,0.26),"metal3":(0.28,0.28)}
BLOCKS=["OTA_I_merge_GH","COMPARATOR","BANDGAP_casc22","BIASGEN_unitfinger"]
info=json.load(open(os.path.join(OUT,"layout_info.json")))
areas={b["block"]:(b["width_um"],b["height_um"]) for b in info["blocks"]}

def region(layout,cell,name):
    li=layout.layer(*LAYERS[name])
    return db.Region(cell.begin_shapes_rec(li))

results={}
for blk in BLOCKS:
    ly=db.Layout(); ly.read(os.path.join(OUT,blk+".gds"))
    cell=ly.cell(blk); W,H=areas[blk]; res={"drc_subset":{},"density":{}}
    for name,(w,s) in RULES.items():
        reg=region(ly,cell,name); reg.merge()
        wc=reg.width_check(int(w*1000)); sc=reg.space_check(int(s*1000))
        res["drc_subset"][name]=dict(width_viol=len(list(wc.each())),
                                     space_viol=len(list(sc.each())),
                                     rule_w=w,rule_s=s)
    for name in ["comp","poly2","metal1","metal2","metal3"]:
        reg=region(ly,cell,name); reg.merge()
        a=reg.area()*1e-6  # dbu^2 -> um2
        res["density"][name]=dict(area_um2=round(a,1),pct=round(100*a/(W*H),2))
    # 30um window hotspot (grid step 10um) for comp/poly
    for name in ["comp","poly2"]:
        reg=region(ly,cell,name); reg.merge(); worst=0
        x=0
        while x<W:
            y=0
            while y<H:
                win=db.Region(db.Box(int(x*1000),int(y*1000),int((x+30)*1000),int((y+30)*1000)))
                inter=reg & win; worst=max(worst,inter.area()*1e-6/900*100); y+=10
            x+=10
        res["density"][name]["win30_max_pct"]=round(worst,2)
    # ---- LayoutToNetlist extraction ----
    l2n=db.LayoutToNetlist(db.RecursiveShapeIterator(ly,cell,[]))
    regs={}
    for name in LAYERS:
        regs[name]=l2n.make_layer(ly.layer(*LAYERS[name]),name)
    lab2=l2n.make_text_layer(ly.layer(36,10),"metal2_label")
    lab3=l2n.make_text_layer(ly.layer(42,10),"metal3_label")
    gate=regs["comp"] & regs["poly2"]; sd=regs["comp"] - regs["poly2"]
    for n in ["metal1","metal2","metal3","contact","via1","via2"]:
        l2n.connect(regs[n])
    l2n.connect(regs["contact"],regs["metal1"]); l2n.connect(regs["contact"],sd)
    l2n.connect(regs["contact"],regs["poly2"])
    l2n.connect(regs["via1"],regs["metal1"]); l2n.connect(regs["via1"],regs["metal2"])
    l2n.connect(regs["via2"],regs["metal2"]); l2n.connect(regs["via2"],regs["metal3"])
    l2n.connect(regs["metal2"],lab2); l2n.connect(regs["metal3"],lab3)
    l2n.connect(gate); l2n.connect(sd)
    l2n.connect(gate,regs["poly2"])
    ext=db.DeviceExtractorMOS3Transistor("mos")
    l2n.extract_devices(ext,{"G":gate,"SD":sd})
    l2n.extract_netlist()
    nl=l2n.netlist(); circ=list(nl.each_circuit())[0]
    devs=list(circ.each_device()); nets=list(circ.each_net())
    named=sorted(n.name for n in nets if n.name)
    res["lvs_lite"]=dict(extracted_devices=len(devs),extracted_nets=len(nets),
                         named_nets=named,
                         note="MOS3 extraction, bulk not extracted; compare vs intended count in checkpoint")
    # cap-PEX estimate: area densities assumed fF/um2 M1 .05 M2 .04 M3 .03 + fringe .02 fF/um perim
    pex={}
    for name,cd in [("metal1",0.05),("metal2",0.04),("metal3",0.03)]:
        reg=region(ly,cell,name); reg.merge()
        a=reg.area()*1e-6; per=sum(p.perimeter()*1e-3 for p in reg.each())
        pex[name]=round(a*cd+per*0.02,2)
    res["cap_pex_fF_total_by_layer"]=pex
    res["cap_pex_fF_sum"]=round(sum(pex.values()),2)
    results[blk]=res
    print(blk,"DRCviol",sum(v["width_viol"]+v["space_viol"] for v in res["drc_subset"].values()),
          "comp%",res["density"]["comp"]["pct"],"win30",res["density"]["comp"]["win30_max_pct"],
          "poly%",res["density"]["poly2"]["pct"],
          "dev",res["lvs_lite"]["extracted_devices"],"nets",res["lvs_lite"]["extracted_nets"],
          "pex_fF",res["cap_pex_fF_sum"])
json.dump(results,open(os.path.join(OUT,"verify_results.json"),"w"),indent=1)

# ---- no-fill SVG screenshots from rects.json ----
rects=json.load(open(os.path.join(OUT,"rects.json")))
COLORS={"comp":"#2ca02c","poly2":"#d62728","metal1":"#1f77b4","metal2":"#9467bd",
        "metal3":"#ff7f0e","contact":"#000000","via1":"#000000","via2":"#000000",
        "nwell":"#bcbd22","nplus":"#17becf","pplus":"#e377c2"}
for blk in BLOCKS:
    W,H=areas[blk]; sc=8
    parts=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{W*sc:.0f}" height="{H*sc+30:.0f}">',
           f'<rect width="100%" height="100%" fill="white"/>',
           f'<text x="4" y="16" font-family="monospace" font-size="13">{blk} no-fill (outline only) {W:.0f}x{H:.0f}um mission053</text>']
    for b,layer,x1,y1,x2,y2 in rects:
        if b!=blk or layer not in COLORS: continue
        parts.append(f'<rect x="{x1*sc:.1f}" y="{20+(H-y2)*sc:.1f}" width="{max((x2-x1)*sc,0.6):.1f}" '
                     f'height="{max((y2-y1)*sc,0.6):.1f}" fill="none" stroke="{COLORS[layer]}" stroke-width="0.5"/>')
    parts.append("</svg>")
    open(os.path.join(OUT,blk+"_nofill.svg"),"w").write("\n".join(parts))
print("SVG written")
