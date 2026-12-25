"""Mission068 shelf redesign geometry packer (GEOMETRY ONLY for non-drawn blocks).

Partition: tall-west zone x0-575 (drawn mux switches + CGA caps + OTA 139.2um
tall, north/south M5 track channels) + east two-shelf zone x575-1650
(E_N y104-198, 8um channel, E_S y2-96; shelf h94). West voids north of caps /
switches are single-row bins. Non-drawn block areas = Mission066 ledger
(272,926um2 total) with drawn switch block 17,303 replacing mux+CMS+integrator
switch allowances 13,433 (+3,870). Flexible rectangles: height = bin height
(CAP_extra h64 = 2 cap rows), width = area/height, 4um gaps. Aux split across
W_N_cap + E_N (aggregate of chop/trim cells; split labelled). No other splits.
Scenarios vary OTA upsize allowance and extra-cap density. Overlap/OOB checked
for every placed rectangle incl. drawn blocks and reserved channels.
Outputs: pack068_results.json, floorplan068.csv, layout068_floorplan.svg
(no fills), floorplan068.gds (marker layers 201/202/203, NOT for DRC/LVS)."""
import json, pathlib, csv
M = pathlib.Path(__file__).parent.parent
GAP = 4.0
DRAWN = [  # name, x0,y0,x1,y1, note
 ("SW_drawn", 8, 26, 158.2, 141.2, "150.2x115.2 drawn 067/068"),
 ("CAP18_drawn", 167, 35, 432, 112, "265x77 conservative bbox, 18pF drawn"),
 ("OTA_drawn", 440, 31.4, 568.7, 170.6, "128.7x139.2 drawn ota055"),
 ("N_track_channel", 8, 176, 568.7, 198.6, "M5 cinL/out/vcm/vdd + nd straps"),
 ("S_track_channel", 8, 2, 568.7, 24, "M5 vss/inn/cinBr"),
 ("E_channel", 575, 96, 1648, 104, "east shelf routing channel"),
]
BINS = {  # name: x,y,w,h
 "W_N_cap": (166, 116, 264, 58),
 "W_N_sw": (8, 145, 150, 29),
 "E_N": (575, 104, 1073, 94),
 "E_S": (575, 2, 1073, 94),
}
def scenario(upsize, capex):
    # (bin, [(name, area, height_or_None), ...]) signal-flow order west->east
    return [
     ("W_N_cap", [("Aux_chop_trim#0", 14500, None)]),
     ("W_N_sw", [("Bias", 4039, None)]),
     ("E_N", [("PQ_buffer", 15000, None), ("Comparator", 10329, None),
              ("StateCaps_x2", 16928, None), ("CAP_extra_21p5", capex, 64),
              ("Aux_chop_trim#1", 10500, None), ("OTA_upsize_allow", upsize, None),
              ("SharedResistors", 22000, None)]),
     ("E_S", [("Ref_hybrid", 21835, None), ("Bandgap", 22398, None),
              ("BG_notch", 5000, None), ("LDO", 48654, None)]),
    ]
SCEN = {
 "S1_066_areas_upsize20k": dict(upsize=20000, capex=10336,
   note="066 ledger + drawn switch excess; OTA +20k 3x-clock upsize allowance retained"),
 "S2_ks110_upsize2k": dict(upsize=2000, capex=10336,
   note="OTA ks1.10 (066) instead of 3x upsize: 2k allowance for bias-device growth"),
 "S4_ks110_upsize5k": dict(upsize=5000, capex=10336,
   note="ks1.10 + extra reserve (e.g. differential Gm2) 5k"),
 "S3_drawn_cap_density": dict(upsize=2000, capex=23957,
   note="extra 21.5pF at drawn cap density 1114um2/pF (20059/18) not 066 compact 481"),
 "S5_compact_cap_pitch": dict(upsize=2000, capex=13932,
   note="HYPOTHETICAL extra caps at 648um2/pF (27x24 pitch/unit), not drawn/DRC-checked"),
}
def pack(upsize, capex):
    placed, bins = [], {}
    for bname, items in scenario(upsize, capex):
        bx, by, bw, bh = BINS[bname]
        x = bx; rows = []
        for name, area, h in items:
            hh = h or bh; w = area / hh
            rows.append(dict(name=name, bin=bname, x=round(x, 1), y=by,
                             w=round(w, 1), h=hh, area=area,
                             x1=round(x + w, 1), y1=by + hh))
            x += w + GAP
        used = x - GAP - bx
        bins[bname] = dict(x=bx, y=by, w=bw, h=bh, used_w=round(used, 1),
                           spare_w=round(bw - used, 1),
                           occupancy_pct=round(100 * used / bw, 1),
                           overflow_w=round(max(0.0, used - bw), 1))
        placed += rows
    return placed, bins
