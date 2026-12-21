#!/usr/bin/env python3
"""Offline5 layout: keepout height-vs-width trade + shelf packing model.

Offline only. 0 live/ngspice/MC, no layout drawn, NO FIT CLAIM.
F5 preferred research, REG C05 deterministic pass / MC fail retained,
adoption HOLD, B177 and branch-chop 170+32 NOT approved.

Inputs transcribed (not re-measured):
- R0 nominal 396.89 k um2 vs keepout 330 / reserve 297
  (continuous-offline2-layout, continuous-offline4) [M arithmetic]
- Keepout 1650x200 um, usable height 180 um [M frame / E usable]
- Int1 drawn 154x156 um/ch [M]; other R0 nominal block areas [E/U rows]
- PDK interface separations 0.6/1.4/1.7/2.5/5.42 um [M open deck,
  offline3; LV/MV applicability and foundry latch-up rules U]
- AZ/CDS adder 9-15, ping-pong adder 30-50 k um2 [E, offline4];
  branch-chop switches 1-3 (Int1x3) / 2-6 (all-6) k um2 and clock
  1.8-7.1 uW/OTA [E, continuous-branch-chop]
- AFE power 4.77 mW, die 3.3x3.3 mm [M/E, offline4 summary]

Labels: [M] measured/file-verified, [E] estimate, [P] proposal/
sensitivity, [U] unknown. Aspect-ratio caps r_max are [P] sensitivity
parameters, NOT PDK rules: they bracket how much a block can reshape
to fill a taller strip. Reality (column stacking of small blocks,
split blocks) lies between the no-stack aspect-capped shelf and the
perfect-reshape arithmetic bound; where in between is [U] until
blocks are drawn (O6).
"""
from __future__ import annotations
import json, math

# --- Frame / baseline [M/E] -------------------------------------------------
W0, H_GROSS0, HU0 = 1650.0, 200.0, 180.0     # um
GUARD_BAND = H_GROSS0 - HU0                  # 20 um [E]
KEEPOUT, RESERVE = 330.0, 297.0              # k um2
R0, SUBTOTAL, ROUTING = 396.89, 317.51, 79.38
DIE_MM2, AFE_MW = 3.3 * 3.3, 4.77
ADDERS = {"AZ_CDS": (9.0, 15.0), "pingpong": (30.0, 50.0),
          "branch_chop_Int1x3": (1.0, 3.0), "branch_chop_all6": (2.0, 6.0)}
# AZ/CDS and ping-pong mutually exclusive [E, offline4]; branch-chop
# switches are a different (internal-node) mechanism, also unapproved.

# R0 nominal blocks: (name, area k um2 per instance, count, label)
BLOCKS = [
    ("bandgap+reference", 75.0, 1, "U"),
    ("bias_gen+replica", 11.0, 1, "E"),
    ("decap", 24.0, 1, "E"),
    ("Int1_cap_array", 24.024, 3, "M"),   # fixed 154x156 drawn
    ("Int2_cap_array", 9.0, 3, "E"),
    ("OTA_pair", 24.48, 3, "E"),          # 73.44/3, gate x3.25
    ("comparator", 5.0, 3, "U"),
    ("switches_D27", 20.0 / 3, 3, "E"),
]
INT1_W, INT1_H = 154.0, 156.0

# --- 1. Iso-area height-vs-width trade --------------------------------------
def required_width(area_k, hu):
    """Strip width to house area_k at usable height hu (area frame)."""
    if hu <= 0: raise ValueError("hu>0")
    return area_k * 1000.0 / hu

def required_height(area_k, w=W0):
    if w <= 0: raise ValueError("w>0")
    return area_k * 1000.0 / w

def trade(area_k, hu=HU0, w=W0):
    """Width-route vs height-route gross keepout for a named total.
    Width growth also extends the 20 um guard band; height growth
    does not, hence height route is gross-area cheaper by
    GUARD_BAND*(W_req-W0)/1000 k um2. Neither is a fit claim:
    packing waste (sec.2) sits on top of this area frame."""
    w_req, hu_req = required_width(area_k, hu), required_height(area_k, w)
    return {
        "area_kum2": area_k,
        "width_route": {"strip_width_um": round(w_req, 1),
                        "delta_width_um": round(w_req - w, 1),
                        "gross_keepout_kum2": round(w_req * (hu + GUARD_BAND) / 1000, 2)},
        "height_route": {"usable_height_um": round(hu_req, 1),
                         "delta_usable_height_um": round(hu_req - hu, 1),
                         "gross_keepout_kum2": round(w * (hu_req + GUARD_BAND) / 1000, 2)},
        "height_route_gross_saving_kum2": round(
            (w_req * (hu + GUARD_BAND) - w * (hu_req + GUARD_BAND)) / 1000, 2),
        "reserve_frame_keepout_kum2": round(area_k / 0.9, 2),
        "marginal_um_width_per_um_height": round(-area_k * 1000.0 / hu ** 2, 2),
        "marginal_um_height_per_um_width": round(-area_k * 1000.0 / w ** 2, 4),
        "pct_of_die_area_frame": round(100 * area_k / 1000.0 / DIE_MM2, 2),
        "fit_claim": False,
    }

