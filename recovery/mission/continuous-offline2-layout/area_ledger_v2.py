#!/usr/bin/env python3
"""AFE area ledger v2 -- unambiguous baseline restatement (offline only).

NO FIT CLAIM. No layout drawn, no DRC/LVS/PEX, no live run, nothing
adopted. Context per task: smart f2a62ec, AEIC 4f0782b; cold247/257
and MC203 proposals NOT approved (no budget spent or repurposed);
gates retained: adoption, flicker, freeze, KLayout, RD-012, 3-hourly
job (paused).

Supersedes nothing in ../continuous-layout-ip/area_ledger.py (v1);
v2 differs only in accounting explicitness and two exact-arithmetic
corrections, both itemised in `v1_reconciliation()`:
  * Int1: drawn 154x156 um = 24.024 kum2/ch (v1 rounded to 24.0).
  * OTA: 6 x 3766 um2 gate [M] x multiplier 2.5/3.25/4.0 [E]
    = 56.49/73.44/90.38 kum2 (v1 used rounded 56/73/90).
Every other input range is carried unchanged from v1 / C5 / P4 /
AFE_AREA_REDUCTION.md. Labels: [M] measured/file-verified,
[E] estimate, [P] proposal/sensitivity, [U] unknown.

Baseline definition (the point of v2). Reference baseline R0 is
defined, not discovered: the eight rows in BLOCKS at the stated
scenario value, PLUS the routing/guard line, with routing overlap
= 0 (disjoint: no square micrometre counted in both a block row
and the routing/guard line). Any other reading of the historical
0.31-0.42 mm2 roll-up is a named variant delta against R0
(`baseline_variants()`), never a silent redefinition. In
particular the historical stated mid (~0.36 mm2) is NOT R0 nominal;
`stated_mid_reconciliations()` shows three mutually exclusive
assumptions that would each reproduce it, so the roll-up alone
cannot identify which was meant.

What each row includes/excludes is in Block.includes / .excludes.
Items with no row at all are in EXCLUDED_NO_ROW with area None:
they are excluded from every total in this file, and no total here
may be quoted as a complete AFE/product area while they are open.
"""
from __future__ import annotations

import json
from dataclasses import dataclass

# --- Frame [M]/[E]/[P] -------------------------------------------------------
KEEPOUT = {"x0": 380.0, "y0": 380.0, "x1": 2030.0, "y1": 580.0}  # um [M]
USABLE_HEIGHT_UM = 180.0       # [E] 200 um strip less guard/rails
RESERVE_FRACTION = 0.10        # [P] ECO/routing reserve target
STATED_ROLLUP_MM2 = {"low": 0.31, "nominal": 0.36, "high": 0.42}  # [E] historical
OTA_GATE_KUM2 = 6 * 3766 / 1000.0        # 22.596 [M arithmetic]
OTA_MULTIPLIER = {"low": 2.5, "nominal": 3.25, "high": 4.0}  # [E]
INT1_DRAWN_KUM2_PER_CH = 154.0 * 156.0 / 1000.0  # 24.024 [M footprint]


@dataclass(frozen=True)
class Block:
    name: str
    group: str            # shared (x1) | ch (per-channel area, count=3)
    low_kum2: float       # per instance if group == "ch"
    high_kum2: float
    label: str            # M/E/U provenance of the range
    source: str
    includes: str
    excludes: str
    count: int = 1
    fixed_w_um: float | None = None
    fixed_h_um: float | None = None

    def area_kum2(self, scenario: str) -> float:
        """Total for all instances. Nominal = midpoint, except OTA
        whose nominal is gate x 3.25 (midpoint of multiplier)."""
        if self.name.startswith("OTA"):
            return OTA_GATE_KUM2 * OTA_MULTIPLIER[scenario]
        if scenario == "low":
            return self.low_kum2 * self.count
        if scenario == "high":
            return self.high_kum2 * self.count
        if scenario == "nominal":
            return 0.5 * (self.low_kum2 + self.high_kum2) * self.count
        raise ValueError(f"unknown scenario {scenario!r}")


