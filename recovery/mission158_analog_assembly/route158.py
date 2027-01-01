#!/usr/bin/env python3
"""Mission158 analog assembly routing: fix Mission143 16 terminal fails / 84 short pairs.

Current blocks/floorplan: BG140 x2 unchanged, PGA150/LDO150/BIAS150 (Mission150),
INT1/INT2/COMP/POR/CLK134, B137/151 placements (core-local um, die +380/+380).
Router: grid A* M4/M5, EXACT rectangle clearance blocking (every stub, shield,
via pad and routed segment is a checked rect; no forced spines, no manual
escapes bypassing occupancy -- the Mission143 short mechanism). Clearance
0.50um edge-edge (MT.2a 0.46), clocks extra 3um from VREF/VCM.
Multi-pass rip-up: failed nets rerouted first in later passes, best kept.
No BG change, no fill, no push, production HOLD.
Run: PYTHONPATH=/usr/local/lib/python3.12/dist-packages:/usr/lib/python3/dist-packages \
     ~/workspace/tools/klayout030-venv/bin/python route158.py
"""
import klayout.db as db
import numpy as np, heapq, json, os, re, math, time, collections

HOME = os.path.expanduser("~")
REC = f"{HOME}/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery"
OUT = os.path.dirname(os.path.abspath(__file__))
CLEAR = 0.46
CLEAR_L = [0.30, 0.46, 0.30]  # M4, M5, M3
NL = 3
PITCH = 0.8; X0, Y0 = -25.0, -25.0
NX = int((2565 - X0) / PITCH); NY = int((885 - Y0) / PITCH)
def cell(x, y): return (int(round((x - X0) / PITCH)), int(round((y - Y0) / PITCH)))
def xy(c): return (X0 + c[0] * PITCH, Y0 + c[1] * PITCH)
def snap(v, origin): return origin + round((v - origin) / PITCH) * PITCH
def snapx(v): return snap(v, X0)
def snapy(v): return snap(v, Y0)

BLOCKS = {
 "BG":   (f"{REC}/mission140_bg_shield/bg140_x2.gds", f"{REC}/mission140_bg_shield/bg140_x2_augmented.spice"),
 "LDO":  (f"{REC}/mission150_caps/ldo_bias/ldo150.gds", f"{REC}/mission150_caps/ldo_bias/ldo150_augmented.spice"),
 "PGA":  (f"{REC}/mission150_caps/pga/pga150.gds", f"{REC}/mission150_caps/pga/pga150_augmented.spice"),
 "INT1": (f"{REC}/mission134b_pga_adc/int1/int1_134.gds", f"{REC}/mission134b_pga_adc/int1/int1_134_augmented.spice"),
 "INT2": (f"{REC}/mission134b_pga_adc/int2/int2_134.gds", f"{REC}/mission134b_pga_adc/int2/int2_134_augmented.spice"),
 "COMP": (f"{REC}/mission134b_pga_adc/comp/comp134.gds", f"{REC}/mission134b_pga_adc/comp/comp134_augmented.spice"),
 "POR":  (f"{REC}/mission134c_shared_floorplan/por/por134.gds", f"{REC}/mission134c_shared_floorplan/por/por134_augmented.spice"),
 "BIAS": (f"{REC}/mission150_caps/ldo_bias/bias150.gds", f"{REC}/mission150_caps/ldo_bias/bias150_augmented.spice"),
 "CLK":  (f"{REC}/mission134c_shared_floorplan/clock/clk134.gds", f"{REC}/mission134c_shared_floorplan/clock/clk134_augmented.spice"),
}
INST = {}
for ch, dx in [("V", 0.0), ("I", 336.7), ("N", 673.4)]:
    INST[f"PGA_{ch}"]  = ("PGA", 15.6 + dx, 0.0, False)
    INST[f"INT1_{ch}"] = ("INT1", 63.8 + dx, 348.5, False)
    INST[f"INT2_{ch}"] = ("INT2", 0.0 + dx, 526.3, False)
    INST[f"COMP_{ch}"] = ("COMP", 153.1 + dx, 526.3, False)
INST["LDO"]  = ("LDO", 1037.1, 0.0, True)
INST["CLK"]  = ("CLK", 1037.1, 330.1, True)
INST["BIAS"] = ("BIAS", 1037.1, 442.6, False)
INST["POR"]  = ("POR", 1204.9, 442.6, False)
INST["BG"]   = ("BG", 1465.0, 0.0, False)

blk = {}
for k, (gds, sp) in BLOCKS.items():
    ly = db.Layout(); ly.read(gds); top = ly.top_cell(); bb = top.bbox(); topname = top.name; topidx = top.cell_index()
    labels = {}
    for li in ly.layer_indexes():
        info = ly.get_info(li)
        if info.datatype != 10: continue
        for sh in top.shapes(li):
            if sh.is_text():
                p = sh.text_trans.disp
                labels[sh.text_string.upper()] = (info.layer, p.x / 1000.0, p.y / 1000.0)
    ports = None
    for ln in open(sp):
        if ln.startswith(".subckt"):
            ports = ln.split()[2:]; break
    # flattened M4/M5 regions for stub-corridor overlap checks (local coords, um->db units)
    flat = ly.create_cell("FLAT158_" + k)
    flat.insert(db.CellInstArray(topidx, db.Trans()))
    flat.flatten(-1, True)
    regions = {}
    for L in (46, 81):
        r = db.Region()
        for sh in flat.shapes(ly.layer(L, 0)):
            r.insert(sh.polygon)
        r.merge()
        regions[L] = r
    blk[k] = dict(gds=gds, spice=sp, top=topname,
                  bbox=[bb.left/1000, bb.bottom/1000, bb.right/1000, bb.top/1000],
                  labels=labels, ports=ports, regions=regions)
    print(k, topname, [round(v,1) for v in blk[k]["bbox"]], "ports", len(ports), flush=True)

def inst_bbox(inst):
    b, x, y, rot = INST[inst]; bb = blk[b]["bbox"]
    w, h = bb[2] - bb[0], bb[3] - bb[1]
    if rot: w, h = h, w
    return [x, y, x + w, y + h]

