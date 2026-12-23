#!/usr/bin/env python3
"""SM-RECOVERY-011 Option C reversible floorplan pilot: 1650x275 um, 1 PGA.
Offline geometry only. Abstract rects at nominal ledger areas [E/U] except
Int1 drawn 154x156 [M]. Checker: bounds, overlaps, area accounting.
Baseline A 1650x200 preserved from smrecovery009 P2 (not modified)."""
import csv, json
from pathlib import Path
HERE = Path(__file__).resolve().parent
EV = HERE / "evidence"; EV.mkdir(exist_ok=True)
W, H = 1650.0, 275.0
GX, GY = 380.0, 380.0          # die offset of strip SW corner [M, 009]
GUARD_S, GUARD_N = 10.0, 10.0  # 10+10 [P] as 010; 15um north halo sensitivity FAILs (see acct)
UY0, UY1 = GUARD_S, H - GUARD_N   # usable y 10..260 (250 um)
SEP = 5.0
rects = []  # id, kind, label, x, y, w, h, note
def add(i, kind, label, x, y, w, h, note=""):
    rects.append(dict(id=i, kind=kind, label=label, x=x, y=y, w=w, h=h,
                      x1=x+w, y1=y+h, area=w*h, note=note))

# --- shared west zone ---
add("guard_south", "overlay", "P", 0, 0, W, GUARD_S, "south guard/rail band")
add("guard_north", "overlay", "P", 0, UY1, W, GUARD_N,
    "north guard/rail; die y 645..655, logic/SRAM row pushed +75 vs A; +5 halo would erase usable margin")
add("bandgap", "block", "U", 5, UY0, 300, 250,
    "75.0k nominal [U point est, range to 140k]; verified ref cells "
    "(trim_rset 109x83.03, servo 46x32.64, ws_cascode 108.2x32.6, "
    "comp_rc 53x41.2, clamp 51.5x32.64, pmirror 87x18.44 = 19.548k [M]) "
    "subsumed inside, not additive; guard ring inside rect [P]")
add("bias", "block", "E", 310, UY0, 55, 200,
    "11.0k nominal [E]; REG repricing risk (C05 gate 9.426k) flagged 009")
add("bias_decap_local", "block", "E", 310, 215, 55, 1200/55,
    "1.2k of decap row at bias (Cnb locality); 1.2+3x7.6=24.0k row [P split]")

# --- channel modules V / I(+PGA) / N, identical except PGA ---
# module internal (dx from module x): Int1 154x156 bottom, switches+comp
# stacked above Int1, OTA pair stacked, Int2 + local decap column.
def channel(name, x0, pga=False):
    add(f"int1_{name}", "block", "M", x0, UY0, 154, 156,
        "drawn 154x156 CC array, dummy ring inside [M]")
    add(f"switches_{name}", "block", "E", x0, UY0+161, 154, 6666.7/154,
        "6.667k/ch [E] undesigned, 1.8/3.3V crossing NOT_STARTED")
    add(f"comp_{name}", "block", "U", x0, UY0+161+6666.7/154+5, 154, 5000/154,
        "5.0k/ch [U] no drawn cell")
    ota_w = 100.0; ota_h = 12239.5/ota_w     # 12.2395k ea [E gate x3.25]
    add(f"ota1_{name}", "block", "E", x0+159, UY0, ota_w, ota_h,
        "12.240k [E]; common-centroid input pair + dummy ring inside [P]")
    add(f"ota2_{name}", "block", "E", x0+159, UY0+ota_h+5, ota_w, ota_h,
        "12.240k [E]")
    add(f"int2_{name}", "block", "E", x0+264, UY0, 60, 150,
        "9.0k/ch [E] scaled unit, PCell regen required")
    add(f"decap_{name}", "block", "E", x0+264, UY0+155, 80, 95,
        "7.6k local decap share [P split of 24k row]")
    w = 344.0
    if pga:
        add(f"pga_{name}", "block", "E", x0+349, UY0, 100, 160,
            "16.0k 1 PGA [E] MOS-Cl; MIM-Cl = 27k sensitivity FAILs usable")
        add(f"pga_decap_{name}", "block", "E", x0+349, UY0+165, 100, 85,
            "8.5k reserve beside PGA (from free pool, not ledger) [P]")
        w = 454.0
    return w

x = 375.0
widths = {}
for name, pga in [("V", False), ("I", True), ("N", False)]:
    widths[name] = channel(name, x, pga)
    x += widths[name] + 15.0   # 15 um inter-channel corridor (matching/guard)
east_free_x = x - 15.0
add("east_reserve", "reserve", "P", east_free_x+5, UY0,
    W-5-(east_free_x+5), UY1-UY0,
    "unassigned reserve / ECO + east routing escape [P]")

# routing corridors (drawn from routing/guard allowance, not additive)
add("corr_north_bias", "corridor", "P", 365, UY1-12, W-370, 12,
    "bias/reference distribution corridor along north usable edge [P]; "
    "overlaps block tops in plan view = M4/M5 over-block routing, coupling [U]")
for i, cx in enumerate([365.0, 375+344+2.5, 375+344+15+454+2.5]):
    add(f"corr_vert_{i}", "corridor", "P", cx, UY0, 10, UY1-UY0,
        "vertical guard/substrate + crossing corridor [P]")

