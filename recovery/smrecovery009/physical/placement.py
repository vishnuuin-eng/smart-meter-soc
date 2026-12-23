#!/usr/bin/env python3
"""SM-RECOVERY-009 physical: normalized AFE ledger + placed pilot (offline).

No simulator/EDA/layout/routing run, no git push. Arithmetic + rectangle
placement only. Labels: [M] measured/file-verified, [E] estimate,
[P] proposal/sensitivity, [U] unknown. NO FIT CLAIM.

Sources (audited, see report.md):
- smrecovery008/afe_routing_physical.md (ledger, routing evidence)
- mission/continuous-layout-ip/{area_ledger.py,results.json}
- continuous-next-mission/task3-4/{REPORT.md,generate.py,coordinates.json}
- mission008/physical/{REPORT.md,results.json}; mission007/physical/results.json
- cp002/eda/evidence/routing_evidence.json; cp006_freeze_a0/A0 plan

Writes beside itself: ledger.json, placement_coordinates.json/.csv,
placement.svg, experiment_matrix.json. Deterministic; rerun to reproduce.
"""
from __future__ import annotations
import csv, json
from pathlib import Path

HERE = Path(__file__).resolve().parent
K = 1000.0  # um2 per kum2

# ---------------------------------------------------------------- frame [M]
STRIP_W, STRIP_H = 1650.0, 200.0          # keepout [380,380]-[2030,580] um
GUARD = 10.0                              # [P] guard/rail band top+bottom
USABLE_H = STRIP_H - 2 * GUARD            # 180 um [E]
KEEPOUT_K = STRIP_W * STRIP_H / K         # 330.0
USABLE_K = STRIP_W * USABLE_H / K         # 297.0 (geometry)
RESERVE_K = 0.9 * KEEPOUT_K               # 297.0 (policy: keepout -10%)
SEP = 5.0                                 # [P] inter-block separation

# ------------------------------------------------------- ledger rows (kum2)
# low/high are TOTAL for the row (per-channel rows already x3), as in
# area_ledger.py, except Int1/OTA recomputed exactly (see notes).
INT1_CH_K = 154.0 * 156.0 / K             # 24.024 [M] drawn CC array /ch
OTA_GATE_UM2 = 3766.0                     # [M] F5 OTA core gate, excl. bias R
OTA_MULT = {"low": 2.5, "nominal": 3.25, "high": 4.0}   # [E] layout mult.
def ota_k(scen): return 6 * OTA_GATE_UM2 * OTA_MULT[scen] / K

ROWS = [
    # id, name, group, count, low, nominal, high, label, basis
    ("bandgap", "Bandgap + reference (shared)", "shared", 1,
     75.0, 75.0, 75.0, "U",
     "single point estimate, no layout; poly+PNP floor 62.256 (see audit); "
     "planning range 75-140 [E] task3-4, not booked"),
    ("bias", "Bias gen + replica/regulated incr. (shared)", "shared", 1,
     2.0, 11.0, 20.0, "E",
     "resistor inclusion ambiguous; C05 bias_gen gate 1.571/ch x6=9.426 gate "
     "alone vs 11.0 layout allowance (REG repricing flagged, not booked)"),
    ("decap", "Decap, supply + bias local (shared)", "shared", 1,
     18.0, 24.0, 30.0, "E", "Cnb 2pF is part of REG noise result, not deletable"),
    ("int1", "Int1 cap array x3", "ch", 3,
     3*INT1_CH_K, 3*INT1_CH_K, 3*INT1_CH_K, "M",
     "drawn 154x156 um/ch = 24.024/ch; CC units + dummy ring inside; "
     "geometry-only CP004, strap parasitics unextracted"),
    ("int2", "Int2 cap array x3", "ch", 3,
     18.0, 27.0, 36.0, "E", "scaled unit; PCell regen required, no hand-scale"),
    ("ota", "OTA x6 (Int1+Int2 x 3ch)", "ch", 6,
     ota_k("low"), ota_k("nominal"), ota_k("high"), "E",
     "6 x 3766 um2 gate [M] x 2.5/3.25/4.0 layout multiplier [E]; "
     "multiplier claims dummies/guard/local routing (overlap audit)"),
    ("comp", "Comparator x3", "ch", 3,
     10.0, 15.0, 20.0, "U", "gate area unknown; NOT mission008 comp_rc "
     "(Miller comp RC, different block - naming trap)"),
    ("switches", "Switches + level shifters (D-27) x3", "ch", 3,
     10.0, 20.0, 30.0, "E", "undesigned; 1.8/3.3V crossing NOT_STARTED"),
]
ROUTING_FRAC = {"low": 0.20, "nominal": 0.25, "high": 0.30}  # [E] of subtotal
STATED_ROLLUP_K = {"low": 310.0, "nominal": 360.0, "high": 420.0}  # [E] 0.31/0.36/0.42

