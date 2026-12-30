#!/usr/bin/env python3
"""Mission146 SRAM audit from existing Mission145 DEF/DRC/guide + SRAM LEF.
Read-only on inputs. Writes sram146.json + sram146_nofill.png beside itself.
No floorplan change, no DRT rerun."""
import collections, json, math, re
from pathlib import Path

HERE = Path(__file__).resolve().parent
REC = HERE.parent
RUN145 = REC / "mission145_option1/runs/RUN145"
DEF = RUN145 / "37-openroad-globalrouting/chip_pads.def"
GUIDE = RUN145 / "37-openroad-globalrouting/after_grt.guide"
DRC = RUN145 / "42-openroad-detailedrouting/chip_pads.drc"
CONFIG = REC / "mission145_option1/config145.yaml"
RESOLVED = RUN145 / "resolved.json"
LEF = Path.home() / "workspace/pdk/gf180mcuD/libs.ref/gf180mcu_ocd_ip_sram/lef/gf180mcu_ocd_ip_sram__sram1024x8m8wm1.lef"
DBU = 2000.0
MW, MH = 301.30, 515.81

def rect_area(r): return max(0.0, r[2]-r[0]) * max(0.0, r[3]-r[1])
def inter(a, b):
    r = (max(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), min(a[3], b[3]))
    return r if r[2] > r[0] and r[3] > r[1] else None
def dist_point_rect(x, y, r):
    dx = max(r[0]-x, 0.0, x-r[2]); dy = max(r[1]-y, 0.0, y-r[3])
    return math.hypot(dx, dy)

# ---- LEF ----
lef = LEF.read_text()
pins = {}
for m in re.finditer(r'PIN ([^\n]+)\n(.*?)\n  END \1', lef, re.S):
    name, body = m.groups(); rects = []; layer = None
    for line in body.splitlines():
        lm = re.search(r'LAYER (\w+)', line)
        if lm: layer = lm.group(1)
        rm = re.search(r'RECT ([-\d.]+) ([-\d.]+) ([-\d.]+) ([-\d.]+)', line)
        if rm: rects.append((layer, *map(float, rm.groups())))
    if rects:
        pins[name] = {
            "rects": len(rects),
            "layers": dict(collections.Counter(r[0] for r in rects)),
            "bbox_um": [min(r[1] for r in rects), min(r[2] for r in rects),
                        max(r[3] for r in rects), max(r[4] for r in rects)]}
signal_pins = {k: v for k, v in pins.items() if k not in ("VDD", "VSS")}
obs_layers = collections.Counter()
obs = lef[lef.find("\n  OBS"):]
cur = None
for line in obs.splitlines():
    lm = re.search(r'LAYER (\w+)', line)
    if lm: cur = lm.group(1)
    if "RECT" in line and cur: obs_layers[cur] += 1

# ---- DEF components / blockages ----
def_text = DEF.read_text(errors="ignore")
macros = []
for m in re.finditer(r'-\s+(\S+)\s+gf180mcu_ocd_ip_sram__sram1024x8m8wm1\s+\+\s+FIXED\s+\(\s*(\d+)\s+(\d+)\s*\)\s+(\w+)\s*;', def_text):
    name = m.group(1).replace("\\", "")
    x, y = int(m.group(2))/DBU, int(m.group(3))/DBU
    macros.append({"instance": name, "x_um": x, "y_um": y,
                   "x2_um": x+MW, "y2_um": y+MH, "orientation": m.group(4),
                   "kind": "imem" if "u_imem" in name else "dmem"})
macros.sort(key=lambda m: (m["y_um"], m["x_um"]))
assert len(macros) == 12, len(macros)
xs = sorted({m["x_um"] for m in macros}); ys = sorted({m["y_um"] for m in macros})
bbox = [min(m["x_um"] for m in macros), min(m["y_um"] for m in macros),
        max(m["x2_um"] for m in macros), max(m["y2_um"] for m in macros)]