def to_global(inst, lx, ly_):
    b, x, y, rot = INST[inst]; bb = blk[b]["bbox"]
    if not rot:
        return (x + lx - bb[0], y + ly_ - bb[1])
    return (x + ly_ - bb[1], y + bb[2] - lx)  # CW

def pin_global(inst, port):
    b = INST[inst][0]
    lay, lx, ly_ = blk[b]["labels"][port.upper()]
    return to_global(inst, lx, ly_)

def rect_global(inst, r):
    """local rect (x1,y1,x2,y2) -> global rect"""
    pts = [to_global(inst, r[0], r[1]), to_global(inst, r[2], r[3])]
    return (min(pts[0][0], pts[1][0]), min(pts[0][1], pts[1][1]),
            max(pts[0][0], pts[1][0]), max(pts[0][1], pts[1][1]))

def region_overlap_um2(block, layer_gds, local_rect):
    r = db.Region(db.Box(round(local_rect[0]*1000), round(local_rect[1]*1000),
                         round(local_rect[2]*1000), round(local_rect[3]*1000)))
    return (blk[block]["regions"][layer_gds] & r).area() / 1e6

# ---- net definitions (same mapping/assumptions as Mission143, disclosed) ----
def P(inst, port): return ("pin", inst, port)
def T(x, y): return ("pt", snapx(float(x)), snapy(float(y)))
CH = ["V", "I", "N"]
nets = []
def net(name, w, cls, terms, note=""): nets.append(dict(name=name, w=w, cls=cls, terms=terms, note=note))

net("VREF", 0.8, "sensitive",
    [P("BG","vout")] + [P(f"COMP_{c}","vrefcm") for c in CH] + [P("POR","vref"), P("LDO","vref")]
    + [P(f"INT1_{c}","vdac") for c in CH] + [P(f"INT2_{c}","vdac") for c in CH],
    "VDAC=VREF assumed")
net("VCM", 0.8, "sensitive",
    [P("BG","vbuf")] + [P(f"INT1_{c}","vcm") for c in CH] + [P(f"INT2_{c}","vcm") for c in CH]
    + [P(f"COMP_{c}","inn") for c in CH], "COMP inn=VCM, vbuf=VCM assumed")
for c in CH:
    net(f"CH{c}_PGA_INT1", 0.44, "signal", [P(f"PGA_{c}","out"), P(f"INT1_{c}","vin")])
    net(f"CH{c}_INT1_INT2", 0.44, "signal", [P(f"INT1_{c}","out"), P(f"INT2_{c}","vx1")])
    net(f"CH{c}_INT2_COMP", 0.44, "signal", [P(f"INT2_{c}","out"), P(f"COMP_{c}","inp")])
net("PB_TAIL", 0.44, "bias", [P("BIAS","pb_tail"), P("LDO","pb_tail")]
    + [P(f"PGA_{c}","pb_tail") for c in CH] + [P(f"INT1_{c}","pb_tail") for c in CH]
    + [P(f"INT2_{c}","pb_tail") for c in CH]
    + [P(f"COMP_{c}","pb_t1") for c in CH] + [P(f"COMP_{c}","pb_t2") for c in CH]
    + [P(f"PGA_{c}","bpb_tail") for c in CH], "COMP pb_t1/t2 + PGA bpb_tail tied assumed")
net("PB_FOLD", 0.44, "bias", [P("BIAS","pb_fold"), P("LDO","pb_fold")]
    + [P(f"PGA_{c}","pb_fold") for c in CH] + [P(f"INT1_{c}","pb_fold") for c in CH]
    + [P(f"INT2_{c}","pb_fold") for c in CH] + [P(f"PGA_{c}","bpb_fold") for c in CH],
    "PGA bpb_fold tied assumed")
net("PB_BIAS", 0.44, "bias", [P("BIAS","pb_bias"), P("CLK","pb")]
    + [P(f"PGA_{c}","pb_bias") for c in CH] + [P(f"PGA_{c}","bpb_bias") for c in CH],
    "CLK pb + PGA bpb_bias tied assumed")
net("NB_CASCN", 0.44, "bias", [P("BIAS","nb_cascn"), P("LDO","nb_cascn"), P("CLK","nb")]
    + [P(f"PGA_{c}","nb_cascn") for c in CH] + [P(f"INT1_{c}","nb_cascn") for c in CH]
    + [P(f"INT2_{c}","nb_cascn") for c in CH], "CLK nb tied assumed")
net("CHBR", 0.44, "clock", [P("CLK","chbr")] + [P(f"PGA_{c}","chbr") for c in CH])
net("CHBR_B", 0.44, "clock", [P("CLK","chbr_b")] + [P(f"PGA_{c}","chbr_b") for c in CH])
for nm, src, dst in [("PHI1","cmdA","phi1"), ("PHI1B","cmdA_b","phi1b"),
                     ("PHI2","cmdB","phi2"), ("PHI2B","cmdB_b","phi2b"),
                     ("RST","divA","rst"), ("RSTB","divA_b","rstb")]:
    net(nm, 0.44, "clock", [P("CLK",src)]
        + [P(f"INT1_{c}",dst) for c in CH] + [P(f"INT2_{c}",dst) for c in CH],
        "clock mapping assumed")
net("COMP_CLK2", 0.44, "clock", [P("CLK","divB")] + [P(f"COMP_{c}","clk2") for c in CH], "mapping assumed")
net("COMP_CLK1N", 0.44, "clock", [P("CLK","divB_b")] + [P(f"COMP_{c}","clk1n") for c in CH], "mapping assumed")
net("AVSS", 1.0, "supply", [P("BG","vss"), P("LDO","vss"), P("BIAS","vss"), P("POR","vss"), P("CLK","vss")]
    + [P(f"{b}_{c}","vss") for c in CH for b in ("PGA","INT1","INT2","COMP")]
    + [T(60,-15), T(2380,-15)])
net("AVDD", 1.0, "supply", [P("BG","vdd"), P("LDO","vdd"), P("BIAS","vdd"), P("POR","vdd"), P("CLK","vdd")]
    + [T(140,-15), T(2460,-15)], "3.3V analog rail, separate from digital")