BLOCKS: list[Block] = [
    Block("bandgap+reference", "shared", 75.0, 75.0, "U",
          "C5/P4 single point estimate, no layout, NO RANGE STATED",
          "assumed: PNP array, servo OTA, resistor network, guard",
          "trim DAC/OTP interface, Vref distribution buffers, decap "
          "(decap row), startup/POR (no row) -- all [U] whether inside 75"),
    Block("bias_gen+replica/regulated incr.", "shared", 2.0, 20.0, "E",
          "C5; contents ambiguous in source (see baseline_variants)",
          "assumed: shared bias_gen devices + replica/regulated increment",
          "Rnb/Rpb resistor pair UNLESS variant says included; per-OTA "
          "local decap (decap row); nb/pb star routing (routing line)"),
    Block("decap supply+bias local", "shared", 18.0, 30.0, "E",
          "C5 (supply ~18 + bias local 1-5 pF/OTA)",
          "supply decap + per-OTA nb/pb local decap capacitance area",
          "decap under routing channels (would be overlap, O3/O5); "
          "MIM vs MOS type [U]"),
    Block("Int1 cap array", "ch", INT1_DRAWN_KUM2_PER_CH,
          INT1_DRAWN_KUM2_PER_CH, "M",
          "154x156 um drawn array per channel, DRC/LVS/PEX nominal",
          "functional Cs/Cf units + common-centroid dummy ring (12-unit "
          "tied ring) inside drawn footprint",
          "inter-array guard/separation (routing line); dummy sharing "
          "saving O2 not taken", count=3),
    Block("Int2 cap array", "ch", 6.0, 12.0, "E",
          "C5 scaled unit; PCell regen required, not drawn",
          "assumed: functional units + own dummy ring",
          "shared Int1+Int2 dummy ring saving O2(b) not taken", count=3),
    Block("OTA x2 (Int1+Int2)", "ch", 56.49 / 3, 90.384 / 3, "E",
          "6x F5 gate 3766 um2 ea [M] x 2.5-4.0 layout multiplier [E]",
          "gate area + multiplier allowance claimed to cover dummies, "
          "wells, spacing, local interconnect/guard inside OTA cell",
          "shared bias_gen (bias row); cap arrays; comparator; "
          "inter-block routing/guard (routing line, unless overlap "
          "variant explicitly double-counts part of multiplier)", count=3),
    Block("comparator", "ch", 10.0 / 3, 20.0 / 3, "U",
          "C5; gate area unknown, not laid out",
          "assumed: comparator core per channel",
          "preamp/latch split, offset trim, kickback isolation [U]", count=3),
    Block("switches+level shifters D-27", "ch", 10.0 / 3, 30.0 / 3, "E",
          "C5; undesigned (D-27)",
          "assumed: sampling/DAC switches + level shifters per channel",
          "phi1/phi2 clock generation + distribution (no row, [U]); "
          "AZ/CDS or chop switches (excluded adder, flicker-gated)", count=3),
]

ROUTING_FRACTION = {"low": 0.20, "nominal": 0.25, "high": 0.30}  # [E] of subtotal
ROUTING_INCLUDES = ("inter-block routing channels, substrate guard ring(s), "
                    "well separation, star nb/pb + shielded phi trunks, "
                    "channel-slice separation")
ROUTING_EXCLUDES = ("intra-cell interconnect/dummies already inside OTA "
                    "multiplier or drawn cap footprint -- counting those "
                    "again is exactly the overlap variant, capped in "
                    "overlap_scenarios()")

# No row in any total. area None = [U], never zero-by-default.
EXCLUDED_NO_ROW = [
    {"item": "AZ/CDS flicker architecture", "area_kum2": (9.0, 15.0),
     "label": "E", "gate": "flicker policy + AZ60-class budget NOT approved"},
    {"item": "ping-pong / branch-chop alternative", "area_kum2": (30.0, 50.0),
     "label": "E", "gate": "flicker policy; mutually exclusive w/ AZ/CDS"},
    {"item": "ESD/pad/IO ring (GF180 product pins)", "area_kum2": None,
     "label": "U", "gate": "MFG/pinout; TT pads do not transfer"},
    {"item": "POR/LDO/PSU interface", "area_kum2": None, "label": "U",
     "gate": "MFG; may sit outside AFE keepout -- undecided"},
    {"item": "test/trim access, OTP/key provisioning", "area_kum2": None,
     "label": "U", "gate": "security/manufacturing contracts"},
    {"item": "phi clock generation + distribution drivers",
     "area_kum2": None, "label": "U",
     "gate": "D-27/clock design; distribution trunks in routing line"},
    {"item": "input mux/protection, Vref buffers", "area_kum2": None,
     "label": "U", "gate": "AFE integration design"},
    {"item": "digital, SRAM, relay/LCD drivers", "area_kum2": None,
     "label": "U", "gate": "outside south keepout by floorplan intent [P]"},
]

