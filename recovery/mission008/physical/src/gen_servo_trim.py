#!/usr/bin/env python3
"""MISSION008-B physical servo/trim cells + diff-pair layout.

Reuse mission007/physical Magic GF180 flow (unit-finger rows, metal3 buses,
metal2 row0 / metal4 row1 stubs, hier+flat DRC, netgen LVS, cap/R-PEX).
Mission007 cells: gensplit cascode 3527, pmirror 1604, rset 991 um2,
DRC0 LVS PASS; servo opamp/trim NOT laid out, ideal servo only.

New cells:
 1. servo_amp    NMOS-input diff pair + PMOS mirror load. PMOS input
    cannot drive PG~1.93V from Vcm~1.22V (input device triode), NMOS
    input can. M1/M2 W20/L2 (2xW10, common-centroid), M3/M4 W20/L4,
    tail W10/L1.5 gate=VBTAIL (integrated: TOP node, Vov tracks Vth).
    inp=X (feedback), inn=VREF, out=PG: X up -> PG up -> REF current
    down. Sized vs mission007/ref ota_fc_v3 servo (Ibias3u, ~42uA OTA):
    this tail ~13uA tt schematic probe, X err -0.8mV tt.
 2. diffpair_nmos same pair/load, tail W20/L1.5 (2 fingers), standalone
    pins for post-layout gm/Rout/gain compare at Vcm1.65.
 3. comp_rc      Miller compensation from mission007/ref: 2pF + 50k
    PG->X. cap_mim_2p0fF 32x32um (extracted cap_mim_2f0_m4m5_noshield
    c_width/c_length 32u, ~2.05pF) in series with ppolyf_u_1k w2 nx4
    seg25.84 (extracted r_length ~99u, R~50k). Pins PG X VSS(body).
 4. trim_rset    segmented Rset: base 0.80x + binary bypass segments
    32/16/8/4/2/1/0.5 % of Rnom12.17k (range 0.80..1.435x, covers
    mission007 design range 0.80..1.30, step 0.5%), NMOS bypass
    switches W60/L0.5 (3xW20 fingers, Ron~40ohm probe) gate T32..T05
    (1=segment bypassed). Base ppolyf_u w4 nx4, segments w4 nx2.
    Extracted-length calibration (probe): nx2 w4 len=2*seg-2.56,
    nx4 w4 len=4*seg-9.76, ppolyf_u_1k w2 nx4 len=4*seg-4.36.
 5. clamp_valid  bias-valid detector + PG clamp kickstart. Skewed
    inverter senses X (trip ~1.05V probe), keeper NMOS latches VALID,
    clamp NMOS pulls PG down through Rclamp 50k (ppolyf_u_1k) while
    VALID_N high, released when X valid. Needed because servo tail
    bias TOP only rises once pmirror conducts (deadlock otherwise).

Terminal geometry (probe + mission007): W10 finger drain cx0.7,
gate cx0.95+L/2, source cx gate+L/2+0.25, guard cx source+0.7,
bbox x-0.3..guard+0.3, y-0.3..11.8 (W20: y-0.3..21.8).
Resistor snake bbox min at placement-0.3, terminals y0.845..1.075,
w4 nx2 terminal cx placement+2.78/+7.18, w4 nx4 +2.78/+16.0,
ppolyf_u_1k w2 nx4 +2.18/+9.38 (rel placement), guard strip
y-0.115..0.115 cx placement+width/2-0.3 approx.
"""
import json, math, os, sys
from collections import Counter

def lam(v):
    n = round(v * 20); assert abs(n / 20 - v) < 1e-9, v; return n

