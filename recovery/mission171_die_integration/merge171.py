#!/usr/bin/env python3
"""Mission171 die merge: digital157 DEF (components+routed wires/vias/pins)
+ PDK stdcell/SRAM/IO GDS cells + analog170_fill (dummy clipped to the
digital analog-obstruction rect) into one merged GDS, top CHIP171.
Analog placed at core offset (380,380)um. Dummy datatype-4 clipped to
local x<=2346,y in [0,810] (obstruction 2346x810) so fill does not spill
into digital; circuit stubs kept. Wire end caps square (approx).
Run: klayout030-venv python merge171.py"""
import re, json, collections
import klayout.db as db

HOME = "/home/hatch"
REC = f"{HOME}/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery"
M171 = f"{REC}/mission171_die_integration"
DEF = f"{REC}/mission157_sram_hold/drt157x/chip_pads_routed.def"
PDK = f"{HOME}/workspace/pdk/gf180mcuD/libs.ref"
LIBS = [f"{PDK}/gf180mcu_as_sc_mcu7t3v3/gds/gf180mcu_as_sc_mcu7t3v3.gds",
        f"{PDK}/gf180mcu_ocd_io/gds/gf180mcu_ocd_io.gds",
        f"{PDK}/gf180mcu_ocd_ip_sram/gds/gf180mcu_ocd_ip_sram__sram1024x8m8wm1.gds",
        f"{REC}/mission170_fill_signoff/analog170_fill.gds"]
LAYER = {"Metal1":34,"Via1":35,"Metal2":36,"Via2":38,"Metal3":42,"Via3":40,
         "Metal4":46,"Via4":41,"Metal5":81}
WIDTH = {"Metal1":230,"Metal2":280,"Metal3":280,"Metal4":280,"Metal5":440}  # nm default
U = 2000.0  # DEF units per um; GDS dbu 0.001um -> DEF unit = 0.5nm; nm = def/2

ly = db.Layout(); ly.dbu = 0.001
for p in LIBS:
    ly.read(p)
    print("read", p.split("/")[-1], "cells", len(list(ly.each_cell())))
top = ly.create_cell("CHIP171")
def L(name, dt=0):
    return ly.layer(LAYER[name], dt)

# --- clip analog dummy (dt4) in ANALOG170F top shapes to obstruction ---
ana = ly.cell("ANALOG170F")
clip = db.Region(db.Box(-20000, 0, 2346000, 810000))  # local nm
clip_stats = {}
for li in list(ly.layer_indexes()):
    info = ly.get_info(li)
    if info.datatype != 4:
        continue
    shapes = [s for s in ana.each_shape(li)]
    if not shapes:
        continue
    r = db.Region()
    for s in shapes:
        r.insert(s.polygon)
    before = r.area()/1e6
    r = (r.merged() & clip)
    ana.clear(li)
    ana.shapes(li).insert(r)
    clip_stats[f"layer{info.layer}"] = {"before_um2": round(before,1),
                                        "after_um2": round(r.area()/1e6,1)}
print("dummy clip", clip_stats)
top.insert(db.CellInstArray(ana.cell_index(), db.Trans(380000, 380000)))

# --- DEF parse ---
text_sections = {}
cur = None
comps, pins, vias_def = [], [], {}
wire_boxes = collections.defaultdict(list)   # layer -> boxes (nm)
via_pts = []                                  # (vianame, x_nm, y_nm)
stats = collections.Counter()

# techlef single vias
techlef = open(f"{PDK}/gf180mcu_as_sc_mcu7t3v3/techlef/gf180mcu_as_sc_mcu7t3v3__nom.tlef").read()
single_vias = {}
for m in re.finditer(r"^VIARULE\s+(Via\d)_GEN_(\w\w)\s+GENERATE\n(.*?)^END\s+\1_GEN_\2", techlef, re.M|re.S):
    layers = re.findall(r"LAYER\s+(\S+)\s*;\s*(?:ENCLOSURE\s+([\d.]+)\s+([\d.]+)|RECT\s+([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s+([-\d.]+))", m.group(3))
    rects = []
    for lay, ex, ey, x1, y1, x2, y2 in layers:
        if x1:
            rects.append((lay, [round(float(v)*1000) for v in (x1,y1,x2,y2)]))
        else:
            exn, eyn = round(float(ex)*1000), round(float(ey)*1000)
            rects.append((lay, [-130-exn, -130-eyn, 130+exn, 130+eyn]))
    single_vias[f"{m.group(1)}_{m.group(2)}"] = rects
print("single vias", list(single_vias))

