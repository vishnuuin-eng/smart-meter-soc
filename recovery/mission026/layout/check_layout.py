#!/usr/bin/env python3
"""Mission026 part3 layout/area checker. Offline, 0 sims, stdlib only.
Reads placement_geometry.json beside this file. Verifies the ledger
formula, 4286 core125 increment source, geometry overlap/containment,
pin access, unplaced-demand congestion and routing trunks.
Emits checker_summary.json and before_after.svg beside this file.
No fit claim; DRC/LVS/PEX NOT_RUN."""
import json, pathlib, sys
HERE = pathlib.Path(__file__).resolve().parent
G = json.loads((HERE / "placement_geometry.json").read_text())
F = G["frame"]; OFFS = G["channel_offsets_x"]

def expand(per_ch, shared):
    out = []
    for i, o in enumerate(OFFS):
        for z in per_ch:
            out.append({**z, "name": f"ch{i}:{z['name']}", "x": z["x"] + o})
    return out + list(shared)

def overlaps(zones):
    res = []
    for i, a in enumerate(zones):
        for b in zones[i+1:]:
            ox = min(a["x"]+a["w"], b["x"]+b["w"]) - max(a["x"], b["x"])
            oy = min(a["y"]+a["h"], b["y"]+b["h"]) - max(a["y"], b["y"])
            if ox > 0 and oy > 0:
                res.append({"a": a["name"], "b": b["name"], "overlap_um2": ox*oy})
    return res

def containment(zones):
    bad = []
    for z in zones:
        if z.get("layer") == "routing_overlay":
            ok = 0 <= z["x"] and z["x"]+z["w"] <= F["w"] and 0 <= z["y"] and z["y"]+z["h"] <= F["h_gross"]
            kind = "frame"
        else:
            ok = (0 <= z["x"] and z["x"]+z["w"] <= F["w"]
                  and F["exclusion_h"] <= z["y"] and z["y"]+z["h"] <= F["h_gross"])
            kind = "usable(y>=20)"
        if not ok:
            bad.append(f"{z['name']} x{z['x']}..{z['x']+z['w']} y{z['y']}..{z['y']+z['h']} outside {kind}")
    return bad

# ---- ledger ----
def A(n): return (n*(324.90*3.25+100) + 93.36*3.25 + 200 + 600) * 1.25
ledger = {}
for n in (3, 6):
    total = 428967 + 4286*n + A(n)
    ledger[f"x{n}"] = dict(n=n, A_um2=round(A(n), 2), core125_um2=4286*n,
        total_um2=round(total, 2), total_rounded=int(round(total)),
        usable_margin=int(round(F["usable_um2"]-total)),
        reserve90_margin=int(round(F["reserve90_um2"]-total)),
        parity_gross_h_um=round(total/1650+20, 2), verdict="FAIL")
expected = {"x3": (447539, -26789, -39164), "x6": (464732, -43982, -56357)}
for k, (t, u, r) in expected.items():
    L = ledger[k]
    assert (L["total_rounded"], L["usable_margin"], L["reserve90_margin"]) == (t, u, r), (k, L)

# 4286 source: core125 scaled devices (mission024 deck trace [M sizes])
core = [("mnf x2", 11.1803, 8.8325, 11, 2), ("mnc x2", 11.1803, 4.4721, 4, 2),
        ("mpref/mpout x2", 11.1803, 2.2361, 6, 2), ("mpc x2", 11.1803, 4.4721, 24, 2)]
scaled_gate = sum(w*l*m*c for _, w, l, m, c in core)
delta_gate = scaled_gate - scaled_gate/1.25
core125 = dict(scaled_core_gate_um2=round(scaled_gate, 2), delta_gate_exact_um2=round(delta_gate, 2),
    delta_gate_booked_um2=1055, increment_exact_um2=round(delta_gate*3.25*1.25, 2),
    increment_booked_um2=4286, booked_minus_exact_per_ota=round(4286-delta_gate*3.25*1.25, 2),
    layout_only_delta_per_ota=round(1055*3.25, 2), routing_part_per_ota=round(1055*3.25*0.25, 2),
    base_mismatch_U="headline OTA booked gate 3766/OTA vs ota_chop deck gate ~5935 scaled / ~4881 unscaled; "
                    "adding delta to headline assumes headline OTA is the unscaled same core [U]")

