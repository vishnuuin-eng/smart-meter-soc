#!/usr/bin/env python3
"""MISSION002 workstream C: layout primitives + Cpg + ADC proposals (OFFLINE).

No live ngspice, no POR42/C35 execution, no push, no fit claim, no spec
weakening. Labels: [M] measured/record, [E] estimate, [S] scenario
arithmetic, [U] unknown/abstain. Geometry here is a rectangle model on
real GF180MCU GDS layer numbers (local PDK lyp/map); gen_geometry_klayout.py
emits it to GDS via KLayout batch and reads it back. Generated geometry is
NOT DRC/LVS/PEX/qualified -- those states are classified separately and
remain NOT_RUN for every primitive in this package.
"""
from __future__ import annotations
import json, math
from dataclasses import dataclass, field

# ---------------------------------------------------------------- layers
# GF180MCU gf180mcuD open_pdks 354ca965..., libs.tech/klayout/tech/
# gf180mcu.lyp + gf180mcu.map [M local PDK read 2026-12-22]
LAYERS = {  # name: (gds_layer, datatype)
    "COMP": (22, 0), "Nwell": (21, 0), "Poly2": (30, 0),
    "Pplus": (31, 0), "Nplus": (32, 0), "Contact": (33, 0),
    "Metal1": (34, 0), "Via1": (35, 0), "Metal2": (36, 0),
    "Metal3": (42, 0), "CAP_MK": (117, 5), "MOS_CAP_MK": (166, 5),
    "COMP_Dummy": (22, 4), "Metal1_Dummy": (34, 4),
}

@dataclass
class Rect:
    layer: str; x0: float; y0: float; x1: float; y1: float; tag: str = ""
    @property
    def w(self): return self.x1 - self.x0
    @property
    def h(self): return self.y1 - self.y0
    @property
    def area(self): return self.w * self.h
    @property
    def cx(self): return 0.5 * (self.x0 + self.x1)
    @property
    def cy(self): return 0.5 * (self.y0 + self.y1)

@dataclass
class Primitive:
    name: str
    purpose: str
    rects: list = field(default_factory=list)
    classification: dict = field(default_factory=lambda: {
        "conceptual": True, "generated_geometry": False,
        "internal_geometry_audit": False, "drc": "NOT_RUN",
        "lvs": "NOT_RUN", "pex": "NOT_RUN", "qualified": False,
        "fit_claimed": False})
    notes: list = field(default_factory=list)

    def bbox(self):
        return (min(r.x0 for r in self.rects), min(r.y0 for r in self.rects),
                max(r.x1 for r in self.rects), max(r.y1 for r in self.rects))
    def bbox_area_um2(self):
        x0, y0, x1, y1 = self.bbox(); return (x1 - x0) * (y1 - y0)
    def centroid(self, tag):
        rs = [r for r in self.rects if r.tag == tag]
        a = sum(r.area for r in rs)
        return (sum(r.area * r.cx for r in rs) / a,
                sum(r.area * r.cy for r in rs) / a) if a else None
    def count(self, tag=None, layer=None):
        return sum(1 for r in self.rects
                   if (tag is None or r.tag == tag)
                   and (layer is None or r.layer == layer))

def _guard_ring(p, x0, y0, x1, y1, w=1.0, tap_pitch=8.0, tag="guard"):
    """COMP+Pplus ring with Metal1 strap and periodic contacts [concept]."""
    for (a, b, c, d) in [(x0, y0, x1, y0 + w), (x0, y1 - w, x1, y1),
                         (x0, y0 + w, x0 + w, y1 - w), (x1 - w, y0 + w, x1, y1 - w)]:
        p.rects += [Rect("COMP", a, b, c, d, tag), Rect("Pplus", a, b, c, d, tag),
                    Rect("Metal1", a, b, c, d, tag + "_strap")]
    x = x0 + tap_pitch / 2
    while x < x1:
        p.rects += [Rect("Contact", x - .2, y0 + .3, x + .2, y0 + .7, tag + "_tap"),
                    Rect("Contact", x - .2, y1 - .7, x + .2, y1 - .3, tag + "_tap")]
        x += tap_pitch

