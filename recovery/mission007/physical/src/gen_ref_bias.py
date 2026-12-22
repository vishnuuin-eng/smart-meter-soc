#!/usr/bin/env python3
"""MISSION007-B physical reference/bias integration.

Three real layout cells (Magic gf180mcuD PCells, existing mission004/005
routing style):
 1. ws_cascode_gensplit : mission005 two-row W40/L1.5 cascode 1:4 with
    GEN-split: single W10 GEN -> 4x W2.5/L1.5 at the four corners
    (former dummy slots), centre slots both dummy W10. Every device
    type centroid exactly (52.3,16.0) um. GEN stub current /4.
 2. pmirror_ratio       : ratio-track PMOS bias mirror, unit W10/L2,
    REF 4 : TOP 4 : GEN 5 (=1.25x Iref, mission006 recommended
    1.10-1.25), 4 dummies, mirror-symmetric common centroid.
    Pins VDD PG X TOP VB (X = servo/Rset node, PG = servo output).
 3. rset_snake          : ppolyf_u Rset for Vref servo, snake nx4,
    segment l=36.7u w=4u calibrated so extracted r_length ~137u
    (bend effect measured: seg34.25->127.24u, seg36.9->137.84u).
    R ~12.16k => Vref1.2162/R = 100uA REF branch. Pins X VSS.
Servo opamp / bandgap / trim switches are NOT in these cells.
"""
import json, os, sys
from collections import Counter

def lam(v):
    n = round(v * 20); assert abs(n / 20 - v) < 1e-9, v; return n

class Gen:
    def __init__(self): self.tcl = []; self.rects = []
    def paint(self, layer, x0, y0, x1, y1, net="", tag=""):
        if y0 > y1: y0, y1 = y1, y0
        self.tcl += [f"box {lam(x0)} {lam(y0)} {lam(x1)} {lam(y1)}", f"paint {layer}"]
        self.rects.append(dict(layer=layer, x0=x0, y0=y0, x1=x1, y1=y1, net=net, tag=tag))
    def stub(self, cx, row, net, bus_y, tag, kind='g', pad_y=None):
        """Stub from device pad to horizontal metal3 bus. row0: metal2,
        row1: metal4 (mission005 style). pad_y=(y0,y1) overrides pad."""
        by = bus_y
        px0, px1 = (cx - 0.20, cx + 0.15) if kind == 'd' else \
                   (cx - 0.15, cx + 0.20) if kind == 's' else (cx - 0.20, cx + 0.20)
        if pad_y is not None:
            pad_y0, pad_y1 = pad_y; via_y = (pad_y0 + pad_y1) / 2
            # via centre must be on 0.05 grid
            via_y = round(via_y * 20) / 20
        elif kind in 'ds':
            if row == 0: pad_y0, pad_y1, via_y = 10.15, 10.65, 10.4
            else: pad_y0, pad_y1, via_y = 21.35, 21.85, 21.6
        else:
            if row == 0: pad_y0, pad_y1, via_y = 10.75, 11.15, 10.95
            else: pad_y0, pad_y1, via_y = 20.85, 21.25, 21.05
        self.paint("metal1", px0, pad_y0, px1, pad_y1, net, tag + "_m1pad")
        self.paint("m2c", cx - 0.15, via_y - 0.15, cx + 0.15, via_y + 0.15, net, tag + "_via1")
        if row == 0:
            lo, hi = min(pad_y0, by - 0.3), max(pad_y1, by + 0.3)
            self.paint("metal2", cx - 0.2, lo, cx + 0.2, hi, net, tag)
            self.paint("metal2", cx - 0.2, by - 0.3, cx + 0.2, by + 0.3, net, tag + "_pad")
            self.paint("m3c", cx - 0.15, by - 0.15, cx + 0.15, by + 0.15, net, tag + "_via")
        else:
            self.paint("metal2", cx - 0.2, pad_y0, cx + 0.2, pad_y1, net, tag + "_m2pad")
            self.paint("m3c", cx - 0.15, via_y - 0.15, cx + 0.15, via_y + 0.15, net, tag + "_via2")
            self.paint("metal3", cx - 0.2, pad_y0, cx + 0.2, pad_y1, net, tag + "_m3pad")
            self.paint("via3", cx - 0.15, via_y - 0.15, cx + 0.15, via_y + 0.15, net, tag + "_via3")
            lo, hi = min(pad_y0, by - 0.3), max(pad_y1, by + 0.3)
            self.paint("metal4", cx - 0.2, lo, cx + 0.2, hi, net, tag)
            self.paint("metal4", cx - 0.2, by - 0.3, cx + 0.2, by + 0.3, net, tag + "_pad")
            self.paint("via3", cx - 0.15, by - 0.15, cx + 0.15, by + 0.15, net, tag + "_via")