# --- checker ---
blocks = [r for r in rects if r["kind"] in ("block",)]
overlaps = []
for i, a in enumerate(blocks):
    for b in blocks[i+1:]:
        ox = min(a["x1"], b["x1"]) - max(a["x"], b["x"])
        oy = min(a["y1"], b["y1"]) - max(a["y"], b["y"])
        if ox > 1e-9 and oy > 1e-9:
            overlaps.append([a["id"], b["id"], round(ox*oy, 2)])
oob = [r["id"] for r in blocks
       if r["x"] < 0 or r["y"] < UY0-1e-9 or r["x1"] > W or r["y1"] > UY1+1e-9]

ledger_subtotal_k = 317.509; routing_k = 79.377; pga_k = 16.0
placed_block_k = sum(r["area"] for r in blocks) / 1000
# placed includes pga_decap reserve rect 8.5k (free pool) -> separate it
pga_decap_k = 8.5
ledger_blocks_placed_k = placed_block_k - pga_decap_k
keepout_k = W*H/1000; usable_k = W*(UY1-UY0)/1000
total_k = ledger_subtotal_k + routing_k + pga_k
corr_k = sum(r["area"] for r in rects if r["kind"] == "corridor")/1000
east = [r for r in rects if r["id"] == "east_reserve"][0]
acct = dict(
    strip_um=[W, H], die_rect_um=[[GX, GY], [GX+W, GY+H]],
    baseline_A_die_rect_um=[[380, 380], [2030, 580]],
    north_edge_move_um=H-200,
    keepout_k=keepout_k, usable_k=usable_k, usable_h_um=UY1-UY0,
    reserve90_k=0.9*keepout_k,
    ledger_subtotal_k=ledger_subtotal_k, routing_guard_k=routing_k,
    pga_k=pga_k, total_nominal_pga1_k=total_k,
    margin_keepout_k=keepout_k-total_k, margin_usable_k=usable_k-total_k,
    margin_reserve90_k=0.9*keepout_k-total_k,
    placed_block_rects_k=round(placed_block_k, 3),
    ledger_blocks_placed_k=round(ledger_blocks_placed_k, 3),
    decap_split_check_k=round(1.2+3*7.6, 3),
    free_in_usable_k=round(usable_k-placed_block_k, 3),
    corridor_drawn_k=round(corr_k, 3),
    east_reserve_k=round(east["area"]/1000, 3),
    east_reserve_w_um=round(east["w"], 2),
    channel_module_widths_um=widths,
    overlaps=overlaps, out_of_usable_bounds=oob,
    sensitivities=dict(
        pga_mim27_total_k=total_k-16+27,
        pga_mim27_margin_usable_k=usable_k-(total_k-16+27),
        bandgap140_total_k=total_k+65,
        bandgap140_margin_usable_k=usable_k-(total_k+65),
        high_scenario_pga1_k=485.493+16,
        high_margin_usable_k=usable_k-(485.493+16),
        pga3_total_k=396.886+48, pga3_margin_usable_k=usable_k-(396.886+48),
        no_pga_total_k=396.886, no_pga_margin_usable_k=usable_k-396.886,
        no_pga_margin_reserve90_k=0.9*keepout_k-396.886,
        north_halo15_usable_k=W*250/1000,
        north_halo15_margin_usable_k=W*250/1000-total_k),
    verdict=("GEOMETRY PACKS at nominal+PGA1 in abstract rects; "
             "reserve90 FAILs by 4.51k; NOT closure: bandgap/comp/switches "
             "undrawn [U/E], routing over-block coupling [U], north edge "
             "+75um into logic/SRAM row unrouted, DRT tail geography moves"))
for r in rects:
    r["die_x"] = r["x"]+GX; r["die_y"] = r["y"]+GY
with open(EV/"placement_c_coordinates.csv", "w", newline="") as f:
    wtr = csv.DictWriter(f, fieldnames=list(rects[0])); wtr.writeheader()
    wtr.writerows(rects)
(EV/"placement_c.json").write_text(json.dumps(
    dict(accounting=acct, rects=rects), indent=1))

# SVG
cols = {"block": "#7fb3d5", "overlay": "#d5d8dc", "corridor": "#f9e79f",
        "reserve": "#a9dfbf"}
s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="1650" height="330">',
     '<rect width="1650" height="330" fill="white"/>']
for r in rects:
    y = 300 - r["y1"]
    s.append(f'<rect x="{r["x"]}" y="{y}" width="{r["w"]}" height="{r["h"]}" '
             f'fill="{cols[r["kind"]]}" fill-opacity="0.55" stroke="black" '
             f'stroke-width="0.5"/>')
    if r["w"] > 45 and r["h"] > 14:
        s.append(f'<text x="{r["x"]+3}" y="{y+13}" font-size="11">'
                 f'{r["id"]}</text>')
s.append('<text x="5" y="322" font-size="13">Option C 1650x275 pilot, '
         '1 PGA (I ch), abstract rects [E/U] except Int1 [M]; '
         'not closure</text></svg>')
(EV/"placement_c.svg").write_text("\n".join(s))
print(json.dumps(acct, indent=1))