def matched_pair_abba(n_fingers_each=4, fw=2.0, fl=10.0, pitch=4.0):
    """ABBA interdigitated matched pair + end dummies + guard ring.
    Finger = Poly2 over COMP stripe (abstract device, not a PCell)."""
    p = Primitive("matched_pair_abba",
                  "input-pair / mirror matching: ABBA interdigitation, "
                  "identical orientation, dummy fingers, guard ring")
    seq = []
    half = n_fingers_each // 2
    seq = ["A"] * half + ["B"] * n_fingers_each + ["A"] * half \
        if n_fingers_each % 2 == 0 else \
        [("A" if i % 2 == 0 else "B") for i in range(2 * n_fingers_each)]
    # ABBA blocks above give coincident x-centroids for even counts.
    x = 0.0
    p.rects.append(Rect("COMP", -pitch, -2, pitch * (len(seq) + 1), fl + 2, "active"))
    for i, t in enumerate(["D"] + seq + ["D"]):
        cx = i * pitch
        p.rects.append(Rect("Poly2", cx, 0, cx + fw, fl,
                            "dummy" if t == "D" else f"finger_{t}"))
        p.rects.append(Rect("Contact", cx + fw/2 - .2, -1.2, cx + fw/2 + .2, -.8,
                            "dummy_tie" if t == "D" else f"tie_{t}"))
    _guard_ring(p, -pitch - 3, -5, pitch * (len(seq) + 1) + 3, fl + 5)
    p.notes = ["centroid coincidence audited in x; y identical by construction",
               "dummy fingers tied (never floating); tie net = quiet rail [P]",
               "NOT a foundry PCell; finger W/L are placeholders [U]"]
    return p

def common_centroid_quad(rows=4, cols=4, unit=5.0, pitch=7.0):
    """2D common-centroid A/B array (PNP 1:8 / mirror ratio template)."""
    p = Primitive("common_centroid_quad",
                  "2D CC array: A/B centroids coincident, dummy ring")
    pat = [[("A" if (i + j) % 2 == 0 else "B") for j in range(cols)]
           for i in range(rows)]
    # checkerboard on even grid => both centroids at array centre
    for i in range(-1, rows + 1):
        for j in range(-1, cols + 1):
            x, y = j * pitch, i * pitch
            if 0 <= i < rows and 0 <= j < cols:
                t = pat[i][j]
                p.rects.append(Rect("COMP", x, y, x + unit, y + unit, f"unit_{t}"))
                p.rects.append(Rect("Metal1", x + 1, y + 1, x + unit - 1,
                                    y + unit - 1, f"strap_{t}"))
            else:
                p.rects.append(Rect("COMP_Dummy", x, y, x + unit, y + unit, "dummy"))
    _guard_ring(p, -pitch - 3, -pitch - 3, cols * pitch + 3, rows * pitch + 3)
    p.notes = ["ratio set by unit count A:B; gradient cancels to 1st order [E]",
               "strap resistance asymmetry NOT audited here [U] -> PEX gate"]
    return p

def cap_array_cc(unit_um=20.0, pitch=24.0):
    """Cs:Cf = 1:4 unit-cap CC array + dummy ring (Int2-class template).
    Unit plate Metal2 over Metal1 bottom plate + CAP_MK marker.
    NOTE: real Int1 array is drawn 154x156 um [M record]; this is a
    reusable template at placeholder unit size, not that array."""
    p = Primitive("cap_array_cc_1to4",
                  "unit-cap common-centroid array, ratio by count, dummy ring, "
                  "bottom-plate shielding")
    # 3x3 active: Cf at corners+edges (8 units would be 1:8); use 5-unit
    # cross+centre variant for 1:4 in 3x3 with 4 dummies in active field:
    layout = [["Cf", "D", "Cf"], ["D", "Cs", "D"], ["Cf", "D", "Cf"]]
    # Cs centroid = centre; Cf centroid = centre (corners) -> coincident.
    for i in range(-1, 4):
        for j in range(-1, 4):
            x, y = j * pitch, i * pitch
            t = layout[i][j] if 0 <= i < 3 and 0 <= j < 3 else "D"
            p.rects.append(Rect("Metal1", x, y, x + unit_um, y + unit_um,
                                "bottom_plate"))
            p.rects.append(Rect("Metal2", x + 1, y + 1, x + unit_um - 1,
                                y + unit_um - 1,
                                "dummy" if t == "D" else f"plate_{t}"))
            p.rects.append(Rect("CAP_MK", x, y, x + unit_um, y + unit_um, "marker"))
    p.notes = ["ratio = plate-area ratio 4:1 by count; fringe/bottom-plate "
               "parasitic ratio is a PEX question [U], cf Int1 PEX 1.99911 [M]",
               "bottom plate = shield/quiet net; top plate = sensitive node [P]"]
    return p