vchannels = [(xs[i]+MW, bbox[1], xs[i+1], bbox[3]) for i in range(len(xs)-1)]
rowgap = (bbox[0], ys[0]+MH, bbox[2], ys[1])
blockages = []
for m in re.finditer(r'-\s+LAYER (\w+) RECT \(\s*(\d+) (\d+)\s*\) \(\s*(\d+) (\d+)\s*\)\s*;', def_text):
    blockages.append((m.group(1), *[int(m.group(i))/DBU for i in range(2, 6)]))
sram_blockages = [b for b in blockages if any(
    abs(b[1]-m["x_um"]) < 0.01 and abs(b[2]-(m["y_um"]+3)) < 0.01 for m in macros)]
resolved = json.loads(RESOLVED.read_text())

# component origins inside channels / row gap (placement reuse evidence)
comp_re = re.compile(r'-\s+(\S+)\s+(\S+)\s+\+\s+(?:FIXED|PLACED)\s+\(\s*(-?\d+)\s+(-?\d+)\s*\)\s+\w+\s*;')
chan_cells = collections.Counter(); rowgap_cells = collections.Counter()
for m in comp_re.finditer(def_text):
    name, cell = m.group(1), m.group(2)
    if "sram1024" in cell: continue
    x, y = int(m.group(3))/DBU, int(m.group(4))/DBU
    cls = ("tap" if "tap" in cell else "fill" if "fill" in cell.lower()
           else "endcap" if "endcap" in cell else "logic/other")
    if any(c[0] <= x < c[2] and c[1] <= y < c[3] for c in vchannels): chan_cells[cls] += 1
    if rowgap[0] <= x < rowgap[2] and rowgap[1] <= y < rowgap[3]: rowgap_cells[cls] += 1

# ---- PDN special-net segments/vias inside SRAM channels ----
spec = def_text[def_text.index("\nSPECIALNETS "):def_text.index("\nNETS ")]
pdn = {}
for net in ("VDD", "VSS"):
    segs = []; vias = []
    for e in re.split(r'\n    - ', spec):
        if not e.startswith(net + " "): continue
        for line in e.splitlines():
            sm = re.search(r'(?:NEW|ROUTED) (Metal\d) (\d+).*?\(\s*(-?\d+) (-?\d+)\s*\)\s*\(\s*(-?\d+) (-?\d+)\s*\)', line)
            if sm:
                segs.append((sm.group(1), int(sm.group(2))/DBU,
                             int(sm.group(3))/DBU, int(sm.group(4))/DBU,
                             int(sm.group(5))/DBU, int(sm.group(6))/DBU))
            vm = re.search(r'\(\s*(-?\d+) (-?\d+)\s*\)\s+(Via\w+|via\w+)', line)
            if vm: vias.append((int(vm.group(1))/DBU, int(vm.group(2))/DBU, vm.group(3)))
    def seg_stats(regions):
        out = {}
        for layer in sorted({s[0] for s in segs}):
            length = 0.0; count = 0
            for s in segs:
                if s[0] != layer: continue
                # axis-aligned segment clipped to each region (regions disjoint here)
                for r in regions:
                    if abs(s[2]-s[4]) < 1e-9 and r[0] <= s[2] <= r[2]:  # vertical
                        lo, hi = max(min(s[3], s[5]), r[1]), min(max(s[3], s[5]), r[3])
                        if hi > lo: length += hi-lo; count += 1
                    elif abs(s[3]-s[5]) < 1e-9 and r[1] <= s[3] <= r[3]:  # horizontal
                        lo, hi = max(min(s[2], s[4]), r[0]), min(max(s[2], s[4]), r[2])
                        if hi > lo: length += hi-lo; count += 1
            if count: out[layer] = {"segments_touching": count, "clipped_length_um": round(length, 1)}
        return out
    pdn[net] = {
        "vertical_channels": seg_stats(vchannels),
        "row_gap": seg_stats([rowgap]),
        "vias_in_vertical_channels": sum(1 for x, y, _ in vias if any(c[0] <= x <= c[2] and c[1] <= y <= c[3] for c in vchannels)),
        "vias_in_row_gap": sum(1 for x, y, _ in vias if rowgap[0] <= x <= rowgap[2] and rowgap[1] <= y <= rowgap[3]),
        "via_types_in_channels": dict(collections.Counter(
            t for x, y, t in vias if any(c[0] <= x <= c[2] and c[1] <= y <= c[3] for c in vchannels)
            or (rowgap[0] <= x <= rowgap[2] and rowgap[1] <= y <= rowgap[3]))),
    }

