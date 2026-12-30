#!/usr/bin/env python3
"""Mission142: high-res full-chip composite GDS photo BEFORE density fill.

Actual geometry sources (no floorplan rectangles for blocks):
- Analog: latest GDS polygons BG140/LDO140, PGA/Int1/Int2/COMP/POR/BIAS/CLK134
  placed at Mission137 B137 (BG-right) coordinates, core offset (380,380) um.
- SRAM: PDK gf180mcu_ocd_ip_sram__sram1024x8m8wm1 GDS polygons x12 at
  Mission138 DEF fixed coordinates.
- Pads: PDK gf180mcu_ocd_io GDS cell polygons per DEF component/orientation.
- Digital: Mission138 final DEF placed stdcells (59,409 comps) drawn as
  LEF-size cell rectangles (placement geometry; DRT not run, no detailed
  routes exist to draw) + SPECIALNETS PDN stripes from DEF.
- eFuse: reserve outline only (no macro placed yet). NO density fill drawn.
Run with klayout venv python (has klayout.db + PIL).
"""
import os, re, json, glob, collections
import klayout.db as db
from PIL import Image, ImageDraw, ImageFont

HOME = os.path.expanduser("~")
REC = f"{HOME}/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery"
PDK = glob.glob(f"{HOME}/workspace/pdk/ciel/gf180mcu/versions/*/gf180mcuB")[0]
DEF = f"{REC}/mission138_fullchip_pnr/trial/pnr/runs/RUN138_B137/final/def/chip_pads.def"
S = 1.2                      # px per um
DIE = 3300.0
MX, MY = 110, 150            # margins (title above)
W = int(DIE*S) + 2*MX
H = int(DIE*S) + MY + 300    # legend below
img = Image.new("RGB", (W, H), (8, 8, 14))
dr = ImageDraw.Draw(img, "RGBA")
FB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FR = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
def font(sz, bold=True): return ImageFont.truetype(FB if bold else FR, sz)
def X(x): return MX + x*S
def Y(y): return MY + (DIE-y)*S   # die y-up -> image y-down

# GF180 layer colours (lyp names): draw low -> high
LAYERS = [  # (layer, datatype, rgba)
 (12,0,(70,40,110,120)), (204,0,(60,60,90,100)), (21,0,(0,90,90,110)),
 (22,0,(30,160,60,105)), (31,0,(200,120,30,140)), (32,0,(230,200,40,140)),
 (30,0,(230,40,40,170)), (62,0,(255,140,0,200)), (49,0,(150,150,150,90)),
 (33,0,(220,220,220,160)), (34,0,(40,90,255,190)), (35,0,(140,180,255,200)),
 (36,0,(0,200,200,190)), (38,0,(160,255,255,200)), (42,0,(40,220,90,190)),
 (40,0,(180,255,190,200)), (46,0,(255,210,0,145)), (41,0,(255,240,160,210)),
 (81,0,(255,60,200,210)), (75,0,(255,120,60,220)), (53,0,(255,80,80,200)),
 (37,0,(255,255,255,230)),
]
stats = collections.Counter()

def render_tile(gds_path, cell_name=None):
    """Render one GDS top/named cell to RGBA tile at S px/um. Returns (tile, bbox_um)."""
    ly = db.Layout(); ly.read(gds_path)
    cell = ly.cell(cell_name) if cell_name else ly.top_cell()
    bb = cell.bbox(); dbu = ly.dbu
    x0, y0, x1, y1 = bb.left*dbu, bb.bottom*dbu, bb.right*dbu, bb.top*dbu
    tw, th = max(1,int(round((x1-x0)*S))), max(1,int(round((y1-y0)*S)))
    tile = Image.new("RGBA", (tw, th), (0,0,0,0))
    td = ImageDraw.Draw(tile, "RGBA")
    for layer, dt, col in LAYERS:
        li = ly.find_layer(layer, dt)
        if li is None: continue
        it = db.RecursiveShapeIterator(ly, cell, li)
        while not it.at_end():
            sh = it.shape()
            try:
                poly = sh.polygon.transformed(it.trans())
            except Exception:
                it.next(); continue
            pts = [( (p.x*dbu-x0)*S, th-(p.y*dbu-y0)*S ) for p in poly.each_point_hull()]
            if len(pts) >= 3:
                td.polygon(pts, fill=col)
                stats[f"layer{layer}"] += 1
            it.next()
    return tile, (x0, y0, x1, y1)