def shield_mesh(w=60.0, h=40.0, pitch=6.0, stripe=2.0):
    """Metal3 shield stripes over sensitive area + Metal2 orthogonal
    stripes (conceptual; slot/density rules NOT checked [U])."""
    p = Primitive("shield_mesh",
                  "clock/supply shielding over sensitive analog node area")
    x = 0.0
    while x < w:
        p.rects.append(Rect("Metal3", x, 0, min(x + stripe, w), h, "shield_m3"))
        x += pitch
    y = 0.0
    while y < h:
        p.rects.append(Rect("Metal2", 0, y, w, min(y + stripe, h), "shield_m2"))
        y += pitch
    _guard_ring(p, -3, -3, w + 3, h + 3)
    p.notes = ["shield tie = quiet analog ground, single-point [P]",
               "decap under phi routing couples clock noise (record) -> "
               "keep shield/decap placement out of phi corridors [P]"]
    return p

def dummy_tie_mesh(cols=6, rows=4, unit=5.0, pitch=7.0):
    """Dummy-unit field with tie mesh: every dummy strapped, mesh taps."""
    p = Primitive("dummy_tie_mesh",
                  "dummy fill with continuous tie mesh (no floating dummies)")
    for i in range(rows):
        for j in range(cols):
            x, y = j * pitch, i * pitch
            p.rects.append(Rect("COMP_Dummy", x, y, x + unit, y + unit, "dummy"))
            p.rects.append(Rect("Metal1_Dummy", x, y + unit/2 - .5,
                                x + unit, y + unit/2 + .5, "tie_mesh"))
        p.rects.append(Rect("Metal1", -2, i * pitch + unit/2 - .5,
                            cols * pitch, i * pitch + unit/2 + .5, "tie_rail"))
    p.notes = ["mesh R per dummy is [U] until extraction; single-point-tie "
               "and floating-dummy are negative tests in qual matrix"]
    return p

def all_primitives():
    return [matched_pair_abba(), common_centroid_quad(), cap_array_cc(),
            shield_mesh(), dummy_tie_mesh()]

def audit_primitive(p: Primitive) -> dict:
    """Internal geometry audit ONLY (centroids/counts/symmetry/bbox).
    This is not DRC: no PDK rule deck is run."""
    out = {"name": p.name, "purpose": p.purpose, "rects": len(p.rects),
           "bbox_um": [round(v, 2) for v in p.bbox()],
           "bbox_area_um2": round(p.bbox_area_um2(), 1),
           "classification": dict(p.classification), "notes": p.notes,
           "checks": {}}
    pairs = [("finger_A", "finger_B"), ("unit_A", "unit_B"),
             ("plate_Cs", "plate_Cf")]
    for a, b in pairs:
        ca, cb = p.centroid(a), p.centroid(b)
        if ca and cb:
            out["checks"][f"centroid_{a}_vs_{b}"] = {
                "a": [round(v, 3) for v in ca], "b": [round(v, 3) for v in cb],
                "delta_um": [round(ca[0] - cb[0], 6), round(ca[1] - cb[1], 6)],
                "coincident": abs(ca[0] - cb[0]) < 1e-9 and abs(ca[1] - cb[1]) < 1e-9}
    out["checks"]["dummy_count"] = p.count(tag="dummy")
    out["checks"]["guard_taps"] = p.count(tag="guard_tap")
    # self spacing sanity on same layer/tag groups (internal rule [S])
    out["classification"]["generated_geometry"] = True
    out["classification"]["internal_geometry_audit"] = True
    return out

# ---------------------------------------------------------------- area ledger
KEEPOUT_MM2 = 0.330
AFE = {"low": 0.3132, "nominal": 0.3962, "high": 0.4849}  # [M record/task]