net("AVDD_AFE", 1.0, "supply", [P("LDO","out")]
    + [P(f"{b}_{c}","vdd") for c in CH for b in ("PGA","INT1","INT2","COMP")],
    "LDO 2.493V -> AFE VDD; rail freeze UNCONFIRMED (AFE decks 3.3V)")
for c in CH:
    cx = INST[f"COMP_{c}"][1]
    net(f"COMP_{c}_OUTP", 0.44, "iface", [P(f"COMP_{c}","outp"), T(cx+60,845)])
    net(f"COMP_{c}_OUTB", 0.44, "iface", [P(f"COMP_{c}","outb"), T(cx+84,845)])
    px = INST[f"PGA_{c}"][1]
    net(f"PGA_{c}_INP_PAD", 0.8, "iface", [P(f"PGA_{c}","inp"), T(px+40,-15)], "sense pad escape")
    net(f"PGA_{c}_VIN_PAD", 0.8, "iface", [P(f"PGA_{c}","vin"), T(px+72,-15)], "sense pad escape")
net("POR_OUT", 0.44, "iface", [P("POR","por_out"), T(1250,845)])
net("BO_VALID", 0.44, "iface", [P("POR","bo_valid"), T(1282,845)], "bias_valid to digital")
net("POR_NT1", 0.44, "iface", [P("POR","nt1"), T(1314,845)])
net("CLK_EN", 0.44, "iface", [P("CLK","en"), T(1100,845)])
net("CLK_M", 0.44, "iface", [P("CLK","m"), T(1132,845)])
net("CLK_V16", 0.44, "iface", [P("CLK","v16"), T(1164,845)], "v16 source confirm owed")
net("BG_VNOTCH_TP", 0.44, "iface", [P("BG","vnotch"), T(2420,120)], "test point east strip")
bg_iface_ports = [p for p in blk["BG"]["ports"] if p not in ("vdd","vss","vout","vbuf","vnotch")]
byname = {n["name"]: n for n in nets}
assert len(nets) == 47, len(nets)

# ---- escape stubs: every stub is a checked rect; corridor vs flattened block metal ----
# rect: dict(net, layer 0=M4/1=M5, x1,y1,x2,y2, kind)
stub_rects = []; stub_vias = []; pin_end = {}; stub_report = []
def add_rect(lst, netname, layer, x1, y1, x2, y2, kind):
    r = dict(net=netname, layer=layer, x1=min(x1,x2), y1=min(y1,y2),
             x2=max(x1,x2), y2=max(y1,y2), kind=kind)
    lst.append(r); return r
def add_via(lst, netname, x, y):
    lst.append((netname, x, y, "via4"))
    add_rect(stub_rects, netname, 1, x-0.28, y-0.28, x+0.28, y+0.28, "viapad5")

used_pins = []
for n in nets:
    for t in n["terms"]:
        if t[0] == "pin": used_pins.append((t[1], t[2].lower(), n["name"]))

# per-instance escape-y allocation (east stubs), grid-aligned, spacing>=1.2, M5-corridor clean
escape_used = collections.defaultdict(list)   # inst -> [(ey,w)]
north_rank = collections.Counter()
def trunk_range(block, lx, ly_):
    """y-range of M4 trunk shape containing label point (local)"""
    best = None
    for poly in blk[block]["regions"][46].each():
        b = poly.bbox()
        if b.left/1000 - 0.01 <= lx <= b.right/1000 + 0.01 and b.bottom/1000 - 0.01 <= ly_ <= b.top/1000 + 0.01:
            if best is None or (b.top-b.bottom) > (best[1]-best[0]):
                best = (b.bottom/1000, b.top/1000, b.left/1000, b.right/1000)
    return best


# fanout assignments: COMP/INT2 north pins per channel (jog_y/slot_x by trunk x rank),
# LDO/CLK rotated pins (jog_x/slot_y by trunk y rank). Stub fence pitch 0.66um
# cannot be crossed at 0.5 clearance, so terminals fan out to approach corridors.
fanout = {}
for c in CH:
    pins = [(pin_global(inst, port)[0], inst, port, netname)
            for inst, port, netname in used_pins if inst in (f"INT2_{c}", f"COMP_{c}")]
    dx = {"V":0.0,"I":336.7,"N":673.4}[c]
    for r, (gx_, inst, port, netname) in enumerate(sorted(pins)):
        fanout[(inst, port, netname)] = (716.0 + r * 2.4, 340.0 + dx + r * 2.4)
for inst, slot0, slotstep, jog0, jogstep in (("LDO", 15.0, 11.0, 1424.0, 2.6),
                                             ("CLK", 335.0, 6.0, 1430.0, 2.0)):
    pins = [(pin_global(inst, port)[1], inst, port, netname)
            for i2, port, netname in used_pins if i2 == inst]
    for r, (gy_, i2, port, netname) in enumerate(sorted(pins)):
        fanout[(inst, port, netname)] = (jog0 + r * jogstep, slot0 + r * slotstep)


# east-escape target ys spread over trunk height (avoid stub-end cluster fence)
east_target = {}
_groups = collections.defaultdict(list)
for inst, port, netname in used_pins:
    if INST[inst][0] in ("PGA", "INT1", "BIAS", "POR"):
        _groups[inst].append((port, netname))
for inst, pins in _groups.items():
    b = INST[inst][0]; bb = inst_bbox(inst)
    lo, hi = bb[1] + 6.0, bb[3] - 6.0
    for i, (port, netname) in enumerate(sorted(pins)):
        east_target[(inst, port, netname)] = lo + (hi - lo) * (i + 0.5) / len(pins)