def ledger(scen: str, overlap: float = 0.0) -> dict:
    """overlap = fraction of routing/guard line assumed already inside the
    OTA layout multiplier. Planning value is 0.0: no credit without evidence."""
    idx = {"low": 4, "nominal": 5, "high": 6}[scen]
    rows = [{"id": r[0], "name": r[1], "group": r[2], "count": r[3],
             "area_kum2": round(r[idx], 3), "label": r[7], "basis": r[8]}
            for r in ROWS]
    subtotal = sum(r["area_kum2"] for r in rows)
    routing = ROUTING_FRAC[scen] * subtotal * (1.0 - overlap)
    total = subtotal + routing
    return {"scenario": scen, "routing_overlap_assumed": overlap, "rows": rows,
            "subtotal_kum2": round(subtotal, 3),
            "routing_guard_kum2": round(routing, 3),
            "routing_frac_of_subtotal": ROUTING_FRAC[scen],
            "total_kum2": round(total, 3), "total_mm2": round(total / K, 4),
            "keepout_kum2": KEEPOUT_K, "usable_kum2": USABLE_K,
            "reserve_target_kum2": RESERVE_K,
            "gap_vs_keepout_kum2": round(total - KEEPOUT_K, 3),
            "gap_vs_usable_or_reserve_kum2": round(total - USABLE_K, 3),
            "stated_rollup_kum2": STATED_ROLLUP_K[scen],
            "delta_vs_stated_rollup_kum2": round(total - STATED_ROLLUP_K[scen], 3),
            "fit_claimed": False}

def implied_overlap(scen: str) -> float:
    """Overlap fraction that would force raw sum onto the stated roll-up."""
    led = ledger(scen)
    return round(1.0 - (STATED_ROLLUP_K[scen] - led["subtotal_kum2"])
                 / led["routing_guard_kum2"], 4)

# --------------------------------------------- verified cells [M] (GDS bbox)
# (id, w_um, h_um, area_um2, source, in_product_pilot, note)
VERIFIED = [
    ("trim_rset",        109.0, 83.03, 9050.3, "mission008", True,
     "segmented Rset + bypass switches; uncompacted; largest verified cell"),
    ("ws_cascode_gensplit", 108.2, 32.6, 3527.3, "mission007", True,
     "wide-swing cascode current generator (two-row)"),
    ("comp_rc",           53.0, 41.2, 2183.6, "mission008", True,
     "Miller comp RC - NOT the ADC comparator"),
    ("clamp_valid",       51.5, 32.64, 1681.0, "mission008", True,
     "bias-valid detector + keeper + clamp"),
    ("pmirror_ratio",     87.0, 18.44, 1604.3, "mission007", True,
     "PMOS mirror ratio cell"),
    ("servo_amp",         46.0, 32.64, 1501.4, "mission008", True,
     "bandgap servo amp (NMOS diff pair + PMOS mirror load)"),
    ("diffpair_nmos",     46.0, 32.64, 1501.4, "mission008", False,
     "EXCLUDED: standalone duplicate of servo pair - counting it double-counts"),
    ("rset_snake",        23.0, 43.09, 991.1, "mission007", False,
     "EXCLUDED: superseded by trim_rset in product pilot"),
]
# Servo gate cross-check: M1/M2 W20/L2, M3/M4 W20/L4, tail W10/L1.5.
SERVO_GATE_UM2 = 2*20*2 + 2*20*4 + 10*1.5     # 255
BANDGAP_POLY_K = (114 + 1072 + 2864 + 3264 + 8000) * 4.0 / K  # 61.256 floor
BANDGAP_PNP_K = 1.0

