#!/usr/bin/env python3
"""MISSION003 slice C correction: GF180 matched NMOS mirror, Wtot=60u/side.

Generator emits Magic Tcl. Each unit is a real gf180mcu::nfet_03v3 PCell
W=10u L=2u. Sequence D A B B A A B B A A B B A D (common-centroid in x,
end dummies; A idx 1,4,5,8,9,12 and B idx 2,3,6,7,10,11 both mean 6.5,
centroid x=40.95um -- asserted in build()). A=reference (diode), B=output,
each 6 units in parallel => Wtot=60u/2u per side, 1:1. Supersedes the
Wtot=20u version (Vgs=1.043V, Vov~373mV at 100uA, failing slice-B Vov
target; W20 evidence preserved in results_w20/). Slice B chose W50/L2
(Vov=223mV, err +1.13%, Rout=723k at Vout=1.65V); W60 is the unit-array
realisation at/above that width.
Routing: metal1 straps/stubs, metal2 buses (VSS/IOUT/IREF), m2c vias.
Dummy D/G/S + every guard-ring/body tied to VSS. Pins IREF IOUT VSS.
Mutations D006..D011 are single deliberate defects (see MUTATIONS).
Coordinates um; Magic box units are lambda = 0.05um (20 lambda/um).
"""
import json, os, sys

SEQ = list("DABBAABBAABBAD")
assert len(SEQ) == 14 and SEQ.count("A") == 6 and SEQ.count("B") == 6
XMAX = (len(SEQ) - 1) * 6.0 + 5.0   # bus east end: 83.0um (was 35.0 for 6 units)
PITCH = 6.0
W_UM, L_UM = 10.0, 2.0
BUS = {"VSS": 13.0, "IOUT": 14.2, "IREF": 15.4}   # bus centre y
MUTATIONS = {
    "nominal": "no defect",
    "D006_missing_contact": "omit via1 (m2c) contact on first A drain stub (drain open); strap omission alone was NOT detected (PCell end pads + stub still connect) -- measured",
    "D007_missing_via": "omit m2c via on first B drain stub (IOUT open for that unit)",
    "D008_floating_dummy": "omit dummy D/G/S stubs (dummy terminals float)",
    "D009_broken_guard": "omit all guard-ring/body tie stubs (body net floats)",
    "D010_wrong_net": "first B drain via lands on IREF bus instead of IOUT",
    "D011_short": "metal2 bridge shorting IOUT bus to VSS bus",
}

def lam(v):  # um -> lambda, exact on 0.05 grid
    n = round(v * 20)
    assert abs(n / 20 - v) < 1e-9, v
    return n

class Gen:
    def __init__(self, variant):
        self.variant = variant
        self.tcl = []
        self.rects = []   # model readback: layer,x0,y0,x1,y1,net,tag
    def paint(self, layer, x0, y0, x1, y1, net="", tag=""):
        self.tcl.append(f"box {lam(x0)} {lam(y0)} {lam(x1)} {lam(y1)}")
        self.tcl.append(f"paint {layer}")
        self.rects.append(dict(layer=layer, x0=x0, y0=y0, x1=x1, y1=y1,
                               net=net, tag=tag))
    def stub(self, cx, y0, net, tag, via=True, bus=None, via1=True):
        # metal1 only below guard-ring contact strip (y 11.385..11.615);
        # metal2 stub crosses guard strip, metal3 buses, m3c via to bus.
        # (metal1 crossing psubdiffcont shorts terminal to body/VSS --
        #  measured failure of first version, all terminals extracted VSS.)
        bus = bus or net
        by = BUS[bus]
        self.paint("metal1", cx - 0.2, y0, cx + 0.2, 11.3, net, tag + "_m1")
        self.paint("metal1", cx - 0.25, 10.8, cx + 0.25, 11.3, net, tag + "_m1pad")
        self.paint("m2c", cx - 0.15, 10.9, cx + 0.15, 11.2, net, tag + "_via1") if via1 else None
        self.paint("metal2", cx - 0.2, 10.8, cx + 0.2, by + 0.3, net, tag)
        self.paint("metal2", cx - 0.25, 10.8, cx + 0.25, 11.3, net, tag + "_m2pad")
        self.paint("metal2", cx - 0.25, by - 0.3, cx + 0.25, by + 0.3, net, tag + "_pad")
        if via:
            self.paint("m3c", cx - 0.15, by - 0.15, cx + 0.15, by + 0.15, net, tag + "_via")

def centroids():
    # unit centre x = i*PITCH + 1.95 (PCell gate centre, cf. W20 report)
    out = {}
    for k in "ABD":
        idx = [i for i, c in enumerate(SEQ) if c == k]
        out[k] = dict(indices=idx, mean_index=sum(idx) / len(idx),
                      centroid_x_um=sum(idx) / len(idx) * PITCH + 1.95)
    assert out["A"]["centroid_x_um"] == out["B"]["centroid_x_um"], out
    return out