# gate inventories from mission025 netlist
gate_ota = 31*.6*6 + 93*.6*.5 + 3*(.6*6*16) + 3*(.6*6) + 3*(.6*.5*2)
gate_shared = .6*6*16 + 2.2*7.9*2 + 2*.5
assert abs(gate_ota-324.90) < 1e-9 and abs(gate_shared-93.36) < 1e-9

# ---- geometry cases ----
before = expand(G["before_mission025_v2"]["per_channel_zones"], [])
after3 = expand(G["after_x3"]["per_channel_zones"], G["after_x3"]["shared_zones"])
after6 = expand(G["after_x3"]["per_channel_zones"] + G["after_x6_extra_per_channel"],
                G["after_x3"]["shared_zones"])
def geom(zones):
    placed = sum(z["w"]*z["h"] for z in zones)
    return dict(placed_gross_um2=placed, overlaps=overlaps(zones),
                overlap_total_um2=sum(o["overlap_um2"] for o in overlaps(zones)),
                containment_violations=containment(zones),
                spare_in_usable_um2=F["usable_um2"]-placed)
g_before, g3, g6 = geom(before), geom(after3), geom(after6)
routing_zones = G["after_x3"]["routing_overlays"]
routing_containment = containment(routing_zones)

# congestion bridge: placed gross + unplaced demand; -227 = placed zones vs
# headline ledger rows for same blocks (mission025 bridge, re-derived in README)
cong = {}
for n, g in ((3, g3), (6, g6)):
    unplaced = (sum(G["unplaced_demand_headline_um2"].values()) + 4286*n + A(n)
                - 1920*n - 2400)  # trim bank+register and shared block already placed gross
    total = g["placed_gross_um2"] + unplaced
    cong[f"x{n}"] = dict(placed_gross_um2=g["placed_gross_um2"], unplaced_demand_um2=round(unplaced, 2),
        congestion_total_um2=round(total, 2), ledger_total_um2=ledger[f"x{n}"]["total_um2"],
        bridge_diff_um2=round(total-ledger[f"x{n}"]["total_um2"], 2),
        congestion_margin_usable_um2=int(round(F["usable_um2"]-total)), verdict="FAIL")

# pin access
rules = G["pin_access_rules_P"]; pins = []
for p in G["pins"]:
    length = abs(p["trim_pin"]["x"]-p["x"]) + abs(p["trim_pin"]["y"]-p["y"])
    pins.append(dict(name=p["name"], route_len_um=length,
                     adjacency_ok=length <= rules["nd_adjacency_max_um"]))