def paste_tile(tile, bbox, die_x, die_y, transpose=None):
    """Paste tile so its bbox lower-left sits at die (die_x,die_y) um."""
    t = tile.transpose(transpose) if transpose else tile
    px, py = int(round(X(die_x))), int(round(Y(die_y) - t.height))
    img.paste(t, (px, py), t)

# ---------- die / core ----------
dr.rectangle([X(0),Y(DIE),X(DIE),Y(0)], outline=(255,255,255), width=3)
dr.rectangle([X(380),Y(2920),X(2920),Y(380)], outline=(120,120,140), width=2)

# ---------- digital placed stdcells + pads from DEF ----------
# LEF sizes
sizes = {}
for lef in [f"{PDK}/libs.ref/gf180mcu_as_sc_mcu7t3v3/lef/gf180mcu_as_sc_mcu7t3v3.lef",
            f"{PDK}/libs.ref/gf180mcu_ocd_io/lef/gf180mcu_ocd_io.lef"]:
    name = None
    for line in open(lef, errors="ignore"):
        m = re.match(r'\s*MACRO\s+(\S+)', line)
        if m: name = m.group(1)
        m = re.match(r'\s*SIZE\s+([\d.]+)\s+BY\s+([\d.]+)', line)
        if m and name: sizes[name] = (float(m.group(1)), float(m.group(2)))
print("LEF macros with sizes:", len(sizes))

comps = []
incomp = False
pat = re.compile(r'-\s+(\S+)\s+(\S+)\s+.*?\b(?:PLACED|FIXED)\s+\(\s*(-?\d+)\s+(-?\d+)\s*\)\s+(\S+)')
for line in open(DEF, errors="ignore"):
    if line.startswith("COMPONENTS"): incomp = True; continue
    if incomp and line.startswith("END COMPONENTS"): break
    if incomp:
        m = pat.search(line)
        if m:
            comps.append((m.group(1), m.group(2), int(m.group(3))/2000.0,
                          int(m.group(4))/2000.0, m.group(5)))
print("DEF components parsed:", len(comps))

ROT = {"W": Image.ROTATE_90, "E": Image.ROTATE_270, "S": Image.ROTATE_180,
       "FN": Image.FLIP_LEFT_RIGHT, "FS": Image.FLIP_TOP_BOTTOM,
       "FW": None, "FE": None, "N": None}
# FW/FE handled as flip+rotate below if present
pad_tiles = {}
n_std = n_tap = n_pad = 0
for inst, cellname, x, y, orient in comps:
    if "ocd_io" in cellname or "sram1024" in cellname:
        continue  # pads/SRAM drawn from actual GDS below
    w, h = sizes.get(cellname, (0.56, 3.92))
    if orient in ("W","E","FW","FE"): w, h = h, w
    if "tap" in cellname or "fill" in cellname or "endcap" in cellname:
        col = (45,45,70,255); n_tap += 1
    elif "df" in cellname:  # flops
        col = (90,60,160,255); n_std += 1
    else:
        col = (55,75,140,255); n_std += 1
    dr.rectangle([X(x), Y(y+h), X(x+w), Y(y)], fill=col)
print(f"stdcells drawn {n_std}, tap/fill/endcap {n_tap}")

# PDN stripes (SPECIALNETS routed geometry)
txt = open(DEF, errors="ignore").read()
pdn = re.findall(r'(?:ROUTED|NEW)\s+(Metal[45])\s+(\d+)\s+\+\s+SHAPE\s+STRIPE\s+'
                 r'\(\s*(-?\d+)\s+(-?\d+)\s*\)\s+\(\s*(-?\d+)\s+(-?\d+)\s*\)', txt)
for lay, wid, x1, y1, x2, y2 in pdn:
    wum = int(wid)/2000.0
    col = (255,210,0,120) if lay == "Metal4" else (255,60,200,120)
    dr.line([X(int(x1)/2000), Y(int(y1)/2000), X(int(x2)/2000), Y(int(y2)/2000)],
            fill=col, width=max(1,int(wum*S)))
print("PDN stripes drawn:", len(pdn))