def finish_tcl(g, cell, pins, internal_labels):
    t = g.tcl
    for net, (lx, ly) in pins.items():
        t += [f"box {lam(lx)} {lam(ly)} {lam(lx)} {lam(ly)}", f"label {net}", "port make"]
    for net, (lx, ly) in internal_labels.items():
        t += [f"box {lam(lx)} {lam(ly)} {lam(lx)} {lam(ly)}", f"label {net}"]
    t += ["select top cell", "expand", "drc check", "drc count",
          f'puts "RESULT {cell} DRC_DONE"',
          "foreach c [cellname list allcells] { if {[string match nfet_* $c] || [string match pfet_* $c] || [string match ppolyf_* $c]} { load $c; save } }",
          f"load {cell}", "save", f"load {cell}", "select top cell", "expand",
          "extract all", "ext2spice lvs", f"ext2spice -o {cell}_hier.spice",
          f"flatten {cell}_flat", f"load {cell}_flat", "select top cell", "expand",
          "drc check", "drc count", f'puts "RESULT {cell} FLAT_DRC_DONE"',
          "save", f"gds write {cell}.gds", "extract all",
          f"ext2spice -o {cell}_pex.spice", "ext2spice lvs",
          f"ext2spice -o {cell}_lvs.spice",
          f'puts "RESULT {cell} DONE"', "quit -noprompt"]
    return "\n".join(t) + "\n"

# ---------------------------------------------------------------- cascode
PAIRS = ["D", "BO", "CO", "BO", "CO", "BR", "BO", "CO", "CR", "BO", "CO",
         "BO", "CO", "BR", "BO", "CO", "CR", "BO", "CO", "BO", "CO", "D"]
assert Counter(PAIRS) == {"D": 2, "BO": 8, "CO": 8, "BR": 2, "CR": 2}
grid = [[None] * 23, [None] * 23]
grid[0][11] = "D"; grid[1][11] = "D"
for i, k in enumerate(PAIRS):
    col = i if i < 11 else i + 1
    kind = "GEN" if k == "D" else k   # former corner dummies -> GEN fingers
    grid[0][col] = kind; grid[1][22 - col] = kind
COUNTS = dict(Counter(c for r in grid for c in r))
assert COUNTS == {"BR": 4, "BO": 16, "CR": 4, "CO": 16, "GEN": 4, "D": 2}, COUNTS
PITCH = 4.6
BUS = {"VSS": 13.0, "MIDR": 14.2, "MIDO": 15.4, "TOP": 16.6, "VB": 17.8, "OUT": 19.0}
NETS = {"BR": ("MIDR", "TOP", "VSS"), "BO": ("MIDO", "TOP", "VSS"),
        "CR": ("TOP", "VB", "MIDR"), "CO": ("OUT", "VB", "MIDO"),
        "GEN": ("VB", "VB", "VSS"), "D": ("VSS", "VSS", "VSS")}
XMAX = 22 * PITCH + 5.0

def cascode_centroids():
    out = {}
    for k in COUNTS:
        pts = [(c * PITCH + 1.7, 5.75 if r == 0 else 26.25)
               for r in range(2) for c in range(23) if grid[r][c] == k]
        out[k] = dict(n=len(pts), cx=sum(p[0] for p in pts) / len(pts),
                      cy=sum(p[1] for p in pts) / len(pts))
    return out