# ---- SRAM-connected nets + GRT guides ----
nets_sec = def_text[def_text.index("\nNETS "):]
sram_net_names = []; pin_conns = []
for e in re.split(r'\n    - ', nets_sec):
    if "u_imem.g_lane" in e or "u_dmem.g_lane" in e:
        sram_net_names.append(e.split()[0])
        pin_conns += re.findall(r'\(\s*(u_core\.u_soc\.u_(?:imem|dmem)[^\s]+)\s+([^\s\)]+)\s*\)', e)
guide_text = GUIDE.read_text(errors="ignore")
guide_map = dict(re.findall(r'^([^\s\(]+)\n\(\n(.*?)\n\)', guide_text, re.M | re.S))
guide_rects = []
for n in sram_net_names:
    if n not in guide_map: continue
    for line in guide_map[n].splitlines():
        a = line.split()
        if len(a) == 5:
            guide_rects.append((n, *[int(v)/DBU for v in a[:4]], a[4]))
def guide_stats(regions):
    out = {}
    for layer in sorted({r[5] for r in guide_rects}):
        cnt = 0; gross = 0.0; nets = set()
        for r in guide_rects:
            if r[5] != layer: continue
            for reg in regions:
                i = inter(r[1:5], reg)
                if i: cnt += 1; gross += rect_area(i); nets.add(r[0]); break
        if cnt: out[layer] = {"guide_rects_touching": cnt, "nets": len(nets),
                              "gross_guide_area_um2": round(gross)}
    return out
macro_rects = [(m["x_um"], m["y_um"], m["x2_um"], m["y2_um"]) for m in macros]
south_escape = [(bbox[0], 1190.0, bbox[2], bbox[1])]
north_strip = [(380.0, bbox[3], 2920.0, 2920.0)]
east_strip = [(bbox[2], bbox[1], 2920.0, bbox[3])]

# ---- DRC 504 geography ----
drc_text = DRC.read_text(errors="ignore")
viols = []
for m in re.finditer(r'violation type: ([^\n]+)\n\s*srcs: ([^\n]+)\n\s*bbox = \(([\d.]+), ([\d.]+)\) - \(([\d.]+), ([\d.]+)\) on Layer (\w+)', drc_text):
    x1, y1, x2, y2 = map(float, m.groups()[2:6])
    viols.append({"type": m.group(1), "srcs": m.group(2), "layer": m.group(7),
                  "cx": (x1+x2)/2, "cy": (y1+y2)/2, "bbox": [x1, y1, x2, y2]})
def in_any(x, y, regions): return any(r[0] <= x <= r[2] and r[1] <= y <= r[3] for r in regions)
regions = {
    "inside_sram_macro": macro_rects,
    "vertical_channels_12um": vchannels,
    "row_gap_40um": [rowgap],
    "south_interface_1190_1230": south_escape,
    "north_of_sram_y_gt_2301": north_strip,
    "east_of_sram_band": east_strip,
    "north_east_x2500_y2500": [(2500, 2500, 3300, 3300)],
    "analog_voids_option1": [(380, 1110, 1417, 1190), (1417, 1000, 1810, 1190)],
}
drc_regions = {k: sum(1 for v in viols if in_any(v["cx"], v["cy"], regs))
               for k, regs in regions.items()}