def iso_curve(area_k, heights=(160, 180, 200, 220, 240.5, 260, 300)):
    return {f"Hu{hu}": {"required_width_um": round(required_width(area_k, hu), 1),
                        "gross_keepout_kum2": round(required_width(area_k, hu) * (hu + GUARD_BAND) / 1000, 1)}
            for hu in heights}

# --- 2. Shelf packing with aspect-ratio caps [P] ----------------------------
def block_shelf_width(area_k, hu, r_max):
    """Min shelf width for one reshapeable block of area_k in a strip
    of usable height hu, aspect ratio (either way) <= r_max.
    Block height h<=hu, width=A/h; aspect feasible iff
    sqrt(A/r)<=h<=sqrt(A*r). Width-minimising h=min(hu,sqrt(A*r));
    infeasible (None) if hu<sqrt(A/r) (block too wide for strip)."""
    a = area_k * 1000.0
    if r_max is None:            # perfect reshape bound
        return a / hu
    if hu < math.sqrt(a / r_max):
        return None
    return a / min(hu, math.sqrt(a * r_max))

def int1_width(hu):
    """Drawn Int1 [M]: normal orientation needs hu>=156, rotated
    (156 wide x154 tall, matching/gradient impact [U]) hu>=154."""
    if hu >= INT1_H: return INT1_W
    if hu >= INT1_W: return INT1_H
    return None

def shelf(hu=HU0, r_max=4.0, routing_instrip_frac=1.0, adder_k=0.0):
    """Single-shelf width, blocks only + in-strip routing fraction.
    routing_instrip_frac=0 means routing wholly over-block on upper
    metal (coupling/shielding risk [U]); =1 wholly in-strip.
    adder_k is distributed per-channel area (reshapeable [E])."""
    if not 0.0 <= routing_instrip_frac <= 1.0:
        raise ValueError("routing fraction in [0,1]")
    widths, infeasible = {}, []
    for name, area, count, _lab in BLOCKS:
        if name == "Int1_cap_array":
            w1 = int1_width(hu)
        else:
            w1 = block_shelf_width(area, hu, r_max)
        if w1 is None:
            infeasible.append(name); widths[name] = None
        else:
            widths[name] = round(w1 * count, 1)
    if infeasible:
        return {"hu_um": hu, "r_max_P": r_max, "feasible": False,
                "infeasible_blocks": infeasible, "fit_claim": False,
                "note": "single-shelf infeasible at this hu/r_max; "
                        "needs split/stack/redraw [U], not a fit verdict"}
    blocks_w = sum(widths.values())
    routing_w = routing_instrip_frac * ROUTING * 1000.0 / hu
    adder_w = adder_k * 1000.0 / hu
    total_w = blocks_w + routing_w + adder_w
    ideal_w = (SUBTOTAL + routing_instrip_frac * ROUTING + adder_k) * 1000.0 / hu
    return {"hu_um": hu, "r_max_P": r_max, "feasible": True,
            "block_widths_um": widths,
            "blocks_width_um": round(blocks_w, 1),
            "routing_width_um": round(routing_w, 1),
            "adder_width_um": round(adder_w, 1),
            "shelf_width_um": round(total_w, 1),
            "overflow_vs_1650_um": round(total_w - W0, 1),
            "packing_waste_um": round(total_w - ideal_w, 1),
            "packing_waste_kum2_at_hu": round((total_w - ideal_w) * hu / 1000, 2),
            "packing_efficiency": round(ideal_w / total_w, 4),
            "fit_claim": False}

def shelf_grid():
    out = {}
    for hu in (154, 156, 180, 200, 220, 240.5, 260, 300):
        out[f"Hu{hu}"] = {f"r{r}": shelf(hu, r) for r in (2, 3, 4, 6, None)}
    return out