class Gen:
    def __init__(self): self.tcl = []; self.rects = []
    def paint(self, layer, x0, y0, x1, y1, net="", tag=""):
        if y0 > y1: y0, y1 = y1, y0
        if x0 > x1: x0, x1 = x1, x0
        self.tcl += [f"box {lam(x0)} {lam(y0)} {lam(x1)} {lam(y1)}", f"paint {layer}"]
        self.rects.append(dict(layer=layer, x0=x0, y0=y0, x1=x1, y1=y1, net=net, tag=tag))
    def stub_m2(self, cx, net, bus_y, pad_y, tag):
        """metal1 pad -> m2c -> metal2 vertical -> m3c -> metal3 bus."""
        pad_y0, pad_y1 = pad_y
        via_y = round(((pad_y0 + pad_y1) / 2) * 20) / 20
        cx = round(cx * 20) / 20
        self.paint("metal1", cx - 0.3, pad_y0, cx + 0.3, pad_y1, net, tag + "_m1pad")
        self.paint("m2c", cx - 0.15, via_y - 0.15, cx + 0.15, via_y + 0.15, net, tag + "_via1")
        lo, hi = min(pad_y0, bus_y - 0.3), max(pad_y1, bus_y + 0.3)
        self.paint("metal2", cx - 0.2, lo, cx + 0.2, hi, net, tag)
        self.paint("m3c", cx - 0.15, bus_y - 0.15, cx + 0.15, bus_y + 0.15, net, tag + "_via")
    def stub_m4(self, cx, net, bus_y, pad_y, tag):
        """metal1 pad -> m2c/metal2 -> m3c/metal3 -> via3 -> metal4
        vertical -> via3 -> metal3 bus (mission007 row1 style)."""
        pad_y0, pad_y1 = pad_y
        via_y = round(((pad_y0 + pad_y1) / 2) * 20) / 20
        cx = round(cx * 20) / 20
        self.paint("metal1", cx - 0.3, pad_y0, cx + 0.3, pad_y1, net, tag + "_m1pad")
        self.paint("m2c", cx - 0.15, via_y - 0.15, cx + 0.15, via_y + 0.15, net, tag + "_via1")
        self.paint("metal2", cx - 0.2, pad_y0, cx + 0.2, pad_y1, net, tag + "_m2pad")
        self.paint("m3c", cx - 0.15, via_y - 0.15, cx + 0.15, via_y + 0.15, net, tag + "_via2")
        self.paint("metal3", cx - 0.2, pad_y0, cx + 0.2, pad_y1, net, tag + "_m3pad")
        self.paint("via3", cx - 0.15, via_y - 0.15, cx + 0.15, via_y + 0.15, net, tag + "_via3")
        lo, hi = min(pad_y0, bus_y - 0.3), max(pad_y1, bus_y + 0.3)
        self.paint("metal4", cx - 0.2, lo, cx + 0.2, hi, net, tag)
        self.paint("via3", cx - 0.15, bus_y - 0.15, cx + 0.15, bus_y + 0.15, net, tag + "_via")
    def stub_m5bus(self, cx, net, bus_y, pad_y, tag):
        """Pad -> metal2/3/4 stack -> via4 -> metal5 vertical -> via4 ->
        metal4 bus. Metal5 crosses other metal4 buses without connecting."""
        pad_y0, pad_y1 = pad_y
        via_y = round(((pad_y0 + pad_y1) / 2) * 20) / 20
        cx = round(cx * 20) / 20
        self.paint("metal1", cx - 0.3, pad_y0, cx + 0.3, pad_y1, net, tag + "_m1pad")
        self.paint("m2c", cx - 0.15, via_y - 0.15, cx + 0.15, via_y + 0.15, net, tag + "_via1")
        self.paint("metal2", cx - 0.2, pad_y0, cx + 0.2, pad_y1, net, tag + "_m2pad")
        self.paint("m3c", cx - 0.15, via_y - 0.15, cx + 0.15, via_y + 0.15, net, tag + "_via2")
        self.paint("metal3", cx - 0.2, pad_y0, cx + 0.2, pad_y1, net, tag + "_m3pad")
        self.paint("via3", cx - 0.15, via_y - 0.15, cx + 0.15, via_y + 0.15, net, tag + "_via3")
        self.paint("metal4", cx - 0.2, pad_y0, cx + 0.2, pad_y1, net, tag + "_m4pad")
        self.paint("via4", cx - 0.15, via_y - 0.15, cx + 0.15, via_y + 0.15, net, tag + "_via4")
        lo, hi = min(pad_y0, bus_y - 0.3), max(pad_y1, bus_y + 0.3)
        self.paint("metal5", cx - 0.2, lo, cx + 0.2, hi, net, tag)
        self.paint("via4", cx - 0.15, bus_y - 0.15, cx + 0.15, bus_y + 0.15, net, tag + "_busvia")
    def stub_m4bus(self, cx, net, bus_y, pad_y, tag):
        """Like stub_m4 but bus itself is metal4 (no via at bus)."""
        pad_y0, pad_y1 = pad_y
        via_y = round(((pad_y0 + pad_y1) / 2) * 20) / 20
        cx = round(cx * 20) / 20
        self.paint("metal1", cx - 0.3, pad_y0, cx + 0.3, pad_y1, net, tag + "_m1pad")
        self.paint("m2c", cx - 0.15, via_y - 0.15, cx + 0.15, via_y + 0.15, net, tag + "_via1")
        self.paint("metal2", cx - 0.2, pad_y0, cx + 0.2, pad_y1, net, tag + "_m2pad")
        self.paint("m3c", cx - 0.15, via_y - 0.15, cx + 0.15, via_y + 0.15, net, tag + "_via2")
        self.paint("metal3", cx - 0.2, pad_y0, cx + 0.2, pad_y1, net, tag + "_m3pad")
        self.paint("via3", cx - 0.15, via_y - 0.15, cx + 0.15, via_y + 0.15, net, tag + "_via3")
        lo, hi = min(pad_y0, bus_y - 0.3), max(pad_y1, bus_y + 0.3)
        self.paint("metal4", cx - 0.2, lo, cx + 0.2, hi, net, tag)