# Saving stacks / adders carried from AFE_AREA_REDUCTION.md s3 [E].
# Inputs only; subtracting any stack requires naming the baseline
# variant it is subtracted from (see REPORT).
SAVING_STACKS_KUM2 = {
    "conservative": (22.0, 31.0),
    "moderate": (35.0, 48.0),
    "aggressive_350ohm_baseline_only": (60.0, 95.0),
}


def keepout_area_kum2() -> float:
    return (KEEPOUT["x1"] - KEEPOUT["x0"]) * (KEEPOUT["y1"] - KEEPOUT["y0"]) / 1000.0


def usable_area_kum2() -> float:
    return (KEEPOUT["x1"] - KEEPOUT["x0"]) * USABLE_HEIGHT_UM / 1000.0


def reserve_target_kum2() -> float:
    return keepout_area_kum2() * (1.0 - RESERVE_FRACTION)


def ledger(scenario: str, routing_overlap_fraction: float = 0.0,
           extra_kum2: float = 0.0) -> dict:
    """R0 roll-up. routing_overlap_fraction = fraction of the
    routing/guard line assumed already inside block rows (chiefly
    the OTA multiplier). 0.0 is the defined reference baseline."""
    if scenario not in ROUTING_FRACTION:
        raise ValueError(f"unknown scenario {scenario!r}")
    if not 0.0 <= routing_overlap_fraction <= 1.0:
        raise ValueError("routing_overlap_fraction must be in [0, 1]")
    rows = [{"name": b.name, "group": b.group, "label": b.label,
             "count": b.count, "area_kum2": round(b.area_kum2(scenario), 3),
             "includes": b.includes, "excludes": b.excludes,
             "source": b.source} for b in BLOCKS]
    subtotal = sum(r["area_kum2"] for r in rows)
    routing_gross = ROUTING_FRACTION[scenario] * subtotal
    overlap = routing_overlap_fraction * routing_gross
    total = subtotal + routing_gross - overlap + extra_kum2
    return {
        "scenario": scenario,
        "baseline": "R0 disjoint" if routing_overlap_fraction == 0
                    and extra_kum2 == 0 else "R0 variant (see fields)",
        "routing_overlap_fraction": routing_overlap_fraction,
        "extra_kum2": extra_kum2,
        "rows": rows,
        "subtotal_kum2": round(subtotal, 2),
        "routing_guard_gross_kum2": round(routing_gross, 2),
        "routing_overlap_kum2": round(overlap, 2),
        "routing_guard_net_kum2": round(routing_gross - overlap, 2),
        "total_kum2": round(total, 2),
        "total_mm2": round(total / 1000.0, 4),
        "keepout_kum2": keepout_area_kum2(),
        "usable_strip_kum2": usable_area_kum2(),
        "reserve_target_kum2": reserve_target_kum2(),
        "gap_vs_keepout_kum2": round(total - keepout_area_kum2(), 2),
        "gap_vs_usable_kum2": round(total - usable_area_kum2(), 2),
        "gap_vs_reserve_kum2": round(total - reserve_target_kum2(), 2),
        "stated_rollup_mm2": STATED_ROLLUP_MM2[scenario],
        "delta_vs_stated_kum2": round(total - STATED_ROLLUP_MM2[scenario] * 1000, 2),
        "excluded_no_row_items": len(EXCLUDED_NO_ROW),
        "fit_claimed": False,
    }


def ota_multiplier_allowance_kum2(scenario: str) -> float:
    """Non-gate area inside the OTA row: the absolute ceiling on
    routing overlap attributable to the OTA multiplier, before
    subtracting OTA dummies/wells/spacing/local interconnect,
    which must also live in this allowance."""
    return OTA_GATE_KUM2 * (OTA_MULTIPLIER[scenario] - 1.0)