def height_growth_effectiveness(r_max=4.0):
    """Shelf width saved per um of added usable height, 180->240.5
    (the area-frame height that houses R0 at W0). Diminishing return
    vs area frame is the aspect-cap + fixed-Int1 waste growth."""
    a, b = shelf(HU0, r_max), shelf(240.5, r_max)
    if not (a["feasible"] and b["feasible"]):
        return {"r_max_P": r_max, "feasible": False}
    return {"r_max_P": r_max, "feasible": True,
            "shelf_width_180_um": a["shelf_width_um"],
            "shelf_width_240p5_um": b["shelf_width_um"],
            "width_saved_per_um_height": round(
                (a["shelf_width_um"] - b["shelf_width_um"]) / 60.5, 2),
            "area_frame_marginal_at_180": round(R0 * 1000 / HU0 ** 2, 2),
            "overflow_at_240p5_um": b["overflow_vs_1650_um"],
            "packing_waste_kum2_180": a["packing_waste_kum2_at_hu"],
            "packing_waste_kum2_240p5": b["packing_waste_kum2_at_hu"],
            "fit_claim": False}

def required_hu_shelf(r_max=4.0, routing_instrip_frac=1.0, adder_k=0.0,
                      w_target=W0, hu_max=800.0):
    """Smallest integer usable height whose single-shelf width fits
    w_target. Contrast area-frame required_height(R0)=240.5 um:
    fixed Int1 + aspect caps make height growth far less effective
    in a single shelf; column stacking/splitting (between this and
    the perfect-reshape bound) is what would recover it [U]."""
    hu = 154.0
    while hu <= hu_max:
        sh = shelf(hu, r_max, routing_instrip_frac, adder_k)
        if sh["feasible"] and sh["shelf_width_um"] <= w_target:
            return {"r_max_P": r_max, "required_hu_um": hu,
                    "shelf_width_um": sh["shelf_width_um"],
                    "area_frame_hu_um": round(required_height(R0 + adder_k), 1),
                    "fit_claim": False}
        hu += 1.0
    return {"r_max_P": r_max, "required_hu_um": None, "fit_claim": False}

# --- 3. Matching / guard / routing overhead sensitivity ---------------------
def overhead_sensitivity():
    """Derivatives around R0 nominal. Routing fraction f and OTA
    multiplier m are coupled: total=(subtotal(m))*(1+f) approx with
    subtotal(m)=317.51-73.44+22.596*m [M gate arithmetic]."""
    gate = 22.596
    def total(m, f):
        return round((SUBTOTAL - 73.44 + gate * m) * (1 + f), 2)
    grid = {f"m{m}_f{int(f*100)}pct": total(m, f)
            for m in (2.5, 3.0, 3.25, 3.5, 4.0) for f in (0.15, 0.20, 0.25, 0.30, 0.35)}
    return {
        "routing_pt_derivative_kum2_per_pt": round(SUBTOTAL / 100, 3),
        "ota_multiplier_derivative_kum2_per_0p25_at_f25": round(gate * 0.25 * 1.25, 2),
        "joint_grid_total_kum2_E": grid,
        "note": "grid is sensitivity [P], not a saving: m=2.5/f=15% "
                "corner requires evidence (O4/O5), double-count "
                "discipline of offline4 applies",
        "fit_claim": False}

def guard_interface_cost(n_interfaces, sep_um, hu=HU0):
    """Separation strip area [M deck sep x E hu]."""
    return round(n_interfaces * sep_um * hu / 1000.0, 3)

def guard_sensitivity():
    seps = {"equipotential_merge_0p6": 0.6, "diff_potential_LV_1p4": 1.4,
            "diff_potential_MV_1p7": 1.7, "DNWELL_equipot_2p5": 2.5,
            "DNWELL_diff_5p42": 5.42}
    # Linear shelf interfaces: 4 super-blocks (S,V,I,N)=3 internal;
    # 18 instances in one row=17; per-channel+shared rings approx.
    counts = {"superblock_shelf_3": 3, "instance_row_17": 17}
    per = {k: {c: guard_interface_cost(n, s) for c, n in counts.items()}
           for k, s in seps.items()}
    # Perimeter ring around whole strip vs sum of per-superblock rings
    def ring(w, h, t): return round((2 * (w + h) * t + 4 * t * t) / 1000, 2)
    rings = {f"ring_t{t}um": {"whole_strip_kum2": ring(W0, HU0, t),
                              "note_P": "ring width t is [P]; latch-up "
                                        "manual rules [U]"}
             for t in (1, 2, 3, 5)}
    # Tap density DF.13/14: max tap distance 15 MV / 20 LV um [M deck]
    taps = {f"pitch{p}um": {"taps_along_1650um": math.ceil(W0 / p),
                            "area_kum2_per_10um2_per_tap_P": round(math.ceil(W0 / p) * 10 / 1000, 2)}
            for p in (15, 20)}
    return {"interface_area_kum2": per, "perimeter_rings_P": rings,
            "tap_density_M_deck": taps, "fit_claim": False}