def area_ledger(extra_kum2: dict | None = None) -> dict:
    """AFE ledger + optional adders. NO FIT CLAIM from estimates."""
    extra = extra_kum2 or {}
    rows = {}
    for scen, mm2 in AFE.items():
        add = sum(extra.values()) / 1000.0
        rows[scen] = {"afe_mm2": mm2, "adders_mm2": round(add, 4),
                      "total_mm2": round(mm2 + add, 4),
                      "gap_vs_keepout_kum2": round((mm2 + add - KEEPOUT_MM2) * 1000, 1),
                      "fit_claimed": False}
    return {"keepout_mm2": KEEPOUT_MM2, "scenarios": rows,
            "adders_kum2": extra,
            "statement": "nominal/high already overflow keepout before any "
                         "adder; low fits only if every block lands low "
                         "simultaneously. No fit claim."}

# ---------------------------------------------------------------- Cpg
# Densities from local PDK models [M]: sm141064_mim.ngspice c_cox
# (pF/um2 with c_length/c_width in um), magic cap defaults carea/cperi,
# sm141064.ngspice MOS-cap tanh coefficients (pF/um2), corner factors.
CAP_TYPES = {
    "mim_2f0": {"carea_fF_um2": 1.99, "cperi_fF_um": 0.2383,
                "corner": (0.90, 1.10), "vmax_v": 6.0,
                "source": "cap_mim_2f0fF model + magic cap_mim_2p0fF defaults "
                          "(5x5um val 54.516fF reproduces carea/cperi exactly)"},
    "mim_1f5": {"carea_fF_um2": 1.47, "cperi_fF_um": None,  # spice c_capsw unit-ambiguous [U]
                "corner": (0.845, 1.155), "vmax_v": 6.0,
                "source": "cap_mim_1f5fF c_cox=1.47e-3; perimeter term [U]"},
    "mim_1f0": {"carea_fF_um2": 0.987, "cperi_fF_um": None,
                "corner": (0.90, 1.10), "vmax_v": 20.0,
                "source": "cap_mim_1f0fF c_cox=0.987e-3; perimeter term [U]"},
    "mos_nmos_03v3": {"carea_fF_um2": 3.983, "cperi_fF_um": None,
                      "corner": (0.90, 1.10), "vmax_v": 3.3,
                      "source": "cap_nmos_03v3 tanh model, max at v(1,2)>=~1V, "
                                "collapses to ~0.025fF/um2 at v<=0"},
    "mos_pmos_03v3": {"carea_fF_um2": 3.958, "cperi_fF_um": None,
                      "corner": (0.90, 1.10), "vmax_v": 3.3,
                      "source": "cap_pmos_03v3 tanh model, max at v(1,2)<=-~1V"},
    "mos_nmos_03v3_b": {"carea_fF_um2": 3.991, "cperi_fF_um": None,
                        "corner": (0.90, 1.10), "vmax_v": 3.3,
                        "source": "cap_nmos_03v3_b (in Nwell) tanh model; "
                                  "3.24fF/um2 at v=0, gentler transition"},
}
MOS_TANH = {  # (cvar1,cvar2,cvar3,cvar4) pF/um2, sm141064.ngspice [M]
    "mos_nmos_03v3": (0.002003, 0.00198, 6.25, -3.9375),
    "mos_pmos_03v3": (0.001998, 0.00196, -6.25, -4.9375),
    "mos_nmos_03v3_b": (0.002458, 0.001533, 1.515152, 0.560606),
}

def mos_density_fF_um2(kind, v12):
    c1, c2, c3, c4 = MOS_TANH[kind]
    return 1000.0 * (c1 + c2 * math.tanh(c3 * v12 + c4))

def mos_charge_avg_density(kind, v_start, v_end, n=2000):
    """Charge-averaged density over a voltage swing: (1/dV) int C(V)dV [S].
    Relevant because Cpg sees pg ramp from ~vdd (Vsg~0) to final Vsg."""
    if v_end == v_start:
        return mos_density_fF_um2(kind, v_start)
    s = 0.0
    for i in range(n):
        v = v_start + (v_end - v_start) * (i + 0.5) / n
        s += mos_density_fF_um2(kind, v)
    return s / n

