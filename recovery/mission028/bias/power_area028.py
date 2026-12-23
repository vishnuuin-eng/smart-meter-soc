#!/usr/bin/env python3
"""Mission028 part1 hand-calc / power / footprint recompute (offline, 0 sims).

Parses trim_bias_gen028.spice for gate area + resistor strips, then
asserts the nominal current table and shared/x1/x3 accounting.
All currents nominal [P/E]; nothing simulated. Writes
power_area028_output.txt and power_area028_summary.json.
"""
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = (HERE / "trim_bias_gen028.spice").read_text()

gate, strips = {}, {}
for line in SRC.splitlines():
    line = line.strip()
    m = re.match(r"^(X\w+)\s+.*\b(pfet_03v3|nfet_03v3)\s+"
                 r"w=([\d.]+)u l=([\d.]+)u m=(\d+)", line)
    if m:
        name, _, w, l, mm = m.groups()
        gate[name] = float(w) * float(l) * int(mm)
    r = re.match(r"^(X\w+)\s+.*\bppolyf_u_1k\s+"
                 r"r_length=([\d.]+)u r_width=([\d.]+)u", line)
    if r:
        name, rl, rw = r.groups()
        strips[name] = dict(length=float(rl), width=float(rw),
                            squares=float(rl) / float(rw),
                            strip_um2=float(rl) * float(rw),
                            ohms=float(rl) / float(rw) * 1000.0)

gate_total = sum(gate.values())
strip_total = sum(v["strip_um2"] for v in strips.values())
# 027 footprint factors [E]: gates x2.75 layout, resistor serpentine
# footprint 5.4k/4750 strip = 1.1368. Reused unchanged, labelled [E/U].
footprint = 2.75 * gate_total + (5400.0 / 4750.0) * strip_total

# Nominal currents [P/E]: unit PFET w0.6/l6 = 256nA [E mission025]
unit = 0.256
currents = {                      # uA, enabled steady state @3.6V tt
    "Xmp_ref_leg_m4": 4 * unit,           # 1.024 = Vref/Rset
    "Xmp_out_leg_m16": 16 * unit,         # 4.096 into nb diode
    "Xmp_tail_m4": 4 * unit,              # 1.024 servo stage1
    "Xmp_bias_diode_m8": 8 * unit,        # 2.048 resistor-fed
    "Xmp_csload_m1": 1 * unit,            # 0.256 servo stage2
    "seed": 0.0,                          # deleted by design
}
gen_uA = sum(currents.values())
assert abs(currents["Xmp_ref_leg_m4"] - 1.216 / strips["XRset"]["ohms"] * 1e6) < 1e-9
assert abs(gen_uA - 8.448) < 1e-12
# XRbias design point: (3.6 - Vsg~1.0)/R = 2.048uA [E]
assert abs(2.6 / strips["XRbias"]["ohms"] * 1e6 - 2.048) < 1e-4  # 2.04803

bank_uA, ref_branch_uA = 7.936, 4.096     # per-OTA bank, shared ref [M027]
def total(n_ota):
    uA = n_ota * bank_uA + ref_branch_uA + gen_uA
    return uA, uA * 3.6

# Rset corner -> current error (inverse) [E from M ibp ss/ff via 027]
rset_err = {f"R{int(p):+d}%": (1.0 / (1 + p / 100) - 1) * 100
            for p in (-17, 25)}
# seed error if 027 Xseed had stayed: 0.40uA into 4.096uA diode
seed_err_pct = 0.40 / 4.096 * 100
# bias-diode current alternatives: Rbias strip vs supply [E]
alt = {}
for i_diode in (1.024, 2.048, 4.096):
    r_ohm = 2.6 / (i_diode * 1e-6)
    alt[f"Ibias_{i_diode}uA"] = dict(
        Rbias_kohm=r_ohm / 1e3, squares=r_ohm / 1e3,
        strip_um2_w2=(r_ohm / 1e3) * 2 * 2,   # length=2*sq, width=2
        gen_uA=gen_uA - 2.048 + i_diode)

summary = {
    "mission": "028 part1 bias only, offline 0 sims, no push",
    "devices": len(gate) + len(strips),
    "gate_area_um2": round(gate_total, 2),
    "gate_area_by_device_um2": {k: round(v, 2) for k, v in gate.items()},
    "resistors": strips,
    "resistor_strip_total_um2": strip_total,
    "footprint_estimate_um2_EU": round(footprint, 1),
    "footprint_factors_E_from027": {"gates_x": 2.75,
                                    "resistor_serpentine_x": 5400 / 4750},
    "currents_uA_nominal_PE": currents,
    "generator_uA_3p6V": gen_uA, "generator_uW_3p6V": gen_uA * 3.6,
    "product_totals_3p6V_EU": {
        f"x{n}": {"uA": total(n)[0], "uW": total(n)[1]} for n in (1, 3, 6)},
    "rset_corner_current_error_pct_E": rset_err,
    "seed_027_error_pct_at_0p40uA_E": seed_err_pct,
    "bias_diode_alternatives_E": alt,
    "contract": "4.096uA +-10%, |dI/I|<=5% -40..125C: preserved, UNVERIFIED [U]",
}
lines = [
    "Mission028 power/area hand calc (nominal [P/E], 0 sims)",
    f"devices={summary['devices']} gate_area={gate_total:.2f}um2 "
    f"resistor_strip={strip_total:.0f}um2 "
    f"(XRset {strips['XRset']['strip_um2']:.0f} + "
    f"XRbias {strips['XRbias']['strip_um2']:.0f})",
    f"footprint estimate [E/U, 027 factors gates x2.75, serpentine "
    f"x{5400/4750:.4f}] = {footprint:.1f}um2 shared "
    f"(027 proposal was ~6.5k um2 but KCL-impossible; AFE fit FAIL "
    f"retained, no fit claim)",
    "currents uA: " + ", ".join(f"{k}={v:.3f}" for k, v in currents.items()),
    f"generator shared = {gen_uA:.3f}uA = {gen_uA*3.6:.4f}uW @3.6V [E]",
]
for n in (1, 3, 6):
    uA, uW = total(n)
    lines.append(f"product x{n} OTA: banks {n}x{bank_uA} + shared ref "
                 f"{ref_branch_uA} + generator {gen_uA} = {uA:.3f}uA "
                 f"= {uW:.4f}uW @3.6V [E/U, decoder/bandgap core excl.]")
lines += [
    f"Rset corner current error [E]: R-17% -> {rset_err['R-17%']:+.2f}%, "
    f"R+25% -> {rset_err['R+25%']:+.2f}% (exceeds +-10%: trim required [U])",
    f"027 seed error at 0.40uA window top = +{seed_err_pct:.2f}% of "
    f"4.096uA; 028 seed deleted, error 0 by construction [P]",
    "bias-diode alternatives [E]: " + "; ".join(
        f"{k}: Rbias {v['Rbias_kohm']:.1f}k strip {v['strip_um2_w2']:.0f}um2 "
        f"gen {v['gen_uA']:.3f}uA" for k, v in alt.items()),
    "contract 4.096uA +-10% / |dI/I|<=5% -40..125C: UNVERIFIED [U]",
]
out = "\n".join(lines) + "\n"
(HERE / "power_area028_output.txt").write_text(out)
(HERE / "power_area028_summary.json").write_text(
    json.dumps(summary, indent=1) + "\n")
print(out, end="")