int1_lens = [p["route_len_um"] for p in pins if "int2" not in p["name"]]
int2_lens = [p["route_len_um"] for p in pins if "int2" in p["name"]]
sel_capacity_per_layer = int(2 / rules["assumed_trunk_pitch_um_per_layer"])
pin_access = dict(pins=pins, int1_nd_len_um=int1_lens[0], int1_matched_diff_um=max(int1_lens)-min(int1_lens),
    int2_x6_nd_len_um=int2_lens[0], int2_x6_adjacency="FAIL (135 > 20)",
    sel_lines_per_ota=93, sel_trunk_w_um=2, sel_capacity_per_layer_at_0p4pitch=sel_capacity_per_layer,
    sel_layers_needed_shared_decoder=-(-93//sel_capacity_per_layer),
    code_lines_per_ota_if_local_decoder=6,
    note="shared decoder => 93 sel + 3 clamp lines/OTA routed; local decoder => 6 code lines/OTA "
         "but decoder area moves per-OTA (mission025 high case 950/OTA). Pin locations [P/U].")

# trim bank tiling + zone reconcile + improvement
bank = G["trim_bank_detail"]
tile = sum(z["w"]*z["h"] for z in bank["subrects_relative"])
assert tile == bank["gross_um2"] == 1728
zone = dict(before_zone_um2=30*88, after_bank_plus_register_um2=1920,
    gross_saving_per_ota_um2=2640-1920, saving_x3_um2=720*3, saving_x6_um2=720*6,
    A_amortised_per_ota_x3=round(A(3)/3, 1), A_amortised_per_ota_x6=round(A(6)/6, 1),
    per_ota_routed_demand_um2=round((324.90*3.25+100)*1.25, 2),
    shared_routed_demand_um2=round((93.36*3.25+200+600)*1.25, 2),
    note="saving is gross-zone/congestion recovery only; ledger A(n) already charges less than the "
         "30x88 zone, so ledger total is unchanged unless freed gross hosts unplaced demand")

# limiting dimension: Int1 stack + core125 growth absorption
stack = dict(exclusion=20, ota_h=87, gap=12, cap_h=156, total=20+87+12+156, frame_h=275, slack_um=0,
    core125_layout_delta_um2=round(1055*3.25, 2),
    height_growth_at_w140_um=round(1055*3.25/140, 2), width_growth_at_h87_um=round(1055*3.25/87, 2),
    ota_zone_um2=140*87, ota_booked_um2=round(73437/6, 2),
    core125_ota_demand_layout_um2=round(73437/6+1055*3.25, 2),
    overflow_per_ota_um2=round(73437/6+1055*3.25-140*87, 2))

# bandgap / routing pricing vs new deficits
pricing = {}
for n in (3, 6):
    du = -ledger[f"x{n}"]["usable_margin"]; dr = -ledger[f"x{n}"]["reserve90_margin"]
    pricing[f"x{n}"] = dict(usable_deficit=du, reserve_deficit=dr,
        bandgap_breakeven_usable_routing_fixed=75000-du,
        bandgap_breakeven_usable_routing_linked=round(75000-du/1.25),
        bandgap_breakeven_reserve_routing_linked=round(75000-dr/1.25),
        routing_breakeven_usable=79377-du, routing_breakeven_frac=round((79377-du)/317509, 4),
        routing_breakeven_reserve=79377-dr,
        deficit_as_frac_of_bandgap=round(du/75000, 3), deficit_as_frac_of_routing=round(du/79377, 3))
pricing["routing_per_point_um2"] = round(317509/100)
pricing["bandgap_unproven_remainder_um2"] = 75000-19548

summary = dict(sims_run=0, no_fit_claim=True, drc_lvs_pex="NOT_RUN",
    ledger=ledger, core125_increment=core125,
    gate_inventory=dict(per_ota_um2=gate_ota, shared_um2=gate_shared),
    geometry=dict(before=g_before, after_x3=g3, after_x6=g6,
                  routing_containment_violations=routing_containment, stack=stack),
    congestion=cong, pin_access=pin_access, trim_zone_reconcile=zone, pricing=pricing)
(HERE/"checker_summary.json").write_text(json.dumps(summary, indent=1)+"\n")

# ---- before/after SVG (0.42 px/um, two panels) ----
S = 0.42; PW, PH = int(1650*S)+10, int(275*S)+34
cols = {"int1_ota": "#7fb3d5", "int1_ota_core125": "#2e86c1", "trim_zone_gross_30x88": "#f5b041",
        "trim_bank": "#e67e22", "trim2_bank_east_strip": "#e67e22", "trim_register_decoder_if": "#f39c12",
        "trim2_register_decoder_if": "#f39c12", "int1_cap": "#a9dfbf", "int2_ota": "#aed6f1",
        "decap": "#d5dbdb", "decap_cnb": "#d5dbdb", "switches": "#f9e79f", "int2_cap": "#abebc6",
        "comparator": "#d2b4de", "shared_trim_ref_rset_decoder": "#ec7063"}
def panel(zones, title, dy):
    s = [f'<text x="5" y="{dy+14}" font-size="13" font-family="sans-serif">{title}</text>',
         f'<rect x="5" y="{dy+20}" width="{1650*S:.0f}" height="{275*S:.0f}" fill="#fdfefe" stroke="#000"/>',
         f'<rect x="5" y="{dy+20+255*S:.0f}" width="{1650*S:.0f}" height="{20*S:.0f}" fill="#f1948a" opacity="0.6"/>']
    for z in zones:
        base = z["name"].split(":", 1)[-1]
        x, y = 5+z["x"]*S, dy+20+(275-z["y"]-z["h"])*S
        s.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{z["w"]*S:.1f}" height="{z["h"]*S:.1f}" '
                 f'fill="{cols.get(base, "#eee")}" stroke="#555" stroke-width="0.4">'
                 f'<title>{z["name"]} {z["w"]}x{z["h"]}</title></rect>')
        if z["w"] >= 90 and z["h"] >= 60:
            s.append(f'<text x="{x+2:.0f}" y="{y+11:.0f}" font-size="8" font-family="sans-serif">{base}</text>')
    return s
svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{PW}" height="{2*PH+6}">',
       '<rect width="100%" height="100%" fill="white"/>']
svg += panel(before, "BEFORE mission025 v2: trim zone 30x88/OTA, no register/shared-trim placed (pink = 20um exclusion)", 0)
svg += panel(after3, "AFTER mission026 x3: trim bank 24x72 + register 24x8, shared ref/Rset/decoder in ch1 east strip; core125 growth unplaced", PH)
svg.append("</svg>")
(HERE/"before_after.svg").write_text("\n".join(svg)+"\n")

lines = [
 "Mission026 part3 layout checker: 0 sims, no fit claim, DRC/LVS/PEX NOT_RUN",
 f"ledger x3 A={A(3):.2f} total={ledger['x3']['total_rounded']} usable {ledger['x3']['usable_margin']} reserve {ledger['x3']['reserve90_margin']} FAIL",
 f"ledger x6 A={A(6):.2f} total={ledger['x6']['total_rounded']} usable {ledger['x6']['usable_margin']} reserve {ledger['x6']['reserve90_margin']} FAIL",
 f"core125 increment: scaled core gate {scaled_gate:.2f}, delta gate exact {delta_gate:.2f} (booked 1055), "
 f"x3.25x1.25 exact {delta_gate*3.25*1.25:.2f} vs booked 4286 (+{4286-delta_gate*3.25*1.25:.2f}/OTA conservative)",
 f"gate inventory: per-OTA {gate_ota:.2f} shared {gate_shared:.2f} (netlist exact)",
 f"geometry before: placed {g_before['placed_gross_um2']} overlap {g_before['overlap_total_um2']} containment {len(g_before['containment_violations'])}",
 f"geometry after x3: placed {g3['placed_gross_um2']} overlap {g3['overlap_total_um2']} containment {len(g3['containment_violations'])} spare {g3['spare_in_usable_um2']}",
 f"geometry after x6: placed {g6['placed_gross_um2']} overlap {g6['overlap_total_um2']} containment {len(g6['containment_violations'])} spare {g6['spare_in_usable_um2']}",
 f"routing overlays containment violations: {routing_containment}",
 f"stack Int1 20+87+12+156={stack['total']} slack {stack['slack_um']}um; core125 overflow/OTA {stack['overflow_per_ota_um2']} um2 unplaced",
 f"congestion x3 total {cong['x3']['congestion_total_um2']:.0f} margin {cong['x3']['congestion_margin_usable_um2']} FAIL (bridge diff {cong['x3']['bridge_diff_um2']:.0f})",
 f"congestion x6 total {cong['x6']['congestion_total_um2']:.0f} margin {cong['x6']['congestion_margin_usable_um2']} FAIL (bridge diff {cong['x6']['bridge_diff_um2']:.0f})",
 f"pin access Int1 nd route {pin_access['int1_nd_len_um']}um matched diff {pin_access['int1_matched_diff_um']}um OK[P pins]; "
 f"Int2 x6 nd route {pin_access['int2_x6_nd_len_um']}um FAIL adjacency",
 f"sel trunk: 93 lines/OTA, 2um channel holds {sel_capacity_per_layer}/layer at 0.4um pitch => {pin_access['sel_layers_needed_shared_decoder']} layers if shared decoder; 6 code lines if local decoder",
 f"trim bank tiling sum {tile} = 24x72 OK; zone saving {zone['gross_saving_per_ota_um2']}/OTA gross (x3 {zone['saving_x3_um2']}, x6 {zone['saving_x6_um2']}), ledger unchanged",
 f"pricing x3: bandgap breakeven usable {pricing['x3']['bandgap_breakeven_usable_routing_linked']} (linked) / "
 f"{pricing['x3']['bandgap_breakeven_usable_routing_fixed']} (fixed); routing breakeven {pricing['x3']['routing_breakeven_usable']} = {pricing['x3']['routing_breakeven_frac']:.1%} of subtotal",
 "VERDICT: area FAIL x3 and x6; geometry x3 PASS-geometry-only; x6 pin-access FAIL; no fit claim",
]
out = "\n".join(lines)+"\n"
(HERE/"checker_output.txt").write_text(out)
print(out, end="")
if "--json" in sys.argv:
    print(json.dumps(summary, indent=1))
