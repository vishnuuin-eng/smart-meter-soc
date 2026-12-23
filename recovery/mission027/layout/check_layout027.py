#!/usr/bin/env python3
"""Mission027 part1+2 layout checker. Offline, 0 sims, stdlib only.
Reads geometry027.json beside this file; writes ledger027.json,
checker_output.txt, before_after.svg beside this file.
Failing-first: mutation cases must be REJECTED by validate_envelope();
the original mission026 24x72 tiling (tile-sum 1728 false-pass, diode
rect 18x8=144 < gate 172.8) must be REJECTED. No fit claim if FAIL.
DRC/LVS/PEX NOT_RUN."""
import copy, json, math, pathlib, sys
HERE = pathlib.Path(__file__).resolve().parent
G = json.loads((HERE / "geometry027.json").read_text())
F = G["frame"]; OFFS = G["channel_offsets_x"]
ENV = G["envelope"]; CELL = ENV["cell_model_P"]
LONG = CELL["long_unit_0p6x6"]["cell_um2"]; SW = CELL["switch_unit_0p6x0p5"]["cell_um2"]
PITCH = 0.4; MAX_LAYERS = 4  # [P] routing-access rule

# ---------- generic geometry ----------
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

def containment(zones, frame_w=None, frame_h=None, y_min=None):
    fw = frame_w or F["w"]; fh = frame_h or F["h_gross"]
    ym = F["exclusion_h"] if y_min is None else y_min
    bad = []
    for z in zones:
        ok = 0 <= z["x"] and z["x"]+z["w"] <= fw and ym <= z["y"] and z["y"]+z["h"] <= fh
        if not ok:
            bad.append(f"{z['name']} x{z['x']}..{z['x']+z['w']} y{z['y']}..{z['y']+z['h']} OOB")
    return bad

# ---------- envelope validation (the failing-first core) ----------
REQ = {  # group -> (active, min_dummy, cell_um2, gate_um2_each)
 "pfet_sources":     (31, 5, LONG, 3.6),
 "mirror_inputs_L":  (16, 2, LONG, 3.6),
 "mirror_inputs_R":  (16, 2, LONG, 3.6),
 "mirror_inputs_D":  (16, 2, LONG, 3.6),
 "steering_switches":(93, 0, SW,   0.3),
 "mirror_outputs":   (3,  2, LONG, 3.6),
 "clamps":           (6,  0, SW,   0.3),
}
def group_demand(assign, name):
    a = assign[name]; n = len(a["active"]) + len(a["dummy"])
    return n * (LONG if a["cell"] == "long" else SW)

