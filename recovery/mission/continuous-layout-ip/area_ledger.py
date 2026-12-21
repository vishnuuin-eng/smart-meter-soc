#!/usr/bin/env python3
"""Analytic AFE-strip area ledger + coordinate sketch (offline prep only).

NO FIT CLAIM. This is arithmetic on planning ranges carried from
continuous-prep/C5_OTA_BIAS_LAYOUT_PLAN.md, continuous-c7c8/P4 and
continuous-next-physical/AFE_AREA_REDUCTION.md. No layout is drawn,
no DRC/LVS/PEX is run, gate area != layout area, and every block
range is an estimate [E] or unknown [U] unless labelled [M].

Coordinate sketch method (deliberately crude, stated so it can be
audited): each placed block is a rectangle of height = usable strip
height (180 um [E]) except Int1 cap arrays, which use their drawn
154x156 um footprint [M]. Width = area / height, i.e. the *minimum*
width the block could occupy if it used the full usable height.
Blocks are shelved left-to-right from the keepout west edge, shared
blocks first, then channel V/I/N. Anything crossing the east edge is
reported as overflow, not squeezed. Routing/guard overhead is an
area line only (it has no rectangle). A sketch that "fits" under
this method would still not be a floorplan; this one does not fit
at nominal, which is the point of reporting it.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field

# --- Frame [M] -------------------------------------------------------------
KEEPOUT = {"x0": 380.0, "y0": 380.0, "x1": 2030.0, "y1": 580.0}  # um
USABLE_HEIGHT_UM = 180.0  # [E] 200 um strip less guard/rails
RESERVE_TARGET_MM2 = 0.297  # [P] keepout less 10% ECO/routing reserve
STATED_ROLLUP_MM2 = {"low": 0.31, "nominal": 0.36, "high": 0.42}  # [E] P4/C5 ("mid")


@dataclass(frozen=True)
class Block:
    name: str
    group: str  # shared | ch (per-channel, x3) | overhead
    low_kum2: float
    high_kum2: float
    label: str  # M/E/U provenance of the range
    source: str
    count: int = 1
    fixed_w_um: float | None = None  # drawn footprint, if known [M]
    fixed_h_um: float | None = None

    def area_kum2(self, scenario: str) -> float:
        if scenario == "low":
            return self.low_kum2 * self.count
        if scenario == "high":
            return self.high_kum2 * self.count
        if scenario == "nominal":
            return 0.5 * (self.low_kum2 + self.high_kum2) * self.count
        raise ValueError(f"unknown scenario {scenario!r}")


# Per-channel blocks carry per-channel area and count=3; OTA line is the
# 6-OTA total split as 2 per channel so the sketch groups by channel.
BLOCKS: list[Block] = [
    Block("bandgap+reference", "shared", 75.0, 75.0, "U",
          "C5/P4 single estimate, no layout"),
    Block("bias_gen+replica/regulated incr.", "shared", 2.0, 20.0, "E",
          "C5; resistor inclusion ambiguous (see REPORT)"),
    Block("decap supply+bias local", "shared", 18.0, 30.0, "E",
          "C5; Cnb part of REG noise result, not free to delete"),
    Block("Int1 cap array", "ch", 24.0, 24.0, "M",
          "154x156 um drawn array per channel", count=3,
          fixed_w_um=154.0, fixed_h_um=156.0),
    Block("Int2 cap array", "ch", 6.0, 12.0, "E",
          "C5 scaled unit; PCell regen required", count=3),
    Block("OTA x2 (Int1+Int2)", "ch", 56.0 / 3, 90.0 / 3, "E",
          "6x F5 gate 3766 um2 ea [M] x2.5-4 multiplier [E]", count=3),
    Block("comparator", "ch", 10.0 / 3, 20.0 / 3, "U",
          "C5 gate area unknown", count=3),
    Block("switches+level shifters D-27", "ch", 10.0 / 3, 30.0 / 3, "E",
          "C5 undesigned", count=3),
]

ROUTING_FRACTION = {"low": 0.20, "nominal": 0.25, "high": 0.30}  # [E] of subtotal

# Area-reduction stacks from AFE_AREA_REDUCTION.md section 3 [E],
# and unapproved flicker-architecture adders [E]. Inputs, not results.
SAVING_STACKS_KUM2 = {
    "conservative": (22.0, 31.0),
    "moderate": (35.0, 48.0),
    "aggressive_350ohm_baseline_only": (60.0, 95.0),
}
UNAPPROVED_ADDERS_KUM2 = {
    "AZ/CDS (AZ60 proposal NOT approved)": (9.0, 15.0),
    "ping-pong": (30.0, 50.0),
}


def keepout_area_mm2() -> float:
    return (KEEPOUT["x1"] - KEEPOUT["x0"]) * (KEEPOUT["y1"] - KEEPOUT["y0"]) / 1e6


def ledger(scenario: str, routing_overlap: float = 0.0) -> dict:
    """Area roll-up for one scenario.

    routing_overlap in [0,1]: fraction of the routing/guard line
    assumed already inside the 2.5-4x OTA layout multiplier (which
    itself claims to cover dummies/guard/routing). 0 = raw sum.
    """
    if not 0.0 <= routing_overlap <= 1.0:
        raise ValueError("routing_overlap must be in [0, 1]")
    rows = [{"name": b.name, "group": b.group, "label": b.label,
             "area_kum2": round(b.area_kum2(scenario), 2),
             "source": b.source} for b in BLOCKS]
    subtotal = sum(r["area_kum2"] for r in rows)
    routing = ROUTING_FRACTION[scenario] * subtotal * (1.0 - routing_overlap)
    total = subtotal + routing
    return {
        "scenario": scenario,
        "routing_overlap_assumed": routing_overlap,
        "rows": rows,
        "subtotal_kum2": round(subtotal, 2),
        "routing_guard_kum2": round(routing, 2),
        "total_kum2": round(total, 2),
        "total_mm2": round(total / 1000.0, 4),
        "keepout_mm2": keepout_area_mm2(),
        "gap_vs_keepout_kum2": round(total - keepout_area_mm2() * 1000, 2),
        "gap_vs_reserve_target_kum2": round(total - RESERVE_TARGET_MM2 * 1000, 2),
        "stated_rollup_mm2": STATED_ROLLUP_MM2[scenario],
        "delta_vs_stated_rollup_kum2": round(
            total - STATED_ROLLUP_MM2[scenario] * 1000, 2),
        "fit_claimed": False,
    }


@dataclass
class Rect:
    name: str
    x0: float
    y0: float
    x1: float
    y1: float
    overflow_um: float = 0.0

    @property
    def w(self) -> float:
        return self.x1 - self.x0

    @property
    def h(self) -> float:
        return self.y1 - self.y0


def coordinate_sketch(scenario: str = "nominal") -> dict:
    """Shelf sketch: shared blocks, then ch V, I, N. See module docstring."""
    y_base = KEEPOUT["y0"] + (200.0 - USABLE_HEIGHT_UM) / 2  # 390 um
    x = KEEPOUT["x0"]
    rects: list[Rect] = []

    def place(name: str, area_kum2: float,
              fixed_w: float | None, fixed_h: float | None) -> None:
        nonlocal x
        h = fixed_h if fixed_h else USABLE_HEIGHT_UM
        w = fixed_w if fixed_w else area_kum2 * 1000.0 / h
        r = Rect(name, x, y_base, x + w, y_base + h)
        r.overflow_um = max(0.0, r.x1 - KEEPOUT["x1"])
        rects.append(r)
        x = r.x1

    for b in BLOCKS:
        if b.group == "shared":
            place(b.name, b.area_kum2(scenario), None, None)
    for ch in ("V", "I", "N"):
        for b in BLOCKS:
            if b.group == "ch":
                per = b.area_kum2(scenario) / b.count
                place(f"ch-{ch} {b.name}", per, b.fixed_w_um, b.fixed_h_um)

    overlaps = []
    for i, a in enumerate(rects):
        for b in rects[i + 1:]:
            if a.x0 < b.x1 and b.x0 < a.x1 and a.y0 < b.y1 and b.y0 < a.y1:
                overlaps.append([a.name, b.name])
    return {
        "scenario": scenario,
        "method": "min-width shelf at usable height; Int1 at drawn 154x156 um",
        "keepout_um": KEEPOUT,
        "usable_y_um": [y_base, y_base + USABLE_HEIGHT_UM],
        "rects": [{"name": r.name, "x0": round(r.x0, 1), "y0": round(r.y0, 1),
                   "x1": round(r.x1, 1), "y1": round(r.y1, 1),
                   "w_um": round(r.w, 1), "h_um": round(r.h, 1),
                   "overflow_um": round(r.overflow_um, 1)} for r in rects],
        "total_shelf_width_um": round(x - KEEPOUT["x0"], 1),
        "strip_width_um": KEEPOUT["x1"] - KEEPOUT["x0"],
        "east_overflow_um": round(max(0.0, x - KEEPOUT["x1"]), 1),
        "overlaps": overlaps,
        "routing_guard_placed": False,
        "fit_claimed": False,
    }


def stacks_vs_gaps() -> dict:
    """Do the documented saving stacks close the documented gaps? [E]"""
    out = {}
    for scen in ("low", "nominal", "high"):
        gap = ledger(scen)["gap_vs_keepout_kum2"]
        reserve_gap = ledger(scen)["gap_vs_reserve_target_kum2"]
        out[scen] = {
            "gap_vs_keepout_kum2": gap,
            "gap_vs_reserve_kum2": reserve_gap,
            "stacks": {
                name: {
                    "saving_kum2": list(rng),
                    "closes_keepout_gap": rng[0] >= gap,
                    "closes_reserve_gap": rng[0] >= reserve_gap,
                } for name, rng in SAVING_STACKS_KUM2.items()
            },
        }
    out["unapproved_adders_kum2"] = {
        k: list(v) for k, v in UNAPPROVED_ADDERS_KUM2.items()}
    return out


def main() -> None:
    results = {
        "status": "offline analytic prep; NO FIT CLAIM; no layout drawn",
        "context": "smart a0eaeda / AEIC 6daca23 (per task); "
                   "REG248/AZ60/blind18 proposals NOT approved, no live run",
        "keepout_mm2": keepout_area_mm2(),
        "ledgers": {s: ledger(s) for s in ("low", "nominal", "high")},
        "nominal_routing_overlap_sensitivity": {
            str(f): ledger("nominal", routing_overlap=f)["total_mm2"]
            for f in (0.0, 0.5, 1.0)},
        "sketch_nominal": coordinate_sketch("nominal"),
        "sketch_low": coordinate_sketch("low"),
        "stacks_vs_gaps": stacks_vs_gaps(),
        "findings": [
            "Sum-of-midpoints nominal total exceeds the stated 0.36 mm2 "
            "mid roll-up; baseline restatement required before any "
            "saving is subtracted (AFE_AREA_REDUCTION section 1).",
            "Nominal min-width shelf overflows the strip east edge "
            "before routing/guard area is placed at all.",
            "Even the low scenario only fits if every [U]/undesigned "
            "block lands at its low end simultaneously.",
        ],
    }
    with open("results.json", "w") as fh:
        json.dump(results, fh, indent=2)
    for s in ("low", "nominal", "high"):
        led = results["ledgers"][s]
        print(f"{s:8s} subtotal {led['subtotal_kum2']:7.1f} + routing "
              f"{led['routing_guard_kum2']:6.1f} = {led['total_mm2']:.3f} mm2 "
              f"(stated {led['stated_rollup_mm2']:.2f}, "
              f"gap vs keepout {led['gap_vs_keepout_kum2']:+.1f} kum2)")
    sk = results["sketch_nominal"]
    print(f"nominal shelf width {sk['total_shelf_width_um']} um vs strip "
          f"{sk['strip_width_um']} um -> overflow {sk['east_overflow_um']} um "
          f"(routing/guard not placed); fit claimed: {sk['fit_claimed']}")


if __name__ == "__main__":
    main()