def cap_area_um2(c_pf, kind, overhead=1.25):
    """Drawn plate area for square cap incl perimeter term where known,
    times routing/guard overhead scenario [E]. Corner-worst = low corner."""
    d = CAP_TYPES[kind]
    c_ff = c_pf * 1000.0
    def solve(dens_scale):
        carea = d["carea_fF_um2"] * dens_scale
        cperi = (d["cperi_fF_um"] or 0.0) * dens_scale
        # carea*s^2 + cperi*4s - c = 0
        s = (-4 * cperi + math.sqrt(16 * cperi**2 + 4 * carea * c_ff)) / (2 * carea)
        return s * s
    return {"plate_um2_nominal": round(solve(1.0), 1),
            "plate_um2_low_corner": round(solve(d["corner"][0]), 1),
            "with_overhead_um2": round(solve(d["corner"][0]) * overhead, 1),
            "overhead_factor_E": overhead}

def cpg_table(values_pf=(0, 5, 10, 15, 20)):
    rows = []
    for c in values_pf:
        row = {"cpg_pf": c, "areas": {}}
        for kind in CAP_TYPES:
            row["areas"][kind] = cap_area_um2(c, kind) if c else {
                "plate_um2_nominal": 0, "plate_um2_low_corner": 0,
                "with_overhead_um2": 0, "overhead_factor_E": 1.25}
        rows.append(row)
    return rows

# Anchors [M record, continuous-autonomous-startup screen, NOT POR42]:
CPG_ANCHORS = {0: {"nb_typ_mv": 403.3, "nb_ss_mv": 395.0, "vref_peak_typ_v": 2.56},
               5: {"nb_typ_mv": 39.5, "nb_ss_mv": 43.9, "vref_peak_typ_v": 1.359},
               20: {"nb_typ_mv": 0.0, "nb_ss_mv": 0.7, "vref_peak_typ_v": 1.216}}

def cpg_screening_interp(c_pf):
    """[S] exponential interpolation between anchors ONLY to rank the
    proposal grid; NOT evidence, must not be quoted as a result."""
    # fit nb_typ = 403.3*exp(-c/C0) through 5pF anchor
    c0 = 5.0 / math.log(403.3 / 39.5)
    return {"cpg_pf": c_pf, "nb_typ_mv_S": round(403.3 * math.exp(-c_pf / c0), 2),
            "label": "S-interpolation, not measured"}

def cpg_qualification_proposal():
    """Deck matrix proposal. NOT executed (no C35/POR42)."""
    axes = {"cpg_pf": [0, 5, 10, 15, 20],
            "topology": ["AFE3", "all-six-feed"],
            "corner": ["tt", "ss", "ff"], "vdd_v": [3.0, 3.3, 3.6],
            "temp_c": [-40, 25, 125],
            "ramp": ["1us", "100us", "10ms"],
            "brownout": ["none", "dip_to_1.8V_10us", "dip_to_2.5V_100us",
                         "dip_to_0V_1ms_restart"]}
    full = 1
    for v in axes.values():
        full *= len(v)
    # staged reduction [P]: stage1 value-finding, stage2 corners on
    # smallest-passing + one step up, stage3 brownout/AC on finalist
    stage1 = 5 * 2 * 3 * 3          # C x topo x corner x ramp @3.3V/25C
    stage2 = 2 * 2 * 3 * 3 * 3 * 2  # 2 C values x topo x corner x V x T x ramp(1us,10ms)
    stage3 = 2 * 2 * 3 * 4          # brownout, finalist+next, topo, corner
    ac = 2 * 3 * 3 * 3              # servo AC/PSRR: 2 C x corner x V x T
    return {"axes": axes, "full_factorial_decks": full,
            "staged_proposal_decks": {"stage1_value_finding": stage1,
                                      "stage2_corners": stage2,
                                      "stage3_brownout": stage3,
                                      "ac_psrr_stability": ac,
                                      "total": stage1 + stage2 + stage3 + ac},
            "metrics": ["nb overshoot mV (limit <=50 retained)",
                        "vref peak + final (provisional band 1.156-1.276V, "
                        "not metering accuracy)",
                        "ibp/ibn/pb_tail excursion + no-latch check",
                        "settle to +-10mV, time-to-bias_valid incl 20us dwell",
                        "servo loop PM/GM with Cpg (AC), pg PSRR DC-1MHz",
                        "peak startup current + Idd final delta vs baseline",
                        "Cpg leakage current at final Vsg, -40/25/125C",
                        "effective C vs V (MOS-cap Vdep) extracted in-deck"],
            "pass_rule_smallest_realizable":
                "smallest C passing ALL stage1-3 metrics with nb margin "
                ">=20% (<=40mV worst) AND vref in band AND PM>=45deg [P] "
                "AND leakage <1% of pg bias current [P]; then confirm "
                "physical area from drawn cap (PEX), not density estimate",
            "executed": False,
            "gates": "separate owner approval; POR42 execution remains "
                     "RESERVED; this proposal spends 0 decks"}