def validate_envelope(env):
    """Return list of errors; [] = pass. Checks assignment completeness/
    uniqueness/dummies, subrect demand>=gate and >=cell-pitch demand,
    exact partition (overlap+coverage, not tile-sum alone), containment,
    contact-row pitch, channel routing capacity."""
    errs = []
    W, H = env["w"], env["h"]; subs = env["subrects_relative"]; assign = env["assignments"]
    # contact access: pitch must include 0.6um S/D contact row each end [P]
    cm = env["cell_model_P"]
    if cm["long_unit_0p6x6"]["pitch_h_um"] < 6 + 1.2 - 1e-9:
        errs.append("contact: long cell pitch_h < L6+2x0.6 contact rows")
    if cm["switch_unit_0p6x0p5"]["pitch_h_um"] < 0.5 + 1.2 - 1e-9:
        errs.append("contact: switch cell pitch_h < L0.5+2x0.6 contact rows")
    if cm["long_unit_0p6x6"]["pitch_w_um"] < 1.2 - 1e-9:
        errs.append("contact: cell pitch_w < W0.6+0.6 spacing/tap share")
    # assignments
    seen = {}
    for name, (nact, ndum, cell, gate) in REQ.items():
        if name not in assign:
            errs.append(f"assignment: group {name} missing"); continue
        a = assign[name]
        if len(a["active"]) != nact:
            errs.append(f"assignment: {name} active {len(a['active'])} != {nact}")
        if len(a["dummy"]) < ndum:
            errs.append(f"dummy: {name} dummy {len(a['dummy'])} < required {ndum} (missing dummy)")
        for uid in a["active"] + a["dummy"]:
            if uid in seen:
                errs.append(f"duplicate assignment: {uid} in {seen[uid]} and {name}")
            seen[uid] = name
    # subrects: partition, containment, demand, channels
    for s in subs:
        if s["x"] < 0 or s["y"] < 0 or s["x"]+s["w"] > W or s["y"]+s["h"] > H:
            errs.append(f"OOB: subrect {s['name']} outside envelope {W}x{H}")
    for o in overlaps(subs):
        errs.append(f"overlap: {o['a']} x {o['b']} = {o['overlap_um2']} um2")
    tile = sum(s["w"]*s["h"] for s in subs)
    if tile != W*H:
        errs.append(f"coverage: tile sum {tile} != envelope {W*H}")
    placed_groups = set()
    for s in subs:
        area = s["w"]*s["h"]
        if s.get("kind") == "cells":
            dem = sum(group_demand(assign, g) for g in s["groups"])
            gate = sum(len(assign[g]["active"])*REQ[g][3]  # netlist gate, dummies in cell demand
                       for g in s["groups"])
            placed_groups.update(s["groups"])
            if area < gate - 1e-9:
                errs.append(f"demand<gate: {s['name']} rect {area} < gate {gate:.1f} "
                            f"shortfall {gate-area:.1f}")
            if area < dem - 1e-9:
                errs.append(f"demand<cellpitch: {s['name']} rect {area} < cell demand {dem:.2f}")
        elif s.get("kind") == "decoder":
            if area < s["demand_um2"]:
                errs.append(f"demand<decoder: {s['name']} rect {area} < {s['demand_um2']}")
        elif s.get("kind") == "channel":
            span = s["w"] if s["orientation"] == "vertical" else s["h"]
            run = s["h"] if s["orientation"] == "vertical" else s["w"]
            if span < 2 - 1e-9:
                errs.append(f"routing access: channel {s['name']} span {span} < 2um min")
            cap = int(span / PITCH)
            layers = math.ceil(s["wires"] / cap) if cap else 999
            if layers > MAX_LAYERS:
                errs.append(f"routing access: channel {s['name']} {s['wires']} wires in "
                            f"{span}um at {PITCH} pitch = {cap}/layer -> {layers} layers > {MAX_LAYERS}")
            if run < 2:
                errs.append(f"routing access: channel {s['name']} run {run} < 2um")
    for name in REQ:
        if name not in placed_groups:
            errs.append(f"assignment: group {name} not placed in any subrect")
    return errs

rev_errs = validate_envelope(ENV)
assert rev_errs == [], rev_errs

# ---------- original 026 bank: tile-sum false-pass, must REJECT ----------
orig = G["original026_bank"]
orig_tile = sum(s["w"]*s["h"] for s in orig["subrects_relative"])
diode = [s for s in orig["subrects_relative"] if s["name"].startswith("diode")][0]
diode_area = diode["w"]*diode["h"]; diode_gate = 48*0.6*6
assert orig_tile == 1728 and diode_area == 144 and abs(diode_gate-172.8) < 1e-9
assert abs((diode_gate-diode_area)-28.8) < 1e-9
# express original as an envelope for the same validator
orig_env = {"w": 24, "h": 72, "cell_model_P": CELL, "assignments": ENV["assignments"],
  "subrects_relative": [
    {"name": "tap_guard_west", "x": 0, "y": 0, "w": 2, "h": 72, "kind": "guard"},
    {"name": "unit_array", "x": 2, "y": 8, "w": 12, "h": 56, "kind": "cells", "groups": ["pfet_sources"]},
    {"name": "steering_switches_93", "x": 14, "y": 8, "w": 6, "h": 56, "kind": "cells", "groups": ["steering_switches"]},
    {"name": "sel_trunk_channel", "x": 20, "y": 0, "w": 2, "h": 72, "kind": "channel", "wires": 93, "orientation": "vertical"},
    {"name": "tap_guard_east", "x": 22, "y": 0, "w": 2, "h": 72, "kind": "guard"},
    {"name": "diode_buses_L_R_D", "x": 2, "y": 64, "w": 18, "h": 8, "kind": "cells",
     "groups": ["mirror_inputs_L", "mirror_inputs_R", "mirror_inputs_D"]},
    {"name": "mirror_outputs_clamps", "x": 2, "y": 0, "w": 18, "h": 8, "kind": "cells",
     "groups": ["mirror_outputs", "clamps"]}]}
orig_errs = validate_envelope(orig_env)
assert any("demand<gate" in e and "28.8" in e for e in orig_errs), orig_errs
assert any("19 layers" in e for e in orig_errs), orig_errs

# ---------- failing-first mutations on revised envelope ----------
def mut(fn):
    e = copy.deepcopy(ENV); fn(e); return validate_envelope(e)
