# Mission140 — fix 3 post-layout FAILs (owner direction)
2026-12-29 GF180MCU. NO PUSH, production HOLD, AFE not closed,
0 fully qualified. Owner: fix short; shield BG to VSS strong
and avoid clock routes; PSRR cap addition + decrease coupling
between LDO power and power supply.

## Verdict
All 3 Mission139 FAILs retired at lumped-cap PEX level [M],
with BG residual ripple retained (below). Fresh Magic
re-extraction both blocks, DRC geometry 0, LVS 5LM match both.

1. **LDO na short FIXED**: ota cascode na->na2, attenuator na
   separate; same-name audit PASS (FAILs M136 negative control).
   OP no latch 9/9, startup tt27/ss105/ff-40 starts.
2. **BG clock injection FIXED (residual retained)**: bch/bchb
   rerouted west away from vout, strong VSS M5 shields flanking
   vout/clocks, Cout 2.03pF added. bch->vout 19.33->1.087fF.
   Ripple 3302->269.5uVpp tt27 (220-270 all 9 PVT), mean shift
   +1.42mV->+0.069mV; dyn worst ~1.78 vs 1.824mV gate PASS [E].
   Residual = NOTCH-internal bch->vout 1.087fF; <200uVpp target
   not met, next lever shield inside NOTCH / compensation cap.
   Correction: vout already had Chold2 20pF; Cout cuts ~9% only.
3. **LDO PSRR FIXED**: fb/ga VSS-shielded, supplies far east
   (fb-vdd 0.8->21.6um), Cc 6->7.5pF, Cfb 6->8pF, Rz 100k->50k.
   PSRRmin PEX il5m 9/9 PASS >=30dB: worst ss-40 31.07
   (was 27.00 FAIL), tt27 33.41, ff 39.4-40.1. No peaking.
   vout 2.4921-2.4928V, Iq 526-543uA unchanged.

## PPA
BG x2 713,763um2 (+0), Idd 257.5uA tt27. LDO 123,772um2
(+2,115, +1.74%), Iq unchanged. Drawn analog ~1.505mm2.

## Retained
Density fill, signoff RC/EM-IR, assembly routing/pin map
(BG south clock ports moved, LDO +5.6um width), BG NOTCH
residual, Rz50k brownout/noise/MC requal, same-name audit
other blocks, POR42, foundry fnoicor, inrush board limit,
AFE-rail freeze, craft verdicts. Analog still NOT fully
qualified; next density fill/signoff RC/EM-IR/assembly +
rerun full PEX suite.

Sub-reports: mission140_ldo_fix/REPORT.md,
mission140_bg_shield/REPORT.md. Staged local only, no push.