# ---------------------------------------------------------------- ADC
# Anchors [M record]: fnoicor=1 SNDR 78.5-78.7dB, f0 F5 88.11dB @201mVpk/
# 500Hz, k(f1)=3.38, k_max=1.320 (ss/125C), 20mV ceiling 72.77dB,
# non-flicker ND floor 3.25uV, ND budget 7.99uV@201mV / 0.795uV@20mV.
ADC = {"sndr_f1_db": 78.6, "sndr_f0_db": 88.11, "k_f1": 3.38,
       "k_max": 1.320, "ceiling_20mv_db": 72.77,
       "nd_nonflicker_uv": 3.25, "amp1_mvpk": 201.0, "amp2_mvpk": 20.0,
       "spec_db": 85.0, "band_hz": 500}

def sndr_db(amp_mvpk, nd_uv):
    return 20 * math.log10((amp_mvpk / math.sqrt(2) * 1000) / nd_uv)

def nd_budget_uv(amp_mvpk, spec_db=85.0):
    return (amp_mvpk / math.sqrt(2) * 1000) / 10 ** (spec_db / 20)

def flicker_nd_uv():
    tot = (ADC["amp1_mvpk"] / math.sqrt(2) * 1000) / 10 ** (ADC["sndr_f1_db"] / 20)
    return math.sqrt(max(tot**2 - ADC["nd_nonflicker_uv"]**2, 0))

def adc_options():
    """Analytical screening [S]. Each option: flicker residual factor,
    non-flicker factor, gain at 20mV range, added ND, power/area [E],
    stability/complexity 1-5, evidence penalty from record."""
    fl, nf = flicker_nd_uv(), ADC["nd_nonflicker_uv"]
    opts = [
        # name, fl_resid, nf_factor, gain20, add_nd_uv, dP_mw, dA_kum2, stab, cplx, evidence
        ("chop_ota", 0.10, 1.05, 1, 0.3, 0.05, 3, 3, 4,
         "branch-chop G1 FAILed cold 3.9-5.4mV [M]; ripple/alias [U]"),
        ("autozero_cds", 0.15, 1.10, 1, 0.4, 0.05, 6, 4, 4,
         "AZ destroys integrator state [M]; B triple-gate/A2 FAIL [M]"),
        ("pga_chopped_x8", 1.0, 1.0, 8, 0.4, 0.45, 18, 3, 5,
         "new block x3ch [E]; closes 20mV only under f0/k<=1.32 ND, NOT f1 [S]"),
        ("pga_chopped_x10", 1.0, 1.0, 10, 0.5, 0.55, 20, 3, 5,
         "as x8, more headroom/power"),
        ("cscd_ranging", 0.55, 0.45, 1, 0.2, 0.02, 24, 4, 4,
         "OTA factor 4.0->1.375 [S record]; a=4 swing/NTF requal [U]"),
        ("fs_range_vdac", 1.0, 0.85, 2, 0.0, 0.0, 1, 2, 2,
         "quant/DAC-referred only; OTA flicker untouched"),
        ("arch_osr_x2", 1.0, 0.71, 1, 0.0, 0.30, 2, 2, 3,
         "white /sqrt2, flicker in-band unchanged; power ~x2 OTA [E]"),
        ("arch_multibit_3rd", 1.0, 0.90, 1, 0.1, 0.20, 15, 4, 5,
         "quant not dominant [S]; DAC mismatch/DEM new risk"),
        ("sensor_ratio_x4", 1.0, 1.0, 4, 0.0, 0.0, 0, 1, 1,
         "system/spec-definition question for owner [U]; surge/phase trade"),
        ("digital_cal", 1.0, 1.0, 1, 0.0, 0.01, 0.5, 1, 2,
         "offset/gain/phase cal; ND unchanged -> 0dB SNDR by construction"),
        ("chop_plus_cscd", 0.10, 0.50, 1, 0.35, 0.07, 27, 4, 5,
         "combined; inherits chop cold-FAIL risk"),
        ("pga_x8_plus_chop_adc", 0.10, 1.05, 8, 0.5, 0.50, 21, 4, 5,
         "only combo closing BOTH f1@201 and 20mV arithmetically [S]"),
    ]
    rows = []
    for (name, fr, nff, g, add, dp, da, stab, cplx, ev) in opts:
        range_only = name in ("cscd_ranging", "fs_range_vdac",
                              "pga_chopped_x8", "pga_chopped_x10",
                              "sensor_ratio_x4")
        nd201 = math.hypot(fl, nf) if range_only else \
            math.sqrt((fl * fr) ** 2 + (nf * nff) ** 2 + add ** 2)
        nd20 = math.sqrt((fl * fr) ** 2 + (nf * nff) ** 2 + add ** 2) / g \
            if name.startswith("pga") or name.startswith("sensor") else \
            math.sqrt((fl * fr) ** 2 + (nf * nff) ** 2 + add ** 2)
        # cscd/fs ranging already in factors; gain applied only to PGA/sensor
        s201, s20 = sndr_db(201, nd201), sndr_db(20, nd20)
        gain_db = max(s201 - ADC["sndr_f1_db"], s20 - (ADC["sndr_f1_db"] - 20))
        cpa = gain_db / (1 + dp + da / 10.0)  # [S] ranking aid only
        rows.append({"option": name, "sndr_201mv_f1_db_S": round(s201, 2),
                     "sndr_20mv_db_S": round(s20, 2),
                     "passes_201_f1": s201 >= 85, "passes_20mv": s20 >= 85,
                     "dP_mw_E": dp, "dA_kum2_E": da, "stability_risk_1to5": stab,
                     "complexity_1to5": cplx, "cpa_db_per_cost_S": round(cpa, 2),
                     "evidence": ev})
    rows.sort(key=lambda r: (r["passes_201_f1"] + r["passes_20mv"],
                             r["cpa_db_per_cost_S"]), reverse=True)
    return rows