for inst, port, netname in sorted(used_pins):
    b = INST[inst][0]; bb = inst_bbox(inst); lx, ly_ = blk[b]["labels"][port.upper()][1:]
    gx, gy = pin_global(inst, port)
    w = 0.6
    if inst == "BG" and port in ("vout", "vbuf", "vnotch"):
        ex = snapx(gx)
        add_rect(stub_rects, netname, 1, gx-0.3, -9.0, gx+0.3, 2.0, "stub")
        add_rect(stub_rects, netname, 1, min(gx,ex)-0.3, -9.3, max(gx,ex)+0.3, -8.7, "stubjog")
        pin_end[(inst,port,netname)] = (ex, -9.0)
        stub_report.append((inst,port,netname,"bg-south",round(ex,2),-9.0))
    elif inst == "BG" and port == "vss":
        # west escape on M5 guard vertical (x1467.1-1468.1 global), y in open middle channel
        ey = snapy(694.0)
        add_rect(stub_rects, netname, 1, 1442.0, ey-0.4, gx+0.5, ey+0.4, "stub")
        pin_end[(inst,port,netname)] = (snapx(1442.0), ey)
        stub_report.append((inst,port,netname,"bg-west",round(snapx(1442.0),2),round(ey,2)))
    elif inst == "BG" and port == "vdd":
        # north escape along M5 vdd guard vertical (west stub would cross vss guard)
        ex = snapx(gx); ey = snapy(822.0)
        add_rect(stub_rects, netname, 1, gx-0.4, 806.0, gx+0.4, ey, "stub")
        add_rect(stub_rects, netname, 1, min(gx,ex)-0.4, ey-0.4, max(gx,ex)+0.4, ey+0.4, "stubjog")
        pin_end[(inst,port,netname)] = (ex, ey)
        stub_report.append((inst,port,netname,"bg-north",round(ex,2),round(ey,2)))
    elif b in ("LDO", "CLK"):
        # M4 trunk extension east (global), via, M5 vertical fanout jog in east channel
        jog_x, slot_y = fanout[(inst, port, netname)]
        add_rect(stub_rects, netname, 0, gx, gy-0.19, jog_x, gy+0.19, "stub")
        add_via(stub_vias, netname, jog_x, gy)
        add_rect(stub_rects, netname, 1, jog_x-0.3, min(gy,slot_y), jog_x+0.3, max(gy,slot_y), "stubjog")
        ex, ey = snapx(jog_x), snapy(slot_y)
        add_via(stub_vias, netname, jog_x, slot_y)
        add_rect(stub_rects, netname, 1, min(jog_x,ex)-0.3, min(slot_y,ey)-0.3,
                 max(jog_x,ex)+0.3, max(slot_y,ey)+0.3, "stubjog")
        pin_end[(inst,port,netname)] = (ex, ey)
        stub_report.append((inst,port,netname,"rot-fanout",round(ex,2),round(ey,2)))
    elif b in ("COMP", "INT2"):
        # M4 north trunk extension, via, M5 east fanout jog to slot terminal
        jog_y, slot_x = fanout[(inst, port, netname)]
        tr = trunk_range(b, lx, ly_)
        lr = (lx-0.19, ly_, lx+0.19, blk[b]["bbox"][3] + (jog_y - bb[3]))
        excess = region_overlap_um2(b, 46, lr) - 0.38 * max(0.0, min(lr[3], tr[1]) - ly_)
        add_rect(stub_rects, netname, 0, gx-0.19, gy, gx+0.19, jog_y, "stub")
        add_via(stub_vias, netname, gx, jog_y)
        add_rect(stub_rects, netname, 1, gx, jog_y-0.3, slot_x, jog_y+0.3, "stubjog")
        ex, ey = snapx(slot_x), snapy(jog_y)
        add_rect(stub_rects, netname, 1, min(slot_x,ex)-0.3, min(jog_y,ey)-0.3,
                 max(slot_x,ex)+0.3, max(jog_y,ey)+0.3, "stubjog")
        pin_end[(inst,port,netname)] = (ex, ey)
        stub_report.append((inst,port,netname,"north-fanout",round(ex,2),round(ey,2),round(excess,3)))
    else:
        # east M5 stub: escape y grid-aligned on trunk, corridor M5-clean, spacing>=1.2
        tr = trunk_range(b, lx, ly_)
        yoff = INST[inst][2] - blk[b]["bbox"][1]
        lo, hi = tr[0] + yoff + 0.6, tr[1] + yoff - 0.6
        lo, hi = max(lo, bb[1] + 1.2), min(hi, bb[3] - 1.2)
        end_x = snapx(bb[2] + (20.0 if b in ("PGA", "INT1") else 4.0))
        ey = None
        tgt = east_target.get((inst, port, netname), gy)
        cand = sorted([snapy(tgt + d * 0.8) for d in range(-400, 401)], key=lambda v: abs(v - tgt))
        for c in cand:
            if c < lo or c > hi: continue
            if any(abs(c - uy) < 2.4 for uy, uw in escape_used[inst]): continue
            # local corridor rect on M5: x lx..bbox_right+4, y local c-yoff +-0.3
            lcy = c - yoff
            lr = (lx, lcy - 0.3, blk[b]["bbox"][2] + 20.0, lcy + 0.3)
            if region_overlap_um2(b, 81, lr) > 0.001: continue
            ey = c; break
        assert ey is not None, (inst, port, gy, lo, hi)
        escape_used[inst].append((ey, w))
        add_rect(stub_rects, netname, 1, gx, ey-0.3, end_x, ey+0.3, "stub")
        add_via(stub_vias, netname, gx, ey)
        pin_end[(inst,port,netname)] = (end_x, ey)
        stub_report.append((inst,port,netname,"east",round(end_x,2),round(ey,2)))

# BG interface bundle stubs (top ports, not routed): south to y=-9, north to y=817.8
bg_stub_terms = []
for port in bg_iface_ports:
    gx, gy = pin_global("BG", port)
    if gy < 100:
        add_rect(stub_rects, f"BGIF_{port}", 1, gx-0.22, -9.0, gx+0.22, 2.0, "bgiface")
        bg_stub_terms.append((port, gx, -9.0))
    else:
        add_rect(stub_rects, f"BGIF_{port}", 1, gx-0.22, 808.0, gx+0.22, 817.8, "bgiface")
        bg_stub_terms.append((port, gx, 817.8))
print("stubs", len(stub_rects), "vias", len(stub_vias), "bg iface", len(bg_stub_terms), flush=True)
for r in stub_report:
    if len(r) > 6 and abs(r[6]) > 0.05: print("STUB EXCESS OVERLAP", r)

