#!/usr/bin/env python3
"""Mission174 child A: corridor audit quantification (no PnR).

Measured [M] from Mission173 GRT DEF + after_grt.guide + config173c.yaml
ROUTING_OBSTRUCTIONS + DRT DRC reports. Required/reserve [E] track math
with stated pitches/assumptions. Writes audit174.json + audit174.md
next to this script.
"""
import json, math, os, re
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
REC = os.path.dirname(HERE)
DEF = os.path.join(REC, "mission173_placement_reroute/candidate/runs/RUN173B/40-openroad-globalrouting/chip_pads.def")
GUIDE = os.path.join(REC, "mission173_placement_reroute/candidate/runs/RUN173B/40-openroad-globalrouting/after_grt.guide")
CFG = os.path.join(REC, "mission173_placement_reroute/candidate/config173c.yaml")
DRC0 = os.path.join(REC, "mission173_placement_reroute/candidate/runs/RUN173B/46-openroad-detailedrouting/drt-run-0/chip_pads.drc")
DRC1 = os.path.join(REC, "mission173_placement_reroute/candidate/runs/RUN173B/46-openroad-detailedrouting/drt-run-1/chip_pads.drc")

# Geometry (die um) [M from task/Mission171]
DIE = (0, 0, 3300, 3300); CORE = (380, 380, 2920, 2920)
ANA = (380, 380, 2726.1, 1190)          # analog envelope
BG = (1810, 380, 2726.1, 1190)          # BG east block
EAST_CH = (2726.1, 380, 2920, 1190)     # east channel
FENCE = (380, 364, 2920, 380)           # south stub fence band (local y -16..0)
PITCH = {"Metal2": 0.56, "Metal3": 0.56, "Metal4": 0.56, "Metal5": 0.9}  # task [E]
DERATE = {"Metal2": 0.85, "Metal3": 0.65, "Metal4": 1.0, "Metal5": 1.0}  # config173c GRT [M]
LAYERS = ["Metal1", "Metal2", "Metal3", "Metal4", "Metal5"]

def inside(pt, r): return r[0] <= pt[0] <= r[2] and r[1] <= pt[1] <= r[3]
def overlap_len(a1, a2, b1, b2): return max(0.0, min(a2, b2) - max(a1, b1))
def rect_overlap_area(r, s):
    return overlap_len(r[0], r[2], s[0], s[2]) * overlap_len(r[1], r[3], s[1], s[3])
def union_intervals(iv):
    iv = sorted([x for x in iv if x[1] > x[0]])
    out = []
    for a, b in iv:
        if out and a <= out[-1][1]: out[-1][1] = max(out[-1][1], b)
        else: out.append([a, b])
    return out
def union_area(rects):
    """Exact union area by coordinate compression."""
    if not rects: return 0.0
    xs = sorted({r[0] for r in rects} | {r[2] for r in rects})
    tot = 0.0
    for i in range(len(xs) - 1):
        xm = (xs[i] + xs[i + 1]) / 2
        ys = union_intervals([(r[1], r[3]) for r in rects if r[0] <= xm <= r[2]])
        tot += (xs[i + 1] - xs[i]) * sum(b - a for a, b in ys)
    return tot
def r2(x): return round(float(x), 2)

# ---------------- config173c obstructions ----------------
def parse_config():
    sections = {"FP_OBSTRUCTIONS": [], "PDN_OBSTRUCTIONS": [], "ROUTING_OBSTRUCTIONS": []}
    cur = None
    for line in open(CFG):
        m = re.match(r"^([A-Z_]+):", line)
        if m:
            cur = m.group(1) if m.group(1) in sections else None
            continue
        if cur and line.strip().startswith("- ["):
            body = line.strip()[3:].split("]")[0]
            parts = [p.strip().strip('"').strip("'") for p in body.split(",")]
            if cur == "FP_OBSTRUCTIONS":
                sections[cur].append([float(p) for p in parts[:4]])
            else:
                sections[cur].append([parts[0]] + [float(p) for p in parts[1:5]])
    return sections

cfg = parse_config()
routing_obs = cfg["ROUTING_OBSTRUCTIONS"]   # [layer,x1,y1,x2,y2]
fp_obs = cfg["FP_OBSTRUCTIONS"]
obs_by_layer = defaultdict(list)
for layer, x1, y1, x2, y2 in routing_obs:
    obs_by_layer[layer].append((x1, y1, x2, y2))

def classify_obs(rect):
    if rect_overlap_area(rect, ANA) > 0: return "analog_envelope"
    if rect[1] >= 1230 and rect[2] <= 2250 and rect[3] <= 2310: return "sram"
    if rect[1] >= 2530: return "efuse_reserve"
    return "other"

# ---------------- DEF: components, pins, nets ----------------
def parse_def():
    comps, pins = [], {}
    section = None; nets_routed_lines = 0; net_names = 0
    special = defaultdict(set)  # (net,layer) -> points inside ANA count
    cur_special = None; cur_layer = None
    comp_re = re.compile(r"^\s+- (\S+) (\S+) (?:\+ SOURCE \w+ )?\+ (PLACED|FIXED|UNPLACED) \( (-?\d+) (-?\d+) \)")
    pin_re = re.compile(r"^\s+- (\S+) \+ NET (\S+)")
    placed_re = re.compile(r"\+ (?:PLACED|FIXED) \( (-?\d+) (-?\d+) \)")
    cur_pin = None
    with open(DEF) as f:
        for line in f:
            if line.startswith("COMPONENTS "): section = "comp"; continue
            if line.startswith("PINS "): section = "pin"; continue
            if line.startswith("BLOCKAGES "): section = "blk"; continue
            if line.startswith("SPECIALNETS "): section = "special"; continue
            if line.startswith("NETS "): section = "net"; continue
            if line.startswith("END "): section = None; cur_pin = None; continue
            if section == "comp":
                m = comp_re.match(line)
                if m:
                    comps.append({"name": m.group(1), "master": m.group(2), "status": m.group(3),
                                  "x": int(m.group(4)) / 2000.0, "y": int(m.group(5)) / 2000.0})
            elif section == "pin":
                m = pin_re.match(line)
                if m: cur_pin = m.group(1); pins[cur_pin] = {"net": m.group(2), "pts": []}
                elif cur_pin:
                    pm = placed_re.search(line)
                    if pm: pins[cur_pin]["pts"].append((int(pm.group(1)) / 2000.0, int(pm.group(2)) / 2000.0))
            elif section == "special":
                m = re.match(r"^\s+- (\S+) ", line)
                if m and "NEW " not in line and "ROUTED" not in line:
                    cur_special = m.group(1)
                lm = re.search(r"(?:ROUTED|NEW) (Metal\d)", line)
                if lm: cur_layer = lm.group(1)
                if cur_special and cur_layer:
                    for px, py in re.findall(r"\( (-?\d+) (-?\d+) \)", line):
                        pt = (int(px) / 2000.0, int(py) / 2000.0)
                        if inside(pt, ANA): special[(cur_special, cur_layer)].add(pt)
            elif section == "net":
                if re.match(r"^\s+- \S+ ", line): net_names += 1
                if "ROUTED" in line or "NEW Metal" in line: nets_routed_lines += 1
    return comps, pins, net_names, nets_routed_lines, special