def behavioral_sdm(seed=7, n=1 << 18, fs=1e6, amp_mvpk=201.0,
                   fl_nd_uv=None, wh_nd_uv=None, chop=False,
                   fchop=125e3):
    """Behavioral 2nd-order 1-bit SDM, input-referred OTA noise synthesized
    as white + 1/f PSD calibrated to in-band ND anchors [S]. fs=1MHz from
    t_phase~500ns record [E]. Ideal in-band (25-500Hz) ND measurement.
    Chop = flicker PSD shifted to fchop (ideal), residual 10% in-band."""
    import numpy as np
    rng = np.random.default_rng(seed)
    fl = flicker_nd_uv() if fl_nd_uv is None else fl_nd_uv
    nf = ADC["nd_nonflicker_uv"] if wh_nd_uv is None else wh_nd_uv
    freqs = np.fft.rfftfreq(n, 1 / fs)
    # PSD shapes (per Hz), normalized so in-band integral = ND^2
    band = (freqs >= 25) & (freqs <= 500)
    df = freqs[1] - freqs[0]
    def synth(shape, nd_uv):
        scale = nd_uv / math.sqrt(np.sum(shape[band]) * df)
        spec = np.sqrt(shape) * scale * np.sqrt(df / 2) * \
            (rng.standard_normal(len(freqs)) + 1j * rng.standard_normal(len(freqs)))
        spec[0] = 0
        return np.fft.irfft(spec, n) * n / math.sqrt(n)  # uV, approx norm
    # calibrate empirically: measure in-band ND of synth, rescale exactly
    def calibrated(shape, nd_uv):
        x = synth(shape, nd_uv)
        X = np.fft.rfft(x) / n
        meas = math.sqrt(np.sum(np.abs(X[band]) ** 2) * 2)
        return x * (nd_uv / meas)
    white_shape = np.ones_like(freqs)
    fl_shape = np.where(freqs >= 20, 1.0 / np.maximum(freqs, 1.0), 0.0)  # HPF: no sub-band leakage [S]
    if chop:
        # flicker moved to fchop: in-band shape ~ flat small residual
        fl_shape = 1.0 / np.maximum(np.abs(freqs - fchop), 25.0)
        fl = fl * 0.10  # residual factor matches adc_options chop [S]
    noise_uv = calibrated(white_shape, nf) + calibrated(fl_shape, fl)
    t = np.arange(n) / fs
    fin = 33 * df  # coherent bin ~125.9Hz
    vin_uv = amp_mvpk * 1000 * np.sin(2 * math.pi * fin * t) + noise_uv
    # Error-feedback behavioral model [S]: y = vin + (1-z^-1)^2 * e,
    # e = white quantization error, step = 800mV FS [S]. NOT a transistor
    # or loop-stability model; validates noise-shaping arithmetic only.
    e = rng.uniform(-400e3, 400e3, n)
    y = vin_uv + e - 2 * np.roll(e, 1) + np.roll(e, 2)
    Y = np.fft.rfft(y) / n
    sig = np.abs(Y[33]) * 2
    noise_bins = band.copy()
    ksig = 33
    noise_bins[max(0, ksig - 2):ksig + 3] = False
    nd_bins = np.sqrt(np.sum(np.abs(Y[noise_bins]) ** 2) * 2)
    sndr = 20 * math.log10((sig / math.sqrt(2)) / nd_bins) if nd_bins else float("inf")
    return {"amp_mvpk": amp_mvpk, "chop": chop, "sndr_db_S": round(float(sndr), 2),
            "fs_hz_E": fs, "n": n, "label": "behavioral screening [S], "
            "noise calibrated to ND anchors, error-feedback NTF ideal"}

