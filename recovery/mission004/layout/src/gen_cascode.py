#!/usr/bin/env python3
"""MISSION004 layout: wide-swing cascode 1:4 NMOS mirror, GF180MCU.

Selected electrical candidate WS_L1p5_W40 (mission004/cascode_elec):
bottom unit W40/L1.5, cascode unit W40/L1.5, ref=1 unit, out=4 units,
Vb diode generator W10/L1.5. Layout unit finger = real PCell
gf180mcu::nfet_03v3 W=10u L=1.5u, so each W40 unit = 4 fingers:
BR (bottom ref) 4, BO (bottom out) 16, CR (cascode ref) 4,
CO (cascode out) 16, GEN (Vb diode) 1, dummy D 4. Total 45 PCells.

Single-row common-centroid: DD + half(20) + GEN + mirror(half) + DD,
pitch 5um. Mirror symmetry => every type centroid = centre index 22
(asserted). Half = [BO CO BR BO CO][BO CO CR BO CO] x2 pattern blocks
(BO8 CO8 BR2 CR2 per half). Bottom/cascode fingers interleaved in the
same row (same environment); mid nodes MIDR/MIDO are metal3 buses.

Nets: BR D=MIDR G=TOP S=VSS; BO D=MIDO G=TOP S=VSS;
CR D=TOP G=VB S=MIDR; CO D=OUT G=VB S=MIDO; GEN D=G=VB S=VSS;
dummy D=G=S=VSS; all guard/body VSS. Pins TOP OUT VB VSS
(Iref injected into TOP, Igen into VB).
Routing as mission003/layout gen_mirror.py: metal1 straps, m2c via1,
metal2 stubs crossing guard strip, metal3 buses, m3c via to bus.
Strap x-centres from flat-mag readback (probe + first run): PCell anchor
is left-edge fixed, so at L=1.5 device centre = placement+1.70 (not +1.95
as at L=2; polycontact 1.015..2.385). Drain ndiffc centre +0.69, source
+2.71, gate +1.70, guard side +3.40, y centre 5.75. First run with +0.25
shift shorted D-G via gate metal piece at 0.96..1.015 (all nets VB).
Coordinates um; Magic box units lambda = 0.05um.
"""
import json, os, sys

HALF = ["BO","CO","BR","BO","CO","BO","CO","CR","BO","CO",
        "BO","CO","BR","BO","CO","BO","CO","CR","BO","CO"]
SEQ = ["D","D"] + HALF + ["GEN"] + HALF[::-1] + ["D","D"]
assert len(SEQ) == 45
COUNTS = {k: SEQ.count(k) for k in ["BR","BO","CR","CO","GEN","D"]}
assert COUNTS == {"BR":4,"BO":16,"CR":4,"CO":16,"GEN":1,"D":4}, COUNTS
PITCH = 5.0
W_UM, L_UM = 10.0, 1.5
XMAX = (len(SEQ)-1)*PITCH + 5.0          # 225.0
BUS = {"VSS":13.0,"MIDR":14.2,"MIDO":15.4,"TOP":16.6,"VB":17.8,"OUT":19.0}
NETS = {  # kind -> (drain, gate, source)
    "BR": ("MIDR","TOP","VSS"), "BO": ("MIDO","TOP","VSS"),
    "CR": ("TOP","VB","MIDR"),  "CO": ("OUT","VB","MIDO"),
    "GEN": ("VB","VB","VSS"),   "D": ("VSS","VSS","VSS"),
}
MUTATIONS = {
    "nominal": "no defect",
    "X1_missing_via": "omit m3c via on first CO drain stub (1 of 16 out cascode fingers open)",
    "X2_wrong_net": "first BO drain via lands on MIDR bus instead of MIDO",
    "X3_short": "metal3 bridge shorting OUT bus to VB bus",
    "X4_floating_dummy": "omit dummy D/G/S stubs (dummy terminals float)",
    "X5_broken_guard": "omit all guard-ring/body tie stubs (body net floats)",
}

def lam(v):
    n = round(v*20)
    assert abs(n/20 - v) < 1e-9, v
    return n

class Gen:
    def __init__(self, variant):
        self.variant = variant; self.tcl = []; self.rects = []
    def paint(self, layer, x0, y0, x1, y1, net="", tag=""):
        self.tcl.append(f"box {lam(x0)} {lam(y0)} {lam(x1)} {lam(y1)}")
        self.tcl.append(f"paint {layer}")
        self.rects.append(dict(layer=layer,x0=x0,y0=y0,x1=x1,y1=y1,net=net,tag=tag))
    def stub(self, cx, y0, net, tag, via=True, bus=None):
        bus = bus or net; by = BUS[bus]
        self.paint("metal1", cx-0.2, y0, cx+0.2, 11.3, net, tag+"_m1")
        self.paint("metal1", cx-0.25, 10.8, cx+0.25, 11.3, net, tag+"_m1pad")
        self.paint("m2c", cx-0.15, 10.9, cx+0.15, 11.2, net, tag+"_via1")
        self.paint("metal2", cx-0.2, 10.8, cx+0.2, by+0.3, net, tag)
        self.paint("metal2", cx-0.25, 10.8, cx+0.25, 11.3, net, tag+"_m2pad")
        self.paint("metal2", cx-0.25, by-0.3, cx+0.25, by+0.3, net, tag+"_pad")
        if via:
            self.paint("m3c", cx-0.15, by-0.15, cx+0.15, by+0.15, net, tag+"_via")