# ---------------------------------------------------------------- placement
def rect(rid, kind, x, y, w, h, label, note=""):
    return {"id": rid, "kind": kind, "x_um": round(x, 2), "y_um": round(y, 2),
            "w_um": round(w, 2), "h_um": round(h, 2),
            "x1_um": round(x + w, 2), "y1_um": round(y + h, 2),
            "area_um2": round(w * h, 1), "label": label, "note": note,
            "overflow_east_um": round(max(0.0, x + w - STRIP_W), 2),
            "overflow_north_um": round(max(0.0, y + h - STRIP_H), 2)}

def check(rects):
    """Pairwise overlap among block/routing rects (guard overlays excluded)."""
    core = [r for r in rects if r["kind"] in ("block", "verified", "routing")]
    overlaps = []
    for i, a in enumerate(core):
        for b in core[i+1:]:
            if (a["x_um"] < b["x1_um"] and b["x_um"] < a["x1_um"]
                    and a["y_um"] < b["y1_um"] and b["y_um"] < a["y1_um"]):
                overlaps.append([a["id"], b["id"]])
    return overlaps

def pilot_verified_only():
    """P1: drawn Int1 x3 + product verified cells at true GDS bbox dims,
    shelf-packed west->east in usable band y=[10,190], SEP gaps.
    Incomplete AFE (no OTA/bandgap-core/comp/switch/decap/routing):
    a floor, never a feasibility proof."""
    items = [(f"int1_{c}", 154.0, 156.0, "M", "drawn CC cap array")
             for c in "VIN"]
    items += [(v[0], v[1], v[2], "M", v[6]) for v in VERIFIED if v[5]]
    items.sort(key=lambda t: -t[1] * t[2])     # largest first
    rects = [rect("guard_south", "overlay", 0, 0, STRIP_W, GUARD, "guard/rail [P]"),
             rect("guard_north", "overlay", 0, STRIP_H-GUARD, STRIP_W, GUARD,
                  "guard/rail [P]")]
    x = 0.0
    for rid, w, h, lab, note in items:
        y = GUARD + (USABLE_H - h) / 2.0       # centred in usable band
        rects.append(rect(rid, "verified", x, y, w, h, lab, note))
        x += w + SEP
    width = x - SEP
    area = sum(r["area_um2"] for r in rects if r["kind"] == "verified")
    return {"id": "P1_verified_only", "boundary_um": [STRIP_W, STRIP_H],
            "usable_h_um": USABLE_H, "sep_um": SEP, "rects": rects,
            "shelf_width_um": round(width, 2),
            "overflow_east_um": round(max(0.0, width - STRIP_W), 2),
            "placed_area_kum2": round(area / K, 3),
            "max_macro_h_um": max(r["h_um"] for r in rects if r["kind"] == "verified"),
            "overlaps": check(rects), "complete_afe": False,
            "verdict": "fits width as a partial floor only; NOT an AFE fit"}

