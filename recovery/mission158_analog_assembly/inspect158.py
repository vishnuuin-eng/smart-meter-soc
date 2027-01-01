import klayout.db as db, os, json
HOME=os.path.expanduser("~")
REC=f"{HOME}/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery"
BLOCKS={
 "BG":(f"{REC}/mission140_bg_shield/bg140_x2.gds",f"{REC}/mission140_bg_shield/bg140_x2_augmented.spice"),
 "LDO":(f"{REC}/mission150_caps/ldo_bias/ldo150.gds",f"{REC}/mission150_caps/ldo_bias/ldo150_augmented.spice"),
 "PGA":(f"{REC}/mission150_caps/pga/pga150.gds",f"{REC}/mission150_caps/pga/pga150_augmented.spice"),
 "INT1":(f"{REC}/mission134b_pga_adc/int1/int1_134.gds",f"{REC}/mission134b_pga_adc/int1/int1_134_augmented.spice"),
 "INT2":(f"{REC}/mission134b_pga_adc/int2/int2_134.gds",f"{REC}/mission134b_pga_adc/int2/int2_134_augmented.spice"),
 "COMP":(f"{REC}/mission134b_pga_adc/comp/comp134.gds",f"{REC}/mission134b_pga_adc/comp/comp134_augmented.spice"),
 "POR":(f"{REC}/mission134c_shared_floorplan/por/por134.gds",f"{REC}/mission134c_shared_floorplan/por/por134_augmented.spice"),
 "BIAS":(f"{REC}/mission150_caps/ldo_bias/bias150.gds",f"{REC}/mission150_caps/ldo_bias/bias150_augmented.spice"),
 "CLK":(f"{REC}/mission134c_shared_floorplan/clock/clk134.gds",f"{REC}/mission134c_shared_floorplan/clock/clk134_augmented.spice"),
}
for k,(gds,sp) in BLOCKS.items():
    ly=db.Layout(); ly.read(gds); top=ly.top_cell(); bb=top.bbox()
    labels={}
    for li in ly.layer_indexes():
        info=ly.get_info(li)
        if info.datatype!=10: continue
        for sh in top.shapes(li):
            if sh.is_text():
                p=sh.text_trans.disp
                labels.setdefault(sh.text_string,[]).append((info.layer,p.x/1000,p.y/1000))
    ports=None
    for ln in open(sp):
        if ln.startswith(".subckt"): ports=ln.split()[2:]; break
    print(k,top.name,[bb.left/1000,bb.bottom/1000,bb.right/1000,bb.top/1000],
          "w",round((bb.right-bb.left)/1000,2),"h",round((bb.top-bb.bottom)/1000,2))
    print(" ports",ports)
    for p in ports:
        print("  ",p,labels.get(p) or labels.get(p.upper()) or labels.get(p.lower()))
    extra=[x for x in labels if x.lower() not in [q.lower() for q in ports]]
    if extra: print("  extra labels",extra[:20])

print("\n=== M4 trunk at label (top-cell shapes only) ===")
for k,(gds,sp) in BLOCKS.items():
    ly=db.Layout(); ly.read(gds); top=ly.top_cell()
    li=ly.layer(46,0); shapes=[]
    for sh in top.shapes(li):
        b=sh.bbox(); shapes.append((b.left/1000,b.bottom/1000,b.right/1000,b.top/1000))
    print(k,"top M4 shapes",len(shapes))
    # east spine: shapes with right edge near bbox right
    bb=top.bbox()
    east=[s for s in shapes if s[2]>bb.right/1000-25]
    for s in sorted(east)[:40]: print("  ",[round(v,2) for v in s])