def centroids():
    out = {}
    for k in ["BR","BO","CR","CO","GEN","D"]:
        idx = [i for i,c in enumerate(SEQ) if c == k]
        out[k] = dict(indices=idx, mean_index=sum(idx)/len(idx),
                      centroid_x_um=sum(idx)/len(idx)*PITCH + 1.70)
    for k in ["BR","BO","CR","CO","GEN","D"]:
        assert out[k]["mean_index"] == 22.0, (k, out[k])
    return out

def build(variant):
    cent = centroids()
    g = Gen(variant)
    cell = "ws_cascode_1to4" if variant == "nominal" else f"mut_{variant}"
    t = g.tcl
    t.append(f"load {cell}")
    for i, kind in enumerate(SEQ):
        x = i*PITCH
        t.append(f"box {lam(x)} 0 {lam(x)+10} 10")
        t.append(f"magic::gencell gf180mcu::nfet_03v3 u{i}_{kind} -spice "
                 f"w {W_UM:g}u l {L_UM:g}u m 1 nf 1 doports 0")
    t.append("select top cell"); t.append("expand")
    for net, by in BUS.items():
        g.paint("metal3", -2.0, by-0.3, XMAX, by+0.3, net, "bus")
    seen = {}
    for i, kind in enumerate(SEQ):
        x = i*PITCH
        idx = seen.get(kind, 0); seen[kind] = idx+1
        dn, gn, sn = NETS[kind]
        floating_dummy = variant == "X4_floating_dummy" and kind == "D"
        # L1.5 straps: drain contact 0.575..0.805, source 2.595..2.825,
        # polycontact 1.015..2.385 (flat readback, centre +1.70)
        g.paint("metal1", x+0.55, 0.7, x+0.85, 10.8, dn, f"u{i}_dstrap")
        g.paint("metal1", x+2.55, 0.7, x+2.85, 10.8, sn, f"u{i}_sstrap")
        g.paint("metal1", x+1.10, 10.9, x+2.30, 11.2, gn, f"u{i}_gstrap")
        if not floating_dummy:
            via = not (variant == "X1_missing_via" and kind == "CO" and idx == 0)
            bus = dn
            if variant == "X2_wrong_net" and kind == "BO" and idx == 0:
                bus = "MIDR"
            g.stub(x+0.70, 10.5, dn, f"u{i}_dstub", via=via, bus=bus)
            g.stub(x+1.70, 11.2, gn, f"u{i}_gstub")
            g.stub(x+2.70, 10.5, sn, f"u{i}_sstub")
        if variant != "X5_broken_guard":
            g.stub(x+3.40, 10.9, "VSS", f"u{i}_guard")
    if variant == "X3_short":
        g.paint("metal3", 10.0, BUS["VB"], 10.6, BUS["OUT"], "SHORT", "short_bridge")
    for net in ["TOP","OUT","VB","VSS"]:
        t.append(f"box {lam(-1.5)} {lam(BUS[net])} {lam(-1.5)} {lam(BUS[net])}")
        t.append(f"label {net}"); t.append("port make")
    for net in ["MIDR","MIDO"]:  # internal labels: name extracted nets
        t.append(f"box {lam(-1.5)} {lam(BUS[net])} {lam(-1.5)} {lam(BUS[net])}")
        t.append(f"label {net}")
    t += ["select top cell", "expand", "drc check", "drc count",
          f'puts "RESULT {variant} DRC_DONE"',
          "foreach c [cellname list allcells] { "
          "if {[string match nfet_* $c]} { load $c; save } }",
          f"load {cell}", "save",
          f"load {cell}", "select top cell", "expand",
          "extract all",
          "ext2spice lvs", f"ext2spice -o {cell}_hier.spice",
          f"flatten {cell}_flat",
          f"load {cell}_flat", "select top cell", "expand", "drc check", "drc count",
          f'puts "RESULT {variant} FLAT_DRC_DONE"',
          "save", f"gds write {cell}.gds",
          "extract all",
          f"ext2spice -o {cell}_pex.spice",
          "ext2spice lvs", f"ext2spice -o {cell}_lvs.spice",
          f'puts "RESULT {variant} DONE"', "quit -noprompt"]
    model = dict(variant=variant, cell=cell, seq=SEQ, pitch_um=PITCH,
                 finger=dict(w_um=W_UM, l_um=L_UM, device="nfet_03v3"),
                 unit_w_um=40.0, counts=COUNTS, buses=BUS, rects=g.rects,
                 centroids=cent, bbox_um=[-2.0,-0.3,XMAX,19.3],
                 bbox_area_um2=(XMAX+2.0)*19.6)
    return "\n".join(t)+"\n", model

def schematic():
    lines = ["* MISSION004 golden: wide-swing cascode 1:4, W40/L1.5 units "
             "(4x W10/L1.5 fingers), Vb diode W10/L1.5, dummies all-VSS",
             ".subckt ws_cascode_1to4 TOP OUT VB VSS"]
    for kind in ["BR","BO","CR","CO","GEN","D"]:
        dn, gn, sn = NETS[kind]
        for i in range(1, COUNTS[kind]+1):
            lines.append(f"X{kind}{i} {dn} {gn} {sn} VSS nfet_03v3 w=10u l=1.5u m=1 par=1")
    lines.append(".ends")
    return "\n".join(lines)+"\n"

if __name__ == "__main__":
    outdir = sys.argv[1]; os.makedirs(outdir, exist_ok=True)
    models = {}
    for v in MUTATIONS:
        tcl, model = build(v)
        open(os.path.join(outdir, f"gen_{v}.tcl"), "w").write(tcl)
        models[v] = model
    json.dump(models, open(os.path.join(outdir, "model.json"), "w"), indent=1)
    open(os.path.join(outdir, "schematic.spice"), "w").write(schematic())
    print("generated", list(MUTATIONS), "counts", COUNTS)
