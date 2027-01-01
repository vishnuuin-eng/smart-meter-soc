#!/usr/bin/env python3
"""Mission171 child A: read-only audit of Mission157 digital DEF.
Streaming parse; gross segment area + 0.14um raster union area per metal layer.
"""
import re, json, collections, math, os
import numpy as np

DEF = os.path.expanduser("~/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery/mission157_sram_hold/drt157x/chip_pads_routed.def")
OUT = os.path.dirname(os.path.abspath(__file__))
U = 2000.0  # units per um
DIE = 3300.0
CORE = (380.0, 380.0, 2920.0, 2920.0)
ANALOG = (380.0, 380.0, 2726.1, 1190.0)  # placement-blockage union bbox (south strip)
EFUSE = (1780.0, 2530.0, 2244.46, 2895.82)
# default signal widths (um): CTS_NDR in DEF + RECT widths agree
WIDTH = {"Metal1": 0.23, "Metal2": 0.28, "Metal3": 0.28, "Metal4": 0.28, "Metal5": 0.44}
LAYERS = ["Metal1", "Metal2", "Metal3", "Metal4", "Metal5"]

def um(v): return round(v / U, 4)

def rect_union_area(rects):
    """exact union area (um2) of axis rects in um via coordinate compression"""
    if not rects: return 0.0
    xs = sorted({r[0] for r in rects} | {r[2] for r in rects})
    area = 0.0
    for i in range(len(xs) - 1):
        x0, x1 = xs[i], xs[i + 1]
        if x1 <= x0: continue
        iv = sorted((r[1], r[3]) for r in rects if r[0] <= x0 and r[2] >= x1)
        cur0 = cur1 = None
        for y0, y1 in iv:
            if cur0 is None: cur0, cur1 = y0, y1
            elif y0 <= cur1: cur1 = max(cur1, y1)
            else: area += (x1 - x0) * (cur1 - cur0); cur0, cur1 = y0, y1
        if cur0 is not None: area += (x1 - x0) * (cur1 - cur0)
    return area

def seg_inside_len(p1, p2, box):
    """length (um) of axis segment p1-p2 (um) inside box"""
    (x1, y1), (x2, y2) = p1, p2
    if y1 == y2:
        if not (box[1] <= y1 <= box[3]): return 0.0
        lo, hi = sorted((x1, x2)); return max(0.0, min(hi, box[2]) - max(lo, box[0]))
    if x1 == x2:
        if not (box[0] <= x1 <= box[2]): return 0.0
        lo, hi = sorted((y1, y2)); return max(0.0, min(hi, box[3]) - max(lo, box[1]))
    return 0.0

# ---------------- state ----------------
rows = []
comp_masters = collections.Counter()
comp_class = collections.Counter()
comp_status = collections.Counter()
comp_bbox = {}          # class -> [x0,y0,x1,y1] origins um
sram, io_pads, io_corners = [], [], []
io_fill_by_side = collections.Counter()
antenna_diodes = 0
dlybuff = 0
comp_in_analog = collections.Counter()
comp_in_efuse = collections.Counter()
comp_east_soft = 0      # origins x>=2900 inside core y
pins = []
blockages = []
special = {}            # name -> dict
nets_meta = {}          # only interface-ish nets kept in detail
net_names = []
# geometry accumulators
gross = {src: {l: {"area_um2": 0.0, "length_um": 0.0, "segments": 0, "rects": 0, "via_points": 0}
               for l in LAYERS} for src in ("NETS", "SPECIALNETS")}