def finish_tcl(g, cell, pins, internal_labels):
    t = g.tcl
    for net, (lx, ly) in pins.items():
        t += [f"box {lam(lx)} {lam(ly)} {lam(lx)} {lam(ly)}", f"label {net}", "port make"]
    for net, (lx, ly) in internal_labels.items():
        t += [f"box {lam(lx)} {lam(ly)} {lam(lx)} {lam(ly)}", f"label {net}"]
    t += ["select top cell", "expand", "drc check", "drc count",
          f'puts "RESULT {cell} DRC_DONE"',
          "foreach c [cellname list allcells] { if {[string match nfet_* $c] || [string match pfet_* $c] || [string match ppolyf_* $c] || [string match cap_* $c]} { load $c; save } }",
          f"load {cell}", "save", f"load {cell}", "select top cell", "expand",
          "extract all", "ext2spice lvs", f"ext2spice -o {cell}_hier.spice",
          f"flatten {cell}_flat", f"load {cell}_flat", "select top cell", "expand",
          "drc check", "drc count", f'puts "RESULT {cell} FLAT_DRC_DONE"',
          "save", f"gds write {cell}.gds", "extract all",
          f"ext2spice -o {cell}_pex.spice", "ext2spice lvs",
          f"ext2spice -o {cell}_lvs.spice",
          f'puts "RESULT {cell} DONE"', "quit -noprompt"]
    return "\n".join(t) + "\n"

def term_offsets(L):
    d = 0.7; gt = round((0.95 + L / 2) * 20) / 20
    s = round((gt + L / 2 + 0.25) * 20) / 20
    guard = round((s + 0.7) * 20) / 20
    return d, gt, s, guard

def fet_finger(g, inst, kind, x, y, W, L, flip=False):
    dev = "nfet_03v3" if kind == "n" else "pfet_03v3"
    g.tcl.append(f"box {lam(x)} {lam(y)} {lam(x)+10} {lam(y)+10}")
    g.tcl.append(f"magic::gencell gf180mcu::{dev} {inst} -spice w {W:g}u l {L:g}u m 1 nf 1 doports 0")
    if flip:
        g.tcl.append(f"select cell {inst}"); g.tcl.append("upsidedown")

def fet_straps_stubs(g, x, y, W, L, nets, guardnet, buses, mode, tag, gate_bus_layer="m3"):
    """nets=(d,g,s). mode 'bot': row y=0 W10, pads near top, stubs m2 to
    buses above. mode 'top': flipped row y=20.5, pads near bottom, stubs
    m4 to buses below. mode 'sw': W20 switch row, pads near top (y+20),
    stubs m2 to buses above; gate stub m4bus if gate_bus_layer='m4'."""
    dn, gn, sn = nets
    d, gt, s, guard = term_offsets(L)
    if mode == "bot":
        sy0, sy1, gy0, gy1 = y + 0.85, y + 10.65, y + 10.9, y + 11.15
        pad_ds, pad_g = (y + 10.15, y + 10.65), (y + 10.75, y + 11.15)
        stub = g.stub_m2
    elif mode == "top":
        sy0, sy1, gy0, gy1 = y + 0.85, y + 10.65, y + 0.35, y + 0.6
        # flipped: straps occupy y+0.85..y+10.65 (21.35..31.15 at y=20.5),
        # gate strap y+0.35..y+0.6 (20.85..21.1)
        pad_ds, pad_g = (y + 0.85, y + 1.35), (y + 0.35, y + 0.75)
        stub = g.stub_m4
    elif mode == "sw":
        sy0, sy1, gy0, gy1 = y + 0.85, y + 20.65, y + 20.9, y + 21.15
        pad_ds, pad_g = (y + 20.15, y + 20.65), (y + 20.75, y + 21.15)
        stub = g.stub_m2
    else:
        raise ValueError(mode)
    d_x1 = min(1.0, gt - 0.25); g_x0 = gt - (0.15 if L < 1 else 0.2)
    g_x1 = gt + (0.15 if L < 1 else 0.2); s_x0 = max(s - 0.25, gt + 0.25)
    g.paint("metal1", x + 0.4, sy0, x + d_x1, sy1, dn, tag + "_dstrap")
    g.paint("metal1", x + s_x0, sy0, x + s + 0.3, sy1, sn, tag + "_sstrap")
    g.paint("metal1", x + g_x0, gy0, x + g_x1, gy1, gn, tag + "_gstrap")
    stub(x + d, dn, buses[dn], pad_ds, tag + "_dstub")
    if gate_bus_layer == "m4":
        g.stub_m5bus(x + gt, gn, buses[gn], pad_g, tag + "_gstub")
    else:
        stub(x + gt, gn, buses[gn], pad_g, tag + "_gstub")
    stub(x + s, sn, buses[sn], pad_ds, tag + "_sstub")
    stub(x + guard, guardnet, buses[guardnet], pad_ds, tag + "_guard")

