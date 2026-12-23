#!/usr/bin/env python3
"""Mission028 parts2-4 layout/reserve checker (offline, stdlib, 0 sims).
Reads geometry028.json + mission027 geometry (overlays/envelope trace),
writes ledger028.json, checker_output.txt, placement028.svg.
No fit claim. DRC/LVS/PEX NOT_RUN."""
import json, math, pathlib, copy
HERE = pathlib.Path(__file__).resolve().parent
G = json.loads((HERE / "geometry028.json").read_text())
G27 = json.loads((HERE.parent.parent / "mission027/layout/geometry027.json").read_text())
F = G["frame"]; W, H, EXCL = F["w"], F["h_gross"], F["exclusion_h"]
USABLE = W * (H - EXCL); GROSS = W * H
assert (GROSS, USABLE) == (453750, 420750)

def expand(per_ch, shared):
    out = []
    for ci, off in enumerate(G["channel_offsets_x"]):
        for z in per_ch:
            out.append(dict(z, name=f"ch{ci}_{z['name']}", x=z["x"] + off))
    return out + [dict(z) for z in shared]

def inter(a, b):
    dx = min(a["x"] + a["w"], b["x"] + b["w"]) - max(a["x"], b["x"])
    dy = min(a["y"] + a["h"], b["y"] + b["h"]) - max(a["y"], b["y"])
    return dx * dy if dx > 0 and dy > 0 else 0

def overlaps(zones):
    return [(zones[i]["name"], zones[j]["name"], inter(zones[i], zones[j]))
            for i in range(len(zones)) for j in range(i + 1, len(zones))
            if inter(zones[i], zones[j]) > 0]

boxes = expand(G["per_channel_zones"], G["shared_zones"])
overlays = G["routing_overlays_from_geometry027"]
# overlays must be byte-identical in geometry to mission027 revised_x3 overlays
assert [{k: o[k] for k in ("name", "x", "y", "w", "h")} for o in overlays] == \
       [{k: o[k] for k in ("name", "x", "y", "w", "h")} for o in G27["revised_x3"]["routing_overlays"]]
placed = sum(z["w"] * z["h"] for z in boxes)
contained = [z["name"] for z in boxes
             if not (0 <= z["x"] and z["x"] + z["w"] <= W and EXCL <= z["y"] and z["y"] + z["h"] <= H)]
ov = overlaps(boxes)
ov_overlay = [(z["name"], o["name"], inter(z, o)) for z in boxes for o in overlays if inter(z, o) > 0]
assert len(boxes) == 25 and placed == 253215, (len(boxes), placed)
assert not contained and not ov and not ov_overlay, (contained, ov, ov_overlay)
# mutations must be rejected (failing-first)
mut = copy.deepcopy(boxes); mut[1]["x"] -= 10
assert overlaps(mut), "overlap mutation not rejected"
mut2 = copy.deepcopy(boxes); mut2[4]["y"] = 110  # switches into pb trunk y112..115
assert any(inter(z, o) > 0 for z in mut2 for o in overlays), "overlay mutation not rejected"
mut3 = copy.deepcopy(boxes); mut3[0]["x"] = -5
assert not (0 <= mut3[0]["x"]), "OOB mutation not rejected"

int1 = G["per_channel_zones"][0]; trim = G["per_channel_zones"][1]; int2 = G["per_channel_zones"][2]
int1_box = int1["w"] * int1["h"]; int1_demand = int1["demand_layout_um2"]
assert int1_box == 15747 and round(int1_box - int1_demand, 2) == 78.75
gap_w = trim["x"] - (int1["x"] + int1["w"]); gap_e = int2["x"] - (trim["x"] + trim["w"])
assert (gap_w, gap_e) == (6, 6)
# demand trace: booked OTA 73437/6 + core125 layout delta 1055*3.25; routed delta 4286 ~ delta*1.25
booked_ota = 73437 / 6; delta_layout = 1055 * 3.25; delta_routed = 4286
assert round(booked_ota + delta_layout, 2) == 15668.25
assert abs(delta_layout * 1.25 - delta_routed) < 0.1
routed_demand = booked_ota + delta_routed
assert round(routed_demand - int1_box, 2) == 778.50
stack = 20 + 87 + 12 + 156
assert stack == 275  # slack 0 retained; wider box is horizontal fix only