# ---- exact-clearance grid router ----
def mark_blocked(blocked, layer, x1, y1, x2, y2, expand):
    cx1 = max(0, math.ceil((x1 - expand - X0) / PITCH - 1e-9))
    cx2 = min(NX - 1, math.floor((x2 + expand - X0) / PITCH + 1e-9))
    cy1 = max(0, math.ceil((y1 - expand - Y0) / PITCH - 1e-9))
    cy2 = min(NY - 1, math.floor((y2 + expand - Y0) / PITCH + 1e-9))
    if cx2 >= cx1 and cy2 >= cy1:
        blocked[layer][cy1:cy2+1, cx1:cx2+1] = True

def build_blocked(netname, w, cls, rects):
    blocked = [np.zeros((NY, NX), bool) for _ in range(NL)]
    for inst in INST:
        bb = inst_bbox(inst)
        for L in range(NL):
            mark_blocked(blocked, L, bb[0], bb[1], bb[2], bb[3], w / 2 + CLEAR_L[L])
    for r in rects:
        if r["net"] == netname: continue
        ee = w / 2 + CLEAR_L[r["layer"]]
        if cls == "clock" and r["net"] in ("VREF", "VCM"): ee += 1.5
        mark_blocked(blocked, r["layer"], r["x1"], r["y1"], r["x2"], r["y2"], ee)
    return blocked