comps, pins, n_nets_def, nets_routed_lines, special = parse_def()
comp_by_name = {c["name"]: c for c in comps}

# South pads: PAD_SOUTH order from config173c [M]
pad_south_order = []
in_ps = False
for line in open(CFG):
    if line.startswith("PAD_SOUTH:"): in_ps = True; continue
    if in_ps:
        m = re.match(r"^\s+- (\S+)", line)
        if m: pad_south_order.append(m.group(1))
        elif re.match(r"^[A-Z_]+:", line): break

def pad_kind(name, master):
    if "sense" in name: return "sense_analog"
    if any(k in name for k in ("avdd", "avss")): return "analog_supply"
    if any(k in name for k in ("dvdd", "dvss", "vdd", "vss")): return "digital_supply"
    if "brk" in name: return "break"
    return "digital_signal"

south_pads = []
for name in pad_south_order:
    c = comp_by_name.get(name)
    if not c: continue
    pin_name = {"u_pad_avdd": "AVDD", "u_pad_avss": "AVSS"}.get(name, "pad_" + name[len("u_pad_"):])
    pin_pts = pins.get(pin_name, {}).get("pts", [])
    kind = pad_kind(name, c["master"])
    x_pin = pin_pts[0][0] if pin_pts else None
    south_pads.append({
        "pad": name, "master": c["master"], "kind": kind,
        "origin_x_um": c["x"], "origin_y_um": c["y"],
        "pin_net": pin_name if pin_pts else None, "pin_x_um": x_pin,
        "pin_y_um": pin_pts[0][1] if pin_pts else None,
        "under_analog_x": bool(x_pin is not None and ANA[0] <= x_pin <= ANA[2]),
        "under_bg_x": bool(x_pin is not None and BG[0] <= x_pin <= BG[2]),
        "must_cross_or_detour": bool(kind == "digital_signal" and x_pin is not None and ANA[0] <= x_pin <= ANA[2]),
    })
south_digital = [p for p in south_pads if p["kind"] == "digital_signal"]

# ---------------- guide traffic ----------------
CUTS_H = {  # horizontal cutline y, x-segment: vertical traffic crossing
    "y1190_analog_x380_2726": (1190.0, 380, 2726.1),
    "y800_analog_x380_2726": (800.0, 380, 2726.1),
    "y380_analog_x380_2726": (380.0, 380, 2726.1),
    "y800_eastch_x2726_2920": (800.0, 2726.1, 2920),
    "y1190_eastch_x2726_2920": (1190.0, 2726.1, 2920),
    "y1190_full_x380_2920": (1190.0, 380, 2920),
    "y800_bg_x1810_2726": (800.0, 1810, 2726.1),
}
CUTS_V = {  # vertical cutline x, y-segment: horizontal traffic crossing
    "x2726_y380_1190": (2726.1, 380, 1190),
    "x1810_y380_1190": (1810.0, 380, 1190),
    "x2200_fence_y344_380": (2200.0, 344, 380),
    "x2600_fence_y344_380": (2600.0, 344, 380),
}

def parse_guide():
    nets_inside = defaultdict(set); rects_inside = Counter(); area_inside = Counter()
    nets_bg = defaultdict(set); nets_eastch = defaultdict(set); nets_fence = defaultdict(set)
    cut_h = {k: defaultdict(set) for k in CUTS_H}; cut_h_rects = {k: Counter() for k in CUTS_H}
    cut_v = {k: defaultdict(set) for k in CUTS_V}; cut_v_rects = {k: Counter() for k in CUTS_V}
    watch = {"clk", "mclk", "rtc_clk", "rst_n"}
    watch_bbox = {}
    total_nets = 0; total_rects = 0
    cur = None
    with open(GUIDE) as f:
        for line in f:
            line = line.strip()
            if not line or line == "(": continue
            if line == ")": cur = None; continue
            m = re.match(r"^(-?\d+) (-?\d+) (-?\d+) (-?\d+) (Metal\d)$", line)
            if not m:
                cur = line; total_nets += 1; continue
            x1, y1, x2, y2 = (int(m.group(i)) / 2000.0 for i in range(1, 5))
            layer = m.group(5); rect = (x1, y1, x2, y2); total_rects += 1
            if cur in watch:
                b = watch_bbox.setdefault(cur, [1e9, 1e9, -1e9, -1e9])
                b[0] = min(b[0], x1); b[1] = min(b[1], y1); b[2] = max(b[2], x2); b[3] = max(b[3], y2)
            a = rect_overlap_area(rect, ANA)
            if a > 0:
                nets_inside[layer].add(cur); rects_inside[layer] += 1; area_inside[layer] += a
            if rect_overlap_area(rect, BG) > 0: nets_bg[layer].add(cur)
            if rect_overlap_area(rect, EAST_CH) > 0: nets_eastch[layer].add(cur)
            if rect_overlap_area(rect, FENCE) > 0: nets_fence[layer].add(cur)
            for k, (yy, xa, xb) in CUTS_H.items():
                if y1 < yy < y2 and overlap_len(x1, x2, xa, xb) > 0:
                    cut_h[k][layer].add(cur); cut_h_rects[k][layer] += 1
            for k, (xx, ya, yb) in CUTS_V.items():
                if x1 < xx < x2 and overlap_len(y1, y2, ya, yb) > 0:
                    cut_v[k][layer].add(cur); cut_v_rects[k][layer] += 1
    def pack(nets_by_layer, rects=None):
        allnets = set().union(*nets_by_layer.values()) if nets_by_layer else set()
        d = {"distinct_nets_total": len(allnets),
             "distinct_nets_by_layer": {l: len(nets_by_layer.get(l, [])) for l in LAYERS}}
        if rects is not None: d["guide_rects_by_layer"] = {l: rects.get(l, 0) for l in LAYERS}
        return d
    return {
        "total_guide_nets": total_nets, "total_guide_rects": total_rects,
        "inside_analog_envelope": {**pack(nets_inside, rects_inside),
            "guide_rect_overlap_area_um2_by_layer": {l: r2(area_inside.get(l, 0)) for l in LAYERS}},
        "inside_bg_rect": pack(nets_bg),
        "inside_east_channel": pack(nets_eastch),
        "inside_south_fence_band_y364_380": pack(nets_fence),
        "cutlines_horizontal": {k: pack(cut_h[k], cut_h_rects[k]) for k in CUTS_H},
        "cutlines_vertical": {k: pack(cut_v[k], cut_v_rects[k]) for k in CUTS_V},
        "south_pad_net_guide_bbox_um": {k: [r2(v) for v in b] for k, b in sorted(watch_bbox.items())},
    }