mutations = {}
mutations["M1_missing_dummy"] = mut(lambda e: e["assignments"]["mirror_inputs_L"].update(dummy=[]))
mutations["M2_duplicate_assignment"] = mut(
    lambda e: e["assignments"]["pfet_sources"]["active"].__setitem__(1, "Xtr_u0"))
def _overlap_same_total(e):  # shift decoder down 2: overlaps channel, tile sum unchanged
    for s in e["subrects_relative"]:
        if s["name"] == "local_decoder_register": s["y"] -= 2
mutations["M3_overlap_same_tile_total"] = mut(_overlap_same_total)
def _oob(e):
    for s in e["subrects_relative"]:
        if s["name"] == "tap_guard_east": s["x"] += 1
mutations["M4_out_of_bounds"] = mut(_oob)
def _contact(e):
    e["cell_model_P"]["long_unit_0p6x6"]["pitch_h_um"] = 6.0  # no contact rows
mutations["M5a_inadequate_contact_access"] = mut(_contact)
def _routing(e):
    for s in e["subrects_relative"]:
        if s["name"] == "code_channel_6wire": s["w"] = 1; s["wires"] = 93  # shared-decoder in narrow channel
mutations["M5b_inadequate_routing_access"] = mut(_routing)
for k, v in mutations.items():
    assert v, f"mutation {k} NOT rejected (checker false-pass)"

# ---------- 24x72 reallocation attempts ----------
cell_demand = sum(group_demand(ENV["assignments"], g) for g in REQ)
local_demand = cell_demand + ENV["decoder_register_demand_um2"]
assert local_demand > 1728  # before any guard/tap/channel
shared_cap = int(2/PITCH); shared_layers = math.ceil(93/shared_cap)
assert (shared_cap, shared_layers) == (5, 19)
code_cap = int(3/PITCH); code_layers = math.ceil(6/code_cap)
assert (code_cap, code_layers) == (7, 1)
attempts = {
 "24x72_local_decoder": {"demand_cells_um2": round(cell_demand,2),
   "decoder_register_um2": 950, "demand_total_um2": round(local_demand,2),
   "gross_um2": 1728, "shortfall_before_guard_channels_um2": round(local_demand-1728,2),
   "verdict": "FAIL area before guard/tap/routing channels"},
 "24x72_shared_decoder": {"sel_wires": 93, "channel_um": 2, "pitch_um": PITCH,
   "capacity_per_layer": shared_cap, "layers": shared_layers, "max_layers_P": MAX_LAYERS,
   "verdict": "FAIL routing access (19 layers); widening channel to 9.6um for 4 layers "
              "steals array width and still leaves diode rect to fix"},
 "revised_32x92_local": {"gross_um2": 2944, "code_wires": 6, "code_channel_um": 3,
   "capacity_per_layer": code_cap, "layers": code_layers, "verdict": "PASS envelope rules [P cell pitch, E decoder]"},
}

# ---------- ledger: reproduce 026, then bridge (no double-count 28.8) ----------
def A026(n): return (n*(324.90*3.25+100) + 93.36*3.25 + 200 + 600) * 1.25
shared_ref_routed = (93.36*3.25 + 200) * 1.25   # decoder removed, Rset retained [U]
def A_rev(n): return n*2944 + shared_ref_routed
ledger = {}
for n in (3, 6):
    t26 = 428967 + 4286*n + A026(n); tr = 428967 + 4286*n + A_rev(n)
    ledger[f"x{n}"] = dict(
      n=n, A026_um2=round(A026(n),2), total026_um2=round(t26,2),
      usable_margin026=int(round(F["usable_um2"]-t26)),
      reserve_margin026=int(round(F["reserve90_um2"]-t26)),
      bridge_lines=[
        {"line": "mission026 total", "um2": round(t26,2)},
        {"line": f"remove booked per-OTA routed trim+register {n}x1444.91", "um2": round(-n*(324.90*3.25+100)*1.25,2)},
        {"line": f"add revised envelope gross {n}x2944 (32x92, incl local decoder/register, dummies, guard, channels)", "um2": n*2944},
        {"line": "remove shared decoder routed 600x1.25 (local decoder now in envelope)", "um2": -750},
        {"line": "diode shortfall 28.8/bank NOT added: gate 172.8 already inside booked 324.90x3.25; envelope diode rect 484 covers it - adding would double-count", "um2": 0},
        {"line": "shared ref+Rset routed retained unchanged", "um2": 0}],
      A_rev_um2=round(A_rev(n),2), delta_A_um2=round(A_rev(n)-A026(n),2),
      total_rev_um2=round(tr,2),
      usable_margin_rev=int(round(F["usable_um2"]-tr)),
      reserve_margin_rev=int(round(F["reserve90_um2"]-tr)),
      parity_gross_h_usable_um=round(tr/1650+20,2),
      parity_gross_h_reserve_um=round(tr/(0.9*1650)+20,2),
      verdict="FAIL" if tr > F["usable_um2"] else "PASS")