def add_wire(layer, w_nm, x1, y1, x2, y2):
    if x1 == x2 and y1 == y2:
        return
    hw = w_nm//2
    if x1 == x2:
        box = db.Box(x1-hw, min(y1,y2)-hw, x1+hw, max(y1,y2)+hw)
    elif y1 == y2:
        box = db.Box(min(x1,x2)-hw, y1-hw, max(x1,x2)+hw, y1+hw)
    else:  # diagonal patch: bbox approx, counted
        stats["diag_wire"] += 1
        box = db.Box(min(x1,x2)-hw, min(y1,y2)-hw, max(x1,x2)+hw, max(y1,y2)+hw)
    wire_boxes[layer].append(box)
    stats[f"wire_{layer}"] += 1

section = None
comp_pat = re.compile(r'-\s+(\S+)\s+(\S+)\s+.*?\b(?:PLACED|FIXED)\s+\(\s*(-?\d+)\s+(-?\d+)\s*\)\s+(\S+)')
cur_layer, cur_width, last_pt = None, None, None
pin_name, pin_layer, pin_rect = None, None, None
for raw in open(DEF, errors="ignore"):
    line = raw.strip()
    if line.startswith(("COMPONENTS","PINS","BLOCKAGES","SPECIALNETS","NETS","VIAS")) and line.endswith(";"):
        section = line.split()[0]; continue
    if line.startswith("END "):
        section = None; continue
    if section == "COMPONENTS":
        m = comp_pat.search(line)
        if m:
            comps.append((m.group(1), m.group(2), int(m.group(3))/2, int(m.group(4))/2, m.group(5)))
    elif section == "VIAS":
        m = re.match(r'-\s+(\S+)\s+\+\s+VIARULE\s+\S+\s+\+\s+CUTSIZE\s+(\d+)\s+(\d+)\s+\+\s+LAYERS\s+(\S+)\s+(\S+)\s+(\S+)\s+\+\s+CUTSPACING\s+(\d+)\s+(\d+)\s+\+\s+ENCLOSURE\s+(\d+)\s+(\d+)\s+(\d+)\s+(\d+)\s+\+\s+ROWCOL\s+(\d+)\s+(\d+)', line)
        if m:
            g = m.groups()
            vias_def[g[0]] = dict(cut=(int(g[1])//2,int(g[2])//2), layers=g[3:6],
                spacing=(int(g[6])//2,int(g[7])//2),
                enc=[int(v)//2 for v in g[8:12]], rowcol=(int(g[12]),int(g[13])))
        else:
            m2 = re.match(r'-\s+(\S+)\s+(.*)', line)
            if m2 and "RECT" in line:
                rects = [(rm.group(1), [int(v)//2 for v in rm.groups()[1:]])
                         for rm in re.finditer(r'\+\s+RECT\s+(\S+)\s+\(\s*(-?\d+)\s+(-?\d+)\s*\)\s+\(\s*(-?\d+)\s+(-?\d+)\s*\)', line)]
                if rects: vias_def[m2.group(1)] = dict(rects=rects)
    elif section == "PINS":
        m = re.match(r'-\s+(\S+)\s+\+\s+NET', line)
        if m: pin_name = m.group(1)
        m = re.search(r'\+\s+LAYER\s+(\S+)\s+\(\s*(-?\d+)\s+(-?\d+)\s*\)\s+\(\s*(-?\d+)\s+(-?\d+)\s*\)', line)
        if m:
            pin_layer = m.group(1); pin_rect = [int(v)//2 for v in m.groups()[1:]]
        m = re.search(r'\+\s+(?:PLACED|FIXED)\s+\(\s*(-?\d+)\s+(-?\d+)\s*\)', line)
        if m and pin_layer and pin_rect:
            x, y = int(m.group(1))//2, int(m.group(2))//2
            wire_boxes[pin_layer].append(db.Box(x+pin_rect[0], y+pin_rect[1], x+pin_rect[2], y+pin_rect[3]))
            stats["pin_shape"] += 1
            pin_layer = pin_rect = None
    elif section in ("NETS","SPECIALNETS"):
        # routed segments: [NEW|+ ROUTED] Layer [width] [+ SHAPE x] ( x y ) [( x y )|ViaName] ...
        for seg in re.finditer(r'(?:NEW|\+ ROUTED|\+ FIXED|\+ COVER)\s+(Metal\d|Via\d)\s*(\d+)?\s*(?:\+\s+SHAPE\s+\S+\s*)?(?:TAPER\s*)?((?:\(\s*(?:-?\d+|\*)\s+(?:-?\d+|\*)(?:\s+-?\d+)?\s*\)\s*)+)(RECT\s*\(\s*-?\d+\s+-?\d+\s+-?\d+\s+-?\d+\s*\)|\S+)?', line):
            layer, width_s, pts_s, via_name = seg.groups()
            pts = [(a,b) for a,b in re.findall(r'\(\s*(-?\d+|\*)\s+(-?\d+|\*)(?:\s+-?\d+)?\s*\)', pts_s)]
            w = int(width_s)//2 if width_s and int(width_s) > 0 else WIDTH.get(layer, 280)
            resolved = []
            lx = ly_ = None
            for a,b in pts:
                x = lx if a == "*" else int(a)//2
                y = ly_ if b == "*" else int(b)//2
                resolved.append((x,y)); lx, ly_ = x, y
            for (x1,y1),(x2,y2) in zip(resolved, resolved[1:]):
                add_wire(layer, w, x1, y1, x2, y2)
            if via_name and via_name.startswith("RECT"):
                rm = re.search(r"\(\s*(-?\d+)\s+(-?\d+)\s+(-?\d+)\s+(-?\d+)\s*\)", via_name)
                if rm and resolved:
                    r = [int(v)//2 for v in rm.groups()]
                    x, y = resolved[-1]
                    wire_boxes[layer].append(db.Box(x+r[0], y+r[1], x+r[2], y+r[3]))
                    stats["rect_patch"] += 1
            elif via_name and via_name not in (";",) and not via_name.startswith("+"):
                if resolved:
                    via_pts.append((via_name, resolved[-1][0], resolved[-1][1]))
                    stats[f"via_{via_name.split('_')[0]}"] += 1
print("comps", len(comps), "via pts", len(via_pts), dict(stats))
print("wire boxes", {k: len(v) for k,v in wire_boxes.items()})

# --- instantiate components ---
ORIENT = {"N":(0,False),"S":(180,False),"FN":(180,True),"FS":(0,True),
          "W":(90,False),"E":(270,False),"FW":(270,True),"FE":(90,True)}
cell_cache, missing = {}, collections.Counter()
for inst, cellname, x_nm, y_nm, orient in comps:
    cell = ly.cell(cellname)
    if cell is None:
        missing[cellname] += 1; continue
    key = (cellname, orient)
    if key not in cell_cache:
        ang, mir = ORIENT[orient]
        t = db.Trans(ang, mir, db.Point(0,0))
        bb = cell.bbox().transformed(t)
        cell_cache[key] = (ang, mir, bb.left, bb.bottom)
    ang, mir, bl, bb_ = cell_cache[key]
    disp = db.Point(int(x_nm)-bl, int(y_nm)-bb_)
    top.insert(db.CellInstArray(cell.cell_index(), db.Trans(ang, mir, disp)))
print("missing cells", dict(missing))

# --- wires + vias into top ---
for layer, boxes in wire_boxes.items():
    sh = top.shapes(L(layer))
    for b in boxes:
        sh.insert(b)
via_missing = collections.Counter()
for name, x, y in via_pts:
    if name in single_vias:
        for layer, r in single_vias[name]:
            if layer in LAYER:
                top.shapes(L(layer)).insert(db.Box(x+r[0], y+r[1], x+r[2], y+r[3]))
    elif name in vias_def:
        v = vias_def[name]
        if "rects" in v:
            for layer, r in v["rects"]:
                if layer in LAYER:
                    top.shapes(L(layer)).insert(db.Box(x+r[0], y+r[1], x+r[2], y+r[3]))
        else:
            cw, ch = v["cut"]; sx, sy = v["spacing"]; rows, cols = v["rowcol"]
            aw = cols*cw + (cols-1)*sx; ah = rows*ch + (rows-1)*sy
            bot, cut, top_l = v["layers"]
            enc = v["enc"]  # bot x,y ; top x,y (approx)
            for layer, ex, ey in ((bot,enc[0],enc[1]), (top_l,enc[2],enc[3])):
                top.shapes(L(layer)).insert(db.Box(x-aw//2-ex, y-ah//2-ey, x+aw//2+ex, y+ah//2+ey))
            for r_ in range(rows):
                for c_ in range(cols):
                    cx = x - aw//2 + c_*(cw+sx); cy = y - ah//2 + r_*(ch+sy)
                    top.shapes(L(cut)).insert(db.Box(cx, cy, cx+cw, cy+ch))
    else:
        via_missing[name] += 1
print("via missing defs", dict(via_missing))

out = f"{M171}/chip171_merged.gds"
ly.write(out)
bb = top.bbox()
res = dict(top="CHIP171", bbox_um=[bb.left/1000, bb.bottom/1000, bb.right/1000, bb.top/1000],
           comps=len(comps), missing=dict(missing), via_pts=len(via_pts),
           via_missing=dict(via_missing), dummy_clip=clip_stats,
           wire_boxes={k:len(v) for k,v in wire_boxes.items()}, stats=dict(stats))
json.dump(res, open(f"{M171}/merge171.json","w"), indent=1)
print(json.dumps(res, indent=1))