def paint_buses(g, buses, x0, x1, layer="metal3"):
    for net, by in buses.items():
        g.paint(layer, x0, by - 0.3, x1, by + 0.3, net, "bus_" + net)

# ---------------------------------------------------------------- servo/diffpair
def build_pair(cell, tail_fingers, pin_names):
    """pin_names: dict role->net for inp, inn, out. Servo: X/VREF/PG.
    Diffpair: INP/INN/OUT."""
    inp, inn, out = pin_names["inp"], pin_names["inn"], pin_names["out"]
    g = Gen(); t = g.tcl
    t.append(f"load {cell}")
    # NMOS bottom row pitch5.0 L2, tail L1.5 fingers centre
    if tail_fingers == 1:
        nseq = ["D", "M1", "M2", "TAIL", "M2", "M1", "D"]
    else:
        nseq = ["D", "M1", "M2", "TAIL", "TAIL", "M2", "M1", "D"]
    nnets = {"M1": ("D1", inp, "TAIL"), "M2": (out, inn, "TAIL"),
             "TAIL": ("TAIL", "VBTAIL", "VSS"), "D": ("VSS", "VSS", "VSS")}
    for c, kind in enumerate(nseq):
        L = 1.5 if kind == "TAIL" else 2
        fet_finger(g, f"n{c}_{kind}", "n", c * 5.0, 0, 10, L)
    # PMOS top row pitch7.0 L4 flipped y=20.5
    pseq = ["D", "M3", "M4", "M4", "M3", "D"]
    pnets = {"M3": ("D1", "D1", "VDD"), "M4": (out, "D1", "VDD"),
             "D": ("VDD", "VDD", "VDD")}
    for c, kind in enumerate(pseq):
        fet_finger(g, f"p{c}_{kind}", "p", c * 7.0, 20.5, 10, 4, flip=True)
    t += ["select top cell", "expand"]
    buses = {"VSS": 11.9, "TAIL": 13.0, "D1": 14.1, out: 15.2,
             inp: 16.3, inn: 17.4, "VBTAIL": 18.5, "VDD": 19.6}
    xmax = max(len(nseq) * 5.0, len(pseq) * 7.0) + 2.0
    paint_buses(g, buses, -2.0, xmax)
    for c, kind in enumerate(nseq):
        L = 1.5 if kind == "TAIL" else 2
        fet_straps_stubs(g, c * 5.0, 0, 10, L, nnets[kind], "VSS", buses,
                         "bot", f"n{c}_{kind}")
    for c, kind in enumerate(pseq):
        fet_straps_stubs(g, c * 7.0, 20.5, 10, 4, pnets[kind], "VDD", buses,
                         "top", f"p{c}_{kind}")
    pins = {n: (-1.5, buses[n]) for n in ["VDD", "VSS", inp, inn, out, "VBTAIL"]}
    internal = {n: (-1.5, buses[n]) for n in ["D1", "TAIL"]}
    bbox = [-2.0, -0.3, xmax, 32.3]
    cents = {}
    for seq, pitch, pref in [(nseq, 5.0, "n"), (pseq, 7.0, "p")]:
        for k in Counter(seq):
            pts = [c * pitch + pitch / 2 for c, kk in enumerate(seq) if kk == k]
            cents[pref + k] = dict(n=len(pts), cx=sum(pts) / len(pts))
    model = dict(cell=cell, nseq=nseq, pseq=pseq, buses=buses, centroids=cents,
                 bbox_um=bbox, bbox_area_um2=(bbox[2]-bbox[0])*(bbox[3]-bbox[1]),
                 sizing="M1/M2 W20/L2, M3/M4 W20/L4, tail W%d/L1.5" % (10*tail_fingers))
    lines = [f"* MISSION008 {cell} NMOS pair W20/L2 PMOS mirror W20/L4 tail W{10*tail_fingers}/L1.5",
             f".subckt {cell} {inp} {inn} {out} VDD VSS VBTAIL"]
    for k, L in [("M1", 2), ("M2", 2)]:
        dn, gn, sn = nnets[k]
        for i in range(1, Counter(nseq)[k] + 1):
            lines.append(f"X{k}_{i} {dn} {gn} {sn} VSS nfet_03v3 w=10u l={L}u m=1 par=1")
    for i in range(1, tail_fingers + 1):
        lines.append(f"XTAIL_{i} TAIL VBTAIL VSS VSS nfet_03v3 w=10u l=1.5u m=1 par=1")
    for i in range(1, Counter(nseq)["D"] + 1):
        lines.append(f"XND{i} VSS VSS VSS VSS nfet_03v3 w=10u l=2u m=1 par=1")
    for k in ["M3", "M4"]:
        dn, gn, sn = pnets[k]
        for i in range(1, Counter(pseq)[k] + 1):
            lines.append(f"X{k}_{i} {dn} {gn} {sn} VDD pfet_03v3 w=10u l=4u m=1 par=1")
    for i in range(1, Counter(pseq)["D"] + 1):
        lines.append(f"XPD{i} VDD VDD VDD VDD pfet_03v3 w=10u l=4u m=1 par=1")
    lines.append(".ends")
    return finish_tcl(g, cell, pins, internal), model, "\n".join(lines) + "\n"