def check(placed):
    rects = [(n, x0, y0, x1, y1) for n, x0, y0, x1, y1, _ in DRAWN]
    rects += [(p['name'], p['x'], p['y'], p['x1'], p['y1']) for p in placed]
    ov = []
    for i in range(len(rects)):
        for j in range(i + 1, len(rects)):
            a, b = rects[i], rects[j]
            if a[1] < b[3] and b[1] < a[3] and a[2] < b[4] and b[2] < a[4]:
                ov.append([a[0], b[0]])
    oob = [r[0] for r in rects if r[1] < 0 or r[2] < 0 or r[3] > 1650 or r[4] > 200]
    return ov, oob
out = dict(frame=[1650, 200], keepout_um2=330000, gap_um=GAP,
           drawn=[dict(name=n, x0=x0, y0=y0, x1=x1, y1=y1, w=round(x1-x0,1),
                       h=round(y1-y0,1), area_bbox=round((x1-x0)*(y1-y0)), note=nt)
                  for n, x0, y0, x1, y1, nt in DRAWN],
           bins={k: dict(x=v[0], y=v[1], w=v[2], h=v[3], area=v[2]*v[3])
                 for k, v in BINS.items()},
           bin_area_total=sum(v[2]*v[3] for v in BINS.values()),
           ledger=dict(total_066=272926, switch_drawn=17303,
                       switch_allowance_066=13433, switch_excess=3870,
                       total_S1=276796, drawn_blocks_area=17303+20059+17915),
           alternatives=dict(
             two_shelf_92="OTA h139.2 > 92 FAIL; SW h115.2 > 92 FAIL (066 shelf)",
             rotate_OTA="139.2w x 128.7h still > 92 shelf, +10.5um width: no shelf gain",
             unequal_shelves="148 tall + 8 channel + 40 low: low shelf 1650x40=66,000um2 << shared 138,926 FAIL",
             tall_west="ADOPTED: west full-height signal zone + east two shelves h94 + west void bins"),
           scenarios={})
for sname, cfg in SCEN.items():
    placed, bins = pack(cfg['upsize'], cfg['capex'])
    ov, oob = check(placed)
    need = sum(p['area'] for p in placed)
    fits = all(b['overflow_w'] == 0 for b in bins.values()) and not ov and not oob
    out['scenarios'][sname] = dict(note=cfg['note'], upsize=cfg['upsize'],
        capex=cfg['capex'], geometry_need_um2=need,
        total_with_drawn_um2=need + 17303 + 20059 + 17915,
        bins=bins, placed=placed, overlaps=ov, out_of_bounds=oob,
        verdict="GEOMETRY_PACK_PASS" if fits else "GEOMETRY_PACK_FAIL")
    print(sname, out['scenarios'][sname]['verdict'], "need", need,
          {k: (v['used_w'], v['spare_w']) for k, v in bins.items()},
          "ov", len(ov), "oob", oob)
# S2 sensitivity: spare E_N width in area terms vs compact-estimate blocks
s2 = out['scenarios']['S2_ks110_upsize2k']
spare_area = s2['bins']['E_N']['spare_w'] * 94 + s2['bins']['E_S']['spare_w'] * 94
compact = 25000 + 16928 + 10329  # aux + state + comparator compact estimates
out['sensitivity_S2'] = dict(
    spare_bin_area_um2=round(spare_area),
    compact_estimate_blocks_um2=compact,
    uniform_growth_breakeven_x=round(1 + spare_area / compact, 3),
    note="geometry only; aspect/gap/density/differential-CGA growth not included")