def pilot_full_nominal():
    """P2: full nominal ledger, single shelf west->east.
    Shared blocks first, then V/I/N channel slices, routing allowance last
    as an explicit in-strip rect. Abstract blocks use full usable height
    (minimum width for their area); Int1 at drawn 154x156. Verified ref
    cells are subsumed in bandgap/bias rows (NOT added again - see audit).
    5 um separation between blocks. This is a minimum-width shelf: any
    real aspect/guard/access constraint only widens it."""
    nom = {r[0]: r[5] for r in ROWS}
    order = [("bandgap", None, "U"), ("bias", None, "E"), ("decap", None, "E")]
    for c in "VIN":
        order += [("int1", c, "M"), ("ota_pair", c, "E"), ("int2", c, "E"),
                  ("comp", c, "U"), ("switches", c, "E")]
    rects = [rect("guard_south", "overlay", 0, 0, STRIP_W, GUARD, "guard/rail [P]"),
             rect("guard_north", "overlay", 0, STRIP_H-GUARD, STRIP_W, GUARD,
                  "guard/rail [P]")]
    x = 0.0
    for bid, ch, lab in order:
        if bid == "int1":
            w, h, area_k = 154.0, 156.0, INT1_CH_K
            note = "drawn CC array [M]; 24um stranded height in usable band"
        elif bid == "ota_pair":
            area_k = nom["ota"] / 3.0
            w, h = area_k * K / USABLE_H, USABLE_H
            note = ("2 OTA/ch abstract [E]: gate 2x3766 x3.25 mult; "
                    "per-OTA ~67.9x180 aspect 2.65 if folded to strip height")
        elif bid in ("int2", "comp", "switches"):
            area_k = nom[bid] / 3.0
            w, h = area_k * K / USABLE_H, USABLE_H
            note = "abstract rect at nominal area [E/U], min-width aspect"
        else:
            area_k = nom[bid]
            w, h = area_k * K / USABLE_H, USABLE_H
            note = ("abstract rect at nominal area; verified ref cells "
                    "subsumed here, not additive" if bid in ("bandgap", "bias")
                    else "abstract rect at nominal area [E]")
        y = GUARD + (USABLE_H - h) / 2.0
        rects.append(rect(bid + (f"_{ch}" if ch else ""), "block", x, y, w, h,
                          lab, note))
        x += w + SEP
    blocks_width = x - SEP
    routing_k = ledger("nominal")["routing_guard_kum2"]
    rw = routing_k * K / USABLE_H
    rects.append(rect("routing_guard", "routing", x, GUARD, rw, USABLE_H, "E",
                      "routing/guard/separation allowance 25% of subtotal, "
                      "placed in-strip; over-block alternative = coupling [U]"))
    total_width = x + rw
    total_k = ledger("nominal")["total_kum2"]
    return {"id": "P2_full_nominal_shelf", "boundary_um": [STRIP_W, STRIP_H],
            "usable_h_um": USABLE_H, "sep_um": SEP, "rects": rects,
            "blocks_shelf_width_um": round(blocks_width, 2),
            "blocks_overflow_east_um": round(blocks_width - STRIP_W, 2),
            "routing_rect_w_um": round(rw, 2),
            "total_shelf_width_um": round(total_width, 2),
            "total_overflow_east_um": round(total_width - STRIP_W, 2),
            "area_lower_bound_width_um": round(total_k * K / USABLE_H, 2),
            "area_lower_bound_overflow_um": round(total_k * K / USABLE_H - STRIP_W, 2),
            "required_gross_h_at_1650w_um": round(total_k * K / STRIP_W + 2*GUARD, 2),
            "max_macro_h_um": USABLE_H, "max_drawn_h_um": 156.0,
            "overlaps": check(rects), "complete_afe": True,
            "verdict": "FAIL: east overflow with and without routing rect; "
                       "area lower bound alone overflows (no packing can fix)"}