assert (ledger["x3"]["usable_margin026"], ledger["x3"]["reserve_margin026"]) == (-26789, -39164)
assert (ledger["x6"]["usable_margin026"], ledger["x6"]["reserve_margin026"]) == (-43982, -56357)
for k in ("x3","x6"):
    L = ledger[k]
    assert abs(sum(b["um2"] for b in L["bridge_lines"]) - L["total_rev_um2"]) < 0.05, k

# ---------- placement geometry ----------
before = expand(G["before_mission026_x3"]["per_channel_zones"], G["before_mission026_x3"]["shared_zones"])
after3 = expand(G["revised_x3"]["per_channel_zones"], G["revised_x3"]["shared_zones"])
after6 = expand(G["revised_x3"]["per_channel_zones"] + G["revised_x6_extra_per_channel"],
                G["revised_x3"]["shared_zones"])
def geom(zones):
    placed = sum(z["w"]*z["h"] for z in zones)
    return dict(placed_gross_um2=placed, overlaps=overlaps(zones),
                overlap_total_um2=sum(o["overlap_um2"] for o in overlaps(zones)),
                containment_violations=containment(zones),
                spare_in_usable_um2=F["usable_um2"]-placed)
g_before, g3, g6 = geom(before), geom(after3), geom(after6)
assert g3["overlap_total_um2"] == 0 and not g3["containment_violations"], g3
assert g6["overlap_total_um2"] == 0 and not g6["containment_violations"], g6
cong = {}
for n, g in ((3, g3), (6, g6)):
    unplaced = (sum(G["unplaced_demand_headline_um2"].values()) + 4286*n + A_rev(n)
                - 2944*n - 2400)
    total = g["placed_gross_um2"] + unplaced
    cong[f"x{n}"] = dict(placed_gross_um2=g["placed_gross_um2"],
        unplaced_demand_um2=round(unplaced,2), congestion_total_um2=round(total,2),
        ledger_total_um2=ledger[f"x{n}"]["total_rev_um2"],
        bridge_diff_um2=round(total-ledger[f"x{n}"]["total_rev_um2"],2),
        congestion_margin_usable_um2=int(round(F["usable_um2"]-total)), verdict="FAIL")

# pins
rules = G["pin_access_rules_P"]; pins = []
for p in G["pins"]:
    ln = abs(p["trim_pin"]["x"]-p["x"]) + abs(p["trim_pin"]["y"]-p["y"])
    pins.append(dict(name=p["name"], route_len_um=ln, adjacency_ok=ln <= rules["nd_adjacency_max_um"]))
int1 = [p["route_len_um"] for p in pins if "int2" not in p["name"]]
int2 = [p["route_len_um"] for p in pins if "int2" in p["name"]]

# OTA box / stack (retained from 026, re-derived)
ota = dict(box_um2=140*87, booked_um2=round(73437/6,2),
           demand_layout_um2=round(73437/6+1055*3.25,2))
ota["overflow_per_ota_um2"] = round(ota["demand_layout_um2"]-ota["box_um2"],2)
assert ota["box_um2"] == 12180 and ota["overflow_per_ota_um2"] == 3488.25
stack = dict(exclusion=20, ota_h=87, gap=12, cap_h=156, total=275, frame_h=275, slack_um=0,
             height_growth_needed_um=round(ota["overflow_per_ota_um2"]/140,2))

# bandgap / routing pricing on revised deficits
pricing = {}
for n in (3, 6):
    du = -ledger[f"x{n}"]["usable_margin_rev"]; dr = -ledger[f"x{n}"]["reserve_margin_rev"]
    pricing[f"x{n}"] = dict(usable_deficit=du, reserve_deficit=dr,
        bandgap_breakeven_usable_routing_fixed=75000-du,
        bandgap_breakeven_usable_routing_linked=round(75000-du/1.25),
        bandgap_breakeven_reserve_routing_linked=round(75000-dr/1.25),
        routing_breakeven_usable=79377-du,
        routing_breakeven_frac=round((79377-du)/317509,4),
        routing_breakeven_reserve=79377-dr)