rects_by_layer = {l: [] for l in LAYERS}   # units, NETS+SPECIAL, for raster union
inside_analog = {src: {l: 0.0 for l in LAYERS} for src in ("NETS", "SPECIALNETS")}  # length um
inside_efuse = {src: {l: 0.0 for l in LAYERS} for src in ("NETS", "SPECIALNETS")}
via_by_name = collections.Counter()
diag_segments = 0
HARD_ANALOG = [(380,380,654.5,721.1),(380,721.1,1810,943.6),(380,943.6,1417.1,1000),
 (380,1000,1417,1110),(654.5,380,716.3,721.1),(716.3,380,991.2,721.1),(991.2,380,1053,721.1),
 (1053,380,1327.9,721.1),(1327.9,380,1401.1,721.1),(1401.1,380,1810,721.1),
 (1522,943.6,1810,1000),(1810,380,2726.1,1190)]
SOFT_ANALOG = [(380,1110,1417,1190),(1417,1000,1810,1190),(1417.1,943.6,1522,1000)]
cross_hard = collections.defaultdict(collections.Counter)
cross_soft = collections.defaultdict(collections.Counter)
spec_cross_hard = collections.defaultdict(collections.Counter)
comp_hard = collections.Counter(); comp_soft = collections.Counter()
pdn_stripes = {"VDD": {"Metal5_y": set(), "Metal4_x": set()}, "VSS": {"Metal5_y": set(), "Metal4_x": set()}}

def inside_len_boxes(p1, p2, boxes):
    (x1,y1),(x2,y2)=p1,p2; iv=[]
    for b in boxes:
        if y1==y2 and b[1]<=y1<=b[3]:
            lo,hi=sorted((x1,x2)); lo,hi=max(lo,b[0]),min(hi,b[2])
            if hi>lo: iv.append((lo,hi))
        elif x1==x2 and b[0]<=x1<=b[2]:
            lo,hi=sorted((y1,y2)); lo,hi=max(lo,b[1]),min(hi,b[3])
            if hi>lo: iv.append((lo,hi))
    iv.sort(); tot=0; c0=c1=None
    for a,b in iv:
        if c0 is None: c0,c1=a,b
        elif a<=c1: c1=max(c1,b)
        else: tot+=c1-c0; c0,c1=a,b
    if c0 is not None: tot+=c1-c0
    return tot


def classify(inst, master):
    m = master.split("__")[-1]
    if "sram" in master: return "sram_macro"
    if "ocd_io" in master:
        if m.startswith("fill"): return "io_fill"
        if m == "cor": return "io_corner"
        return "io_pad"
    if m.startswith("tap"): return "tap"
    if m.startswith("diode"): return "antenna_diode"
    if m.startswith("tie"): return "tie"
    if m.startswith("clkbuff"): return "clkbuff"
    if m.startswith("dlybuff"): return "dlybuff"
    if m.startswith("buff"): return "buff"
    return "stdcell_logic"

def add_rect(layer, x1, y1, x2, y2):
    rects_by_layer[layer].append((min(x1, x2), min(y1, y2), max(x1, x2), max(y1, y2)))

def add_segment(src, layer, p1, p2, width_um):
    """p in units; width um. Returns length um."""
    global diag_segments
    x1, y1 = p1; x2, y2 = p2
    length = (abs(x2 - x1) + abs(y2 - y1)) / U
    if x1 != x2 and y1 != y2:
        diag_segments += 1
        length = math.hypot(x2 - x1, y2 - y1) / U
    g = gross[src][layer]
    g["length_um"] += length; g["area_um2"] += length * width_um; g["segments"] += 1
    wu = width_um * U / 2.0
    if y1 == y2: add_rect(layer, min(x1, x2), y1 - wu, max(x1, x2), y1 + wu)
    elif x1 == x2: add_rect(layer, x1 - wu, min(y1, y2), x1 + wu, max(y1, y2))
    else: add_rect(layer, min(x1, x2) - wu, min(y1, y2) - wu, max(x1, x2) + wu, max(y1, y2) + wu)
    a = (x1 / U, y1 / U); b = (x2 / U, y2 / U)
    inside_analog[src][layer] += seg_inside_len(a, b, ANALOG)
    inside_efuse[src][layer] += seg_inside_len(a, b, EFUSE)
    return length