guide = parse_guide()

# ---------------- cells inside analog ----------------
def cell_class(c):
    m, n = c["master"], c["name"]
    if "ocd_io" in m: return "pad_io"
    if "sram" in m: return "sram"
    if "diode" in m: return "antenna_diode"
    if any(k in m for k in ("fill", "tap", "endcap", "decap")): return "filler_tap_endcap"
    if "tiel" in m or "tieh" in m: return "tie"
    return "logic"

def in_fp_obs(pt):
    return any(inside(pt, tuple(r)) for r in fp_obs)

cells_ana = [c for c in comps if inside((c["x"], c["y"]), ANA)]
cells_bg = [c for c in comps if inside((c["x"], c["y"]), BG)]
cells_east = [c for c in comps if inside((c["x"], c["y"]), EAST_CH)]
cells_void = [c for c in cells_ana if not in_fp_obs((c["x"], c["y"]))]
cells_in_obs = [c for c in cells_ana if in_fp_obs((c["x"], c["y"]))]
def cell_summary(cells):
    return {"total_by_origin": len(cells),
            "by_class": dict(Counter(cell_class(c) for c in cells)),
            "by_status": dict(Counter(c["status"] for c in cells)),
            "logic_excl_pad_sram": sum(1 for c in cells if cell_class(c) not in ("pad_io", "sram"))}