def build_cascode():
    g = Gen(); t = g.tcl; cell = "ws_cascode_gensplit"
    t.append(f"load {cell}")
    for r in range(2):
        for c in range(23):
            kind = grid[r][c]; x = c * PITCH
            if kind == "GEN":
                # W2.5 finger centred in slot: row0 y=3.75 (bbox3.45..8.05,
                # centre5.75); row1 unflipped y=24.25 (bbox23.95..28.55,
                # centre26.25). Same x terminal geometry as W10.
                y = 3.75 if r == 0 else 24.25
                t.append(f"box {lam(x)} {lam(y)} {lam(x)+10} {lam(y)+10}")
                t.append(f"magic::gencell gf180mcu::nfet_03v3 u{r}_{c}_GEN -spice w 2.5u l 1.5u m 1 nf 1 doports 0")
            else:
                y = 0 if r == 0 else 20.5
                t.append(f"box {lam(x)} {lam(y)} {lam(x)+10} {lam(y)+10}")
                t.append(f"magic::gencell gf180mcu::nfet_03v3 u{r}_{c}_{kind} -spice w 10u l 1.5u m 1 nf 1 doports 0")
                if r == 1:
                    t.append(f"select cell u{r}_{c}_{kind}"); t.append("upsidedown")
    t += ["select top cell", "expand"]
    for net, by in BUS.items():
        g.paint("metal3", -2.0, by - 0.3, XMAX, by + 0.3, net, "bus")
    for r in range(2):
        for c in range(23):
            kind = grid[r][c]; x = c * PITCH; dn, gn, sn = NETS[kind]
            if kind == "GEN":
                # short straps over contact ranges only; metal2/4 stubs
                # cross gate/guard metal1 bands on a different layer.
                if r == 0:
                    g.paint("metal1", x + 0.40, 4.60, x + 1.00, 6.90, dn, f"u{r}_{c}_dstrap")
                    g.paint("metal1", x + 2.35, 4.60, x + 2.90, 6.90, sn, f"u{r}_{c}_sstrap")
                    g.paint("metal1", x + 1.50, 7.15, x + 1.90, 7.40, gn, f"u{r}_{c}_gstrap")
                    g.stub(x + 0.70, r, dn, BUS[dn], f"u{r}_{c}_dstub", "d", pad_y=(5.55, 5.95))
                    g.stub(x + 1.70, r, gn, BUS[gn], f"u{r}_{c}_gstub", "g", pad_y=(7.15, 7.40))
                    g.stub(x + 2.70, r, sn, BUS[sn], f"u{r}_{c}_sstub", "s", pad_y=(5.55, 5.95))
                    g.stub(x + 3.40, r, "VSS", BUS["VSS"], f"u{r}_{c}_guard", "guard", pad_y=(7.00, 7.40))
                else:
                    g.paint("metal1", x + 0.40, 25.10, x + 1.00, 27.40, dn, f"u{r}_{c}_dstrap")  # contact y25.065..27.435; strap must not reach gate strip y27.665+
                    g.paint("metal1", x + 2.35, 25.10, x + 2.90, 27.40, sn, f"u{r}_{c}_sstrap")
                    g.paint("metal1", x + 1.50, 27.65, x + 1.90, 27.90, gn, f"u{r}_{c}_gstrap")  # top polycontact y27.665..27.895
                    g.stub(x + 0.70, r, dn, BUS[dn], f"u{r}_{c}_dstub", "d", pad_y=(26.05, 26.45))
                    g.stub(x + 1.70, r, gn, BUS[gn], f"u{r}_{c}_gstub", "g", pad_y=(27.65, 27.90))
                    g.stub(x + 2.70, r, sn, BUS[sn], f"u{r}_{c}_sstub", "s", pad_y=(26.05, 26.45))
                    g.stub(x + 3.40, r, "VSS", BUS["VSS"], f"u{r}_{c}_guard", "guard", pad_y=(26.05, 26.45))
                continue
            sy0, sy1 = (0.85, 10.65) if r == 0 else (21.35, 31.15)
            gy0, gy1 = (10.9, 11.15) if r == 0 else (20.85, 21.1)
            g.paint("metal1", x + 0.40, sy0, x + 1.00, sy1, dn, f"u{r}_{c}_dstrap")
            g.paint("metal1", x + 2.35, sy0, x + 2.90, sy1, sn, f"u{r}_{c}_sstrap")
            g.paint("metal1", x + 1.50, gy0, x + 1.90, gy1, gn, f"u{r}_{c}_gstrap")
            g.stub(x + 0.70, r, dn, BUS[dn], f"u{r}_{c}_dstub", "d")
            g.stub(x + 1.70, r, gn, BUS[gn], f"u{r}_{c}_gstub")
            g.stub(x + 2.70, r, sn, BUS[sn], f"u{r}_{c}_sstub", "s")
            g.stub(x + 3.40, r, "VSS", BUS["VSS"], f"u{r}_{c}_guard", "guard")
    pins = {n: (-1.5, BUS[n]) for n in ["TOP", "OUT", "VB", "VSS"]}
    internal = {n: (-1.5, BUS[n]) for n in ["MIDR", "MIDO"]}
    bbox = [-2.0, -0.3, XMAX, 32.6]
    model = dict(cell=cell, grid=grid, pitch_um=PITCH, counts=COUNTS, buses=BUS,
                 centroids=cascode_centroids(), bbox_um=bbox,
                 bbox_area_um2=(bbox[2] - bbox[0]) * (bbox[3] - bbox[1]),
                 gen="4x W2.5/L1.5 corners, total W10, centroid exact")
    lines = ["* MISSION007 gensplit ws cascode 1:4 (GEN 4xW2.5, D=2)",
             ".subckt ws_cascode_gensplit TOP OUT VB VSS"]
    for k in ["BR", "BO", "CR", "CO"]:
        dn, gn, sn = NETS[k]
        for i in range(1, COUNTS[k] + 1):
            lines.append(f"X{k}{i} {dn} {gn} {sn} VSS nfet_03v3 w=10u l=1.5u m=1 par=1")
    for i in range(1, 5):
        lines.append(f"XGEN{i} VB VB VSS VSS nfet_03v3 w=2.5u l=1.5u m=1 par=1")
    for i in range(1, 3):
        lines.append(f"XD{i} VSS VSS VSS VSS nfet_03v3 w=10u l=1.5u m=1 par=1")
    lines.append(".ends")
    return finish_tcl(g, cell, pins, internal), model, "\n".join(lines) + "\n"