# ---------------- parse ----------------
sec = None
cur_pin = None; pin_buf = []
cur_net = None; net_conns = []; net_use = None
cur_spec = None

def flush_pin():
    if cur_pin is None: return
    txt = " ".join(pin_buf)
    head = pin_buf[0]
    direction = re.search(r"DIRECTION (\w+)", txt)
    use = re.search(r"USE (\w+)", txt)
    ports = []
    for port in txt.split("+ PORT")[1:]:
        rects = [(l, [um(int(v)) for v in (a, b, c, d)])
                 for l, a, b, c, d in re.findall(r"LAYER (Metal\d) \( (-?\d+) (-?\d+) \) \( (-?\d+) (-?\d+) \)", port)]
        placed = re.search(r"\+ (PLACED|FIXED) \( (-?\d+) (-?\d+) \) (\w+)", port)
        ports.append({
            "rects": [{"layer": l, "rel_um": r,
                       "size_um": [round(abs(r[2]-r[0]),3), round(abs(r[3]-r[1]),3)],
                       "area_um2": round(abs(r[2]-r[0])*abs(r[3]-r[1]),2)} for l, r in rects],
            "placed_um": [um(int(placed.group(2))), um(int(placed.group(3)))] if placed else None,
            "status": placed.group(1) if placed else None,
            "orient": placed.group(4) if placed else None})
    pins.append({"name": cur_pin, "direction": direction.group(1) if direction else None,
                 "use": use.group(1) if use else None, "special": "+ SPECIAL" in head,
                 "ports": ports})