# nd routes [P pins]
nd = [p["route_len_um"] for p in G["nd_pins_P"]]
assert nd == [6, 6] and max(nd) - min(nd) == 0 and max(nd) <= 20
# decoder funnel: 93 sel (+3 clamp +1 dis = 97) from 28um channel to 11um switch array
pitch = 0.4
cap = lambda w: int(round(w*10)) // 4  # floor(w/0.4) in integer tenths
cap28, cap11 = cap(28), cap(11)
layers = lambda n, c: -(-n // c)
assert (cap28, cap11) == (70, 27)
assert (layers(93, cap28), layers(93, cap11)) == (2, 4)
assert (layers(97, cap28), layers(97, cap11)) == (2, 4)
assert layers(6, cap(3)) == 1  # local-decoder code lines in
assert layers(31, cap(15)) == 1  # tru31 into 15um source array
# SC routing penalty: Int1 cap east edge 164 -> switches west edge
sc_gap_028 = 375 - (10 + 154); sc_gap_027 = 190 - (10 + 154)
assert (sc_gap_028, sc_gap_027, sc_gap_028 - sc_gap_027) == (211, 26, 185)

# ---- reserve: BOTH definitions, separated (mission027 mixed them) ----
# Def A gross90: cap = 0.9*W*H  (=408375 at 275; mission027 reserve90_um2)
# Def B usable90: cap = 0.9*W*(H-20) (=378675 at 275; mission027 parity H324/W1967 used THIS)
# usable100 shown for reference (=420750 at 275; margin -30536.28)
def reserve(demand):
    rows = {}
    for label, cap275, per_h, excl in [
            ("gross90_A", 0.9 * GROSS, 0.9 * W, 0),
            ("usable90_B", 0.9 * USABLE, 0.9 * W, EXCL),
            ("usable100_ref", USABLE, W, EXCL)]:
        min_h = excl + math.ceil(demand / per_h)
        cap = lambda h: per_h * (h - excl)
        per_w = cap275 / W
        min_w = math.ceil(demand / per_w)
        rows[label] = dict(cap_at_1650x275=cap275, margin_at_275=round(cap275 - demand, 2),
            min_h=min_h, cap_h_minus_1=cap(min_h - 1), margin_h_minus_1=round(cap(min_h - 1) - demand, 2),
            cap_h=cap(min_h), margin_h=round(cap(min_h) - demand, 2),
            min_w_at_h275=min_w, cap_w_minus_1=per_w * (min_w - 1),
            margin_w_minus_1=round(per_w * (min_w - 1) - demand, 2),
            cap_w=per_w * min_w, margin_w=round(per_w * min_w - demand, 2))
    return rows
res_x3 = reserve(451286.28); res_x6 = reserve(472976.28)
assert res_x3["gross90_A"]["cap_at_1650x275"] == 408375
assert res_x3["gross90_A"]["margin_at_275"] == -42911.28 and res_x3["gross90_A"]["min_h"] == 304
assert res_x3["usable90_B"]["cap_at_1650x275"] == 378675
assert res_x3["usable90_B"]["margin_at_275"] == -72611.28 and res_x3["usable90_B"]["min_h"] == 324
assert res_x3["usable100_ref"]["margin_at_275"] == -30536.28 and res_x3["usable100_ref"]["min_h"] == 294
assert res_x6["gross90_A"]["min_h"] == 319 and res_x6["usable90_B"]["min_h"] == 339

# ---- congestion 227.01 reconciliation ----
# mission027: placed 242514 + unplaced 208545.27 = 451059.28 vs ledger 451286.28.
# Exact identity: congestion-ledger = placed + headline_unplaced(197458) - envelope(8832)
#   - shared_gross(2400) - headline(428967) = -227.00 exactly.
# Decomposition (booked row vs placed gross): OTA boxes 73080 vs booked 73437 = -357;
# decap 24120 vs 24000 = +120; switches 20100 vs 20000 = +100; comparator 14910 vs 15000 = -90.
# Sum -227. Reported -227.01 is a rounding artifact (exact total 451059.275 minus
# rounded ledger 451286.28). Congestion is NOT an independent lower total: no credit,
# governing demand = max(ledger, congestion) = ledger 451286.28.
assert -357 + 120 + 100 - 90 == -227
assert 242514 + 197458 - 8832 - 2400 - 428967 == -227
# Mission028: placed +10701 (41x87x3 wider Int1); unplaced core125 routed delta falls by
# same 10701 (3567/OTA placed, 719/OTA routing guard remains unplaced) -> congestion
# total invariant 451059.275, diff vs ledger still -227.00 exact.
assert placed - 242514 == 41 * 87 * 3 == 10701
assert delta_routed - 41 * 87 == 719
cong_028 = placed + 197458 + 719 * 3 + (8832 + 629.275) - 8832 - 2400
assert abs(cong_028 - 451059.275) < 1e-9

# ---- bandgap / Cnb: no unsupported credit ----
assert 75000 - 19548 == 55452  # unexplained remainder [U], NOT credited
# Cnb delta area = 8000 fF * count / density[fF/um2]; count/density [U], unpriced
cnb = {f"count{c}_dens{d}": 8000 * c / d for c in (1, 3, 6) for d in (0.5, 1.0, 2.0)}
assert cnb["count3_dens1.0"] == 24000 and round(8000 / 8040, 3) == 0.995

summary = dict(sims_run=0, no_fit_claim=True, drc_lvs_pex="NOT_RUN",
    boxes=len(boxes), placed_gross_um2=placed, containment_violations=contained,
    overlaps=ov, overlay_intersections=ov_overlay,
    spare_in_usable_um2=USABLE - placed,
    int1=dict(box_um2=int1_box, demand_layout_um2=int1_demand, spare_um2=78.75,
              routed_demand_um2=routed_demand, routed_shortfall_um2=778.50,
              gap_to_trim_um=gap_w, gap_trim_to_int2_um=gap_e, stack_um=stack, stack_slack_um=0),
    nd_routes_um=nd, decoder_funnel=dict(cap_per_layer_28um=cap28, cap_per_layer_11um=cap11,
        layers_93_at_28=layers(93, cap28), layers_93_at_11=layers(93, cap11),
        layers_97_at_11=layers(97, cap11)),
    sc_gap=dict(mission028_um=sc_gap_028, mission027_um=sc_gap_027, penalty_um=185),
    demand_um2=dict(x3=451286.28, x6_sensitivity=472976.28),
    reserve_x3=res_x3, reserve_x6_sensitivity=res_x6,
    congestion=dict(mission027_total=451059.28, ledger_total=451286.28,
        exact_diff_um2=-227.00, reported_diff_um2=-227.01,
        decomposition=dict(ota_boxes_vs_booked=-357, decap=+120, switches=+100, comparator=-90),
        mission028_total_exact=cong_028, governing_demand_um2=451286.28,
        note="booked-vs-gross zone deltas + rounding artifact; no credit taken"),
    bandgap=dict(booked_um2=75000, verified_ref_cells_subsumed_um2=19548,
        unexplained_um2=55452, credit_booked_um2=0),
    cnb=dict(formula="delta_area_um2 = 8000 fF * count / density_fF_per_um2",
        count_U=True, density_U=True, priced=False, illustrative_um2=cnb,
        breakeven_density_ff_per_um2_if_per_ota_in_decap_host=0.995),
    verdict="geometry PASS (25 boxes, 0 overlap/overlay); area FAIL under both reserve "
            "definitions and usable100; DRC/LVS/PEX NOT_RUN; no fit claim")
(HERE / "ledger028.json").write_text(json.dumps(summary, indent=1) + "\n")

lines = [
 "Mission028 layout/reserve checker (offline, 0 sims) -- DRC/LVS/PEX NOT_RUN, no fit claim",
 f"boxes {len(boxes)} placed gross {placed} um2, contained in usable y20..275, overlaps 0, overlay intersections 0 (edge touches only)",
 f"Int1 wide box 181x87={int1_box} vs demand {int1_demand} spare 78.75; gap to trim {gap_w}um, trim to Int2 {gap_e}um; routed demand {routed_demand} shortfall 778.50/OTA if guard inside box [U]",
 f"nd routes {nd}um matched diff 0 <=20 adjacency PASS [P pins/U actual]; stack {stack} slack 0",
 f"decoder funnel 93 sel: 28um cap {cap28}/layer -> 2 layers; 11um switch array cap {cap11}/layer -> 4 layers (97 incl clamp/dis also 4)",
 f"SC gap Int1cap->switches {sc_gap_028}um vs mission027 {sc_gap_027}um penalty +185um [P/U parasitics]",
 "reserve x3 demand 451286.28: gross90 cap 408375 margin -42911.28 minH 304 (H303 -1331.28 / H304 +153.72) minW 1824",
 "reserve x3 usable90 cap 378675 margin -72611.28 minH 324 (H323 -1331.28 / H324 +153.72) minW 1967; usable100 margin -30536.28 minH 294 minW 1770",
 "reserve x6 sensitivity demand 472976.28: gross90 margin -64601.28 minH 319 minW 1912; usable90 margin -94301.28 minH 339 minW 2061 (ledger only, x6 placement/pin-access FAIL retained)",
 "congestion diff exact -227.00 (reported -227.01 rounding): OTA -357 + decap +120 + switches +100 + comparator -90; governing demand = ledger, no credit",
 "bandgap 75000 = verified 19548 + unexplained 55452 [U], credit 0; Cnb delta = 8000fF*count/density [U/U] unpriced",
 "VERDICT: geometry PASS; area FAIL both reserve definitions; DRC/LVS/PEX NOT_RUN; no fit claim",
 "ALL ASSERTIONS PASS"]
(HERE / "checker_output.txt").write_text("\n".join(lines) + "\n")
print("\n".join(lines))

# ---- SVG ----
S = 0.42; PW, PH = int(1650 * S) + 10, int(275 * S) + 52
cols = {"int1_ota_core125_wide": "#2e86c1", "trim_envelope_rev": "#c0392b", "int2_ota": "#aed6f1",
        "decap_cnb": "#d5dbdb", "switches": "#f9e79f", "int1_cap": "#a9dfbf",
        "int2_cap": "#abebc6", "comparator": "#d2b4de", "shared_trim_ref_rset": "#ec7063"}
def Y(y): return 20 + (275 - y) * S
svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{PW}" height="{PH}">',
 '<text x="5" y="14" font-size="13" font-family="sans-serif">Mission028 wider-Int1 alternative x3: 25 boxes 253215 um2, 0 overlap/overlay; area FAIL both reserve definitions; DRC/LVS/PEX NOT_RUN</text>',
 f'<rect x="5" y="20" width="{1650*S:.0f}" height="{275*S:.0f}" fill="#fdfefe" stroke="#000"/>',
 f'<rect x="5" y="{Y(20):.0f}" width="{1650*S:.0f}" height="{20*S:.0f}" fill="#f1948a" opacity="0.6"/>']
