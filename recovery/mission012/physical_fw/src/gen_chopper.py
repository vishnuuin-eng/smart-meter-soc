#!/usr/bin/env python3
"""MISSION012 physical: GF180 chopper switch array cell (switch core only).

4 NMOS switches x 2 units W10/L2 nfet_03v3 PCells + 2 end dummies:
  A INP->OUTP gate PHI | B INN->OUTN gate PHI
  C INP->OUTN gate PHIB | D INN->OUTP gate PHIB
Sequence X A B C D D C B A X (X=dummy, all VSS): every switch centroid
index 4.5 (asserted), common-centroid in x. Body/guard VSS.
NOT included (stated limits): level shifters / gate drivers / bootstrap,
dummy-switch charge-injection compensation, PMOS/TG devices. W10/L2 is
the qualified-geometry unit from mission003 (terminal coords known);
Ron sizing vs chop spec is NOT claimed -- PEX sim reports Ron at stated
bias only. Routing style identical to mission003 gen_mirror.py:
metal1 straps, metal2 stubs crossing guard strip, metal3 buses, m2c/m3c.
Coordinates um; Magic lambda = 0.05um.
"""
import json, os, sys

SEQ = list("XABCDDCBAX")
assert len(SEQ) == 10
PITCH = 6.0
W_UM, L_UM = 10.0, 2.0
XMAX = (len(SEQ) - 1) * PITCH + 5.0          # 59.0 bus east end
BUS = {"VSS": 13.0, "INP": 14.2, "INN": 15.4, "OUTP": 16.6,
       "OUTN": 17.8, "PHI": 19.0, "PHIB": 20.2}
# switch -> (drain, source, gate)
SW = {"A": ("INP", "OUTP", "PHI"), "B": ("INN", "OUTN", "PHI"),
      "C": ("INP", "OUTN", "PHIB"), "D": ("INN", "OUTP", "PHIB"),
      "X": ("VSS", "VSS", "VSS")}

def lam(v):
    n = round(v * 20)
    assert abs(n / 20 - v) < 1e-9, v
    return n

class Gen:
    def __init__(self):
        self.tcl, self.rects = [], []
    def paint(self, layer, x0, y0, x1, y1, net="", tag=""):
        self.tcl.append(f"box {lam(x0)} {lam(y0)} {lam(x1)} {lam(y1)}")
        self.tcl.append(f"paint {layer}")
        self.rects.append(dict(layer=layer, x0=x0, y0=y0, x1=x1, y1=y1,
                               net=net, tag=tag))
    def stub(self, cx, y0, net, tag):
        by = BUS[net]
        self.paint("metal1", cx - 0.2, y0, cx + 0.2, 11.3, net, tag + "_m1")
        self.paint("metal1", cx - 0.25, 10.8, cx + 0.25, 11.3, net, tag + "_m1pad")
        self.paint("m2c", cx - 0.15, 10.9, cx + 0.15, 11.2, net, tag + "_via1")
        self.paint("metal2", cx - 0.2, 10.8, cx + 0.2, by + 0.3, net, tag)
        self.paint("metal2", cx - 0.25, 10.8, cx + 0.25, 11.3, net, tag + "_m2pad")
        self.paint("metal2", cx - 0.25, by - 0.3, cx + 0.25, by + 0.3, net, tag + "_pad")
        self.paint("m3c", cx - 0.15, by - 0.15, cx + 0.15, by + 0.15, net, tag + "_via")

def centroids():
    out = {}
    for k in "ABCDX":
        idx = [i for i, c in enumerate(SEQ) if c == k]
        out[k] = dict(indices=idx, mean_index=sum(idx) / len(idx),
                      centroid_x_um=sum(idx) / len(idx) * PITCH + 1.95)
    assert len({v["centroid_x_um"] for v in out.values()}) == 1, out
    return out