with open(DEF) as f:
    for line in f:
        s = line.strip()
        if s.startswith("ROW "):
            t = s.split()
            rows.append((int(t[3]), int(t[4]), int(t[t.index("DO")+1]), int(t[t.index("STEP")+1])))
            continue
        if s.startswith("COMPONENTS "): sec = "C"; continue
        if s == "END COMPONENTS": sec = None; continue
        if s.startswith("PINS "): sec = "P"; continue
        if s == "END PINS": flush_pin(); cur_pin = None; sec = None; continue
        if s.startswith("BLOCKAGES"): sec = "B"; continue
        if s == "END BLOCKAGES": sec = None; continue
        if s.startswith("SPECIALNETS"): sec = "S"; continue
        if s == "END SPECIALNETS": sec = None; continue
        if s.startswith("NETS "): sec = "N"; continue
        if s == "END NETS": sec = None; continue
        if sec is None: continue

        if sec == "C" and s.startswith("- "):
            m = re.match(r"- (\S+) (\S+)(.*)\+ (PLACED|FIXED|UNPLACED)(?: \( (-?\d+) (-?\d+) \) (\w+))?", s)
            if not m: continue
            inst, master, status = m.group(1), m.group(2), m.group(4)
            x, y = (um(int(m.group(5))), um(int(m.group(6)))) if m.group(5) else (None, None)
            orient = m.group(7)
            cls = classify(inst, master)
            comp_masters[master] += 1; comp_class[cls] += 1; comp_status[status] += 1
            if x is not None:
                bb = comp_bbox.setdefault(cls, [x, y, x, y])
                bb[0] = min(bb[0], x); bb[1] = min(bb[1], y); bb[2] = max(bb[2], x); bb[3] = max(bb[3], y)
                if ANALOG[0] <= x <= ANALOG[2] and ANALOG[1] <= y <= ANALOG[3]: comp_in_analog[cls] += 1
                if any(b[0]<=x<=b[2] and b[1]<=y<=b[3] for b in HARD_ANALOG): comp_hard[cls] += 1
                elif any(b[0]<=x<=b[2] and b[1]<=y<=b[3] for b in SOFT_ANALOG): comp_soft[cls] += 1
                if EFUSE[0] <= x <= EFUSE[2] and EFUSE[1] <= y <= EFUSE[3]: comp_in_efuse[cls] += 1
                if x >= 2900 and CORE[1] <= y <= CORE[3]: comp_east_soft += 1
            if cls == "sram_macro": sram.append({"inst": inst, "master": master, "origin_um": [x, y], "orient": orient})
            elif cls == "io_pad": io_pads.append({"inst": inst, "master": master.split("__")[-1], "origin_um": [x, y], "orient": orient})
            elif cls == "io_corner": io_corners.append({"inst": inst, "origin_um": [x, y], "orient": orient})
            elif cls == "io_fill":
                side = inst.split("_")[2] if len(inst.split("_")) > 2 else "?"
                io_fill_by_side[side] += 1
            if inst.startswith("ANTENNA_"): antenna_diodes += 1
            if master.endswith("__dlybuff_2"): dlybuff += 1

        elif sec == "P":
            if s.startswith("- "):
                flush_pin(); cur_pin = s.split()[1]; pin_buf = [s]
            else:
                pin_buf.append(s)

        elif sec == "B" and s.startswith("- "):
            m = re.match(r"- (LAYER (Metal\d)|PLACEMENT)( \+ SOFT)?( \+ PARTIAL ([\d.]+))? RECT \( (-?\d+) (-?\d+) \) \( (-?\d+) (-?\d+) \)", s)
            if m:
                blockages.append({"kind": "routing" if m.group(2) else "placement",
                                  "layer": m.group(2), "soft": bool(m.group(3)),
                                  "partial": float(m.group(5)) if m.group(5) else None,
                                  "rect_um": [um(int(m.group(i))) for i in (6, 7, 8, 9)]})
            else:
                blockages.append({"raw": s})

        elif sec == "S":
            if s.startswith("- "):
                cur_spec = s.split()[1]
                conns = re.findall(r"\( (\S+) (\S+) \)", s)
                special[cur_spec] = {"connections": [list(c) for c in conns], "conn_count": len(conns),
                                     "segments": 0, "via_points": 0,
                                     "by_layer": {l: {"area_um2": 0.0, "length_um": 0.0, "segments": 0, "via_points": 0} for l in LAYERS},
                                     "widths_um": collections.Counter(), "bbox_um": None}
                # connections may continue on next lines until + USE / + ROUTED
                special[cur_spec]["_open"] = ("+ USE" not in s and "+ ROUTED" not in s)
            elif cur_spec:
                sp = special[cur_spec]
                if sp.get("_open") and s.startswith("("):
                    conns = re.findall(r"\( (\S+) (\S+) \)", s.split("+")[0])
                    sp["connections"] += [list(c) for c in conns]; sp["conn_count"] += len(conns)
                    if "+ USE" in s or "+ ROUTED" in s: sp["_open"] = False
                    continue
                m = re.search(r"(?:ROUTED|NEW) (Metal\d) (\d+)(?: \+ SHAPE (\w+))? \( (-?\d+) (-?\d+) \)(?: \( (-?\d+) (-?\d+) \)|\s+(\S+))?", s)
                if m:
                    layer, w = m.group(1), int(m.group(2)) / U
                    p1 = (int(m.group(4)), int(m.group(5)))
                    sp["segments"] += 1
                    if m.group(6) is not None:
                        p2 = (int(m.group(6)), int(m.group(7)))
                        ln = add_segment("SPECIALNETS", layer, p1, p2, w)
                        hl = inside_len_boxes((p1[0]/U,p1[1]/U),(p2[0]/U,p2[1]/U),HARD_ANALOG)
                        if hl: spec_cross_hard[cur_spec][layer] += hl
                        if cur_spec in pdn_stripes and abs(w-1.6) < 1e-9:
                            if layer=="Metal5" and p1[1]==p2[1] and abs(p2[0]-p1[0])/U>500:
                                pdn_stripes[cur_spec]["Metal5_y"].add(round(p1[1]/U,2))
                            if layer=="Metal4" and p1[0]==p2[0] and abs(p2[1]-p1[1])/U>500:
                                pdn_stripes[cur_spec]["Metal4_x"].add(round(p1[0]/U,2))
                        bl = sp["by_layer"][layer]; bl["area_um2"] += ln * w; bl["length_um"] += ln; bl["segments"] += 1
                        sp["widths_um"][round(w, 3)] += 1
                        pts = [p1, p2]
                    else:
                        gross["SPECIALNETS"][layer]["via_points"] += 1
                        sp["via_points"] += 1; sp["by_layer"][layer]["via_points"] += 1
                        if m.group(8): via_by_name[m.group(8)] += 1
                        pts = [p1]
                    bb = sp["bbox_um"] or [1e9, 1e9, -1e9, -1e9]
                    for (px, py) in pts:
                        bb[0] = min(bb[0], px/U); bb[1] = min(bb[1], py/U)
                        bb[2] = max(bb[2], px/U); bb[3] = max(bb[3], py/U)
                    sp["bbox_um"] = bb

        elif sec == "N":
            if s.startswith("- "):
                cur_net = s.split()[1]; net_names.append(cur_net)
                net_conns = re.findall(r"\( (\S+) (\S+) \)", s.split("+ USE")[0].split("+ ROUTED")[0])
                net_use = None
                if re.search(r"(adc|afe|pga|gain|trim|por|bias|sense|vref|vcm|ldo|vreg|analog|phi|bit_in|_bit$|^clk$|^mclk$|^rst_n$|rtc_clk)", cur_net, re.I):
                    nets_meta[cur_net] = {"connections": [list(c) for c in net_conns], "bbox_um": None, "segments": 0}
            elif cur_net:
                if cur_net in nets_meta and s.startswith("("):
                    nets_meta[cur_net]["connections"] += [list(c) for c in re.findall(r"\( (\S+) (\S+) \)", s.split("+")[0])]
                m = re.search(r"(?:ROUTED|NEW) (Metal\d) \( (-?\d+) (-?\d+)(?: -?\d+)? \) (?:\( (\S+) (\S+)(?: -?\d+)? \)|\s*(RECT) \( (-?\d+) (-?\d+) (-?\d+) (-?\d+) \)|(\S+))", s)
                if m:
                    layer = m.group(1); p1 = (int(m.group(2)), int(m.group(3)))
                    if cur_net in nets_meta:
                        bb = nets_meta[cur_net]["bbox_um"] or [1e9, 1e9, -1e9, -1e9]
                        bb[0] = min(bb[0], p1[0]/U); bb[1] = min(bb[1], p1[1]/U)
                        bb[2] = max(bb[2], p1[0]/U); bb[3] = max(bb[3], p1[1]/U)
                        nets_meta[cur_net]["bbox_um"] = bb; nets_meta[cur_net]["segments"] += 1
                    if m.group(4) is not None:
                        x2 = p1[0] if m.group(4) == "*" else int(m.group(4))
                        y2 = p1[1] if m.group(5) == "*" else int(m.group(5))
                        add_segment("NETS", layer, p1, (x2, y2), WIDTH[layer])
                        hl = inside_len_boxes((p1[0]/U,p1[1]/U),(x2/U,y2/U),HARD_ANALOG)
                        sl = inside_len_boxes((p1[0]/U,p1[1]/U),(x2/U,y2/U),SOFT_ANALOG)
                        if hl: cross_hard[cur_net][layer] += hl
                        if sl: cross_soft[cur_net][layer] += sl
                        if cur_net in nets_meta:
                            bb = nets_meta[cur_net]["bbox_um"]
                            bb[0] = min(bb[0], x2/U); bb[1] = min(bb[1], y2/U)
                            bb[2] = max(bb[2], x2/U); bb[3] = max(bb[3], y2/U)
                    elif m.group(6) == "RECT":
                        dx1, dy1, dx2, dy2 = (int(m.group(i)) for i in (7, 8, 9, 10))
                        area = abs(dx2-dx1)*abs(dy2-dy1)/U/U
                        g = gross["NETS"][layer]; g["area_um2"] += area; g["rects"] += 1
                        add_rect(layer, p1[0]+dx1, p1[1]+dy1, p1[0]+dx2, p1[1]+dy2)
                    elif m.group(11):
                        gross["NETS"][layer]["via_points"] += 1
                        via_by_name[m.group(11).rstrip(";")] += 1
                        wu = WIDTH[layer]*U/2
                        add_rect(layer, p1[0]-wu, p1[1]-wu, p1[0]+wu, p1[1]+wu)