def overlap_scenarios(scenario: str = "nominal") -> dict:
    """Routing-overlap scenarios with plausibility caps.

    Overlap can only be area that is genuinely in both a block row
    and the routing line. The only block rows that claim routing/
    guard content are the OTA multiplier (allowance above) and the
    drawn Int1 footprint (dummy ring inside 154x156). Overlap
    beyond the OTA allowance therefore requires naming another
    row's double-counted content; overlap = 100% of the routing
    line is arithmetic only, not a physical scenario.
    """
    base = ledger(scenario)
    gross = base["routing_guard_gross_kum2"]
    allowance = ota_multiplier_allowance_kum2(scenario)
    out = {}
    for name, frac in [("OVL-0 disjoint (R0)", 0.0),
                       ("OVL-25", 0.25), ("OVL-45 stated-mid-like", 0.45),
                       ("OVL-50", 0.50), ("OVL-100 arithmetic bound", 1.0)]:
        led = ledger(scenario, routing_overlap_fraction=frac)
        out[name] = {
            "overlap_fraction_of_routing": frac,
            "overlap_kum2": led["routing_overlap_kum2"],
            "total_kum2": led["total_kum2"],
            "total_mm2": led["total_mm2"],
            "gap_vs_keepout_kum2": led["gap_vs_keepout_kum2"],
            "overlap_as_fraction_of_ota_allowance":
                round(led["routing_overlap_kum2"] / allowance, 3),
            "within_ota_allowance_ceiling":
                led["routing_overlap_kum2"] <= allowance,
        }
    out["_caps"] = {
        "ota_multiplier_allowance_kum2": round(allowance, 2),
        "routing_gross_kum2": gross,
        "max_overlap_fraction_within_ota_ceiling": round(allowance / gross, 3),
        "note": "ceiling, not estimate: OTA dummies/wells/spacing/local "
                "interconnect also consume the allowance, so defensible "
                "overlap is strictly below the ceiling by an [U] amount",
    }
    return out


def stated_mid_reconciliations() -> dict:
    """Three mutually exclusive single-assumption changes to R0
    nominal that each reproduce the historical stated mid 360 kum2.
    The stated roll-up cannot distinguish them => it is not a
    baseline until one is adopted in writing."""
    nom = ledger("nominal")
    sub, gross, total = (nom["subtotal_kum2"],
                         nom["routing_guard_gross_kum2"], nom["total_kum2"])
    delta = total - 360.0
    return {
        "r0_nominal_total_kum2": total,
        "stated_mid_kum2": 360.0,
        "delta_kum2": round(delta, 2),
        "A_routing_overlap_only": {
            "required_overlap_fraction": round(delta / gross, 3),
            "required_overlap_kum2": round(delta, 2),
            "as_fraction_of_ota_allowance": round(
                delta / ota_multiplier_allowance_kum2("nominal"), 3)},
        "B_routing_fraction_only": {
            "required_routing_fraction_of_subtotal":
                round((360.0 - sub) / sub, 3),
            "vs_assumed": ROUTING_FRACTION["nominal"]},
        "C_subtotal_only_correlated_low": {
            "required_subtotal_kum2": round(360.0 / 1.25, 2),
            "reduction_from_midpoints_kum2": round(sub - 360.0 / 1.25, 2),
            "note": "every [U]/undesigned row lands below midpoint "
                    "simultaneously; bandgap alone at -29 kum2 would do it"},
    }


def baseline_variants(scenario: str = "nominal") -> dict:
    """Resistor/bias-content variants as deltas against R0.

    R0's bias row (2-20, nominal 11) does not state whether the
    Rnb/Rpb pair is inside it. Physical totals differ by reading:
      included  -> pair already paid, delta 0
      excluded  -> pair must be added on top of R0
    REG deletes the pair but adds +633 um2 gate once [M]
    (+1.6-2.5 kum2 layout [E]); whether that increment is already
    inside R0's bias row is likewise unstated, hence both readings.
    Adoption of F5/REG is owner-gated; these are accounting
    variants, not a recommendation.
    """
    base = ledger(scenario)["total_kum2"]
    variants = {
        "R0 as defined (bias contents as-is, overlap 0)": (0.0, 0.0),
        "F5 + ppolyf_u_1k pair, pair INCLUDED in bias row": (0.0, 0.0),
        "F5 + ppolyf_u_1k pair, pair EXCLUDED from bias row": (4.0, 8.0),
        "F5 + ppolyf_u 350ohm pair, pair INCLUDED in bias row": (0.0, 0.0),
        "F5 + ppolyf_u 350ohm pair, pair EXCLUDED from bias row": (25.0, 50.0),
        "REG (pair deleted), replica incr. INCLUDED in bias row": (0.0, 0.0),
        "REG (pair deleted), replica incr. EXCLUDED from bias row": (1.6, 2.5),
    }
    return {name: {"delta_vs_r0_kum2": list(d),
                   "total_kum2": [round(base + d[0], 2), round(base + d[1], 2)],
                   "gap_vs_keepout_kum2": [round(base + d[0] - 330.0, 2),
                                           round(base + d[1] - 330.0, 2)]}
            for name, d in variants.items()}