def build(variant):
    cent = centroids()
    g = Gen(variant)
    cell = "nmos_mirror_abba" if variant == "nominal" else f"mut_{variant}"
    t = g.tcl
    t.append(f"load {cell}")
    # units (real PCells: pwell, ndiff+ndiffc, poly+polycontact, psub guard)
    for i, kind in enumerate(SEQ):
        x = i * PITCH
        t.append(f"box {lam(x)} 0 {lam(x)+10} 10")
        t.append(f"magic::gencell gf180mcu::nfet_03v3 u{i}_{kind} -spice "
                 f"w {W_UM:g}u l {L_UM:g}u m 1 nf 1 doports 0")
    t.append("select top cell")
    t.append("expand")
    # buses first (metal2)
    for net, by in BUS.items():
        g.paint("metal3", -2.0, by - 0.3, XMAX, by + 0.3, net, "bus")
    seen = {"A": 0, "B": 0}
    for i, kind in enumerate(SEQ):
        x = i * PITCH
        idx = seen.get(kind, 0)
        if kind in seen: seen[kind] += 1
        drain_net = {"A": "IREF", "B": "IOUT", "D": "VSS"}[kind]
        gate_net = "VSS" if kind == "D" else "IREF"
        floating_dummy = variant == "D008_floating_dummy" and kind == "D"
        # terminal straps over PCell contacts (local coords from nfet_prim.mag)
        g.paint("metal1", x + 0.55, 0.7, x + 0.85, 10.8, drain_net, f"u{i}_dstrap")
        g.paint("metal1", x + 3.05, 0.7, x + 3.35, 10.8, "VSS", f"u{i}_sstrap")
        g.paint("metal1", x + 1.1, 10.9, x + 2.8, 11.2, gate_net, f"u{i}_gstrap")
        if not floating_dummy:
            via = not (variant == "D007_missing_via" and kind == "B" and idx == 0)
            bus = drain_net
            if variant == "D010_wrong_net" and kind == "B" and idx == 0:
                bus = "IREF"
            g.stub(x + 0.7, 10.5, drain_net, f"u{i}_dstub", via=via, bus=bus,
                   via1=not (variant == "D006_missing_contact" and kind == "A" and idx == 0))
            g.stub(x + 1.95, 11.2, gate_net, f"u{i}_gstub")
        g.stub(x + 3.2, 10.5, "VSS", f"u{i}_sstub")
        # guard ring / body tie: stub over right guard corner metal
        if variant != "D009_broken_guard":
            g.stub(x + 3.85, 10.9, "VSS", f"u{i}_guard")
    if variant == "D011_short":
        g.paint("metal3", 20.0, 13.0, 20.6, 14.2, "SHORT", "short_bridge")
    # pins
    for n, net in enumerate(["IREF", "IOUT", "VSS"], 1):
        t.append(f"box {lam(-1.5)} {lam(BUS[net])} {lam(-1.5)} {lam(BUS[net])}")
        t.append(f"label {net}")
        t.append("port make")
    t += ["select top cell", "expand", "drc check", "drc count",
          f'puts "RESULT {variant} DRC_DONE"',
          # save PCell subcell too, else reload/flatten loses devices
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
          # PEX first: ext2spice lvs mode suppresses caps in later extracts
          "extract all",
          f"ext2spice -o {cell}_pex.spice",
          "ext2spice lvs", f"ext2spice -o {cell}_lvs.spice",
          f'puts "RESULT {variant} DONE"', "quit -noprompt"]
    model = dict(variant=variant, cell=cell, seq=SEQ, pitch_um=PITCH,
                 unit=dict(w_um=W_UM, l_um=L_UM, device="nfet_03v3"),
                 buses=BUS, rects=g.rects, centroids=cent,
                 counts={k: SEQ.count(k) for k in "ABD"},
                 wtot_per_side_um=6 * W_UM,
                 bbox_um=[-2.0, -0.3, XMAX, 15.7],
                 bbox_area_um2=(XMAX + 2.0) * 16.0)
    return "\n".join(t) + "\n", model

SCHEMATIC = ("* MISSION003 slice C correction golden: matched NMOS mirror, "
             "common-centroid D A B B A A B B A A B B A D\n"
             "* A (ref, diode) 6x W10/L2, B (out) 6x W10/L2 (Wtot=60u/2u per "
             "side), dummies D/G/S/B=VSS.\n"
             ".subckt nmos_mirror_abba IREF IOUT VSS\n"
             + "".join(f"XA{i} IREF IREF VSS VSS nfet_03v3 w=10u l=2u m=1 par=1\n"
                       for i in range(1, 7))
             + "".join(f"XB{i} IOUT IREF VSS VSS nfet_03v3 w=10u l=2u m=1 par=1\n"
                       for i in range(1, 7))
             + "".join(f"XD{i} VSS VSS VSS VSS nfet_03v3 w=10u l=2u m=1 par=1\n"
                       for i in range(1, 3))
             + ".ends\n")

if __name__ == "__main__":
    outdir = sys.argv[1]
    os.makedirs(outdir, exist_ok=True)
    models = {}
    for v in MUTATIONS:
        tcl, model = build(v)
        with open(os.path.join(outdir, f"gen_{v}.tcl"), "w") as fh:
            fh.write(tcl)
        models[v] = model
    with open(os.path.join(outdir, "model.json"), "w") as fh:
        json.dump(models, fh, indent=1)
    with open(os.path.join(outdir, "schematic.spice"), "w") as fh:
        fh.write(SCHEMATIC)
    print("generated", list(MUTATIONS))