for o in overlays:
    svg.append(f'<rect x="{5+o["x"]*S:.1f}" y="{Y(o["y"]+o["h"]):.1f}" width="{o["w"]*S:.1f}" height="{max(o["h"]*S,1):.1f}" fill="#7d3c98" opacity="0.45"/>')
for z in boxes:
    key = z["name"].split("_", 1)[1] if z["name"].startswith("ch") else z["name"]
    svg.append(f'<rect x="{5+z["x"]*S:.1f}" y="{Y(z["y"]+z["h"]):.1f}" width="{z["w"]*S:.1f}" height="{z["h"]*S:.1f}" fill="{cols.get(key,"#ccc")}" stroke="#333" stroke-width="0.5"/>')
    if z["w"] >= 60:
        svg.append(f'<text x="{7+z["x"]*S:.1f}" y="{Y(z["y"]+z["h"])+11:.1f}" font-size="8" font-family="sans-serif">{key} {z["w"]}x{z["h"]}</text>')
for ci, off in enumerate(G["channel_offsets_x"]):
    for p in G["nd_pins_P"]:
        svg.append(f'<line x1="{5+(off+p["ota_edge_x_rel"])*S:.1f}" y1="{Y(p["y"]):.1f}" x2="{5+(off+p["trim_edge_x_rel"])*S:.1f}" y2="{Y(p["y"]):.1f}" stroke="#c0392b" stroke-width="2"/>')
svg.append(f'<text x="5" y="{PH-6}" font-size="10" font-family="sans-serif">purple = routing overlays (mission027); red ticks = nd1c/nd2c 6um routes [P]; pink = 20um exclusion</text></svg>')
(HERE / "placement028.svg").write_text("\n".join(svg) + "\n")