# ---------------- raster union ----------------
CELL = 280  # units = 0.14 um
N = int(math.ceil(6600000 / CELL))
regions = {"die": (0, 0, DIE, DIE), "core": CORE, "analog_bbox": ANALOG,
           "efuse_bbox": EFUSE}
raster = {}
for layer in LAYERS:
    grid = np.zeros((N, N), dtype=bool)
    for (x1, y1, x2, y2) in rects_by_layer[layer]:
        ix1 = max(0, int(round(x1/CELL))); ix2 = min(N, int(round(x2/CELL)))
        iy1 = max(0, int(round(y1/CELL))); iy2 = min(N, int(round(y2/CELL)))
        if ix2 > ix1 and iy2 > iy1:
            grid[iy1:iy2, ix1:ix2] = True
    cell_um2 = (CELL/U)**2
    entry = {"union_area_um2": float(grid.sum()*cell_um2), "rects": len(rects_by_layer[layer])}
    for name, (rx1, ry1, rx2, ry2) in regions.items():
        ix1, ix2 = int(round(rx1*U/CELL)), int(round(rx2*U/CELL))
        iy1, iy2 = int(round(ry1*U/CELL)), int(round(ry2*U/CELL))
        sub = grid[iy1:iy2, ix1:ix2]
        entry[name] = {"area_um2": float(sub.sum()*cell_um2),
                       "coverage_pct": round(100*float(sub.mean()), 2)}
    # rest of die outside analog bbox
    entry["die_outside_analog_bbox"] = {
        "area_um2": entry["die"]["area_um2"] - entry["analog_bbox"]["area_um2"],
        "coverage_pct": round(100*(entry["die"]["area_um2"]-entry["analog_bbox"]["area_um2"])
                              / (DIE*DIE - (ANALOG[2]-ANALOG[0])*(ANALOG[3]-ANALOG[1])), 2)}
    raster[layer] = entry
    del grid