def main():
    prims = [audit_primitive(p) for p in all_primitives()]
    results = {
        "status": "MISSION002-C offline proposals; 0 live decks; no push; "
                  "no fit/spec/adoption claim",
        "tooling": {"magic": "present (not run)", "klayout": "0.28.16 batch "
                    "python pya (geometry gen/readback)",
                    "gdstk": "ABSENT", "gdspy": "ABSENT",
                    "klayout_python_module": "ABSENT (use klayout -b -r)"},
        "primitives": prims,
        "area_ledger_base": area_ledger(),
        "cpg": {"anchors_M": CPG_ANCHORS, "cap_types": CAP_TYPES,
                "table": cpg_table(),
                "interp_S": [cpg_screening_interp(c) for c in (0, 5, 10, 15, 20)],
                "mos_vdep": {k: {"density_at_v12": {
                    str(v): round(mos_density_fF_um2(k, v), 3)
                    for v in (-3.3, -1.65, -1.0, -0.5, 0, 0.5, 1.0, 1.65, 3.3)},
                    "charge_avg_0_to_1p65": round(
                        mos_charge_avg_density(k, 0, 1.65), 3),
                    "charge_avg_0_to_-1p65": round(
                        mos_charge_avg_density(k, 0, -1.65), 3)}
                    for k in MOS_TANH},
                "qualification_proposal": cpg_qualification_proposal()},
        "adc": {"anchors_M": ADC, "flicker_nd_uv_S": round(flicker_nd_uv(), 2),
                "nd_budget_201_uv": round(nd_budget_uv(201), 3),
                "nd_budget_20_uv": round(nd_budget_uv(20), 3),
                "options_ranked_S": adc_options(),
                "behavioral": [behavioral_sdm(),
                               behavioral_sdm(chop=True),
                               behavioral_sdm(amp_mvpk=20.0)]},
    }
    # ledger with smallest-realizable-candidate adders [E]: Cpg10 MIM2.0
    cpg10 = cap_area_um2(10, "mim_2f0")["with_overhead_um2"] / 1000
    results["area_ledger_with_cpg10_mim2"] = area_ledger(
        {"cpg10_mim2_kum2": round(cpg10, 2)})
    with open("results.json", "w") as fh:
        json.dump(results, fh, indent=2)
    print(json.dumps({"primitives": [(p["name"], p["bbox_area_um2"],
                                     p["checks"]) for p in prims],
                      "adc_top": results["adc"]["options_ranked_S"][:4],
                      "behavioral": results["adc"]["behavioral"]}, indent=1))

if __name__ == "__main__":
    main()