pricing["trace"] = ("bandgap 75000 [U] (verified ref cells subsumed 19548, unproven remainder 55452); "
                    "routing 79377 = 25% of subtotal 317509 [E]; 1 routing point = 3175 um2")

# smallest single-dimension frame change (x3 primary, x6 sensitivity)
def frame_change(n):
    tr = ledger[f"x{n}"]["total_rev_um2"]
    h_use = math.ceil(tr/1650+20); h_res = math.ceil(tr/(0.9*1650)+20)
    h_stack = 275 + math.ceil(stack["height_growth_needed_um"])
    return dict(parity_h_usable_um=h_use, parity_h_reserve_um=h_res,
                h_for_ota_stack_um=h_stack,
                smallest_h_usable_and_stack_um=max(h_use, h_stack),
                smallest_h_reserve_and_stack_um=max(h_res, h_stack),
                delta_h_usable_stack_um=max(h_use, h_stack)-275,
                delta_h_reserve_stack_um=max(h_res, h_stack)-275,
                parity_w_usable_um=math.ceil(tr/255), parity_w_reserve_um=math.ceil(tr/(0.9*255)),
                note="height is the smaller change; owner-gated keepout renegotiation, not booked")
fc = {f"x{n}": frame_change(n) for n in (3, 6)}

cnb = dict(deck_pf=10, ledger_pf=2, delta_pf=8,
  note="Cnb nb_cascn 10pF in mission026 decks (single-OTA fixture) vs 2pF ledger [U]; "
       "count sharing nb trunk [U], cap density [U] - unpriced, NOT in bridge",
  formula="delta_area = 8pF x (OTAs sharing Cnb) x cap_density[U]",
  decap_host_um2_per_ch=120*67,
  breakeven_density_ff_per_um2_if_per_ota=round(8000/(120*67),3))

summary = dict(sims_run=0, no_fit_claim=True, drc_lvs_pex="NOT_RUN",
  frame=dict(w=1650, h_gross=275, usable_um2=F["usable_um2"], reserve90_um2=F["reserve90_um2"]),
  original026_rejected=dict(tile_sum_um2=orig_tile, tile_sum_alone="PASS (false-pass)",
    diode_rect_um2=diode_area, diode_gate_um2=diode_gate, shortfall_um2=28.8,
    errors=orig_errs),
  mutations_rejected={k: v for k, v in mutations.items()},
  attempts_24x72=attempts,
  envelope=dict(w=32, h=92, gross_um2=2944, cell_demand_um2=round(cell_demand,2),
    decoder_register_um2=950, demand_total_um2=round(local_demand,2),
    assignments={g: {"active": len(ENV["assignments"][g]["active"]),
                     "dummy": len(ENV["assignments"][g]["dummy"])} for g in REQ},
    validation_errors=rev_errs),
  ledger=ledger, geometry=dict(before026_x3=g_before, revised_x3=g3, revised_x6=g6),
  congestion=cong, ota_box=ota, stack=stack, pricing=pricing, cnb=cnb,
  frame_change=fc,
  pin_access=dict(int1_nd_len_um=int1[0], int1_matched_diff_um=max(int1)-min(int1),
                  int2_x6_nd_len_um=int2[0], int2_x6_adjacency="FAIL (135 > 20)"))
(HERE/"ledger027.json").write_text(json.dumps(summary, indent=1)+"\n")

# ---------- SVG before/after ----------
S = 0.42; PW, PH = int(1650*S)+10, int(275*S)+34
cols = {"int1_ota_core125": "#2e86c1", "trim_bank": "#e67e22", "trim_register_decoder_if": "#f39c12",
        "trim_envelope_rev": "#c0392b", "int1_cap": "#a9dfbf", "int2_ota": "#aed6f1",
        "decap_cnb": "#d5dbdb", "switches": "#f9e79f", "int2_cap": "#abebc6",
        "comparator": "#d2b4de", "shared_trim_ref_rset_decoder": "#ec7063",
        "shared_trim_ref_rset": "#ec7063"}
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
svg += panel(before, "BEFORE mission026 x3: trim bank 24x72 (diode rect 144 &lt; gate 172.8 REJECTED) + register 24x8", 0)
svg += panel(after3, "AFTER mission027 x3: trim envelope 32x92 local decoder, switches +10 east; core125 OTA growth unplaced, area FAIL", PH)
svg.append("</svg>")
(HERE/"before_after.svg").write_text("\n".join(svg)+"\n")