# ---------------------------------------------------------------- pmirror
PSEQ = ["D", "GEN", "TOP", "REF", "REF", "TOP", "GEN", "D", "GEN",
        "D", "GEN", "TOP", "REF", "REF", "TOP", "GEN", "D"]
assert Counter(PSEQ) == {"D": 4, "GEN": 5, "TOP": 4, "REF": 4}, Counter(PSEQ)
assert PSEQ == PSEQ[::-1]
PPITCH = 5.0
PBUS = {"VDD": 13.0, "PG": 14.2, "X": 15.4, "TOP": 16.6, "VB": 17.8}
PNETS = {"REF": ("X", "PG", "VDD"), "TOP": ("TOP", "PG", "VDD"),
         "GEN": ("VB", "PG", "VDD"), "D": ("VDD", "VDD", "VDD")}

def build_pmirror():
    g = Gen(); t = g.tcl; cell = "pmirror_ratio"
    t.append(f"load {cell}")
    for c, kind in enumerate(PSEQ):
        x = c * PPITCH
        t.append(f"box {lam(x)} 0 {lam(x)+10} 10")
        t.append(f"magic::gencell gf180mcu::pfet_03v3 u{c}_{kind} -spice w 10u l 2u m 1 nf 1 doports 0")
    t += ["select top cell", "expand"]
    pxmax = 16 * PPITCH + 5.0
    for net, by in PBUS.items():
        g.paint("metal3", -2.0, by - 0.3, pxmax, by + 0.3, net, "bus")
    for c, kind in enumerate(PSEQ):
        x = c * PPITCH; dn, gn, sn = PNETS[kind]
        g.paint("metal1", x + 0.40, 0.85, x + 1.00, 10.65, dn, f"u{c}_dstrap")
        g.paint("metal1", x + 2.95, 0.85, x + 3.50, 10.65, sn, f"u{c}_sstrap")
        g.paint("metal1", x + 1.75, 10.90, x + 2.15, 11.15, gn, f"u{c}_gstrap")
        g.stub(x + 0.70, 0, dn, PBUS[dn], f"u{c}_dstub", "d")
        g.stub(x + 1.95, 0, gn, PBUS[gn], f"u{c}_gstub")
        g.stub(x + 3.20, 0, sn, PBUS[sn], f"u{c}_sstub", "s")
        g.stub(x + 3.90, 0, "VDD", PBUS["VDD"], f"u{c}_guard", "guard")
    pins = {n: (-1.5, PBUS[n]) for n in ["VDD", "PG", "X", "TOP", "VB"]}
    bbox = [-2.0, -0.3, pxmax, 18.1]
    cents = {}
    for k in Counter(PSEQ):
        pts = [c * PPITCH + 1.95 for c, kk in enumerate(PSEQ) if kk == k]
        cents[k] = dict(n=len(pts), cx=sum(pts) / len(pts), cy=5.75)
    model = dict(cell=cell, seq=PSEQ, pitch_um=PPITCH, buses=PBUS, centroids=cents,
                 bbox_um=bbox, bbox_area_um2=(bbox[2] - bbox[0]) * (bbox[3] - bbox[1]),
                 ratio="REF4:TOP4:GEN5 unit W10/L2 pfet")
    lines = ["* MISSION007 ratio-track PMOS mirror REF4 TOP4 GEN5 D4 W10/L2",
             ".subckt pmirror_ratio VDD PG X TOP VB"]
    for k in ["REF", "TOP", "GEN", "D"]:
        dn, gn, sn = PNETS[k]
        for i in range(1, Counter(PSEQ)[k] + 1):
            lines.append(f"XP{k}{i} {dn} {gn} {sn} VDD pfet_03v3 w=10u l=2u m=1 par=1")
    lines.append(".ends")
    return finish_tcl(g, cell, pins, {}), model, "\n".join(lines) + "\n"