def build_servo():
    return build_pair("servo_amp", 1, {"inp": "X", "inn": "VREF", "out": "PG"})

def build_diffpair():
    return build_pair("diffpair_nmos", 2, {"inp": "INP", "inn": "INN", "out": "OUT"})

# ---------------------------------------------------------------- resistors
def resistor(g, inst, dev, x, y, w, seg, nx):
    g.tcl.append(f"box {lam(x)} {lam(y)} {lam(x)+10} {lam(y)+10}")
    g.tcl.append(f"magic::gencell gf180mcu::{dev} {inst} -spice w {w:g}u l {seg:g}u m 1 snake 1 nx {nx}")

def resistor_terminals(dev, w, nx, x, y):
    """Return (cx1, cx2, guard_cx, width, height_factor) placement-relative.
    Terminal y band y+0.845..y+1.075, guard strip y-0.115..y+0.115."""
    if dev == "ppolyf_u" and w == 4 and nx == 2:
        return x + 2.78, x + 7.18, x + 4.98, 10.56
    if dev == "ppolyf_u" and w == 4 and nx == 4:
        return x + 2.78, x + 16.0, x + 9.38, 19.36
    if dev == "ppolyf_u_1k" and w == 2 and nx == 4:
        return x + 2.18, x + 9.38, x + 5.78, 11.56
    raise ValueError((dev, w, nx))

def resistor_connect(g, dev, w, nx, x, y, net1, net2, guardnet, buses, tag, guard_dx=0.0, guard_m4=False):
    cx1, cx2, gcx, width = resistor_terminals(dev, w, nx, x, y)
    gcx += guard_dx
    for cx, net in [(cx1, net1), (cx2, net2)]:
        g.stub_m2(cx, net, buses[net], (y + 0.7, y + 1.2), tag + "_" + net)
    if guard_m4:
        g.stub_m4(gcx, guardnet, buses[guardnet], (y - 0.2, y + 0.2), tag + "_guard")
    else:
        g.stub_m2(gcx, guardnet, buses[guardnet], (y - 0.2, y + 0.2), tag + "_guard")
    return width

# ---------------------------------------------------------------- comp_rc
def build_comp():
    g = Gen(); t = g.tcl; cell = "comp_rc"
    t.append(f"load {cell}")
    # MIM cap 32x32 at origin, bbox 0..34.4 x 0..33.2, bottom plate
    # metal4 frame, top plate metal5 strip x33.65..34.09
    t.append("box 0 0 10 10")
    t.append("magic::gencell gf180mcu::cap_mim_2p0fF cdev -spice w 32u l 32u nx 1 ny 1")
    # Rcomp ppolyf_u_1k w2 nx4 seg25.84 at x=38
    resistor(g, "rdev", "ppolyf_u_1k", 38.0, 0, 2, 25.84, 4)
    t += ["select top cell", "expand"]
    buses = {"X": -2.0, "M": -3.2, "PG": -4.4, "VSS": -5.6}
    paint_buses(g, buses, -2.0, 51.0)
    # cap bottom plate (X): metal4 extension down to X bus + via3
    g.paint("metal4", 1.7, -2.3, 2.3, 0.35, "X", "cap_bot_ext")
    g.paint("via3", 1.85, -2.15, 2.15, -1.85, "X", "cap_bot_via")
    # cap top plate (M): metal4 pad on mimcapcontact centre + via4 +
    # metal5 route out over the TOP (right via4 strip is bottom-plate
    # contact; crossing it shorts M to X - probe-proven, see REPORT)
    g.paint("metal4", 15.7, 15.7, 16.3, 16.3, "M", "cap_top_pad")
    g.paint("via4", 15.85, 15.85, 16.15, 16.15, "M", "cap_top_via")
    g.paint("metal5", 15.7, 15.7, 16.3, 35.3, "M", "cap_top_v1")
    g.paint("metal5", 15.7, 34.7, 36.3, 35.3, "M", "cap_top_h")
    g.paint("metal5", 35.7, -3.5, 36.3, 35.3, "M", "cap_top_v")
    g.paint("via4", 35.85, -3.35, 36.15, -3.05, "M", "cap_top_via4")
    g.paint("metal4", 35.7, -3.5, 36.3, -2.9, "M", "cap_top_m4pad")
    g.paint("via3", 35.85, -3.35, 36.15, -3.05, "M", "cap_top_via3")
    # resistor M (t1) PG (t2) guard VSS
    resistor_connect(g, "ppolyf_u_1k", 2, 4, 38.0, 0, "M", "PG", "VSS", buses, "rcomp")
    pins = {n: (-1.5, buses[n]) for n in ["PG", "X", "VSS"]}
    internal = {"M": (-1.5, buses["M"])}
    bbox = [-2.0, -5.9, 51.0, 35.3]
    model = dict(cell=cell, buses=buses, bbox_um=bbox,
                 bbox_area_um2=(bbox[2]-bbox[0])*(bbox[3]-bbox[1]),
                 sizing="cap_mim_2p0fF 32x32um ~2.05pF series ppolyf_u_1k w2 nx4 seg25.84 len~99u R~50k")
    lines = ["* MISSION008 comp_rc Miller 2pF+50k PG-X",
             ".subckt comp_rc PG X VSS",
             "XC M X cap_mim_2f0_m4m5_noshield c_width=32u c_length=32u",
             "XR M PG VSS ppolyf_u_1k r_length=99u r_width=2u",
             ".ends"]
    return finish_tcl(g, cell, pins, internal), model, "\n".join(lines) + "\n"