print("sensitivity", out['sensitivity_S2'])
(M / 'pack068_results.json').write_text(json.dumps(out, indent=1))
with open(M / 'floorplan068.csv', 'w', newline='') as f:
    wr = csv.writer(f); wr.writerow(['scenario','name','bin','x','y','w','h','area_um2','kind'])
    for d in out['drawn']:
        wr.writerow(['drawn/reserved', d['name'], '-', d['x0'], d['y0'], d['w'], d['h'], d['area_bbox'], 'drawn_or_channel'])
    for sname, s in out['scenarios'].items():
        for p in s['placed']:
            wr.writerow([sname, p['name'], p['bin'], p['x'], p['y'], p['w'], p['h'], p['area'], 'geometry_estimate'])

# ---- SVG no-fill, S2 placement ----
s2p = s2['placed']; W, H, SC = 1650, 200, 0.62
def Y(y): return (H - y) * SC
svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W*SC:.0f}" height="{H*SC+46:.0f}" '
       f'viewBox="0 0 {W*SC:.0f} {H*SC+46:.0f}" font-family="monospace" font-size="9">',
       '<rect x="0" y="0" width="100%" height="100%" fill="white"/>',
       f'<text x="4" y="13" font-size="12">Mission068 shelf redesign 1650x200um NO FILL - '
       f'solid=drawn mux/CGA/OTA, outline=geometry-estimate blocks (S2 ks1.10), dashed=bins/channels</text>']
for n, x0, y0, x1, y1, _ in DRAWN:
    ch = 'channel' in n
    svg.append(f'<rect x="{x0*SC:.1f}" y="{Y(y1)+18:.1f}" width="{(x1-x0)*SC:.1f}" '
               f'height="{(y1-y0)*SC:.1f}" fill="{"none" if ch else "#cfe3ff"}" '
               f'stroke="{"#888" if ch else "#1450a0"}" stroke-dasharray="{"4 3" if ch else "none"}"/>')
    svg.append(f'<text x="{x0*SC+3:.1f}" y="{Y(y1)+30:.1f}">{n} {x1-x0:.0f}x{y1-y0:.0f}</text>')
for bn, (bx, by, bw, bh) in BINS.items():
    svg.append(f'<rect x="{bx*SC:.1f}" y="{Y(by+bh)+18:.1f}" width="{bw*SC:.1f}" height="{bh*SC:.1f}" '
               f'fill="none" stroke="#c06000" stroke-dasharray="6 3"/>')
for p in s2p:
    svg.append(f'<rect x="{p["x"]*SC:.1f}" y="{Y(p["y1"])+18:.1f}" width="{p["w"]*SC:.1f}" '
               f'height="{p["h"]*SC:.1f}" fill="none" stroke="#a03030"/>')
    svg.append(f'<text x="{p["x"]*SC+3:.1f}" y="{Y(p["y1"])+30:.1f}">{p["name"]}</text>')
    svg.append(f'<text x="{p["x"]*SC+3:.1f}" y="{Y(p["y1"])+41:.1f}">{p["w"]:.0f}x{p["h"]:.0f} {p["area"]//1000}k</text>')
svg.append(f'<text x="4" y="{H*SC+38:.0f}">signal flow W-&gt;E: mux SW -&gt; CGA caps -&gt; OTA (tall-west) -&gt; PQ/comp/state (E_N); '
           f'Ref/BG/LDO E_S. Geometry pass != drawn/DRC/LVS fit. S1/S3 overflow, see pack068_results.json</text></svg>')
(M / 'layout068_floorplan.svg').write_text("\n".join(svg))

# ---- floorplan GDS marker layers ----
import klayout.db as db
ly = db.Layout(); ly.dbu = 0.001; top = ly.create_cell('FLOORPLAN068')
for lay, rects in [(201, [(d['name'], d['x0'], d['y0'], d['x1'], d['y1']) for d in out['drawn']]),
                   (202, [(p['name'], p['x'], p['y'], p['x1'], p['y1']) for p in s2p]),
                   (203, [(k, v[0], v[1], v[0]+v[2], v[1]+v[3]) for k, v in BINS.items()])]:
    li = ly.layer(lay, 0); lt = ly.layer(lay, 10)
    for n, x0, y0, x1, y1 in rects:
        top.shapes(li).insert(db.Box(round(x0*1000), round(y0*1000), round(x1*1000), round(y1*1000)))
        top.shapes(lt).insert(db.Text(n, db.Trans(db.Vector(round((x0+2)*1000), round((y0+2)*1000)))))
ly.write(str(M / 'floorplan068.gds'))
print('PACK068_DONE')