def dummy_finger_overhead():
    """Dummy fingers each end [P count, U required number]: row-width
    overhead per matching group from finger counts [M, physical
    constraints example]. Gate-area share of OTA row is [U], so this
    is a device-row sensitivity, not an OTA-area adder."""
    groups = {"input_pair_13f": 13, "fold_pair_11f": 11,
              "mirror_src_3f": 3, "mirror_casc_12f": 12, "ncasc_4f": 4}
    return {g: {f"dummies_{d}_each_end_pct_row_width": round(100 * 2 * d / n, 1)
                for d in (1, 2)} for g, n in groups.items()}

# --- 4. Adder placement options ---------------------------------------------
def adder_placement(name):
    """Placement options for an unapproved flicker adder [E area].
    Total area is placement-invariant; what changes is which frame
    dimension grows, interface count, star/matching environment."""
    lo, hi = ADDERS[name]
    def rng(fn): return [round(fn(lo), 1), round(fn(hi), 1)]
    return {
        "adder": name, "area_kum2_E": [lo, hi], "approved": False,
        "A_in_slice_per_channel": {
            "width_growth_um_at_Hu180": rng(lambda a: a * 1000 / HU0),
            "per_channel_width_um": rng(lambda a: a * 1000 / 3 / HU0),
            "interfaces_added": 0,
            "matching": "identical per channel, adjacent OTA [P best]",
            "risk": "slice pitch grows; Caz/switch parasitics on "
                    "high-Z nodes [U]"},
        "B_shared_annex_east_west": {
            "width_growth_um_at_Hu180": rng(lambda a: a * 1000 / HU0),
            "interfaces_added": 1,
            "matching": "channels see different distance/environment [E worse]",
            "risk": "phi/star length asymmetry up to annex offset [U]"},
        "C_north_annex_full_width": {
            "height_growth_um_at_W1650": rng(lambda a: a * 1000 / W0),
            "interfaces_added": 1,
            "matching": "per-channel columns preserved if annex "
                        "segmented per channel [P]",
            "risk": "eats digital/SRAM north, thermal gradient [E]; "
                    "fragmentation if annex not full-width usable [U]"},
        "D_over_block_under_routing": {
            "frame_growth_um": [0.0, 0.0],
            "matching": "Caz over OTA/caps: coupling [U]",
            "risk": "MIM/MOS stack availability + ratio/PEX evidence "
                    "[U]; overlaps O3/O5 pool - count once"},
        "new_total_on_R0_kum2": [round(R0 + lo, 2), round(R0 + hi, 2)],
        "gap_vs_keepout_kum2": [round(R0 + lo - KEEPOUT, 2),
                                round(R0 + hi - KEEPOUT, 2)],
        "fit_claim": False}

def clock_power():
    """Branch-chop clock [E]: 1.8-7.1 uW/OTA."""
    return {"per_ota_uw_E": [1.8, 7.1],
            "int1x3_uw": [round(3 * 1.8, 1), round(3 * 7.1, 1)],
            "all6_uw": [round(6 * 1.8, 1), round(6 * 7.1, 1)],
            "pct_of_afe_4p77mW_all6": [round(100 * 6 * 1.8 / 4770, 2),
                                       round(100 * 6 * 7.1 / 4770, 2)],
            "pingpong_duplicate_bias_power": "[U] - OTA bias share "
            "not in sources; do not assume both OTAs biased"}

# --- 5. Reusable physical constraints v1.1 (validator) ----------------------
def validate_constraints(doc):
    """Abstain-style validator: returns list of violations ([]=ok).
    Rules: fit_claim must be False; [U] numeric must be null;
    AZ+pingpong together forbidden; r_max/routing-frac declared;
    adder approval flag explicit."""
    v = []
    if doc.get("fit_claim") is not False: v.append("fit_claim must be False")
    if doc.get("schema") != "aeic.physical_constraints/1.1":
        v.append("schema must be aeic.physical_constraints/1.1")
    frame = doc.get("frame_trade", {})
    for k in ("hu_um", "w_um", "r_max_P", "routing_instrip_frac"):
        if k not in frame: v.append(f"frame_trade.{k} undeclared")
    if frame.get("r_max_P") is not None and not (1 <= frame.get("r_max_P", 0) <= 20):
        v.append("r_max_P out of declared sensitivity range")
    adders = doc.get("adders", {})
    if adders.get("AZ_CDS", {}).get("selected") and \
       adders.get("pingpong", {}).get("selected"):
        v.append("AZ_CDS and pingpong mutually exclusive")
    for name, a in adders.items():
        if "approved" not in a: v.append(f"adders.{name}.approved undeclared")
        if a.get("selected") and not a.get("approved"):
            v.append(f"adders.{name} selected but NOT approved")
    def walk(x, path=""):
        if isinstance(x, dict):
            if x.get("label") == "U" and x.get("value") is not None:
                v.append(f"{path}: [U] numeric must be null")
            for k, val in x.items(): walk(val, f"{path}.{k}")
        elif isinstance(x, list):
            for i, val in enumerate(x): walk(val, f"{path}[{i}]")
    walk(doc)
    return v