dist_bins = collections.Counter()
for v in viols:
    d = min(dist_point_rect(v["cx"], v["cy"], r) for r in macro_rects)
    dist_bins["inside" if d == 0 else "<20um" if d < 20 else "20-80um" if d < 80
              else "80-160um" if d < 160 else ">160um"] += 1

# ---- area arithmetic / scenarios [E] ----
bbox_area = rect_area(bbox); macro_area = 12 * MW * MH
def scenario(col_gap, row_gap):
    w = 6*MW + 5*col_gap; h = 2*MH + row_gap
    return {"col_gap_um": col_gap, "row_gap_um": row_gap,
            "bbox_um": [round(w, 2), round(h, 2)],
            "freed_mm2": round((bbox_area - w*h)/1e6, 4)}
scenarios = [scenario(12, 24), scenario(12, 20), scenario(12, 12),
             scenario(8, 40), scenario(4, 40), scenario(4, 24),
             scenario(8, 24), scenario(0, 0)]

out = {
    "mission": 146, "label": "measured from Mission145 DEF/DRC/guide + SRAM LEF unless marked estimate",
    "macro": {"cell": "gf180mcu_ocd_ip_sram__sram1024x8m8wm1", "size_um": [MW, MH],
              "count": 12, "imem": 8, "dmem": 4, "total_area_mm2": round(macro_area/1e6, 4),
              "lef_symmetry_declared": bool(re.search(r'SYMMETRY', lef)),
              "lef_obs_rects_by_layer": dict(obs_layers),
              "signal_pins_per_macro": len(signal_pins),
              "signal_pin_side": "south edge, Metal2, y 0-3 um (all 37)",
              "signal_pin_x_span_um": [min(v["bbox_um"][0] for v in signal_pins.values()),
                                       max(v["bbox_um"][2] for v in signal_pins.values())],
              "power_pins": {k: pins[k] for k in ("VDD", "VSS")}},
    "placement": {"macros": macros, "columns_x_um": xs, "rows_y_um": ys,
                  "pitch_x_um": round(xs[1]-xs[0], 2), "pitch_y_um": round(ys[1]-ys[0], 2),
                  "col_gap_um": round(xs[1]-xs[0]-MW, 2), "row_gap_um": round(ys[1]-ys[0]-MH, 2),
                  "bbox_um": bbox, "bbox_area_mm2": round(bbox_area/1e6, 4),
                  "bbox_waste_mm2": round((bbox_area-macro_area)/1e6, 4),
                  "vertical_channel_area_mm2": round(sum(rect_area(c) for c in vchannels)/1e6, 4),
                  "row_gap_area_mm2": round(rect_area(rowgap)/1e6, 4),
                  "margins_um": {"west_to_core_edge": bbox[0]-380, "east_to_core_edge": 2920-bbox[2],
                                 "south_to_analog_top_1190": bbox[1]-1190,
                                 "north_to_core_edge": 2920-bbox[3]},
                  "halo_um": {"fp_horizontal": resolved.get("FP_MACRO_HORIZONTAL_HALO"),
                              "fp_vertical": resolved.get("FP_MACRO_VERTICAL_HALO"),
                              "pdn_horizontal": resolved.get("PDN_HORIZONTAL_HALO"),
                              "pdn_vertical": resolved.get("PDN_VERTICAL_HALO")},
                  "component_origins_in_vertical_channels": dict(chan_cells),
                  "component_origins_in_row_gap": dict(rowgap_cells)},
    "obstructions": {"def_blockages_total": len(blockages),
                     "sram_m2_m3_blockages": len(sram_blockages),
                     "rule": "Metal2/Metal3 blocked over each macro from y+3um (above south pin strip) to macro top; Metal4/Metal5 open over macros"},
    "pdn_in_channels": pdn,
    "sram_nets": {"connected_nets_in_def": len(sram_net_names),
                  "signal_pin_connections": sum(1 for _, p in pin_conns if p != "ZERO"),
                  "pin_connection_classes": dict(collections.Counter(p.split("[")[0] for _, p in pin_conns)),
                  "guide_rects_by_layer": dict(collections.Counter(r[5] for r in guide_rects)),
                  "guides_over_macro_interiors": guide_stats(macro_rects),
                  "guides_in_vertical_channels": guide_stats(vchannels),
                  "guides_in_row_gap": guide_stats([rowgap]),
                  "guides_in_south_escape": guide_stats(south_escape),
                  "guides_north_strip": guide_stats(north_strip),
                  "guides_east_strip": guide_stats(east_strip)},
    "drc145": {"total": len(viols),
               "by_layer": dict(collections.Counter(v["layer"] for v in viols)),
               "by_type": dict(collections.Counter(v["type"] for v in viols)),
               "by_region_centre": drc_regions,
               "distance_to_nearest_sram": dict(dist_bins),
               "src_mentions_sram_instance": sum(1 for v in viols if "u_imem" in v["srcs"] or "u_dmem" in v["srcs"])},
    "gap_shrink_scenarios_estimate": scenarios,
    "violations_xy": [[round(v["cx"], 1), round(v["cy"], 1), v["layer"]] for v in viols],
}
(HERE / "sram146.json").write_text(json.dumps(out, indent=1))
print(json.dumps({k: out[k] for k in ("placement", "obstructions", "drc145")}, indent=1)[:4000])
print("PDN", json.dumps(pdn, indent=1))
print("NETS", json.dumps(out["sram_nets"], indent=1))
print("SCEN", scenarios)