def svg(pilot, path):
    W = max(STRIP_W, pilot.get("total_shelf_width_um",
                               pilot.get("shelf_width_um", STRIP_W))) + 40
    H = 300.0
    cols = {"M": "#2e7d32", "E": "#ef6c00", "U": "#b71c1c"}
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W:.0f}" height="{H:.0f}" '
           f'viewBox="0 0 {W:.0f} {H:.0f}">',
           '<rect width="100%" height="100%" fill="white"/>',
           f'<text x="10" y="22" font-family="monospace" font-size="15">'
           f'{pilot["id"]} strip 1650x200um usable180 sep5 - SM-RECOVERY-009 (no fit claim)</text>',
           f'<rect x="10" y="40" width="{STRIP_W}" height="{STRIP_H}" fill="none" '
           f'stroke="black" stroke-width="2"/>']
    for r in pilot["rects"]:
        fill = "#cfd8dc" if r["kind"] == "overlay" else \
               "#90caf9" if r["kind"] == "routing" else cols.get(r["label"], "#999")
        out.append(f'<rect x="{10+r["x_um"]:.1f}" y="{40+r["y_um"]:.1f}" '
                   f'width="{r["w_um"]:.1f}" height="{r["h_um"]:.1f}" fill="{fill}" '
                   f'fill-opacity="0.55" stroke="black" stroke-width="0.6"/>')
        if r["w_um"] > 42:
            out.append(f'<text x="{12+r["x_um"]:.1f}" y="{58+r["y_um"]:.1f}" '
                       f'font-family="monospace" font-size="10">{r["id"]} [{r["label"]}]</text>')
            out.append(f'<text x="{12+r["x_um"]:.1f}" y="{72+r["y_um"]:.1f}" '
                       f'font-family="monospace" font-size="9">{r["w_um"]:.0f}x{r["h_um"]:.0f}</text>')
    out.append(f'<text x="10" y="{40+STRIP_H+28:.0f}" font-family="monospace" '
               f'font-size="12">{pilot["verdict"]}</text></svg>')
    path.write_text("\n".join(out))

# ------------------------------------------------- routing experiments [P]
EXPERIMENTS = [
    {"id": "A0", "status": "PREPARED_NOT_LAUNCHED_RESERVED",
     "gate": "signed RTL freeze form (CP005-FREEZE-CANDIDATE-1) + qualify_env PASS; owner-reserved",
     "variable": "none vs frozen config except DRT_OPT_ITERS 12->2 probe cap",
     "hypothesis": "first current-netlist geography/trend; probe success = evidence, not convergence",
     "cap": "240 min wall hard (preflight15/synth-place-CTS-GRT105/DRT0 60/DRT1 45/evidence15)",
     "stop": "hash/env fail; GRT congestion !=0; iter1>=iter0; cap breach; VM restart (persist, no auto-resume)",
     "metric": "violations/iter by type/layer/zone, unrouted, connectivity, density, post-CTS STA"},
    {"id": "R1_keepout_halo", "status": "PREPARED_NOT_LAUNCHED",
     "gate": "after A0 geography; separately budgeted; freeze/A0 reserved",
     "variable": "placement blockage/halo band north of keepout edge (y580..620) + SRAM row shift north 20um (A1 class), one change only",
     "hypothesis": "89/259 in y575-590 band = pin-access/detour squeeze at M2/M3 obstruction edge abutting SRAM row (347 insts in band)",
     "cap": "240 min, DRT iters capped at 4 for comparison vs preserved iter4 geography",
     "stop": "GRT congestion !=0; south-band share not reduced vs A0 at same iter; cap breach",
     "metric": "keepout-band violations, total iter4-equivalent, density achieved, WL delta"},
    {"id": "R2_pdn_promotion", "status": "PREPARED_NOT_LAUNCHED",
     "gate": "after A0; separately budgeted",
     "variable": "promote named VDD/VSS tail straps / net1203,1208,1638,1640 class to M4/M5 (A4 class) OR widen east PDN strap spacing - pick one, not both",
     "hypothesis": "117/259 (45%) involve VDD/VSS, NE tile 73/259; M4/M5 currently 0 violations = spare capacity",
     "cap": "240 min, DRT iters capped at 4",
     "stop": "PDN IR/EM screen regresses; east share not reduced; cap breach",
     "metric": "VDD/VSS-involved violations, NE-tile count, M4/M5 usage, PSM flags"},
    {"id": "R3_east_density", "status": "PREPARED_NOT_LAUNCHED",
     "gate": "after A0; separately budgeted",
     "variable": "east-strip regional density cap / LCD pad pin-access keepout (A3 class), one change only",
     "hypothesis": "east x>2669 = 97/259 in ~251um strip with LCD pads + PDN ring; global density ~47% min-feasible vs 35% target",
     "cap": "240 min, DRT iters capped at 4",
     "stop": "density infeasible (placer fails); interior violations grow > east saving; cap breach",
     "metric": "east violations, achieved density by region, WL, STA"},
    {"id": "R4_m3_crossing", "status": "PREPARED_NOT_LAUNCHED",
     "gate": "only if R1 insufficient and A0 shows detour dominance; owner/freeze impact",
     "variable": "allow M3 crossing over south keepout, M2 still blocked (A2 class)",
     "hypothesis": "detour congestion at obstruction edge, not direct obstruction shorts (only 13/259 obstruction-sourced)",
     "cap": "240 min, DRT iters capped at 4",
     "stop": "AFE coupling review fails (M3 over analog strip); south share not reduced; cap breach",
     "metric": "south-band violations, M3-over-keepout track count, coupling review note"},
    {"id": "R5_iter_extension", "status": "PREPARED_NOT_LAUNCHED",
     "gate": "only if A0 trend strong + geography diffuse; separately budgeted",
     "variable": "continue identical A0 config DRT iters 2->12, per-iter DRC report + log persisted before any number is reported; DRT_SAVE_SNAPSHOTS=1 as restart insurance (not continuation)",
     "hypothesis": "iter2->4 trend 2806->403->259 suggests possible convergence, but keepout/PDN shares barely moved iter1->4 = plateau risk >0",
     "cap": "separate owner budget; per-iter checkpoint persistence mandatory (231-loss lesson)",
     "stop": "two consecutive iters with <5% reduction and same geography = plateau, report not grind; VM restart = persist + re-baseline",
     "metric": "violations/iter to 0 or plateau, unrouted=0, connectivity, post-route STA/DRC/LVS/antenna/EM-IR (campaign acceptance, none met)"},
]