# ---------------------------------------------------------------- trim_rset
TRIM_SEGS = [("S32", 32), ("S16", 16), ("S8", 8), ("S4", 4),
             ("S2", 2), ("S1", 1), ("S05", 0.5)]
RNOM_LEN = 137.0  # um at w4, Rnom 12.17k (mission007 rset)

def build_trim():
    g = Gen(); t = g.tcl; cell = "trim_rset"
    t.append(f"load {cell}")
    # resistors: base nx4 slot x0 w21, segments nx2 slots w12
    base_len = 0.80 * RNOM_LEN
    base_seg = (base_len + 9.76) / 4
    resistor(g, "rbase", "ppolyf_u", 0, 0, 4, round(base_seg, 2), 4)
    seg_x = {}
    x = 21.0
    seg_info = {}
    for name, pct in TRIM_SEGS:
        target_len = pct / 100 * RNOM_LEN
        if pct >= 4:
            seg = (target_len + 2.56) / 2
            seg_info[name] = dict(pct=pct, target_len_um=target_len, seg_um=round(seg, 3), style="snake_nx2")
            resistor(g, "r" + name.lower(), "ppolyf_u", x, 0, 4, round(seg, 2), 2)
        else:
            # snake seg<w extracts r_width=seg (wrong R); straight nx1 exact
            # for l>=1.0, l0.7 extracts r_length=1.0 (S05 step 0.73% not 0.5%)
            seg_info[name] = dict(pct=pct, target_len_um=max(target_len, 1.0),
                                  seg_um=round(max(target_len, 0.7), 3), style="straight_nx1")
            g.tcl.append(f"box {lam(x)} 0 {lam(x)+10} 10")
            g.tcl.append(f"magic::gencell gf180mcu::ppolyf_u r{name.lower()} -spice w 4u l {max(target_len,0.7):g}u m 1 snake 0 nx 1")
        seg_x[name] = x
        x += 12.0
    xmax_res = x  # 105
    # switches: W20/L0.5 x3 per segment + 2 dummies, pitch3.5, row y=-36
    sw_seq = ["D"] + [n for n, _ in TRIM_SEGS for _ in range(3)] + ["D"]
    for c, kind in enumerate(sw_seq):
        fet_finger(g, f"sw{c}_{kind}", "n", c * 3.5, -36.0, 20, 0.5)
    t += ["select top cell", "expand"]
    # chain buses metal3 only; gate joins metal4 below switch row
    # (full-width metal4 gate buses interleaved/overlapping chain buses
    # shorted N3/N4/N6 to VSS in extraction - measured, removed)
    order = ["X", "N0", "N1", "N2", "N3", "N4", "N5", "N6", "VSS"]
    buses = {n: -2.0 - 1.15 * i for i, n in enumerate(order)}
    paint_buses(g, buses, -2.0, xmax_res + 2.0)
    gate_buses = {"T" + n[1:]: -50.0 for n, _ in TRIM_SEGS}
    for gi, (name, _) in enumerate(TRIM_SEGS):
        gnet = "T" + name[1:]
        gx0 = (1 + 3 * gi) * 3.5 + 1.2; gx1 = (3 + 3 * gi) * 3.5 + 1.2
        g.paint("metal4", gx0 - 0.3, -50.3, gx1 + 0.3, -49.7, gnet, "gjoin_" + gnet)
    all_buses = dict(buses); all_buses.update(gate_buses)
    # resistor connections: chain X-BASE-N0-S32-N1-...-S05-VSS
    resistor_connect(g, "ppolyf_u", 4, 4, 0, 0, "X", "N0", "VSS", buses, "rbase", guard_m4=True)
    nodes = ["N0", "N1", "N2", "N3", "N4", "N5", "N6", "VSS"]
    for i, (name, pct) in enumerate(TRIM_SEGS):
        if pct >= 4:
            resistor_connect(g, "ppolyf_u", 4, 2, seg_x[name], 0,
                             nodes[i], nodes[i + 1], "VSS", buses, "r" + name.lower(),
                             guard_m4=True)  # metal4 guard stub avoids switch-stub metal2 verticals
        else:
            # straight: bottom terminal = lower node, top terminal routed
            # metal2 side channel down to upper node bus
            rx = seg_x[name]; cx = round((rx + 2.78) * 20) / 20
            g.stub_m2(cx, nodes[i + 1], buses[nodes[i + 1]], (0.7, 1.2), "r" + name.lower() + "_bot")
            g.stub_m4(rx + 5.0, "VSS", buses["VSS"], (-0.2, 0.2), "r" + name.lower() + "_guard")
            llen = max(pct / 100 * RNOM_LEN, 0.7)
            top_y = round((llen + 1.62) * 20) / 20
            g.paint("metal1", cx - 0.3, top_y - 0.25, cx + 0.3, top_y + 0.25, nodes[i], "r" + name.lower() + "_toppad")
            g.paint("m2c", cx - 0.15, top_y - 0.15, cx + 0.15, top_y + 0.15, nodes[i], "r" + name.lower() + "_topvia")
            g.paint("metal2", cx - 0.2, top_y - 0.2, rx + 6.5, top_y + 0.2, nodes[i], "r" + name.lower() + "_toph")
            g.paint("metal2", rx + 6.1, buses[nodes[i]] - 0.3, rx + 6.5, top_y + 0.2, nodes[i], "r" + name.lower() + "_topv")
            g.paint("m3c", rx + 6.15, buses[nodes[i]] - 0.15, rx + 6.45, buses[nodes[i]] + 0.15, nodes[i], "r" + name.lower() + "_topbusvia")
    # switch connections
    for c, kind in enumerate(sw_seq):
        if kind == "D":
            nets = ("VSS", "VSS", "VSS")
        else:
            i = [n for n, _ in TRIM_SEGS].index(kind)
            nets = (nodes[i], "T" + kind[1:], nodes[i + 1])
        fet_straps_stubs(g, c * 3.5, -36.0, 20, 0.5, nets, "VSS", all_buses,
                         "sw", f"sw{c}_{kind}",
                         gate_bus_layer="m4" if kind != "D" else "m3")
    pins = {"X": (-1.5, buses["X"]), "VSS": (-1.5, buses["VSS"])}
    for gi, (name, _) in enumerate(TRIM_SEGS):
        gnet = "T" + name[1:]
        pins[gnet] = ((2 + 3 * gi) * 3.5 + 1.2, -50.0)
    internal = {n: (-1.5, buses[n]) for n in nodes[:-1]}
    bbox = [-2.0, -50.3, xmax_res + 2.0, 33.03]
    model = dict(cell=cell, buses=buses, gate_buses=gate_buses, seg_info=seg_info,
                 base_len_um=base_len, base_seg_um=round(base_seg, 3),
                 bbox_um=bbox, bbox_area_um2=(bbox[2]-bbox[0])*(bbox[3]-bbox[1]),
                 sizing="base0.80x + bypass segs 32/16/8/4/2/1/0.5% Rnom, switches W60/L0.5")
    lines = ["* MISSION008 trim_rset base0.80x + binary bypass segments, switches W60/L0.5",
             ".subckt trim_rset X VSS T32 T16 T8 T4 T2 T1 T05",
             f"XRB X N0 VSS ppolyf_u r_length={base_len:g}u r_width=4u"]
    for i, (name, pct) in enumerate(TRIM_SEGS):
        lines.append(f"XR{name} {nodes[i]} {nodes[i+1]} VSS ppolyf_u "
                     f"r_length={seg_info[name]['target_len_um']:g}u r_width=4u")
        for j in range(1, 4):
            lines.append(f"XSW{name}_{j} {nodes[i]} T{name[1:]} {nodes[i+1]} VSS "
                         f"nfet_03v3 w=20u l=0.5u m=1 par=1")
    for j in range(1, 3):
        lines.append(f"XSWD{j} VSS VSS VSS VSS nfet_03v3 w=20u l=0.5u m=1 par=1")
    lines.append(".ends")
    return finish_tcl(g, cell, pins, internal), model, "\n".join(lines) + "\n"