# ---- drawing, no fills: outlines + channels + violations ----
from PIL import Image, ImageDraw
W, H = 1500, 1500; S = W / 3300.0
img = Image.new("RGB", (W, H+150), "white"); d = ImageDraw.Draw(img)
def X(x): return x*S
def Y(y): return H - y*S
def box(r, **kw): d.rectangle([X(r[0]), Y(r[3]), X(r[2]), Y(r[1])], **kw)
box((380, 380, 2920, 2920), outline=(120, 120, 120), width=2)
box((380, 380, 2726.1, 1190), outline=(200, 0, 0), width=3)          # analog envelope
box((1780, 2530, 2244.46, 2895.82), outline=(140, 0, 180), width=3)  # eFuse reserve
for c in vchannels: box(c, outline=(255, 140, 0), width=3)
box(rowgap, outline=(255, 140, 0), width=3)
box(south_escape[0], outline=(0, 160, 0), width=2)
for m in macros:
    box((m["x_um"], m["y_um"], m["x2_um"], m["y2_um"]), outline=(0, 70, 200), width=3)
    d.line([X(m["x_um"]), Y(m["y_um"]), X(m["x2_um"]), Y(m["y_um"])], fill=(0, 180, 0), width=5)
    d.text((X(m["x_um"])+4, Y(m["y2_um"])+4),
           ("IMEM" if m["kind"] == "imem" else "DMEM"), fill=(0, 70, 200))
for v in viols:
    x, y = X(v["cx"]), Y(v["cy"]); r = 4
    d.ellipse([x-r, y-r, x+r, y+r], outline=(220, 0, 0), width=2)
d.text((20, H+10), "Mission146 SRAM audit - NO FILLS. Blue=12 SRAM (green edge=south signal pins), orange=12um channels + 40um row gap,", fill="black")
d.text((20, H+35), "red outline=analog, purple=eFuse reserve, green outline=40um south interface, red circles=504 Mission145 DRT violations.", fill="black")
d.text((20, H+60), "Violations cluster north/east logic, not in SRAM channels. Halo 10um/side: vertical channels have no placement room.", fill="black")
d.text((20, H+85), "PDN M4 pair lives in each 12um channel; M5 pair + north-row pin escape live in 40um row gap.", fill="black")
img.save(HERE / "sram146_nofill.png")
print("wrote", HERE / "sram146.json", HERE / "sram146_nofill.png")