void_xbins = Counter(int((c["x"] - 380) // 200) for c in cells_void if cell_class(c) == "logic")
void_ybands = Counter()
for c in cells_void:
    if cell_class(c) != "logic": continue
    y = c["y"]
    void_ybands["380_721" if y < 721.1 else "721_944" if y < 943.6 else "944_1000" if y < 1000 else "1000_1110" if y < 1110 else "1110_1190"] += 1

# ---------------- DRC ----------------
def parse_drc(path):
    entries = []
    typ = None; srcs = ""
    for line in open(path):
        if line.startswith("violation type:"): typ = line.split(":", 1)[1].strip()
        elif "srcs:" in line: srcs = line
        else:
            m = re.search(r"bbox = \(([\d.]+), ([\d.]+)\) - \(([\d.]+), ([\d.]+)\) on Layer (Metal\d)", line)
            if m:
                x1, y1, x2, y2 = (float(m.group(i)) for i in range(1, 5))
                entries.append({"type": typ, "layer": m.group(5),
                                "cx": (x1 + x2) / 2, "cy": (y1 + y2) / 2,
                                "obstruction_src": "obstruction:" in srcs})
    def hist(keyfn):
        return dict(sorted(Counter(keyfn(e) for e in entries).items(), key=lambda kv: str(kv[0])))
    return {
        "file": os.path.relpath(path, REC), "total": len(entries),
        "by_type": hist(lambda e: e["type"]), "by_layer": hist(lambda e: e["layer"]),
        "by_type_layer": hist(lambda e: f"{e['type']}|{e['layer']}"),
        "x_bin_200um_from_0": hist(lambda e: f"{int(e['cx']//200)*200}-{int(e['cx']//200)*200+200}"),
        "y_band": hist(lambda e: "<380" if e["cy"] < 380 else "380-800" if e["cy"] < 800 else
                       "800-1190" if e["cy"] < 1190 else "1190-1230" if e["cy"] < 1230 else ">1230"),
        "inside_analog_envelope_center": sum(1 for e in entries if inside((e["cx"], e["cy"]), ANA)),
        "inside_bg_center": sum(1 for e in entries if inside((e["cx"], e["cy"]), BG)),
        "inside_east_channel_center": sum(1 for e in entries if inside((e["cx"], e["cy"]), EAST_CH)),
        "south_fence_y_lt_380": sum(1 for e in entries if e["cy"] < 380),
        "bg_ne_quadrant_x_ge_2400_y_ge_800": sum(1 for e in entries if e["cx"] >= 2400 and e["cy"] >= 800),
        "x_ge_2400": sum(1 for e in entries if e["cx"] >= 2400),
        "with_obstruction_src": sum(1 for e in entries if e["obstruction_src"]),
        "inside_analog_by_layer": hist(lambda e: e["layer"]) if False else
            dict(Counter(e["layer"] for e in entries if inside((e["cx"], e["cy"]), ANA))),
    }

drc0 = parse_drc(DRC0); drc1 = parse_drc(DRC1)

# ---------------- track capacity at cutlines ----------------
def free_at_cut(axis, coord, seg_a, seg_b):
    """axis 'h': horizontal cutline y=coord, segment x seg_a..seg_b (vertical traffic).
       axis 'v': vertical cutline x=coord, segment y seg_a..seg_b (horizontal traffic).
       Blocked = union of ROUTING_OBSTRUCTIONS rects strictly containing coord."""
    out = {}
    for layer in ["Metal2", "Metal3", "Metal4", "Metal5"]:
        blocked = []
        for (x1, y1, x2, y2) in obs_by_layer.get(layer, []):
            if axis == "h" and y1 < coord < y2:
                blocked.append((max(x1, seg_a), min(x2, seg_b)))
            if axis == "v" and x1 < coord < x2:
                blocked.append((max(y1, seg_a), min(y2, seg_b)))
        blocked = union_intervals(blocked)
        blocked_len = sum(b - a for a, b in blocked)
        gaps, prev = [], seg_a
        for a, b in blocked:
            if a > prev: gaps.append((prev, a))
            prev = max(prev, b)
        if prev < seg_b: gaps.append((prev, seg_b))
        free_len = (seg_b - seg_a) - blocked_len
        pitch = PITCH[layer]
        out[layer] = {
            "segment_um": r2(seg_b - seg_a), "blocked_union_um": r2(blocked_len),
            "free_um": r2(free_len), "free_tracks": r2(free_len / pitch),
            "free_tracks_derated_grt": r2(free_len / pitch * DERATE[layer]),
            "largest_free_gap_um": r2(max((b - a for a, b in gaps), default=0)),
            "free_gaps_ge_2p8um": sum(1 for a, b in gaps if b - a >= 2.8),
            "free_len_in_gaps_ge_2p8um": r2(sum(b - a for a, b in gaps if b - a >= 2.8)),
            "free_gaps": [[r2(a), r2(b)] for a, b in gaps if b - a >= 2.8],
        }
    return out

CAP_CUTS = {
    "y1190_just_inside_1189p9_x380_2726": ("h", 1189.9, 380, 2726.1),
    "y1190_just_north_1190p1_x380_2726": ("h", 1190.1, 380, 2726.1),
    "y800_x380_2726": ("h", 800.0, 380, 2726.1),
    "y380_just_south_379p9_x380_2726": ("h", 379.9, 380, 2726.1),
    "y380_just_inside_380p1_x380_2726": ("h", 380.1, 380, 2726.1),
    "y800_eastch_x2726_2920": ("h", 800.0, 2726.1, 2920),
    "y1190_eastch_x2726_2920": ("h", 1190.0, 2726.1, 2920),
    "x2726_just_inside_2725p9_y380_1190": ("v", 2725.9, 380, 1190),
    "x2726_just_east_2726p2_y380_1190": ("v", 2726.2, 380, 1190),
    "x1810_y380_1190": ("v", 1810.0, 380, 1190),
    "x2200_fence16_y364_380": ("v", 2200.0, 364, 380),
    "x2200_fence36_y344_380": ("v", 2200.0, 344, 380),
    "x2600_fence16_y364_380": ("v", 2600.0, 364, 380),
}
capacity = {k: free_at_cut(*v) for k, v in CAP_CUTS.items()}

# obstruction inventory
obs_inv = {}
for layer in ["Metal2", "Metal3", "Metal4", "Metal5"]:
    rects = obs_by_layer.get(layer, [])
    obs_inv[layer] = {
        "rects": len(rects),
        "by_class": dict(Counter(classify_obs(r) for r in rects)),
        "union_area_in_analog_envelope_um2": r2(union_area(
            [(max(r[0], ANA[0]), max(r[1], ANA[1]), min(r[2], ANA[2]), min(r[3], ANA[3]))
             for r in rects if rect_overlap_area(r, ANA) > 0])),
        "analog_envelope_area_um2": r2((ANA[2] - ANA[0]) * (ANA[3] - ANA[1])),
    }
m2_analog_bands = [list(r) for r in obs_by_layer["Metal2"] if classify_obs(r) == "analog_envelope"]

# Band-sampled capacity: exact cutlines can fall between 4um tile rows
# (e.g. y=800 M4/M5 blocked=0), so sample offset cutlines across the band.
def sampled_capacity(axis, coords, seg_a, seg_b):
    per = {l: [] for l in ["Metal2", "Metal3", "Metal4", "Metal5"]}
    for c in coords:
        fc = free_at_cut(axis, c, seg_a, seg_b)
        for l in per: per[l].append(fc[l]["free_tracks"])
    return {l: {"mean_free_tracks": r2(sum(v)/len(v)), "min_free_tracks": r2(min(v)),
                "samples": len(v)} for l, v in per.items()}
sampled = {
    "H_y402_to_1182_step20_analog_x380_2726": sampled_capacity("h", [402+20*i for i in range(40)], 380, 2726.1),
    "H_y402_to_1182_step20_bg_x1810_2726": sampled_capacity("h", [402+20*i for i in range(40)], 1810, 2726.1),
    "H_y402_to_1182_step20_eastch_x2726_2920": sampled_capacity("h", [402+20*i for i in range(40)], 2726.1, 2920),
    "V_x402_to_2702_step20_y380_1190": sampled_capacity("v", [402+20*i for i in range(116)], 380, 1190),
    "V_x1902_to_2902_step20_fence_y364_380": sampled_capacity("v", [1902+20*i for i in range(51)], 364, 380),
}
cells_north_ch = [c for c in comps if 380 <= c["x"] <= 2920 and 1190 <= c["y"] < 1230]
cells_fence = [c for c in comps if 380 <= c["x"] <= 2920 and 344 <= c["y"] < 380]

# ---------------- required tracks [E] ----------------
# Interface split [M counts from Mission171/172]: 91 = 48 south fence
# (32 BG s/sb trim + 16 BG ctrl bch/ckq/cks) + 43 north fence
# (24 BG t/tb trim + 9 BG ctrl sch/st/ph + 10 data COMPx6/CLK_EN/CLK_M/POR/BO).
def tracks(n, pitch): return r2(n * pitch)
required = {
    "assumptions": {
        "pitch_um": PITCH, "grt_derate": DERATE,
        "shield_allowance": "1 guard track per bundle side + 1 spare per 8 signal tracks [E]",
        "interface_split": {"south_fence_48": "32 BG s/sb trim + 16 BG ctrl (bch/bchb, ckq x6, cks x8)",
                            "north_fence_43": "24 BG t/tb trim + 9 BG ctrl (sch/schb, st/stb x4, ph1-3) + 10 data"},
    },
    "bg_fence_eastbound_horizontal_48": {
        "nets": 48, "width_if_all_M3_um": tracks(48, 0.56), "width_if_all_M5_um": tracks(48, 0.9),
        "split_M3_32_M5_16_um": {"Metal3": tracks(32, 0.56), "Metal5": tracks(16, 0.9)},
        "plus_4_southpad_clock_if_east_detour_nets": 52,
        "fence_corridor_capacity": {
            f"height_{h}um": {"Metal3_tracks": r2(h / 0.56), "Metal5_tracks": r2(h / 0.9),
                              "Metal5_tracks_after_PDN_AVSS_5um": r2((h - 5) / 0.9),
                              "M3_plus_M5net_tracks": r2(h / 0.56 + (h - 5) / 0.9)}
            for h in (16, 32, 36, 40)},
    },
    "east_channel_northbound_vertical": {
        "bg_fence_48_width_M2_or_M4_um": tracks(48, 0.56),
        "bg_split_M2_24_M4_24_um_each": tracks(24, 0.56),
        "pdn_east_riser_2rails_12um_each_um": 24,
        "southpad_clock_4_plus_2shield_width_um": tracks(6, 0.56),
        "channel_width_um": r2(2920 - 2726.1),
        "existing_guide_nets_crossing_y800_eastch_M": guide["cutlines_horizontal"]["y800_eastch_x2726_2920"]["distinct_nets_total"],
    },
    "north_interface_northbound_43": {
        "nets": 43, "width_M2_or_M4_um": tracks(43, 0.56),
        "existing_guide_nets_crossing_y1190_analog_M": guide["cutlines_horizontal"]["y1190_analog_x380_2726"]["distinct_nets_total"],
        "pdn_north_2rails_8um_each_horizontal_um": 16,
        "north_channel_height_um": 40,
    },
    "pdn_strap_widths_in_tracks": {
        "south_AVDD_M4_8um": r2(8 / 0.56), "south_AVSS_M5_5um": r2(5 / 0.9),
        "east_riser_each_rail_12um_M4tracks": r2(12 / 0.56), "east_riser_each_rail_12um_M5tracks": r2(12 / 0.9),
        "north_each_rail_8um_M4tracks": r2(8 / 0.56), "north_each_rail_8um_M5tracks": r2(8 / 0.9),
    },
    "sense_fanout_6": {"nets": 6, "pairs": 3,
        "width_per_pair_with_2_guards_M3_um": tracks(4, 0.56),
        "note": "vertical crossing at y380 is 6 nets; horizontal fanout length is pad-label dx, see south_pads + Mission171 labels"},
    "south_pad_digital_4": {"nets": [p["pin_net"] for p in south_digital],
        "width_M2_or_M4_um": tracks(4, 0.56), "width_with_shields_6tracks_um": tracks(6, 0.56)},
}

# comparison rows: required vs free (measured capacity, estimate demand)
def cap(cut, layer, field="free_tracks"): return capacity[cut][layer][field]
comparison = [
    {"cut": "south fence eastbound, height 16um (y364-380) at x2200",
     "required_tracks": 48, "free_tracks_M3plusM5net_E": required["bg_fence_eastbound_horizontal_48"]["fence_corridor_capacity"]["height_16um"]["M3_plus_M5net_tracks"],
     "verdict": "BINDING: 48 (+4 clock detour =52) > M3+M5(net of PDN) capacity of 16um fence; needs corridor widening or M4 horizontal use"},
    {"cut": "south fence eastbound, height 32um (y364-396, +16 analog south strip)",
     "required_tracks": 52, "free_tracks_M3plusM5net_E": required["bg_fence_eastbound_horizontal_48"]["fence_corridor_capacity"]["height_32um"]["M3_plus_M5net_tracks"],
     "verdict": "fits with shield/spare margin if analog-side strip agreed"},
    {"cut": "y1190 north crossing x380-2726, vertical M2+M4 free just north",
     "required_tracks": 43, "free_tracks_M2": cap("y1190_just_north_1190p1_x380_2726", "Metal2"),
     "free_tracks_M4": cap("y1190_just_north_1190p1_x380_2726", "Metal4"),
     "existing_guide_nets_M": guide["cutlines_horizontal"]["y1190_analog_x380_2726"]["distinct_nets_total"],
     "verdict": "track count ample north of envelope; constraint is north-channel PDN/stub layer sharing, not raw tracks"},
    {"cut": "y800 inside analog x380-2726, vertical M2+M4 free",
     "required_tracks": "existing digital only (interface must NOT cross here)",
     "free_tracks_M2": cap("y800_x380_2726", "Metal2"), "free_tracks_M4": cap("y800_x380_2726", "Metal4"),
     "existing_guide_nets_M": guide["cutlines_horizontal"]["y800_analog_x380_2726"]["distinct_nets_total"],
     "verdict": "M2/M3 band-blocked over analog; existing traffic forced into M4/M5 tile gaps + voids = DRC source"},
    {"cut": "east channel y800 x2726-2920, vertical M2+M4 free",
     "required_tracks": "48 BG + 4 clock + PDN 24um + existing digital",
     "free_tracks_M2": cap("y800_eastch_x2726_2920", "Metal2"), "free_tracks_M4": cap("y800_eastch_x2726_2920", "Metal4"),
     "existing_guide_nets_M": guide["cutlines_horizontal"]["y800_eastch_x2726_2920"]["distinct_nets_total"],
     "verdict": "width ample (194um); allocation/shielding discipline is the issue, not raw tracks"},
    {"cut": "x1810 BG west edge y380-1190, horizontal M3+M5 free just at edge",
     "required_tracks": "existing digital only",
     "free_tracks_M3": cap("x1810_y380_1190", "Metal3"), "free_tracks_M5": cap("x1810_y380_1190", "Metal5"),
     "existing_guide_nets_M": guide["cutlines_vertical"]["x1810_y380_1190"]["distinct_nets_total"],
     "verdict": "BG interior must stay closed to digital horizontal traffic; route around via fence/east/north"},
]

reserve = [
    {"name": "R1 BG fence east run (widened corridor)", "rect_die_um": [2050, 364, 2790, 397],
     "layers": "Metal3 (32 nets, y364-382) + Metal5 (16 nets, y382-397); AVSS shield Metal4 y380-388 under M5 subset",
     "justification_E": "48 nets = 17.9um on M3 + 14.4um on M5; 33um corridor incl. guards/spare. Needs analog-side keepout strip y380-397 over BG south edge (static trim only, no clocks, coupling PEX owed) OR south expansion over pad tops y344-364 pending pad-LEF top-metal check [U]. 16um fence alone is short (see comparison)."},
    {"name": "R2 East riser BG bundle", "rect_die_um": [2786, 364, 2846, 1230],
     "layers": "Metal2+Metal4 vertical (24+24 nets = 13.4um/layer) + guard tracks both sides",
     "justification_E": "60um wide: bundle + via farms + shield separation from PDN pair (west) and clock slot (east); spare absorbs jogs. Static trim/ctrl only beside BG. Requires placement blockage: east channel currently holds 1879 logic cells by origin [M]."},
    {"name": "R3 PDN east riser pair", "rect_die_um": [2746, 364, 2774, 1230],
     "layers": "AVSS Metal4+Metal5 x2746-2758 (inboard shield, 20um from BG edge 2726), AVDD Metal4+Metal5 x2762-2774",
     "justification_E": "12um/rail per Mission171 sizing; DC only beside BG."},
    {"name": "R4 PDN south pair", "rect_die_um": [440, 364, 2790, 372],
     "layers": "AVDD Metal4 8um y364-372; AVSS Metal5 5um y364-369 (stacked, offset)",
     "justification_E": "Mission171 south stack; sense/clock crossings vertical on Metal2/Metal4 jogs clear of AVDD band; taps at avdd/avss pads + east stubs."},
    {"name": "R5 South-pad clock escape (fence + east slot)", "rect_die_um": [1880, 374, 2878, 380],
     "layers": "Metal4 eastbound y374-380 (clk/mclk/rtc_clk/rst_n + AVSS guards, clk/mclk guard-separated), then east riser slot x2854-2878 y364-1230 Metal2/Metal4",
     "justification_E": "4 nets + 2 shields = 3.4um; 6um fence band + 24um riser slot gives shield/spacing. Avoids clock routes over BG interior (M2/M3 blocked, M4/M5 tile gaps) - the current DRC/coupling path."},
    {"name": "R6 Sense fanout", "rect_die_um": [440, 344, 1620, 384],
     "layers": "Metal2 vertical crossings + Metal3/Metal5 pair fanout, AVSS guard both sides of each pair",
     "justification_E": "6 nets/3 pairs; pair+2 guards = 2.2um on M3 per pair, width is for fanout dx (label-to-pad, up to ~400um with DEF pad pitch - see report) and pair spacing, not track count. Cross PDN south pair on Metal2 under AVSS shield."},
    {"name": "R7 Interface north escape", "rect_die_um": [1100, 1190, 2726, 1230],
     "layers": "Metal2/Metal4 vertical crossings (43 nets = 24.1um one layer, split); COMP/CLK/POR sub-band x1100-1900, BG t-trim sub-band x2050-2726",
     "justification_E": "North channel 40um tall (SRAM south row y1230); crossings share channel with R8 PDN north pair on M4/M5 horizontal - cross PDN on Metal2, via north of strap. No digital cells in channel (currently 1243 logic cells by origin y1190-1230 [M] - placement relief required)."},
    {"name": "R8 PDN north pair", "rect_die_um": [380, 1196, 2790, 1216],
     "layers": "AVSS Metal5 8um y1196-1204; AVDD Metal4 8um y1208-1216",
     "justification_E": "8um/rail Mission171; 20um of 40um channel incl. spacing, leaving stub/crossing room; closes south+east+north ring."},
    {"name": "R9 Digital spare east channel", "rect_die_um": [2886, 380, 2916, 1190],
     "layers": "Metal2-Metal5",
     "justification_E": "Preserves existing south-east digital escape so R2/R3/R5 reservation does not seal it (Mission172 notch-seal lesson); 30um + R2 spare."},
    {"name": "R10 Analog interior closure (keep)", "rect_die_um": [380, 380, 2726, 1190],
     "layers": "Keep Metal2/Metal3 band blockage + Metal4/Metal5 tile blockage; no new digital cells in voids adjacent to BG/PGA inputs",
     "justification_E": "Existing void cells/traffic are the DRC source; corridor reservation only works if interior stays closed except R1 strip."},
]

result = {
    "mission": "174 child A corridor audit", "label_key": "[M] measured, [E] estimate, [U] unmeasured/owed",
    "inputs": {"def_grt": os.path.relpath(DEF, REC), "guide": os.path.relpath(GUIDE, REC),
               "config": os.path.relpath(CFG, REC), "drc_best_356": drc0["file"], "drc_second_pass_636": drc1["file"]},
    "geometry_um": {"die": DIE, "core": CORE, "analog_envelope": ANA, "bg": BG, "east_channel": EAST_CH},
    "def_nets": {"nets_in_def": n_nets_def, "routed_lines_in_nets_section": nets_routed_lines,
                 "note_M": "GRT DEF signal NETS are unrouted; traffic measured from after_grt.guide rects. PDN/special routed shapes are in SPECIALNETS."},
    "specialnets_points_inside_analog": {f"{k[0]}|{k[1]}": len(v) for k, v in sorted(special.items())},
    "south_pads": south_pads, "south_digital_signal_pads": south_digital,
    "guide_traffic_M": guide,
    "cells_M": {"inside_analog_envelope": cell_summary(cells_ana),
                "inside_bg_rect": cell_summary(cells_bg),
                "inside_east_channel": cell_summary(cells_east),
                "inside_analog_in_fp_obstruction": cell_summary(cells_in_obs),
                "inside_analog_in_voids_not_fp_obstructed": cell_summary(cells_void),
                "void_logic_x_bin_200um_from_380": {f"{380+k*200}-{580+k*200}": v for k, v in sorted(void_xbins.items())},
                "void_logic_y_band": dict(void_ybands),
                "fp_obstructions": fp_obs,
                "analog_area_um2": r2((ANA[2]-ANA[0])*(ANA[3]-ANA[1])),
                "fp_obstruction_union_area_in_analog_um2": r2(union_area(
                    [(max(r[0],ANA[0]),max(r[1],ANA[1]),min(r[2],ANA[2]),min(r[3],ANA[3])) for r in fp_obs if rect_overlap_area(tuple(r),ANA)>0]))},
    "drc_M": {"best_356_drt_run0": drc0, "second_pass_636_drt_run1": drc1},
    "routing_obstructions_M": {"inventory_by_layer": obs_inv,
        "metal2_analog_bands": m2_analog_bands,
        "note": "Metal2/Metal3 22 rects each = 9 analog stepped bands + 12 SRAM + 1 eFuse. Gaps between PGA channels and north notch are NOT M2/M3-blocked (void channels). Metal4/Metal5 = tile blockage over analog170 metal."},
    "track_capacity_M_blockage_E_pitch": capacity,
    "track_capacity_band_sampled_M_E": sampled,
    "cells_north_channel_y1190_1230": cell_summary(cells_north_ch),
    "cells_south_fence_y344_380": cell_summary(cells_fence),
    "required_tracks_E": required,
    "required_vs_free": comparison,
    "reserve_proposal_E": reserve,
}
with open(os.path.join(HERE, "audit174.json"), "w") as f:
    json.dump(result, f, indent=1)

# ---------------- markdown ----------------
g = guide; ch = g["cutlines_horizontal"]; cv = g["cutlines_vertical"]
def tbl(rows): return "\n".join(rows)
south_rows = ["| pad | kind | pin net | pin x (um) | under BG x | cross/detour |", "|---|---|---|---:|---|---|"]
for p in south_pads:
    south_rows.append(f"| {p['pad']} | {p['kind']} | {p['pin_net']} | {p['pin_x_um']} | {p['under_bg_x']} | {p['must_cross_or_detour']} |")
cap_rows = ["| cut | M2 free tr (derated) | M3 free tr (derated) | M4 free tr | M5 free tr | largest M4 gap um |",
            "|---|---:|---:|---:|---:|---:|"]
for k in CAP_CUTS:
    c = capacity[k]
    cap_rows.append(f"| {k} | {c['Metal2']['free_tracks']} ({c['Metal2']['free_tracks_derated_grt']}) | "
                    f"{c['Metal3']['free_tracks']} ({c['Metal3']['free_tracks_derated_grt']}) | {c['Metal4']['free_tracks']} | "
                    f"{c['Metal5']['free_tracks']} | {c['Metal4']['largest_free_gap_um']} |")
comp_rows = ["| cut | required | free / existing | verdict |", "|---|---|---|---|"]
for c in comparison:
    free = ", ".join(f"{k}={v}" for k, v in c.items() if k.startswith(("free", "existing")))
    comp_rows.append(f"| {c['cut']} | {c['required_tracks']} | {free} | {c['verdict']} |")
res_rows = ["| reserve | rect die um [x1,y1,x2,y2] | layers | justification [E] |", "|---|---|---|---|"]
for r in reserve:
    res_rows.append(f"| {r['name']} | {r['rect_die_um']} | {r['layers']} | {r['justification_E']} |")

md = f"""# Mission174 child A — corridor audit quantification

[M] measured from Mission173 files, [E] estimate (pitch/assumptions stated),
[U] unmeasured/owed. No PnR run. Machine twin: `audit174.json` (script `audit174.py`).
Inputs [M]: GRT DEF `mission173_placement_reroute/candidate/runs/RUN173B/40-openroad-globalrouting/chip_pads.def`,
guide `after_grt.guide` beside it, `candidate/config173c.yaml`,
DRC `46-openroad-detailedrouting/drt-run-0/chip_pads.drc` (= **356**, best iter9)
and `drt-run-1/chip_pads.drc` (= **636**, second-pass plateau in Mission173 REPORT).
Geometry [M]: die 3300, core [380,380]-[2920,2920], analog envelope
[380,380]-[2726.1,1190], BG x1810-2726.1.

## Plain verdict

**Two binding constraints. For NEW reserved traffic: the south fence
corridor height. For EXISTING Mission173 DRC: BG east/north-east tile-gap
escape** — {drc0['bg_ne_quadrant_x_ge_2400_y_ge_800']}/{drc0['total']} best-356
violations sit at x>=2400,y>=800 and {drc0['inside_bg_center']} inside the BG
rect, mostly Metal4 shorts against tile obstructions
({drc0['with_obstruction_src']} with obstruction source). East channel and
north crossing have ample raw tracks but are **occupied**: east channel
holds {result['cells_M']['inside_east_channel']['by_class'].get('logic',0)} logic
cells by origin and the north channel y1190-1230 holds
{result['cells_north_channel_y1190_1230']['by_class'].get('logic',0)} — reserving
R2/R3/R5/R7/R8 there requires placement blockage/relief, not just routing
reservation. The 48 BG south-fence lines eastbound need
{required['bg_fence_eastbound_horizontal_48']['width_if_all_M3_um']} um on M3 alone
(or M3 32 + M5 16 = 17.9 + 14.4 um stacked by layer); the 16 um stub-fence
band (y364-380) offers only
{required['bg_fence_eastbound_horizontal_48']['fence_corridor_capacity']['height_16um']['M3_plus_M5net_tracks']}
M3+M5 tracks net of the PDN AVSS strap — short of 48, and shorter still
with the 4 south-pad clocks detoured east (52). Widening the corridor to
32 um (fence + 16 um analog south strip, or over pad tops pending LEF
check [U]) fits with shield margin. East channel (194 um wide) and north
crossing have ample raw tracks; their problem is allocation/shielding,
existing cell occupancy, and sharing with existing digital traffic
({ch['y800_eastch_x2726_2920']['distinct_nets_total']} guide nets cross y800 in
the east channel, {ch['y1190_analog_x380_2726']['distinct_nets_total']} cross
y1190 over the analog x-range, mostly north-strip void-cell escape). Inside the analog envelope,
M2/M3 are band-blocked and M4/M5 tile-blocked, so existing digital
traffic + void cells are forced into tile gaps — that is where the DRC
violations sit. Reserve ALL traffic in fence/east/north corridors and
keep the analog interior closed (R10).

## 1. South pads [M]

DEF PINS/components, PAD_SOUTH order from config173c. Digital signal pads
that must cross the analog bbox northward or detour around it:
**{len(south_digital)}** — {", ".join(p['pin_net']+' @x='+str(p['pin_x_um']) for p in south_digital)}.
All four sit under BG x-range (1810-2726), so a straight north route
crosses BG interior where M2/M3 are blocked and M4/M5 are tile-blocked.
Sense (6) and AVDD/AVSS pads are analog destinations, not crossings.
Note [M]: DEF south pad pitch is 144 um (pin x above); Mission171 pad
table (100 um pitch, e.g. v_sense_p 612, avdd 812) does **not** match
this DEF (v_sense_p pin x={[p['pin_x_um'] for p in south_pads if p['pad']=='u_pad_v_sense_p'][0]},
avdd pin x={[p['pin_x_um'] for p in south_pads if p['pad']=='u_pad_avdd'][0]}) —
sense/PDN fanout dx must be recomputed from DEF pins, and there is no
ldo_vout/VREG25 pad in PAD_SOUTH. Guide bboxes for the 4 clock/reset
nets [M]: {g['south_pad_net_guide_bbox_um']}.

{tbl(south_rows)}

## 2. Existing Mission173 traffic [M]

GRT DEF signal NETS ({n_nets_def} nets) contain **{nets_routed_lines} routed
lines** — traffic is in `after_grt.guide` ({g['total_guide_nets']} nets,
{g['total_guide_rects']} guide rects, gcell-sized so rect counts overstate
tracks; distinct-net counts are the demand proxy). PDN/special shapes are
routed in SPECIALNETS; special-net points inside analog envelope:
{result['specialnets_points_inside_analog']}.

- Guide nets with rects inside analog envelope: **{g['inside_analog_envelope']['distinct_nets_total']}**
  distinct; by layer {g['inside_analog_envelope']['distinct_nets_by_layer']};
  rects {g['inside_analog_envelope']['guide_rects_by_layer']}.
- Inside BG rect: {g['inside_bg_rect']['distinct_nets_total']} distinct {g['inside_bg_rect']['distinct_nets_by_layer']}.
- Inside east channel: {g['inside_east_channel']['distinct_nets_total']} distinct {g['inside_east_channel']['distinct_nets_by_layer']}.
- Inside south fence band y364-380: {g['inside_south_fence_band_y364_380']['distinct_nets_total']} distinct {g['inside_south_fence_band_y364_380']['distinct_nets_by_layer']}.
- Cutline distinct guide nets crossing: y=1190 analog x380-2726:
  **{ch['y1190_analog_x380_2726']['distinct_nets_total']}** {ch['y1190_analog_x380_2726']['distinct_nets_by_layer']};
  y=800 analog: **{ch['y800_analog_x380_2726']['distinct_nets_total']}** {ch['y800_analog_x380_2726']['distinct_nets_by_layer']};
  y=380 analog: {ch['y380_analog_x380_2726']['distinct_nets_total']};
  y=800 east channel: **{ch['y800_eastch_x2726_2920']['distinct_nets_total']}**;
  y=1190 east channel: {ch['y1190_eastch_x2726_2920']['distinct_nets_total']};
  y=1190 full x380-2920: {ch['y1190_full_x380_2920']['distinct_nets_total']};
  x=2726 y380-1190: **{cv['x2726_y380_1190']['distinct_nets_total']}** {cv['x2726_y380_1190']['distinct_nets_by_layer']};
  x=1810 y380-1190: **{cv['x1810_y380_1190']['distinct_nets_total']}** {cv['x1810_y380_1190']['distinct_nets_by_layer']}.
- Cells by origin inside analog envelope: {result['cells_M']['inside_analog_envelope']};
  inside BG rect: {result['cells_M']['inside_bg_rect']};
  east channel: {result['cells_M']['inside_east_channel']}.
  In FP-obstructed area: {result['cells_M']['inside_analog_in_fp_obstruction']['total_by_origin']};
  in voids (envelope minus stepped FP obstructions): {result['cells_M']['inside_analog_in_voids_not_fp_obstructed']}.
  Void logic x-bins: {result['cells_M']['void_logic_x_bin_200um_from_380']};
  y-bands: {result['cells_M']['void_logic_y_band']}.
  FP obstruction union in envelope {result['cells_M']['fp_obstruction_union_area_in_analog_um2']} of
  {result['cells_M']['analog_area_um2']} um2.

## 3. DRC violations [M]

Best 356 (drt-run-0, task-named file): by type {drc0['by_type']}, by layer
{drc0['by_layer']}, inside analog envelope (bbox centre)
**{drc0['inside_analog_envelope_center']}/{drc0['total']}**, inside BG
{drc0['inside_bg_center']}, east channel {drc0['inside_east_channel_center']},
south of y380 {drc0['south_fence_y_lt_380']}, with obstruction source
{drc0['with_obstruction_src']}. x-bins (200 um): {drc0['x_bin_200um_from_0']}.
y-bands: {drc0['y_band']}. Inside-analog by layer: {drc0['inside_analog_by_layer']}.
Second pass 636 (drt-run-1): by type {drc1['by_type']}, by layer {drc1['by_layer']},
inside analog **{drc1['inside_analog_envelope_center']}/{drc1['total']}**, BG
{drc1['inside_bg_center']}, east channel {drc1['inside_east_channel_center']},
obstruction-src {drc1['with_obstruction_src']}. x-bins: {drc1['x_bin_200um_from_0']}.

## 4. Track capacity [M blockage, E pitch]

Pitches [E, task]: M2/M4 vertical 0.56, M3 horizontal 0.56, M5 horizontal
0.9 um. GRT derate [M config173c]: M2 0.85, M3 0.65. Free = segment minus
union of ROUTING_OBSTRUCTIONS rects strictly containing the cutline
(edge cuts shown just inside/outside). Full gap lists in JSON.

Routing obstructions [M]: {json.dumps(obs_inv)}.
Metal2/Metal3 22 rects each = 9 analog stepped bands + 12 SRAM + 1 eFuse;
analog bands {m2_analog_bands}. Gaps between PGA channels
(x654.5-716.3, 991.2-1053, 1327.9-1401.1) and the north notch
(x1417-1810, y943.6-1190; y1110-1190 west) are **not** M2/M3-blocked —
those void channels carry the existing traffic. Metal4/Metal5 are tile
blockage over analog170 metal (union area in envelope above).

{tbl(cap_rows)}

Band-sampled capacity [M/E] (offset cutlines every 20 um; exact lines can
fall between 4 um tile rows, e.g. y=800 M4/M5 blocked=0): over BG
x1810-2726, M2/M3 mean/min free tracks =
{sampled['H_y402_to_1182_step20_bg_x1810_2726']['Metal2']['mean_free_tracks']}/
{sampled['H_y402_to_1182_step20_bg_x1810_2726']['Metal2']['min_free_tracks']} at every
sampled height — BG interior is closed on M2/M3, full stop. M4 over BG
mean {sampled['H_y402_to_1182_step20_bg_x1810_2726']['Metal4']['mean_free_tracks']}
min {sampled['H_y402_to_1182_step20_bg_x1810_2726']['Metal4']['min_free_tracks']} tracks
(fragmented tile gaps, not a bundle corridor). East channel sampled
M2/M4 mean {sampled['H_y402_to_1182_step20_eastch_x2726_2920']['Metal2']['mean_free_tracks']}/
{sampled['H_y402_to_1182_step20_eastch_x2726_2920']['Metal4']['mean_free_tracks']} tracks
(full width, no routing obstruction — occupancy is cells, not blockage).
Fence y364-380 sampled M3 mean
{sampled['V_x1902_to_2902_step20_fence_y364_380']['Metal3']['mean_free_tracks']},
M5 mean {sampled['V_x1902_to_2902_step20_fence_y364_380']['Metal5']['mean_free_tracks']}
min {sampled['V_x1902_to_2902_step20_fence_y364_380']['Metal5']['min_free_tracks']} tracks
(M5 south trunk tiles eat the fence). Full sampled table in JSON.

## 5. Required tracks [E] and required-vs-free

Interface split [M counts]: 91 = 48 south fence (32 BG s/sb trim + 16 BG
ctrl) east-then-north + 43 north fence (24 BG t/tb trim + 9 BG ctrl +
10 data) north. PDN [E, Mission171 sizes]: south AVDD M4 8 um
({required['pdn_strap_widths_in_tracks']['south_AVDD_M4_8um']} M4 tracks) +
AVSS M5 5 um ({required['pdn_strap_widths_in_tracks']['south_AVSS_M5_5um']} M5 tracks);
east riser 12 um/rail; north 8 um/rail. Sense 6 (3 pairs + guards);
south-pad digital 4 (+2 shields = {required['south_pad_digital_4']['width_with_shields_6tracks_um']} um).
East channel demand: BG 48 split M2/M4 {required['east_channel_northbound_vertical']['bg_split_M2_24_M4_24_um_each']} um/layer
+ PDN 24 um + clock slot + existing {required['east_channel_northbound_vertical']['existing_guide_nets_crossing_y800_eastch_M']}
guide nets crossing y800 there [M]. North crossing demand: 43 interface
({required['north_interface_northbound_43']['width_M2_or_M4_um']} um one layer)
+ existing {required['north_interface_northbound_43']['existing_guide_nets_crossing_y1190_analog_M']} guide nets [M],
sharing the 40 um north channel with PDN north pair (16 um horizontal).

{tbl(comp_rows)}

**Binding cut (new traffic): south fence eastbound height** (16 um fence
short of 48-52 tracks on M3+M5 net of PDN; M4 horizontal use there is the
current unreserved path). **Binding cut (existing DRC): BG east/north-east
escape** through M4/M5 tile gaps ({drc0['bg_ne_quadrant_x_ge_2400_y_ge_800']}/{drc0['total']}
at x>=2400,y>=800). East channel/north crossing are occupancy+allocation
problems, not raw-track problems.

## 6. Reserve proposal [E] — concrete corridors (die um)

{tbl(res_rows)}

Conditions/owed [U]: analog-side agreement for R1 strip y380-397 over BG
south edge (or pad-LEF top-metal check for south expansion); coupling
PEX for trim bundle over BG south edge and clock slot beside BG;
sense p/n assignment; VREG25 pad absence; interface level/isolation;
existing void-cell disposition (relocate vs slow-logic-only with
reserved escape) and east/north-channel cell relocation under R2/R3/R5/
R7/R8 placement blockage — corridor reserve alone does not fix void-cell
escape if cells stay, and density cost of clearing east+north channels
must be re-measured in PnR (not run here). No BG change, no push (per task).
"""
with open(os.path.join(HERE, "audit174.md"), "w") as f:
    f.write(md)
print(json.dumps({
    "south_digital": [(p["pin_net"], p["pin_x_um"]) for p in south_digital],
    "guide_inside_analog": g["inside_analog_envelope"]["distinct_nets_total"],
    "cut_y1190": ch["y1190_analog_x380_2726"]["distinct_nets_total"],
    "cut_y800": ch["y800_analog_x380_2726"]["distinct_nets_total"],
    "cut_x2726": cv["x2726_y380_1190"]["distinct_nets_total"],
    "cut_x1810": cv["x1810_y380_1190"]["distinct_nets_total"],
    "cells_ana": result["cells_M"]["inside_analog_envelope"],
    "cells_void": result["cells_M"]["inside_analog_in_voids_not_fp_obstructed"],
    "drc0": {k: drc0[k] for k in ("total", "by_type", "by_layer", "inside_analog_envelope_center", "inside_bg_center")},
    "drc1_inside": drc1["inside_analog_envelope_center"],
    "obs": {l: obs_inv[l]["rects"] for l in obs_inv},
}, indent=1))