# ---------------------------------------------------------------- rset
def build_rset():
    g = Gen(); t = g.tcl; cell = "rset_snake"
    t.append(f"load {cell}")
    t.append("box 0 0 10 10")
    t.append("magic::gencell gf180mcu::ppolyf_u dev -spice w 4u l 36.7u m 1 snake 1 nx 4")
    t += ["select top cell", "expand"]
    # buses below cell: X y=-2.0, VSS y=-3.2 (metal3)
    g.paint("metal3", -2.0, -2.3, 21.0, -1.7, "X", "bus")
    g.paint("metal3", -2.0, -3.5, 21.0, -2.9, "VSS", "bus")
    # terminal pads over polycontact bands (A cx2.78, B cx15.98, y0.845..1.075)
    for cx, net, by in [(2.80, "X", -2.0), (16.00, "VSS", -3.2)]:
        g.paint("metal1", cx - 0.3, 0.70, cx + 0.3, 1.20, net, net + "_pad")
        g.paint("m2c", cx - 0.15, 0.80, cx + 0.15, 1.10, net, net + "_via1")
        g.paint("metal2", cx - 0.2, by - 0.3, cx + 0.2, 1.20, net, net + "_stub")
        g.paint("metal2", cx - 0.2, by - 0.3, cx + 0.2, by + 0.3, net, net + "_pad2")
        g.paint("m3c", cx - 0.15, by - 0.15, cx + 0.15, by + 0.15, net, net + "_via")
    # substrate/guard tie: pad over bottom guard metal1 strip (y-0.115..0.115)
    cx = 9.40
    g.paint("metal1", cx - 0.3, -0.20, cx + 0.3, 0.20, "VSS", "guard_pad")
    g.paint("m2c", cx - 0.15, -0.15, cx + 0.15, 0.15, "VSS", "guard_via1")
    g.paint("metal2", cx - 0.2, -3.5, cx + 0.2, 0.20, "VSS", "guard_stub")
    g.paint("m3c", cx - 0.15, -3.35, cx + 0.15, -3.05, "VSS", "guard_via")
    pins = {"X": (-1.5, -2.0), "VSS": (-1.5, -3.2)}
    bbox = [-2.0, -3.5, 21.0, 39.6]
    model = dict(cell=cell, bbox_um=bbox,
                 bbox_area_um2=(bbox[2] - bbox[0]) * (bbox[3] - bbox[1]),
                 device="ppolyf_u w4 snake nx4 seg l36.7u, extracted ~137u target")
    lines = ["* MISSION007 Rset ppolyf_u snake nx4 (extracted ~137u/4u)",
             ".subckt rset_snake X VSS",
             "XRSET X VSS VSS ppolyf_u r_length=137u r_width=4u",
             ".ends"]
    return finish_tcl(g, cell, pins, {}), model, "\n".join(lines) + "\n"

if __name__ == "__main__":
    out = sys.argv[1]; os.makedirs(out, exist_ok=True)
    models = {}
    for name, builder in [("ws_cascode_gensplit", build_cascode),
                          ("pmirror_ratio", build_pmirror),
                          ("rset_snake", build_rset)]:
        tcl, model, schem = builder()
        open(os.path.join(out, f"gen_{name}.tcl"), "w").write(tcl)
        open(os.path.join(out, f"schematic_{name}.spice"), "w").write(schem)
        models[name] = model
        print(name, "bbox", model["bbox_um"], "area", round(model["bbox_area_um2"], 1),
              "centroids", model.get("centroids"))
    json.dump(models, open(os.path.join(out, "model.json"), "w"), indent=1)