# ---------- SRAM actual GDS x12 ----------
sram_gds = f"{PDK}/libs.ref/gf180mcu_ocd_ip_sram/gds/gf180mcu_ocd_ip_sram__sram1024x8m8wm1.gds"
tile, bb = render_tile(sram_gds)
sram_pos = [(x,y) for inst,c,x,y,o in comps if "sram1024" in c]
for x, y in sram_pos: paste_tile(tile, bb, x, y)
print("SRAM macros pasted:", len(sram_pos), "bbox", bb)

# ---------- pads actual GDS ----------
io_gds = f"{PDK}/libs.ref/gf180mcu_ocd_io/gds/gf180mcu_ocd_io.gds"
for inst, cellname, x, y, orient in comps:
    if "ocd_io" not in cellname: continue
    if cellname not in pad_tiles:
        pad_tiles[cellname] = render_tile(io_gds, cellname)
    t, b = pad_tiles[cellname]
    tr = ROT.get(orient)
    tt = t
    if orient == "FW": tt = t.transpose(Image.FLIP_LEFT_RIGHT).transpose(Image.ROTATE_90)
    elif orient == "FE": tt = t.transpose(Image.FLIP_LEFT_RIGHT).transpose(Image.ROTATE_270)
    elif tr: tt = t.transpose(tr)
    px, py = int(round(X(x))), int(round(Y(y) - tt.height))
    img.paste(tt, (px, py), tt)
    n_pad += 1
print("pad/fill/corner cells pasted:", n_pad, "types:", sorted(pad_tiles))

# ---------- analog actual GDS at B137 placements (core-local + 380) ----------
C = 380.0
analog = [  # name, gds, core_x, core_y, transpose, label
 ("PGA_V", f"{REC}/mission134b_pga_adc/pga/pga134.gds", 15.6, 0, None),
 ("PGA_I", f"{REC}/mission134b_pga_adc/pga/pga134.gds", 352.3, 0, None),
 ("PGA_N", f"{REC}/mission134b_pga_adc/pga/pga134.gds", 689.0, 0, None),
 ("INT1_V", f"{REC}/mission134b_pga_adc/int1/int1_134.gds", 63.8, 348.5, None),
 ("INT1_I", f"{REC}/mission134b_pga_adc/int1/int1_134.gds", 400.5, 348.5, None),
 ("INT1_N", f"{REC}/mission134b_pga_adc/int1/int1_134.gds", 737.2, 348.5, None),
 ("INT2_V", f"{REC}/mission134b_pga_adc/int2/int2_134.gds", 0.0, 526.3, None),
 ("INT2_I", f"{REC}/mission134b_pga_adc/int2/int2_134.gds", 336.7, 526.3, None),
 ("INT2_N", f"{REC}/mission134b_pga_adc/int2/int2_134.gds", 673.4, 526.3, None),
 ("COMP_V", f"{REC}/mission134b_pga_adc/comp/comp134.gds", 153.1, 526.3, None),
 ("COMP_I", f"{REC}/mission134b_pga_adc/comp/comp134.gds", 489.8, 526.3, None),
 ("COMP_N", f"{REC}/mission134b_pga_adc/comp/comp134.gds", 826.5, 526.3, None),
 # LDO/CLK placed rotated in B137; rotation direction unspecified there,
 # assumed 90 CW here (pin-map owed, see REPORT).
 ("LDO140", f"{REC}/mission140_ldo_fix/ldo140.gds", 1037.1, 0, Image.ROTATE_270),
 ("CLK", f"{REC}/mission134c_shared_floorplan/clock/clk134.gds", 1037.1, 330.1, Image.ROTATE_270),
 ("BIAS", f"{REC}/mission134c_shared_floorplan/bias/bias134.gds", 1037.1, 442.6, None),
 ("POR", f"{REC}/mission134c_shared_floorplan/por/por134.gds", 1204.9, 442.6, None),
 ("BG_X2_140", f"{REC}/mission140_bg_shield/bg140_x2.gds", 1465.0, 0, None),
]
tile_cache = {}
labels = []
for name, gds, cx, cy, tr in analog:
    if gds not in tile_cache: tile_cache[gds] = render_tile(gds)
    t, b = tile_cache[gds]
    tt = t.transpose(tr) if tr else t
    px, py = int(round(X(C+cx))), int(round(Y(C+cy) - tt.height))
    img.paste(tt, (px, py), tt)
    labels.append((name, C+cx, C+cy, tt.width/S, tt.height/S))
    print(name, "placed die", C+cx, C+cy, "size_um", tt.width/S, tt.height/S)