# blockage unions
blk_union = {}
for kind in ("placement", "routing"):
    for layer in [None]+LAYERS:
        rects = [tuple(b["rect_um"]) for b in blockages
                 if b.get("kind") == kind and (layer is None or b.get("layer") == layer)
                 and not b.get("soft")]
        if rects:
            blk_union[f"{kind}:{layer or 'all'}"] = {"rects": len(rects),
                                                     "union_area_um2": round(rect_union_area(rects), 1)}
soft_rects = [tuple(b["rect_um"]) for b in blockages if b.get("soft")]
blk_union["placement_soft"] = {"rects": len(soft_rects), "union_area_um2": round(rect_union_area(soft_rects), 1)}

# pin port area (duplicate representation check)
pin_port_area = {}
for pin in pins:
    a = collections.Counter()
    for port in pin["ports"]:
        for r in port["rects"]: a[r["layer"]] += r["area_um2"]
    if a: pin_port_area[pin["name"]] = dict(a)

for sp in special.values():
    sp["widths_um"] = {str(k): v for k, v in sorted(sp["widths_um"].items())}
    sp.pop("_open", None)
    for l in LAYERS:
        sp["by_layer"][l]["area_um2"] = round(sp["by_layer"][l]["area_um2"], 1)
        sp["by_layer"][l]["length_um"] = round(sp["by_layer"][l]["length_um"], 1)
    if sp["bbox_um"]: sp["bbox_um"] = [round(v, 2) for v in sp["bbox_um"]]
    if sp["conn_count"] > 40: sp["connections"] = sp["connections"][:10] + [["...", f"{sp['conn_count']-10} more"]]

