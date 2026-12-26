# Mission 090 — AFE schematic closure step-by-step (web research + simulation)
2026-12-26. Schematic only, layout gated, no push, production HOLD/frozen, ≤105°C.
Failures retired: 0 fully qualified (conditional schematic retirements below do not lift NOT_QUALIFIED).

## 1 PGA gain/ripple/THD/MC — mission090_pga/REPORT.md
w1.25 + Rf16.510k recentre: gain +0.407/-0.409/-0.008/-0.811%, asym max0.488%, fold0.4962uV, SNDR20 86.94dB — first ALL_PASS, ideal boosted clocks only, asym margin 0.012pp.
Ripple 55-68mVpp; synchronous/boxcar demod nulls (±1% window ->0.41-0.55mVpp); passive RC not viable.
THD 0.195% tt/0.205% ss105 @20mVpk; 100mVpk saturates ~12-14%.
MC bounded n=6/4 mismatch: gain sd0.07%, offset sd147/214uV; resistor-ratio + w1.25 MC owed.

## 2 Bootstrap driver — FAIL integrated
Real cap+lift+cascode-precharge: plateau +0.76..0.83/-0.58..-0.65V (short of ±0.9), oxide TG≤3.28V, driver≤4.74V, startup thin margins.
Integrated PGA FAIL gain -18..-23%, asym1.9-3.8%, ripple90-146mVpp (transition charge/droop). Next: stronger link/less droop/edge align, rerun w1.25.

## 3 BG PTAT DAC/MC — mission090_bg_por/REPORT.md
Transistor 6b PTAT DAC LSB -2.065..-2.083uV/K; two-temp trim MC 56/56 pass, worst err0.547mV box≤3.28ppm/K.
Retained: untrimmed offset +5..+14mV const recentre -10mV mandatory; ff-40 collapse >3.50V; chopped MC owed (seed ripple2.98mVpp).

## 4 Comparator — mission090_comp_ldo/REPORT.md
Isolation preamp+1pF bucket: kick CM 17-20mV ->0.17mV all corners, delay improves. Conditional: no CMFB (poly R ±20% -> ∓330mV CM), offset MC/noise/real chain owed. +20uA/ch.

## 5 LDO PSRR
Gain-boost+RC prefilter+Cout100nF: PSRR min28.9-42.9dB all corners/loads pass provisional20dB. Cost Iq451uA, 2 external caps BOM owner decision; on-chip caps impossible. Light-load PM~17deg retained.

## 6 POR (POR42 NOT executed, owner-reserved)
bias_valid+300us dwell+soft-start containment: gated nb peak≤0.04mV, raw≤50mV still FAIL (76-232mV).
NEW blocking: ff-40 slow ramp 100/200us startup stuck vref~0.12V, fail-safe never valid. Startup redesign owed.

## Verdict
Schematic NOT closed, layout gated. Progress: PGA all-gate ideal-clock, BG actuator transistor-validated, comp/LDO conditional fixes.
Blockers: bootstrap integrated, BG const recentre+chopped MC, comp CMFB, LDO BOM+PM, POR ff-40 startup+owner fills.