# eFuse reserve outline only
ex, ey, ew, eh = C+1400, C+2150, 464.46, 365.82
for i in range(0, int(ew*S), 18):
    dr.line([X(ex)+i, Y(ey+eh), X(ex)+i+9, Y(ey+eh)], fill=(255,150,0), width=3)
    dr.line([X(ex)+i, Y(ey), X(ex)+i+9, Y(ey)], fill=(255,150,0), width=3)
dr.rectangle([X(ex),Y(ey+eh),X(ex+ew),Y(ey)], outline=(255,150,0), width=2)

# ---------- labels ----------
def label(text, x, y, sz=34, col=(255,255,120), anchor="la"):
    dr.text((X(x), Y(y)), text, font=font(sz), fill=col, anchor=anchor,
            stroke_width=3, stroke_fill=(0,0,0))
for name, x, y, w, h in labels:
    short = name.replace("140","").replace("BG_X2","BG x2")
    label(short, x+w/2, y+h/2, 30 if w > 180 else 24, anchor="mm")
label("SRAM 12x 1024x8 (8 imem + 4 dmem)", 380+930, 380+1070, 36, (140,255,170), "mm")
label("LOGIC placed stdcells (Mission138 DEF)", 380+2200, 380+1500, 34, (170,190,255), "mm")
label("eFuse OTP reserve\n(no macro yet)", ex+ew/2, ey+eh/2, 30, (255,180,80), "mm")
label("PADS 89 + fill/corner (actual IO GDS)", 1650, 120, 32, (255,255,255), "mm")
label("ANALOG south strip — BG right, LDO near AFE", 380+1170, 380+845, 32, (255,255,120), "mm")

dr.text((MX, 28), "Smart-meter SoC GF180MCU — full-chip GDS composite BEFORE density fill",
        font=font(52), fill=(255,255,255))
dr.text((MX, 92), "Mission142  •  die 3.3 x 3.3 mm  •  analog BG140/LDO140 + PGA/ADC/POR/BIAS/CLK134 actual GDS polygons",
        font=font(34, False), fill=(200,200,220))
ly0 = MY + int(DIE*S) + 24
legend = [
 ("COMP/diff", (30,160,60)), ("Poly", (230,40,40)), ("M1", (40,90,255)),
 ("M2", (0,200,200)), ("M3", (40,220,90)), ("M4", (255,210,0)),
 ("M5", (255,60,200)), ("MIM/res", (255,140,0)), ("stdcell", (55,75,140)),
 ("flop", (90,60,160)),
]
lx = MX
for txt_, col in legend:
    dr.rectangle([lx, ly0, lx+44, ly0+30], fill=col)
    dr.text((lx+54, ly0), txt_, font=font(30, False), fill=(230,230,230))
    lx += 54 + int(dr.textlength(txt_, font=font(30, False))) + 36
notes = [
 "Actual polygons: analog + SRAM + IO pads from GDS. Digital = placed stdcell rectangles from Mission138 DEF (GRT done, DRT not run — no detailed routes exist yet) + PDN stripes.",
 "NO density fill drawn (fill is Mission141, cautious analog/clock keepouts). Assembly routing/pin-map between analog-digital not drawn. LDO/CLK rotation direction assumed; eFuse is reserve only.",
 "Production HOLD, AFE not fully qualified. This is a composite render of separate block GDS + DEF placement, not a merged signoff GDS.",
]
for i, n in enumerate(notes):
    dr.text((MX, ly0+52+i*42), n, font=font(27, False), fill=(190,190,205))

out1 = f"{HOME}/workspace/fullchip142_gds_nofill.png"
out2 = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fullchip142_gds_nofill.png")
img.save(out1); img.save(out2)
print("saved", out1, img.size, os.path.getsize(out1))
print("polygon stats", dict(stats))
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "render142_stats.json"), "w") as f:
    json.dump({"def_components": len(comps), "stdcells": n_std, "tap_fill": n_tap,
               "pad_cells": n_pad, "sram": len(sram_pos), "pdn_stripes": len(pdn),
               "image_px": img.size, "polygons_by_layer": dict(stats)}, f, indent=1)