def build():
    cent = centroids()
    g = Gen(); t = g.tcl; cell = "chop_sw_array"
    t.append(f"load {cell}")
    for i, kind in enumerate(SEQ):
        x = i * PITCH
        t.append(f"box {lam(x)} 0 {lam(x)+10} 10")
        t.append(f"magic::gencell gf180mcu::nfet_03v3 u{i}_{kind} -spice "
                 f"w {W_UM:g}u l {L_UM:g}u m 1 nf 1 doports 0")
    t += ["select top cell", "expand"]
    for net, by in BUS.items():
        g.paint("metal3", -2.0, by - 0.3, XMAX, by + 0.3, net, "bus")
    for i, kind in enumerate(SEQ):
        x = i * PITCH
        dn, sn, gn = SW[kind]
        g.paint("metal1", x + 0.55, 0.7, x + 0.85, 10.8, dn, f"u{i}_dstrap")
        g.paint("metal1", x + 3.05, 0.7, x + 3.35, 10.8, sn, f"u{i}_sstrap")
        g.paint("metal1", x + 1.1, 10.9, x + 2.8, 11.2, gn, f"u{i}_gstrap")
        g.stub(x + 0.7, 10.5, dn, f"u{i}_dstub")
        g.stub(x + 1.95, 11.2, gn, f"u{i}_gstub")
        g.stub(x + 3.2, 10.5, sn, f"u{i}_sstub")
        g.stub(x + 3.85, 10.9, "VSS", f"u{i}_guard")
    for net in ["INP", "INN", "OUTP", "OUTN", "PHI", "PHIB", "VSS"]:
        t.append(f"box {lam(-1.5)} {lam(BUS[net])} {lam(-1.5)} {lam(BUS[net])}")
        t.append(f"label {net}"); t.append("port make")
    t += ["select top cell", "expand", "drc check", "drc count",
          'puts "RESULT chop DRC_DONE"',
          "foreach c [cellname list allcells] { "
          "if {[string match nfet_* $c]} { load $c; save } }",
          f"load {cell}", "save",
          f"load {cell}", "select top cell", "expand",
          "extract all", "ext2spice lvs", f"ext2spice -o {cell}_hier.spice",
          f"flatten {cell}_flat",
          f"load {cell}_flat", "select top cell", "expand",
          "drc check", "drc count",
          'puts "RESULT chop FLAT_DRC_DONE"',
          "save", f"gds write {cell}.gds",
          "extract all", f"ext2spice -o {cell}_pex.spice",
          "ext2spice lvs", f"ext2spice -o {cell}_lvs.spice",
          'puts "RESULT chop DONE"', "quit -noprompt"]
    bbox = [-2.0, -0.3, XMAX, 20.5]
    model = dict(cell=cell, seq=SEQ, pitch_um=PITCH,
                 unit=dict(w_um=W_UM, l_um=L_UM, device="nfet_03v3"),
                 switches={k: dict(drain=v[0], source=v[1], gate=v[2],
                                   units=SEQ.count(k)) for k, v in SW.items()},
                 buses=BUS, rects=g.rects, centroids=cent,
                 bbox_um=bbox,
                 bbox_area_um2=(bbox[2]-bbox[0])*(bbox[3]-bbox[1]))
    return "\n".join(t) + "\n", model

SCHEMATIC = ("* MISSION012 golden: chopper switch array, 4 switches x2u "
             "W10/L2 + 2 dummies, X A B C D D C B A X\n"
             ".subckt chop_sw_array INP INN OUTP OUTN PHI PHIB VSS\n"
             "XA1 INP PHI OUTP VSS nfet_03v3 w=10u l=2u m=1 par=1\n"
             "XA2 INP PHI OUTP VSS nfet_03v3 w=10u l=2u m=1 par=1\n"
             "XB1 INN PHI OUTN VSS nfet_03v3 w=10u l=2u m=1 par=1\n"
             "XB2 INN PHI OUTN VSS nfet_03v3 w=10u l=2u m=1 par=1\n"
             "XC1 INP PHIB OUTN VSS nfet_03v3 w=10u l=2u m=1 par=1\n"
             "XC2 INP PHIB OUTN VSS nfet_03v3 w=10u l=2u m=1 par=1\n"
             "XD1 INN PHIB OUTP VSS nfet_03v3 w=10u l=2u m=1 par=1\n"
             "XD2 INN PHIB OUTP VSS nfet_03v3 w=10u l=2u m=1 par=1\n"
             "XX1 VSS VSS VSS VSS nfet_03v3 w=10u l=2u m=1 par=1\n"
             "XX2 VSS VSS VSS VSS nfet_03v3 w=10u l=2u m=1 par=1\n"
             ".ends\n")

if __name__ == "__main__":
    outdir = sys.argv[1]
    os.makedirs(outdir, exist_ok=True)
    tcl, model = build()
    open(os.path.join(outdir, "gen_chop.tcl"), "w").write(tcl)
    json.dump(model, open(os.path.join(outdir, "model.json"), "w"), indent=1)
    open(os.path.join(outdir, "schematic.spice"), "w").write(SCHEMATIC)
    print("generated chop_sw_array bbox_area_um2", model["bbox_area_um2"],
          "centroid_x", model["centroids"]["A"]["centroid_x_um"])