def bandgap_sensitivity() -> dict:
    """Bandgap is a point [U] with no range: sensitivity, not range.
    +/-25/50% [P] applied to R0 nominal incl. 25% routing on delta."""
    out = {}
    for pct in (-0.50, -0.25, 0.0, 0.25, 0.50):
        delta = 75.0 * pct * 1.25
        led = ledger("nominal", extra_kum2=delta)
        out[f"{pct:+.0%}"] = {"bandgap_kum2": 75.0 * (1 + pct),
                              "total_kum2": led["total_kum2"],
                              "gap_vs_keepout_kum2": led["gap_vs_keepout_kum2"]}
    return out


# --- Floorplan variant geometry (min-width shelf, as v1) --------------------
def _block_widths(scenario: str) -> tuple[float, float]:
    """(shared width, per-channel width) at usable height; Int1 at
    drawn 154 um width (156 um height wastes 24 um of strip)."""
    shared = sum(b.area_kum2(scenario) for b in BLOCKS
                 if b.group == "shared") * 1000.0 / USABLE_HEIGHT_UM
    ch = 154.0 + sum(b.area_kum2(scenario) / b.count for b in BLOCKS
                     if b.group == "ch" and not b.name.startswith("Int1")
                     ) * 1000.0 / USABLE_HEIGHT_UM
    return shared, ch


def _bias_centre_offset_um(scenario: str) -> float:
    """Bias row centre measured from shared-block west edge, shelf
    order bandgap | bias | decap (v1 order)."""
    bg = BLOCKS[0].area_kum2(scenario) * 1000.0 / USABLE_HEIGHT_UM
    bias_w = BLOCKS[1].area_kum2(scenario) * 1000.0 / USABLE_HEIGHT_UM
    return bg + bias_w / 2.0


def _ota_centre_offset_um(scenario: str) -> float:
    """OTA-pair centre from channel-slice west edge, order
    Int1 | Int2 | OTA | comparator | switches."""
    w = 154.0
    for b in BLOCKS:
        if b.group == "ch" and b.name.startswith("Int2"):
            w += b.area_kum2(scenario) / b.count * 1000.0 / USABLE_HEIGHT_UM
        if b.group == "ch" and b.name.startswith("OTA"):
            w += b.area_kum2(scenario) / b.count * 1000.0 / USABLE_HEIGHT_UM / 2.0
    return w