result = {
    "def": DEF, "units_per_um": U, "die_um": [DIE, DIE], "core_um": CORE, "analog_bbox_um": ANALOG,
    "rows": {"count": len(rows),
             "x_um": [um(min(r[0] for r in rows)), um(max(r[0]+r[2]*r[3] for r in rows))],
             "y_um": [um(min(r[1] for r in rows)), um(max(r[1] for r in rows))]},
    "components": {"total": sum(comp_class.values()), "by_class": dict(comp_class),
                   "by_status": dict(comp_status), "masters": dict(comp_masters.most_common()),
                   "origin_bbox_um_by_class": {k: [round(v,2) for v in bb] for k, bb in comp_bbox.items()},
                   "origins_inside_analog_bbox": dict(comp_in_analog),
                   "origins_inside_efuse_bbox": dict(comp_in_efuse),
                   "origins_east_soft_strip_x_ge_2900": comp_east_soft,
                   "antenna_instance_diodes": antenna_diodes, "dlybuff_2_total": dlybuff},
    "sram": sram, "io_pads": io_pads, "io_corners": io_corners,
    "io_fill_by_side": dict(io_fill_by_side),
    "pins": pins, "pin_port_area_um2": pin_port_area,
    "blockages": blockages, "blockage_union": blk_union,
    "specialnets": special,
    "nets": {"count": len(net_names),
             "interface_detail": {k: v for k, v in nets_meta.items()
                                  if not k.startswith("u_core.u_soc.u_meter.gain")
                                  and "gain_lat" not in k and "u_rtc.trim" not in k}},
    "geometry_gross": {src: {l: {k: (round(v,1) if isinstance(v, float) else v) for k, v in gross[src][l].items()}
                             for l in LAYERS} for src in gross},
    "geometry_raster_union_0p14um": raster,
    "segment_length_inside_analog_bbox_um": {src: {l: round(inside_analog[src][l],1) for l in LAYERS} for src in inside_analog},
    "segment_length_inside_efuse_bbox_um": {src: {l: round(inside_efuse[src][l],1) for l in LAYERS} for src in inside_efuse},
    "via_points_by_name": dict(via_by_name.most_common()),
    "diagonal_segments": diag_segments,
    "analog_crossing": {
        "hard_rects_um": HARD_ANALOG, "soft_rects_um": SOFT_ANALOG,
        "component_origins_hard": dict(comp_hard), "component_origins_soft": dict(comp_soft),
        "nets_hard": {"distinct": len(cross_hard),
                      "length_um_by_layer": {l: round(sum(c.get(l,0) for c in cross_hard.values()),1) for l in LAYERS},
                      "top": sorted(([round(sum(c.values()),1), n, {k: round(v,1) for k,v in c.items()}] for n,c in cross_hard.items()), reverse=True)[:20]},
        "nets_soft": {"distinct": len(cross_soft),
                      "length_um_by_layer": {l: round(sum(c.get(l,0) for c in cross_soft.values()),1) for l in LAYERS}},
        "specialnets_hard": {n: {k: round(v,1) for k,v in c.items()} for n,c in spec_cross_hard.items()}},
    "pdn_long_stripe_centers_um": {n: {k: sorted(v) for k,v in d.items()} for n,d in pdn_stripes.items()},
    "signal_widths_assumed_um": WIDTH,
}
with open(os.path.join(OUT, "digital_audit.json"), "w") as f:
    json.dump(result, f, indent=1)
print(json.dumps({k: result[k] for k in ("components", "geometry_gross", "geometry_raster_union_0p14um",
                                          "segment_length_inside_analog_bbox_um", "blockage_union")}, indent=1)[:8000])
print("pins", len(pins), "pads", len(io_pads), "sram", len(sram), "special", len(special), "nets", len(net_names))