lines = [
 "Mission027 part1+2 layout checker: 0 sims, no fit claim, DRC/LVS/PEX NOT_RUN",
 f"original026 bank: tile sum {orig_tile} PASS-alone (false-pass) but REJECTED: diode rect 18x8={diode_area} < gate {diode_gate:.1f} shortfall 28.8/bank; sel channel 19 layers",
 "mutations REJECTED: " + ", ".join(f"{k}({len(v)} err)" for k, v in mutations.items()),
 f"24x72 local-decoder attempt: cell demand {cell_demand:.2f} + decoder/register 950 = {local_demand:.2f} > 1728 shortfall {local_demand-1728:.2f} before guard/channels FAIL",
 f"24x72 shared-decoder attempt: 93 wires / 2um channel at 0.4 pitch = {shared_cap}/layer -> {shared_layers} layers FAIL; local decoder 6 code wires / 3um = {code_cap}/layer -> {code_layers} layer OK",
 "revised envelope 32x92=2944/OTA: 31 sources+5 dummy, 48 mirror inputs+6 dummy, 93 switches, outputs 3+2 dummy, clamps 6, local decoder/register 950 in 28x34=952; validation errors []",
 f"ledger026 reproduced x3 total {ledger['x3']['total026_um2']:.0f} usable {ledger['x3']['usable_margin026']} reserve {ledger['x3']['reserve_margin026']}; x6 usable {ledger['x6']['usable_margin026']} reserve {ledger['x6']['reserve_margin026']}",
 f"bridge x3: -{3*(324.90*3.25+100)*1.25:.2f} booked +{3*2944} envelope -750 shared decoder, diode 28.8 NOT added (no double-count) -> total {ledger['x3']['total_rev_um2']:.0f} usable {ledger['x3']['usable_margin_rev']} reserve {ledger['x3']['reserve_margin_rev']} FAIL",
 f"bridge x6 sensitivity: total {ledger['x6']['total_rev_um2']:.0f} usable {ledger['x6']['usable_margin_rev']} reserve {ledger['x6']['reserve_margin_rev']} FAIL; Int2 nd route {int2[0]}um adjacency FAIL",
 f"geometry revised x3 placed {g3['placed_gross_um2']} overlap {g3['overlap_total_um2']} containment {len(g3['containment_violations'])}; x6 placed {g6['placed_gross_um2']} overlap {g6['overlap_total_um2']} containment {len(g6['containment_violations'])}",
 f"congestion x3 {cong['x3']['congestion_total_um2']:.0f} margin {cong['x3']['congestion_margin_usable_um2']} FAIL; x6 margin {cong['x6']['congestion_margin_usable_um2']} FAIL (bridge diff {cong['x3']['bridge_diff_um2']:.0f})",
 f"OTA box 140x87={ota['box_um2']} vs demand {ota['demand_layout_um2']} overflow {ota['overflow_per_ota_um2']}/OTA unplaced; stack 20+87+12+156=275 slack 0um",
 f"frame 1650x275 usable {F['usable_um2']} reserve90 {F['reserve90_um2']}; smallest H change x3 usable+stack {fc['x3']['smallest_h_usable_and_stack_um']} (+{fc['x3']['delta_h_usable_stack_um']}), reserve+stack {fc['x3']['smallest_h_reserve_and_stack_um']} (+{fc['x3']['delta_h_reserve_stack_um']}) [P owner-gated]",
 f"pricing x3 revised: bandgap breakeven usable {pricing['x3']['bandgap_breakeven_usable_routing_linked']} linked / {pricing['x3']['bandgap_breakeven_usable_routing_fixed']} fixed (booked 75000); routing breakeven {pricing['x3']['routing_breakeven_usable']} = {pricing['x3']['routing_breakeven_frac']:.1%} (booked 79377)",
 "Cnb deck 10pF vs ledger 2pF delta 8pF unpriced [U density/count], not in bridge",
 "VERDICT: envelope rules PASS [P/E]; area FAIL x3 and x6 at 1650x275; no fit claim; DRC/LVS/PEX NOT_RUN",
]
out = "\n".join(lines)+"\n"
(HERE/"checker_output.txt").write_text(out)
print(out, end="")
if "--json" in sys.argv:
    print(json.dumps(summary, indent=1))