# ---------------------------------------------------------------- clamp_valid
def build_clamp():
    g = Gen(); t = g.tcl; cell = "clamp_valid"
    t.append(f"load {cell}")
    nseq = ["D", "DETN", "DETN", "INVN", "KEEP", "CLAMP", "D"]
    nnets = {"DETN": ("VALID_N", "X", "VSS"), "INVN": ("VALID", "VALID_N", "VSS"),
             "KEEP": ("VALID_N", "VALID", "VSS"), "CLAMP": ("CLD", "VALID_N", "VSS"),
             "D": ("VSS", "VSS", "VSS")}
    for c, kind in enumerate(nseq):
        fet_finger(g, f"n{c}_{kind}", "n", c * 4.6, 0, 10, 1.5)
    pseq = ["D", "DETSW", "DETP", "INVP", "D", "D"]
    # DETSW disconnects detector after VALID (static crowbar 109uA measured
    # without it); keeper NMOS holds VALID_N low thereafter.
    pnets = {"DETP": ("VALID_N", "X", "DETVDD"), "INVP": ("VALID", "VALID_N", "VDD"),
             "DETSW": ("DETVDD", "VALID", "VDD"), "D": ("VDD", "VDD", "VDD")}
    for c, kind in enumerate(pseq):
        fet_finger(g, f"p{c}_{kind}", "p", c * 5.0, 20.5, 10, 2, flip=True)
    # Rclamp ppolyf_u_1k w2 nx4 seg25.84 at x=36
    resistor(g, "rclamp", "ppolyf_u_1k", 36.0, 0, 2, 25.84, 4)
    t += ["select top cell", "expand"]
    buses = {"VSS": 11.9, "VALID_N": 13.0, "VALID": 14.1, "X": 15.2,
             "CLD": 16.3, "PG": 17.4, "DETVDD": 18.5, "VDD": 19.6}
    paint_buses(g, buses, -2.0, 49.5)
    for c, kind in enumerate(nseq):
        fet_straps_stubs(g, c * 4.6, 0, 10, 1.5, nnets[kind], "VSS", buses,
                         "bot", f"n{c}_{kind}")
    for c, kind in enumerate(pseq):
        fet_straps_stubs(g, c * 5.0, 20.5, 10, 2, pnets[kind], "VDD", buses,
                         "top", f"p{c}_{kind}")
    resistor_connect(g, "ppolyf_u_1k", 2, 4, 36.0, 0, "CLD", "PG", "VSS", buses, "rclamp")
    pins = {n: (-1.5, buses[n]) for n in ["X", "PG", "VDD", "VSS", "VALID"]}
    internal = {n: (-1.5, buses[n]) for n in ["VALID_N", "CLD", "DETVDD"]}
    bbox = [-2.0, -0.3, 49.5, 32.3]
    model = dict(cell=cell, nseq=nseq, pseq=pseq, buses=buses, bbox_um=bbox,
                 bbox_area_um2=(bbox[2]-bbox[0])*(bbox[3]-bbox[1]),
                 sizing="detector PMOS W10/L2 NMOS W20/L1.5 trip~1.05V, keeper/clamp W10/L1.5, Rclamp50k")
    lines = ["* MISSION008 clamp_valid detector+keeper+PG clamp via 50k",
             ".subckt clamp_valid X PG VDD VSS VALID",
             "XDETP VALID_N X DETVDD VDD pfet_03v3 w=10u l=2u m=1 par=1",
             "XDETSW DETVDD VALID VDD VDD pfet_03v3 w=10u l=2u m=1 par=1",
             "XDETN1 VALID_N X VSS VSS nfet_03v3 w=10u l=1.5u m=1 par=1",
             "XDETN2 VALID_N X VSS VSS nfet_03v3 w=10u l=1.5u m=1 par=1",
             "XINVP VALID VALID_N VDD VDD pfet_03v3 w=10u l=2u m=1 par=1",
             "XINVN VALID VALID_N VSS VSS nfet_03v3 w=10u l=1.5u m=1 par=1",
             "XKEEP VALID_N VALID VSS VSS nfet_03v3 w=10u l=1.5u m=1 par=1",
             "XCLAMP CLD VALID_N VSS VSS nfet_03v3 w=10u l=1.5u m=1 par=1",
             "XRCLAMP CLD PG VSS ppolyf_u_1k r_length=99u r_width=2u"]
    for i in range(1, 3):
        lines.append(f"XND{i} VSS VSS VSS VSS nfet_03v3 w=10u l=1.5u m=1 par=1")
    for i in range(1, 4):
        lines.append(f"XPD{i} VDD VDD VDD VDD pfet_03v3 w=10u l=2u m=1 par=1")
    lines.append(".ends")
    return finish_tcl(g, cell, pins, internal), model, "\n".join(lines) + "\n"

BUILDERS = [("servo_amp", build_servo), ("diffpair_nmos", build_diffpair),
            ("comp_rc", build_comp), ("trim_rset", build_trim),
            ("clamp_valid", build_clamp)]

if __name__ == "__main__":
    out = sys.argv[1]; os.makedirs(out, exist_ok=True)
    models = {}
    for name, builder in BUILDERS:
        tcl, model, schem = builder()
        open(os.path.join(out, f"gen_{name}.tcl"), "w").write(tcl)
        open(os.path.join(out, f"schematic_{name}.spice"), "w").write(schem)
        models[name] = model
        print(name, "bbox", model["bbox_um"], "area", round(model["bbox_area_um2"], 1))
    json.dump(models, open(os.path.join(out, "model.json"), "w"), indent=1)