def example_constraints():
    return {
        "schema": "aeic.physical_constraints/1.1",
        "extends": "aeic.physical_constraints/1.0 (continuous-next-physical)",
        "ip": "AFE strip (3ch + shared), F5 preferred research, adoption HOLD",
        "fit_claim": False,
        "frame_trade": {"w_um": W0, "hu_um": HU0, "guard_band_um": GUARD_BAND,
                        "r_max_P": 4.0, "routing_instrip_frac": 1.0,
                        "int1_fixed_um": [INT1_W, INT1_H],
                        "note": "r_max/routing-frac are [P] sensitivities, "
                                "declare per study; never default silently"},
        "overhead_budget": {
            "routing_fraction_E": 0.25, "ota_multiplier_E": 3.25,
            "interface_sep_um_M_deck": {"equipotential": 0.6,
                                        "diff_potential": [1.4, 1.7],
                                        "dnwell_diff": 5.42},
            "tap_pitch_um_M_deck": [15, 20],
            "latchup_manual": {"value": None, "label": "U"}},
        "adders": {k: {"area_kum2_E": list(v), "approved": False,
                       "selected": False,
                       "placement_options": ["A_in_slice", "B_annex_EW",
                                             "C_annex_north", "D_over_block"]}
                   for k, v in ADDERS.items()},
        "matching": {"dummy_fingers_each_end": {"value": None, "label": "U"},
                     "cap_dummy_sharing_default": False,
                     "channel_orientation_identical_P": True},
        "abstain_when": ["r_max or routing-frac undeclared",
                         "[U] rule value needed for a number",
                         "adder selected without approval flag",
                         "shelf infeasible at declared hu/r_max"],
        "evidence_required": ["drawn blocks O6 (bandgap/comp/switches first)",
                              "signed baseline D1-D4", "DRC/LVS/PEX when "
                              "layout gate opens", "extracted nb star R/C"],
    }

def summary():
    totals = {"R0": R0,
              "R0+AZ_CDS": (R0 + 9, R0 + 15),
              "R0+pingpong": (R0 + 30, R0 + 50),
              "moderate_stack_on_R0_E": (348.89, 361.89)}  # offline4
    return {
        "label": "OFFLINE5_LAYOUT_NO_FIT_NO_LIVE",
        "trade_R0": trade(R0),
        "trade_R0_plus_AZ_hi": trade(R0 + 15),
        "trade_R0_plus_pingpong_hi": trade(R0 + 50),
        "trade_moderate_hi_E": trade(361.89),
        "iso_curve_R0": iso_curve(R0),
        "shelf_at_Hu180": {f"r{r}": shelf(HU0, r) for r in (2, 3, 4, 6, None)},
        "shelf_routing_frac_Hu180_r4": {f"f{f}": shelf(HU0, 4.0, f)
                                        for f in (0.0, 0.5, 1.0)},
        "shelf_grid": shelf_grid(),
        "height_growth_effectiveness": {f"r{r}": height_growth_effectiveness(r)
                                        for r in (3, 4, 6, None)},
        "required_hu_shelf": {f"r{r}": required_hu_shelf(r)
                              for r in (3, 4, 6, None)},
        "overhead": overhead_sensitivity(),
        "guard": guard_sensitivity(),
        "dummy_fingers_P": dummy_finger_overhead(),
        "adder_placement": {k: adder_placement(k) for k in ADDERS},
        "clock_power": clock_power(),
        "constraints_example_violations": validate_constraints(example_constraints()),
        "fails_retained": ["REG C05 MC FAIL", "fnoicor=1 FAIL", "20mV FAIL",
                           "AZ FAIL retained", "AFE fit unproven"],
        "gates": ["adoption HOLD", "B177 NOT approved",
                  "branch-chop 170+32 NOT approved", "flicker/freeze/"
                  "KLayout/RD-012/3h untouched", "0 live/ngspice/MC"],
    }

if __name__ == "__main__":
    print(json.dumps(summary(), indent=1))