def floorplan_variant(order: tuple[str, ...], scenario: str = "nominal") -> dict:
    """Shelf variant from a token order, e.g. ('S','V','I','N')
    west-shared or ('V','S','I','N') centre-shared. Placement
    cannot change total shelf width or overflow (same blocks);
    it changes bias-star lengths, channel adjacency (O2 dummy
    sharing opportunities), and slice contiguity/environment."""
    if sorted(order) != ["I", "N", "S", "V"]:
        raise ValueError("order must be a permutation of S,V,I,N")
    shared_w, ch_w = _block_widths(scenario)
    x = KEEPOUT["x0"]
    bias_x = None
    ota_x: dict[str, float] = {}
    spans: dict[str, tuple[float, float]] = {}
    for tok in order:
        w = shared_w if tok == "S" else ch_w
        spans[tok] = (round(x, 1), round(x + w, 1))
        if tok == "S":
            bias_x = x + _bias_centre_offset_um(scenario)
        else:
            ota_x[tok] = x + _ota_centre_offset_um(scenario)
        x += w
    star = {ch: round(abs(ota_x[ch] - bias_x), 1) for ch in "VIN"}
    adj_pairs = [(a, b) for a, b in zip(order, order[1:])
                 if a != "S" and b != "S"]
    total_w = x - KEEPOUT["x0"]
    routing_w = (ledger(scenario)["routing_guard_net_kum2"]
                 * 1000.0 / USABLE_HEIGHT_UM)
    return {
        "order": "-".join(order),
        "scenario": scenario,
        "spans_um": spans,
        "shared_width_um": round(shared_w, 1),
        "channel_width_um": round(ch_w, 1),
        "shelf_width_blocks_only_um": round(total_w, 1),
        "strip_width_um": KEEPOUT["x1"] - KEEPOUT["x0"],
        "east_overflow_blocks_only_um": round(
            max(0.0, total_w - (KEEPOUT["x1"] - KEEPOUT["x0"])), 1),
        "routing_shelf_width_if_in_strip_um": round(routing_w, 1),
        "east_overflow_if_routing_in_strip_um": round(
            max(0.0, total_w + routing_w - (KEEPOUT["x1"] - KEEPOUT["x0"])), 1),
        "bias_centre_x_um": round(bias_x, 1),
        "ota_centre_x_um": {k: round(v, 1) for k, v in ota_x.items()},
        "bias_star_length_um": star,
        "bias_star_max_um": max(star.values()),
        "bias_star_mean_um": round(sum(star.values()) / 3.0, 1),
        "bias_star_spread_um": round(max(star.values()) - min(star.values()), 1),
        "shared_channel_interfaces": sum(
            1 for a, b in zip(order, order[1:]) if (a == "S") != (b == "S")),
        "shelf_footprint_kum2": round(total_w * USABLE_HEIGHT_UM / 1000.0, 2),
        "packing_waste_kum2": round(
            total_w * USABLE_HEIGHT_UM / 1000.0
            - ledger(scenario)["subtotal_kum2"], 2),
        "channel_adjacencies_retained": len(adj_pairs),
        "channel_adjacencies_of_possible": 2,
        "channels_contiguous": len(adj_pairs) == 2,
        "routing_guard_placed": False,
        "fit_claimed": False,
    }


def keepout_renegotiation(scenario: str = "nominal",
                          routing_overlap_fraction: float = 0.0) -> dict:
    """O7 quantified: strip growth needed to house the R0 total.
    Two honest frames: (a) area in usable strip (180 um) -- the
    binding frame; (b) area in gross keepout (200 um) -- optimistic,
    assumes guard/rail band is usable. Width growth also grows the
    guard band, so height growth is more area-efficient. Reserve
    frame: total <= 90% of new keepout. Owner/freeze gate; this
    moves the constraint, it is not an AFE saving."""
    total = ledger(scenario, routing_overlap_fraction)["total_kum2"]
    w0 = KEEPOUT["x1"] - KEEPOUT["x0"]
    need_w_usable = total * 1000.0 / USABLE_HEIGHT_UM
    need_h_usable = total * 1000.0 / w0
    guard_band = 200.0 - USABLE_HEIGHT_UM
    return {
        "scenario": scenario,
        "routing_overlap_fraction": routing_overlap_fraction,
        "total_kum2": total,
        "width_growth_usable_frame": {
            "required_strip_width_um": round(need_w_usable, 1),
            "delta_width_um": round(max(0.0, need_w_usable - w0), 1),
            "delta_width_pct": round(max(0.0, need_w_usable - w0) / w0 * 100, 1),
            "new_keepout_kum2": round(need_w_usable * 200.0 / 1000.0, 1)},
        "height_growth_usable_frame": {
            "required_usable_height_um": round(need_h_usable, 1),
            "delta_usable_height_um": round(
                max(0.0, need_h_usable - USABLE_HEIGHT_UM), 1),
            "required_keepout_height_um": round(need_h_usable + guard_band, 1),
            "new_keepout_kum2": round(
                w0 * (need_h_usable + guard_band) / 1000.0, 1)},
        "reserve_frame": {
            "required_keepout_kum2": round(total / (1 - RESERVE_FRACTION), 1),
            "delta_keepout_kum2": round(
                total / (1 - RESERVE_FRACTION) - keepout_area_kum2(), 1)},
        "gross_area_frame_optimistic": {
            "required_strip_width_um": round(total * 1000.0 / 200.0, 1),
            "delta_width_um": round(max(0.0, total * 5.0 - w0), 1)},
        "fit_claimed": False,
    }


