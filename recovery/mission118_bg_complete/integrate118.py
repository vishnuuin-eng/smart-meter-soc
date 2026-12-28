#!/usr/bin/env python3
"""Mission118 integration: place complete BG x2 from real drawn block sizes.
Placement only: inter-block routing NOT drawn, no integrated DRC/LVS claim.
Blocks: BG115 core x2, BG118 aux x2, const DAC x2, PTAT DAC x2, notchbuf x1.
A flank left, B flank mirrored right, cores+notch centre column."""
import json, pathlib
import klayout.db as db

M = pathlib.Path(__file__).parent
REC = M.parent
SOURCES = [
    (REC / "mission115_bg_layout/bg115_core.gds", "BG115_CORE"),
    (M / "aux/bg118_aux.gds", "BG118_AUX"),
    (M / "dac/bg118_dac.gds", "BG118_DAC_CONST"),
    (M / "dac/bg118_dac.gds", "BG118_DAC_PTAT"),
    (M / "notchbuf/bg118_notchbuf.gds", "BG118_NOTCHBUF"),
]
ly = db.Layout(); ly.dbu = 0.001
cells = {}
for path, name in SOURCES:
    src = db.Layout(); src.read(str(path))
    # copy cell (flatten-copy shapes+instances recursively via copy_tree)
    cells[name] = ly.create_cell(name)
    cells[name].copy_tree(src.cell(name))

def bbox_um(cell):
    b = cell.bbox()
    return [b.left/1000, b.bottom/1000, b.right/1000, b.top/1000]

# (label, cell, x, y, mirror_x)  x,y = target bbox bottom-left, 10um gaps
PLACEMENT = [
    ("DAC_CONST_A", "BG118_DAC_CONST", 0,   0,   False),
    ("NOTCHBUF",    "BG118_NOTCHBUF",  269, 0,   False),
    ("DAC_CONST_B", "BG118_DAC_CONST", 727, 0,   True),
    ("AUX_A",       "BG118_AUX",       0,   397, False),
    ("CORE_A",      "BG115_CORE",      291, 397, False),
    ("AUX_B",       "BG118_AUX",       711, 397, True),
    ("DAC_PTAT_A",  "BG118_DAC_PTAT",  25,  662, False),
    ("CORE_B",      "BG115_CORE",      276, 662, True),
    ("DAC_PTAT_B",  "BG118_DAC_PTAT",  696, 662, True),
]
top = ly.create_cell("BG118_COMPLETE_X2_PLACEMENT")
info = {"placement_only": True, "interblock_routing_drawn": False, "blocks": []}
for label, name, x, y, mir in PLACEMENT:
    cell = cells[name]
    bb = bbox_um(cell)
    w, h = bb[2]-bb[0], bb[3]-bb[1]
    if mir:  # x' = -x + dx ; want bbox left = x  => dx = x + bb[2]
        tr = db.Trans(2, True, db.Vector(round((x + bb[2])*1000), round((y - bb[1])*1000)))
    else:
        tr = db.Trans(db.Vector(round((x - bb[0])*1000), round((y - bb[1])*1000)))
    top.insert(db.CellInstArray(cell.cell_index(), tr))
    # block label on M4 label layer
    lbl = ly.layer(46, 10)
    top.shapes(lbl).insert(db.Text(label, db.Trans(
        db.Vector(round((x + w/2)*1000), round((y + h/2)*1000)))))
    info["blocks"].append(dict(label=label, cell=name, x=x, y=y,
        w_um=round(w, 2), h_um=round(h, 2), area_um2=round(w*h),
        aspect_w_h=round(w/h, 3), mirrored=mir))
    print(label, name, x, y, round(w,1), round(h,1), round(w*h), "mir" if mir else "")

bb = top.bbox()
W, H = bb.width()/1000, bb.height()/1000
block_sum = sum(b["area_um2"] for b in info["blocks"])
info.update(bbox_um=[bb.left/1000, bb.bottom/1000, bb.right/1000, bb.top/1000],
            width_um=round(W,2), height_um=round(H,2),
            placement_area_um2=round(W*H), block_sum_um2=block_sum,
            fill_pct=round(100*block_sum/(W*H),1),
            mission117_bg_alloc_um2=97990*2+90610+41000,
            afe_keepout_um2=1500000)
print("placement", W, H, round(W*H), "block_sum", block_sum,
      "fill%", info["fill_pct"], "117alloc", info["mission117_bg_alloc_um2"])
ly.write(str(M / "bg118_complete_x2_placement.gds"))
(M / "info118_integration.json").write_text(json.dumps(info, indent=1))