def main():
    ledgers = {s: ledger(s) for s in ("low", "nominal", "high")}
    nom = ledgers["nominal"]
    verified_product_k = sum(v[3] for v in VERIFIED if v[5]) / K
    audit = {
        "reconciliation": {
            "stated_rollup_kum2": STATED_ROLLUP_K,
            "raw_sum_kum2": {s: ledgers[s]["total_kum2"] for s in ledgers},
            "delta_kum2": {s: ledgers[s]["delta_vs_stated_rollup_kum2"] for s in ledgers},
            "implied_routing_overlap_to_force_stated":
                {s: implied_overlap(s) for s in ledgers},
            "finding": "implied overlap is inconsistent (low 7.4%, nominal 46.5%, "
                       "high 58.5%): stated 0.31/0.36/0.42 is a compressed "
                       "judgment range (not-all-extremes + unstated overlap), "
                       "not a sum. Normalized planning ledger therefore books "
                       "raw sum with overlap=0; overlap shown as sensitivity only.",
            "overlap_sensitivity_nominal_kum2":
                {str(f): ledger("nominal", f)["total_kum2"]
                 for f in (0.0, 0.25, 0.5, 0.75, 1.0)},
            "overlap_needed_to_fit_keepout_nominal":
                round(1 - (KEEPOUT_K - nom["subtotal_kum2"])
                      / nom["routing_guard_kum2"], 4),
            "overlap_needed_to_fit_usable_nominal":
                round(1 - (USABLE_K - nom["subtotal_kum2"])
                      / nom["routing_guard_kum2"], 4),
        },
        "double_count_audit": [
            {"pair": "OTA multiplier (2.5-4x) vs routing/guard 25%",
             "risk": "multiplier claims dummies/guard/local routing; routing line "
                     "claims inter-block channels/shield/star/guard. Overlap "
                     "real but unquantified; crediting >=84% needed to fit "
                     "keepout by accounting alone - not credible.",
             "disposition": "no credit booked (overlap=0); sensitivity only"},
            {"pair": "Int1 dummy ring (inside 24.024/ch [M]) vs guard line + O2 saving",
             "risk": "dummy overhead pool ~50.8k (Int1+Int2) already inside cap "
                     "rows; O2 recovery 12.7-25.4k must not also be taken from guard line",
             "disposition": "counted once, in cap rows; O2 is a layout change, not accounting"},
            {"pair": "bandgap poly floor vs bias row vs REG deletion (O1)",
             "risk": "poly floor 61.256k includes XRpb/XRnb/Rseed; REG deletes "
                     "Rnb/Rpb but adds replica; resistor baseline (350 vs 1k ohm/sq) "
                     "unrecorded, bias-row resistor inclusion ambiguous",
             "disposition": "no O1 saving booked; baseline restatement required"},
            {"pair": "verified ref cells vs bandgap+bias rows",
             "risk": "product verified cells 19.548k (trim/cascode/comp_rc/clamp/"
                     "pmirror/servo) + poly/PNP floor 62.256k = 81.804k vs "
                     "bandgap+bias nominal allowance 86.0k, before serpentine "
                     "pitch, guard, bias replicas, trim OTP/POR. Rows are "
                     "plausibly LOW, not padded. Adding cells on top of rows "
                     "would double-count; ignoring them understates floor.",
             "disposition": "subsumed in rows for placement; floor flagged"},
            {"pair": "diffpair_nmos / rset_snake vs servo_amp / trim_rset",
             "risk": "standalone duplicates/superseded cells",
             "disposition": "excluded from product pilot"},
            {"pair": "comp_rc (Miller RC) vs comparator row",
             "risk": "name collision; comp_rc 2.184k is servo compensation, "
                     "comparator 15k nominal remains [U] undesigned",
             "disposition": "kept separate; comparator uncertainty retained"},
            {"pair": "decap row vs routing channels (MOS decap under routing, O3/O5)",
             "risk": "O3 saving overlaps O5 guard/routing saving",
             "disposition": "count once if ever claimed; none booked"},
            {"pair": "usable 297 (geometry 1650x180) vs reserve 297 (policy -10%)",
             "risk": "same number, different reasons; conflating hides that "
                     "meeting usable leaves zero ECO reserve",
             "disposition": "reported separately, coincidentally equal"},
        ],
        "multipliers": {
            "ota_gate_um2_each_M": OTA_GATE_UM2,
            "ota_layout_mult_E": OTA_MULT,
            "ota_x6_kum2": {s: round(ota_k(s), 3) for s in OTA_MULT},
            "ota_each_nominal_kum2": round(ota_k("nominal") / 6, 3),
            "servo_cell_crosscheck": {
                "gate_um2": SERVO_GATE_UM2, "layout_um2_M": 1501.4,
                "layout_over_gate": round(1501.4 / SERVO_GATE_UM2, 2),
                "note": "small-cell fixed overhead (guard/buses/CC) inflates "
                        "ratio; OTA at 2.5x already allows 5.65k overhead/OTA "
                        "vs servo total overhead 1.25k. Multiplier not proven "
                        "optimistic by this check, nor proven sufficient for "
                        "CC input pair + well separation at strip height."},
            "cap_array": {"int1_ch_kum2_M": INT1_CH_K,
                          "note": "drawn footprint, no multiplier; dummy ring inside"},
            "bandgap_floor_kum2": round(BANDGAP_POLY_K + BANDGAP_PNP_K, 3),
        },
        "verified_cells": [
            {"id": v[0], "w_um": v[1], "h_um": v[2], "area_um2": v[3],
             "source": v[4], "in_product_pilot": v[5], "note": v[6],
             "drc_lvs": "Magic DRC 0 hier+flat, netgen LVS PASS unique, cap+R PEX; "
                        "KLayout foundry DRC BLOCKED"}
            for v in VERIFIED],
        "verified_product_total_kum2": round(verified_product_k, 3),
        "traceable_floor_kum2": round(verified_product_k + 3 * INT1_CH_K, 3),
        "sensitivities_not_booked": {
            "bandgap_at_140k_nominal_total_kum2":
                round(nom["total_kum2"] + (140 - 75) * 1.25, 3),
            "az_cds_adder_kum2": [9, 15], "ping_pong_adder_kum2": [30, 50],
            "note": "adders before routing fraction; flicker architecture and area are coupled"},
    }
    p1, p2 = pilot_verified_only(), pilot_full_nominal()
    ledger_doc = {"mission": "SM-RECOVERY-009 physical", "fit_claimed": False,
                  "frame": {"strip_um": [STRIP_W, STRIP_H], "guard_um": GUARD,
                            "usable_h_um": USABLE_H, "keepout_kum2": KEEPOUT_K,
                            "usable_kum2": USABLE_K, "reserve_target_kum2": RESERVE_K},
                  "ledgers": ledgers, "audit": audit,
                  "placement_summary": {p["id"]: {k: v for k, v in p.items()
                                                  if k != "rects"}
                                        for p in (p1, p2)}}
    (HERE / "ledger.json").write_text(json.dumps(ledger_doc, indent=1))
    (HERE / "placement_coordinates.json").write_text(
        json.dumps({"pilots": [p1, p2]}, indent=1))
    with open(HERE / "placement_coordinates.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["pilot", "id", "kind", "label", "x_um", "y_um", "w_um",
                    "h_um", "x1_um", "y1_um", "area_um2",
                    "overflow_east_um", "overflow_north_um", "note"])
        for p in (p1, p2):
            for r in p["rects"]:
                w.writerow([p["id"], r["id"], r["kind"], r["label"], r["x_um"],
                            r["y_um"], r["w_um"], r["h_um"], r["x1_um"],
                            r["y1_um"], r["area_um2"], r["overflow_east_um"],
                            r["overflow_north_um"], r["note"]])
    (HERE / "experiment_matrix.json").write_text(json.dumps(
        {"status": "PREPARED_NOT_LAUNCHED", "reserved": "RTL freeze signing / A0 launch owner-reserved",
         "experiments": EXPERIMENTS}, indent=1))
    svg(p2, HERE / "placement.svg")
    for s in ("low", "nominal", "high"):
        l = ledgers[s]
        print(f"{s:8s} subtotal {l['subtotal_kum2']:.3f} + routing "
              f"{l['routing_guard_kum2']:.3f} = {l['total_kum2']:.3f}k "
              f"({l['total_mm2']:.4f}mm2) gap_keepout {l['gap_vs_keepout_kum2']:+.3f}k "
              f"stated {l['stated_rollup_kum2']:.0f}k implied_overlap "
              f"{implied_overlap(s):.1%}")
    print(f"P1 verified-only width {p1['shelf_width_um']}um overflow "
          f"{p1['overflow_east_um']} area {p1['placed_area_kum2']}k overlaps {p1['overlaps']}")
    print(f"P2 blocks width {p2['blocks_shelf_width_um']}um overflow "
          f"{p2['blocks_overflow_east_um']}; +routing {p2['total_shelf_width_um']}um "
          f"overflow {p2['total_overflow_east_um']}; area-LB width "
          f"{p2['area_lower_bound_width_um']}um overflow {p2['area_lower_bound_overflow_um']}; "
          f"req gross H {p2['required_gross_h_at_1650w_um']}um overlaps {p2['overlaps']}")
    print(f"verified product {verified_product_k:.3f}k traceable floor "
          f"{audit['traceable_floor_kum2']}k bandgap floor "
          f"{audit['multipliers']['bandgap_floor_kum2']}k servo mult "
          f"{audit['multipliers']['servo_cell_crosscheck']['layout_over_gate']}x")

if __name__ == "__main__":
    main()