def v1_reconciliation() -> dict:
    """v2 nominal vs v1 nominal (396.25 kum2, results.json v1)."""
    return {
        "v1_nominal_total_kum2": 396.25,
        "v2_nominal_total_kum2": ledger("nominal")["total_kum2"],
        "delta_kum2": round(ledger("nominal")["total_kum2"] - 396.25, 2),
        "causes": [
            "Int1 24.0 -> 24.024 kum2/ch exact drawn footprint (+0.07)",
            "OTA 73.0 -> 73.44 kum2 exact gate x 3.25 (+0.44)",
            "routing 25% applied to corrected subtotal (+0.13)",
            "no input range, fraction, or scenario definition changed",
        ],
    }


def main() -> None:
    results = {
        "status": "offline analytic prep; NO FIT CLAIM; no layout drawn",
        "context": "smart f2a62ec / AEIC 4f0782b (per task); "
                   "cold247/257 + MC203 NOT approved; gates adoption/"
                   "flicker/freeze/KLayout/RD-012/3h retained",
        "fails_retained": [
            "fnoicor=1 SNDR approx 78.8 dB FAIL",
            "20 mV SNDR approx 67.9 dB FAIL",
            "REG W60 ss+V3.0 SC 503.6 uV > 500 uV FAIL",
            "DRT not converged to zero",
            "AFE fit in 0.33 mm2 keepout unproven",
        ],
        "baseline_R0_definition": "8 BLOCKS rows + routing/guard line, "
                                  "overlap 0 (disjoint); excluded items "
                                  "listed, area [U] never zero",
        "routing_includes": ROUTING_INCLUDES,
        "routing_excludes": ROUTING_EXCLUDES,
        "excluded_no_row": [
            {**e, "area_kum2": list(e["area_kum2"])
             if e["area_kum2"] else None} for e in EXCLUDED_NO_ROW],
        "ledgers_R0": {s: ledger(s) for s in ("low", "nominal", "high")},
        "overlap_scenarios_nominal": overlap_scenarios("nominal"),
        "stated_mid_reconciliations": stated_mid_reconciliations(),
        "baseline_variants_nominal": baseline_variants("nominal"),
        "bandgap_sensitivity_nominal": bandgap_sensitivity(),
        "floorplan_variants_nominal": {
            "west_shared_SVIN": floorplan_variant(("S", "V", "I", "N")),
            "centre_shared_VSIN": floorplan_variant(("V", "S", "I", "N")),
            "centre_shared_VISN": floorplan_variant(("V", "I", "S", "N")),
            "east_shared_VINS": floorplan_variant(("V", "I", "N", "S")),
        },
        "floorplan_variants_low": {
            "west_shared_SVIN": floorplan_variant(("S", "V", "I", "N"), "low"),
            "centre_shared_VSIN": floorplan_variant(("V", "S", "I", "N"), "low"),
        },
        "keepout_renegotiation": {
            s: keepout_renegotiation(s) for s in ("low", "nominal", "high")},
        "keepout_renegotiation_nominal_ovl45":
            keepout_renegotiation("nominal", 0.45),
        "saving_stacks_kum2_inputs_only": {
            k: list(v) for k, v in SAVING_STACKS_KUM2.items()},
        "v1_reconciliation": v1_reconciliation(),
    }
    with open("results.json", "w") as fh:
        json.dump(results, fh, indent=2)
    for s in ("low", "nominal", "high"):
        led = results["ledgers_R0"][s]
        print(f"R0 {s:8s} subtotal {led['subtotal_kum2']:7.2f} + routing "
              f"{led['routing_guard_net_kum2']:6.2f} = {led['total_kum2']:.2f} "
              f"kum2 ({led['total_mm2']:.4f} mm2) gap vs keepout "
              f"{led['gap_vs_keepout_kum2']:+.2f}")
    for name, v in results["floorplan_variants_nominal"].items():
        print(f"{name:22s} shelf {v['shelf_width_blocks_only_um']} um "
              f"overflow {v['east_overflow_blocks_only_um']} um "
              f"star max/mean/spread {v['bias_star_max_um']}/"
              f"{v['bias_star_mean_um']}/{v['bias_star_spread_um']} um "
              f"adjacencies {v['channel_adjacencies_retained']}/2")
    kr = results["keepout_renegotiation"]["nominal"]
    print(f"O7 nominal: +{kr['width_growth_usable_frame']['delta_width_um']} um "
          f"width or +{kr['height_growth_usable_frame']['delta_usable_height_um']} "
          f"um usable height; fit claimed: False")


if __name__ == "__main__":
    main()