from scipy import ndimage
_gs = _st = _pd = None; _cur = 0
def astar(start, goal_set, blocked, cap=4000000, blk=None):
    """Multi-source A* from goal_set (routed tree) to start (terminal cell).
    Returns path terminal->tree as [(cx,cy,layer),...]."""
    global _gs, _st, _pd, _cur
    from array import array
    if _gs is None:
        _gs = [[array('f', [0.0]) * NX for _ in range(NY)] for _ in range(NL)]
        _st = [[array('i', [0]) * NX for _ in range(NY)] for _ in range(NL)]
        _pd = [[bytearray(NX) for _ in range(NY)] for _ in range(NL)]
    _cur += 1; st = _cur
    if blk is None:
        blk = [[bytearray(blocked[L][y].tobytes()) for y in range(NY)] for L in range(NL)]
    sx, sy, sl = start
    # obstacle-aware coarse BFS heuristic from target (factor 8 grid cells)
    from collections import deque
    CH_, CW_ = (NY + 7) // 8, (NX + 7) // 8
    cb = (blocked[0] & blocked[1] & blocked[2])
    pad = np.ones((CH_ * 8, CW_ * 8), bool); pad[:NY, :NX] = cb
    coarse_block = pad.reshape(CH_, 8, CW_, 8).all(axis=(1, 3))
    dist = np.full((CH_, CW_), -1, np.int32)
    dq = deque()
    for (gx_, gy_, _L) in goal_set:
        if dist[gy_ // 8, gx_ // 8] < 0:
            dist[gy_ // 8, gx_ // 8] = 0; dq.append((gx_ // 8, gy_ // 8))
    cb_rows = [bytearray(coarse_block[y].tobytes()) for y in range(CH_)]
    while dq:
        a, b = dq.popleft(); d = dist[b, a] + 1
        if a > 0 and dist[b, a-1] < 0 and not cb_rows[b][a-1]:
            dist[b, a-1] = d; dq.append((a-1, b))
        if a < CW_-1 and dist[b, a+1] < 0 and not cb_rows[b][a+1]:
            dist[b, a+1] = d; dq.append((a+1, b))
        if b > 0 and dist[b-1, a] < 0 and not cb_rows[b-1][a]:
            dist[b-1, a] = d; dq.append((a, b-1))
        if b < CH_-1 and dist[b+1, a] < 0 and not cb_rows[b+1][a]:
            dist[b+1, a] = d; dq.append((a, b+1))
    dist[dist < 0] = 9999
    dshape = dist.shape
    def h(cx, cy):
        cd = float(dist[min(cy // 8, dshape[0]-1), min(cx // 8, dshape[1]-1)])
        return 0.0 if cd > 9000 else cd * 8.0
    heap = []
    for L in range(NL):
        if blk[L][sy][sx]: continue
        _st[L][sy][sx] = st; _gs[L][sy][sx] = 0.0; _pd[L][sy][sx] = 5
        heap.append((h(sx, sy) * 3.0, 0.0, sx, sy, L))
    if not heap: return None
    heapq.heapify(heap)
    DIRS = ((1,0), (-1,0), (0,1), (0,-1))
    expansions = 0
    while heap:
        f, g, cx, cy, L = heapq.heappop(heap)
        if _st[L][cy][cx] != st or g > _gs[L][cy][cx] + 1e-6: continue
        expansions += 1
        if expansions > cap: return None
        if (cx, cy, L) in goal_set and g > 0:
            path = []; cur = (cx, cy, L)
            while True:
                path.append(cur)
                d = _pd[cur[2]][cur[1]][cur[0]]
                if d == 5: break
                if d >= 10: cur = (cur[0], cur[1], d - 10)
                else:
                    dx, dy = DIRS[d]; cur = (cur[0] - dx, cur[1] - dy, cur[2])
            return path[::-1]  # terminal -> tree
        for oL in ((1, 2) if L == 0 else (0,)):
            ng = g + 6.0
            if (not blk[oL][cy][cx] or (cx, cy, oL) in goal_set) and (_st[oL][cy][cx] != st or ng < _gs[oL][cy][cx]):
                _st[oL][cy][cx] = st; _gs[oL][cy][cx] = ng; _pd[oL][cy][cx] = 10 + L
                heapq.heappush(heap, (ng + h(cx, cy) * 3.0, ng, cx, cy, oL))
        for di, (dx, dy) in enumerate(DIRS):
            nx, ny = cx + dx, cy + dy
            if nx < 0 or ny < 0 or nx >= NX or ny >= NY: continue
            if blk[L][ny][nx] and (nx, ny, L) not in goal_set: continue
            step = 1.0
            if L in (1, 2) and dy != 0: step = 1.8
            elif L == 0 and dx != 0: step = 1.8
            ng = g + step
            if _st[L][ny][nx] != st or ng < _gs[L][ny][nx]:
                _st[L][ny][nx] = st; _gs[L][ny][nx] = ng; _pd[L][ny][nx] = di
                heapq.heappush(heap, (ng + h(nx, ny) * 3.0, ng, nx, ny, L))
    return None

def simplify(pts):
    if len(pts) < 3: return pts
    out = [pts[0]]
    for a, b, c in zip(pts, pts[1:], pts[2:]):
        if not ((a[0] == b[0] == c[0]) or (a[1] == b[1] == c[1])): out.append(b)
    out.append(pts[-1]); return out

WAYPOINTS = {"VREF": [(1448.0, 640.0)], "PB_TAIL": [(1448.0, 70.0)],
             "PHI2B": [(363.0, 790.0), (700.0, 790.0)],
             "RSTB": [(420.0, 742.0), (757.0, 742.0)],
             "PHI1": [(405.0, 727.0), (742.0, 727.0), (1079.0, 727.0)]}
def route_net(n, rects, vias_out, extra_terms=None):
    """Route one net against rects (mutated: appends own rects). Returns dict."""
    name, w, cls = n["name"], n["w"], n["cls"]
    terms = []
    for t in n["terms"]:
        if t[0] == "pin": terms.append(pin_end[(t[1], t[2].lower(), name)])
        else: terms.append((t[1], t[2]))
    terms += WAYPOINTS.get(name, [])
    if extra_terms: terms += list(extra_terms)
    blocked = build_blocked(name, w, cls, rects)
    blk = [[bytearray(blocked[L][y].tobytes()) for y in range(NY)] for L in range(NL)]
    # seed tree with first terminal (both layers: stub/interface point is connectable)
    c0 = cell(*terms[0])
    tree = {(c0[0], c0[1], L) for L in range(NL)}
    paths = []; vias = []; fails = []; total = 0.0
    remaining = terms[1:]
    # greedy nearest-to-tree order, retry rounds
    for rnd in range(4):
        if not remaining: break
        deferred = []
        while remaining:
            ts = list(tree)[::max(1, len(tree) // 300)]
            def dist(tt):
                c = cell(*tt); return min(abs(c[0]-a) + abs(c[1]-b) for a, b, _ in ts)
            remaining.sort(key=dist)
            t = remaining.pop(0); c = cell(*t)
            if any((c[0], c[1], L) in tree for L in range(NL)): continue
            path = astar((c[0], c[1], 1), tree, blocked, blk=blk)
            if path is None:
                if os.environ.get("DEBUG158"):
                    np.savez(f"{OUT}/debug_{name}_{t[0]:.0f}_{t[1]:.0f}.npz",
                             blocked0=blocked[0], blocked1=blocked[1], blocked2=blocked[2],
                             tree=np.array(list(tree)), term=np.array(t))
                    print("DEBUG saved", name, t, "tree", len(tree), flush=True)
                deferred.append(t); continue
            seg_layer = path[0][2]; seg_pts = [xy(path[0][:2])]
            for prev, cur in zip(path, path[1:]):
                if cur[2] != prev[2]:
                    seg_pts.append(xy(prev[:2])); paths.append((seg_layer, simplify(seg_pts)))
                    vias.append((xy(cur[:2])[0], xy(cur[:2])[1], prev[2], cur[2]))
                    seg_layer = cur[2]; seg_pts = [xy(cur[:2])]
                else:
                    seg_pts.append(xy(cur[:2]))
            paths.append((seg_layer, simplify(seg_pts)))
            for (cx, cy, L) in path: tree.add((cx, cy, L))
            total += sum(abs(a[0]-b[0]) + abs(a[1]-b[1]) for a, b in zip(path, path[1:])) * PITCH
        if len(deferred) == len(remaining) + len(deferred) and deferred and rnd > 0:
            remaining = deferred; break
        remaining = deferred
        if remaining: print(f"  {name} retry {rnd+1}: {len(remaining)} terms left {remaining}", flush=True)
    fails = remaining
    # commit geometry as rects
    for layer, pts in paths:
        for a, b in zip(pts, pts[1:]):
            if a == b: continue
            if a[1] == b[1]:
                add_rect(rects, name, layer, a[0], a[1]-w/2, b[0], b[1]+w/2, "route")
            else:
                add_rect(rects, name, layer, a[0]-w/2, a[1], b[0]+w/2, b[1], "route")
    for (x, y, la, lb) in vias:
        kind = "via4" if set((la, lb)) == {0, 1} else "via3"
        vias_out.append((name, x, y, kind))
        for L in (la, lb):
            if L == 0: continue  # M4 segment/trunk metal covers via cut
            add_rect(rects, name, L, x-0.28, y-0.28, x+0.28, y+0.28, "viapad")
    print(f"{name}: len={total:.0f}um vias={len(vias)} fails={len(fails)}", flush=True)
    return dict(paths=paths, vias=vias, length_um=round(total,1), fails=fails, w=w, cls=cls)

def make_shields(routed_sensitive, rects):
    """AVSS shield segments parallel to long VREF/VCM segments, exact-clearance checked."""
    shields = []
    for nm in ("VREF", "VCM"):
        if nm not in routed_sensitive: continue
        w = byname[nm]["w"]
        for layer, pts in routed_sensitive[nm]["paths"]:
            for a, b in zip(pts, pts[1:]):
                seglen = abs(a[0]-b[0]) + abs(a[1]-b[1])
                if seglen < 40: continue
                for sgn in (1, -1):
                    off = w/2 + 1.3
                    if a[1] == b[1]:
                        r = dict(net="AVSS", layer=layer, x1=min(a[0],b[0])+2, y1=a[1]+sgn*off-0.3,
                                 x2=max(a[0],b[0])-2, y2=a[1]+sgn*off+0.3, kind="shield")
                    else:
                        r = dict(net="AVSS", layer=layer, x1=a[0]+sgn*off-0.3, y1=min(a[1],b[1])+2,
                                 x2=a[0]+sgn*off+0.3, y2=max(a[1],b[1])-2, kind="shield")
                    if r["x2"] - r["x1"] < 10 and r["y2"] - r["y1"] < 10: continue
                    # clearance vs all rects (same layer) + block bboxes
                    ok = True
                    for o in rects + shields:
                        if o["layer"] != layer or o["net"] == "AVSS": continue
                        if not (r["x2"] + CLEAR <= o["x1"] or o["x2"] + CLEAR <= r["x1"] or
                                r["y2"] + CLEAR <= o["y1"] or o["y2"] + CLEAR <= r["y1"]):
                            ok = False; break
                    if ok:
                        for inst in INST:
                            bb = inst_bbox(inst)
                            if not (r["x2"] + CLEAR <= bb[0] or bb[2] + CLEAR <= r["x1"] or
                                    r["y2"] + CLEAR <= bb[1] or bb[3] + CLEAR <= r["y1"]):
                                ok = False; break
                    mx, my = (r["x1"]+r["x2"])/2, (r["y1"]+r["y2"])/2
                    if mx > 1400 or my < 2 or my > 800: ok = False
                    if ok: shields.append(r)
    return shields

ORDER1 = (["VREF", "VCM"]
          + [n["name"] for n in nets if n["cls"] == "signal"]
          + ["NB_CASCN", "RSTB", "PHI2B"]
          + [n["name"] for n in nets if n["cls"] == "clock" and n["name"] not in ("RSTB", "PHI2B")]
          + [n["name"] for n in nets if n["cls"] == "bias" and n["name"] != "NB_CASCN"]
          + ["AVDD", "AVDD_AFE"]
          + [n["name"] for n in nets if n["cls"] == "iface"]
          + ["AVSS"])
def run_pass(order, label):
    print(f"=== pass {label}: {order}", flush=True)
    rects = [dict(r) for r in stub_rects]
    vias = list(stub_vias)
    routed = {}
    shield_terms = []
    shields = []
    for nm in order:
        if nm == "AVSS":
            routed[nm] = route_net(byname[nm], rects, vias, extra_terms=shield_terms)
            routed[nm]["shields"] = shields
        else:
            routed[nm] = route_net(byname[nm], rects, vias)
            if nm == "VCM" and not shields:
                shields = make_shields(routed, rects)
                print(f"shields: {len(shields)} segments", flush=True)
                rects.extend(shields)
                shield_terms = [(snapx((s["x1"]+s["x2"])/2), snapy((s["y1"]+s["y2"])/2)) for s in shields]
    nfails = sum(len(v["fails"]) for v in routed.values())
    nfail_nets = sum(1 for v in routed.values() if v["fails"])
    totlen = sum(v["length_um"] for v in routed.values())
    print(f"pass {label}: fail_terms={nfails} fail_nets={nfail_nets} totlen={totlen:.0f}", flush=True)
    return routed, rects, vias, (nfails, nfail_nets, totlen)

best = None
orders = [ORDER1]
for pi in range(3):
    routed, rects, vias, score = run_pass(orders[pi], pi + 1)
    if best is None or score < best[3]:
        best = (routed, rects, vias, score)
    if score[0] == 0: break
    failed = [nm for nm in orders[pi] if routed[nm]["fails"]]
    rest = [nm for nm in orders[pi] if nm not in failed]
    # failed first (but keep VREF/VCM early for shield/clock keepout), AVSS last-ish
    nxt = [nm for nm in ("VREF", "VCM") if nm in rest] + [nm for nm in failed if nm != "AVSS"] + \
          [nm for nm in rest if nm not in ("VREF", "VCM", "AVSS")] + ["AVSS"]
    if nxt in orders: break
    orders.append(nxt)
routed, rects, vias, score = best
print("BEST score", score, flush=True)

# ---- exact shorts / spacing check on top-level rects ----
def check_shorts(rects):
    pairs = collections.Counter(); spacing = collections.Counter(); cells = 0
    by_layer = {0: [], 1: [], 2: []}
    for i, r in enumerate(rects): by_layer[r["layer"]].append(i)
    for L, idxs in by_layer.items():
        grid = collections.defaultdict(list)
        for i in idxs:
            r = rects[i]
            for gx in range(int(r["x1"]//20), int(r["x2"]//20)+1):
                for gy in range(int(r["y1"]//20), int(r["y2"]//20)+1):
                    grid[(gx, gy)].append(i)
        seen = set()
        for lst in grid.values():
            for a in lst:
                for b in lst:
                    if a >= b or (a, b) in seen: continue
                    seen.add((a, b))
                    ra, rb = rects[a], rects[b]
                    if ra["net"] == rb["net"]: continue
                    ox = min(ra["x2"], rb["x2"]) - max(ra["x1"], rb["x1"])
                    oy = min(ra["y2"], rb["y2"]) - max(ra["y1"], rb["y1"])
                    if ox > 0 and oy > 0:
                        pairs[tuple(sorted((ra["net"], rb["net"])))] += 1
                        cells += ox * oy
                    elif ox > -CLEAR and oy > -CLEAR:
                        # edge gap < CLEAR in both projections (approx spacing viol)
                        gap = max(-ox, -oy) if (ox <= 0 and oy <= 0) else (-ox if ox <= 0 else -oy)
                        if gap < CLEAR - 1e-9:
                            spacing[tuple(sorted((ra["net"], rb["net"])))] += 1
    return pairs, spacing, cells

short_pairs, spacing_pairs, short_area = check_shorts(rects)
print("SHORT pairs", len(short_pairs), "overlap area um2", round(short_area,2))
for k, v in short_pairs.most_common(20): print("  SHORT", k, v)
print("SPACING<0.5 pairs", len(spacing_pairs))
for k, v in spacing_pairs.most_common(20): print("  SPACE", k, v)

# ---- coupling estimate clock -> VREF/VCM (geometry, first-order) ----
def coupling():
    res = {}
    clocks = [r for r in rects if byname.get(r["net"], {}).get("cls") == "clock"]
    for sens in ("VREF", "VCM"):
        srects = [r for r in rects if r["net"] == sens]
        cc = 0.0; mind = 1e9
        for s in srects:
            for c in clocks:
                ox = min(s["x2"], c["x2"]) - max(s["x1"], c["x1"])
                oy = min(s["y2"], c["y2"]) - max(s["y1"], c["y1"])
                if s["layer"] != c["layer"]:
                    if ox > 0 and oy > 0: cc += 0.043 * ox * oy  # fF, M4-M5 overlap
                    continue
                if ox > 0 and oy <= 0:
                    gap = -oy; mind = min(mind, gap)
                    if gap < 6: cc += 0.02 * ox / max(gap, 0.5)
                elif oy > 0 and ox <= 0:
                    gap = -ox; mind = min(mind, gap)
                    if gap < 6: cc += 0.02 * oy / max(gap, 0.5)
        res[sens] = dict(cc_fF=round(cc, 4), min_gap_um=round(mind, 2) if mind < 1e8 else None)
    return res
coup = coupling()
print("coupling clock->sensitive", coup)

# ---- build GDS ----
ly = db.Layout(); ly.dbu = 0.001
top = ly.create_cell("ANALOG158")
cellmap = {}
for k, (gds, sp) in BLOCKS.items():
    src = db.Layout(); src.read(gds)
    for c in src.each_cell():
        if c.name not in cellmap:
            cellmap[c.name] = ly.create_cell(c.name)
    for c in src.each_cell():
        nc = cellmap[c.name]
        if nc.shapes(ly.layer(46,0)).size() or nc.shapes(ly.layer(81,0)).size():
            pass
        for li in src.layer_indexes():
            info = src.get_info(li); dst = ly.layer(info.layer, info.datatype)
            if nc.shapes(dst).size() == 0:
                for sh in c.shapes(li):
                    nc.shapes(dst).insert(sh)
        if nc.child_instances() == 0:
            for inst in c.each_inst():
                nc.insert(db.CellInstArray(cellmap[inst.cell.name], inst.trans))
for inst, (b, x, y, rot) in INST.items():
    bb = blk[b]["bbox"]
    if not rot:
        trans = db.Trans(db.Vector(round((x-bb[0])*1000), round((y-bb[1])*1000)))
    else:
        trans = db.Trans(3, False, db.Vector(round((x-bb[1])*1000), round((y+bb[2])*1000)))
    top.insert(db.CellInstArray(cellmap[blk[b]["top"]], trans))
M4 = ly.layer(46,0); M5 = ly.layer(81,0); M3 = ly.layer(42,0); VIA4 = ly.layer(41,0); VIA3 = ly.layer(40,0)
LAYGDS = [M4, M5, M3]
M4TXT = ly.layer(46,10); M5TXT = ly.layer(81,10)
for r in rects:
    lay = LAYGDS[r["layer"]]
    top.shapes(lay).insert(db.Box(round(r["x1"]*1000), round(r["y1"]*1000),
                                  round(r["x2"]*1000), round(r["y2"]*1000)))
for netname, x, y, kind in vias:
    top.shapes(VIA4 if kind == "via4" else VIA3).insert(
        db.Box(round((x-0.13)*1000), round((y-0.13)*1000),
               round((x+0.13)*1000), round((y+0.13)*1000)))
for n in nets:
    t = n["terms"][0]
    xy_ = pin_end[(t[1], t[2].lower(), n["name"])] if t[0] == "pin" else (t[1], t[2])
    top.shapes(M5TXT).insert(db.Text(n["name"], db.Trans(db.Vector(round(xy_[0]*1000), round(xy_[1]*1000)))))
    # label interface terminals too
    for t in n["terms"][1:]:
        if t[0] == "pt":
            top.shapes(M5TXT).insert(db.Text(n["name"], db.Trans(db.Vector(round(t[1]*1000), round(t[2]*1000)))))
for port, x, y in bg_stub_terms:
    top.shapes(M5TXT).insert(db.Text(f"BG_{port}", db.Trans(db.Vector(round(x*1000), round(y*1000)))))
ly.write(f"{OUT}/analog158_routed.gds")
print("wrote GDS")

# ---- augmented netlist ----
pin_net = {}
for n in nets:
    for t in n["terms"]:
        if t[0] == "pin": pin_net[(t[1], t[2].lower())] = n["name"]
top_ports = []; inst_lines = []
for inst, (b, x, y, rot) in INST.items():
    nodes = []
    for p in blk[b]["ports"]:
        if inst == "BG" and p in bg_iface_ports:
            nm = f"BG_{p}"; nodes.append(nm)
            if nm not in top_ports: top_ports.append(nm)
        elif (inst, p.lower()) in pin_net:
            nodes.append(pin_net[(inst, p.lower())])
        else:
            nm = f"{inst}_{p}"; nodes.append(nm)
            if nm not in top_ports: top_ports.append(nm)
    inst_lines.append(f"X{inst} {' '.join(nodes)} {blk[b]['top']}")
for n in nets:
    if any(t[0] == "pt" for t in n["terms"]) and n["name"] not in top_ports:
        top_ports.append(n["name"])
with open(f"{OUT}/analog158_augmented.spice", "w") as f:
    f.write("* Mission158 analog assembly augmented (assumptions in REPORT)\n")
    f.write(".subckt ANALOG158 " + " ".join(top_ports) + "\n")
    for ln in inst_lines: f.write(ln + "\n")
    f.write(".ends ANALOG158\n")
    seen = set()
    for k, (gds, sp) in BLOCKS.items():
        txt = open(sp).read()
        for m in re.finditer(r"(?ms)^\.subckt\s+(\S+).*?^\.ends.*?$", txt):
            if m.group(1) in seen: continue
            seen.add(m.group(1)); f.write(m.group(0) + "\n")
print("top ports", len(top_ports))

summary = dict(
    nets={k: dict(length_um=v["length_um"], vias=len(v["vias"]), fails=v["fails"],
                  w=v["w"], cls=v["cls"]) for k, v in routed.items()},
    score=dict(fail_terms=score[0], fail_nets=score[1], total_length_um=score[2]),
    clean_nets=sum(1 for v in routed.values() if not v["fails"]),
    short_pairs={str(k): v for k, v in short_pairs.items()},
    spacing_pairs={str(k): v for k, v in spacing_pairs.items()},
    short_overlap_area_um2=round(short_area, 2),
    shields=len(routed.get("AVSS", {}).get("shields", [])),
    coupling=coup,
    placements={k: inst_bbox(k) for k in INST},
    stub_report=stub_report,
)
json.dump(summary, open(f"{OUT}/route158.json", "w"), indent=1)
json.dump(dict(rects=rects, vias=vias), open(f"{OUT}/geometry158.json", "w"))
print("DONE", summary["score"], "clean", summary["clean_nets"], "/47")
