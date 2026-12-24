# Mission 036 — Area-aware OTA topology choice (2026-12-24)
Verdict: CONDITIONAL_PASS. Production HOLD. Schematic precision before physical; floorplan D signalflow (owner pick) parked until gates close.
Temp -40..+105C. Gates predeclared in SPEC_GATES.md.

## Pick
**Primary: FC-mid folded cascode, re-biased lower current density**
tail6 in10 fold8(L6) ncasc3 pmir4 pcas16(L3), ~0.5x current.
Gate+bias 3,100 um2 (-42% vs FC029 5,340), IDD tt 0.108mA / 0.36mW (-60%).
Sim (follower AC, CM1.65, Cl3p): tt 109.7dB/8.7MHz/PM48.9; ss105 99.5/6.9/56.7; ff-40 109.9/10.3/48.7.
Only preferred miss: ss UGB 6.9<8MHz (hard >=5 pass; tau still <<534ns phi).
**Smallest passing: FC-shrink** 2,400um2, 0.30mW, gain>=74.7dB, PM>=65.8, UGB>=6.0MHz.
Keep as area fallback; less gain/noise WL margin.

## Why not others (simulated, sim/SIM_REPORT.md)
- FC029 baseline: FAIL ss105 gain 56.8dB at CM=1.65V/3.0V (original chopped deck 53.1dB rerun);
  passes 87.2dB only at CM=VDD/2=1.5V. Over-biased: tail+input stack starves. Owner freeze needed: CM fixed 1.65 or VDD/2?
  Shrink/mid pass at fixed 1.65V, so pick does not depend on that freeze.
- Two-stage Miller: analysis ranked #1, simulation overturns at true load: PM 25.1-27.5deg FAIL at Cl=3pF
  (passes only under 3pF-total-cap rule Cc2p+Cl1p). Revisit only if load definition changes; Cc area + PSRR@fchop + doublet risks.
- Telescopic 61.4dB ss / current-mirror 61.6dB ss: barely pass hard, reject (margin/headroom/gain ceiling).
- NMOS-input FC passes AC, smallest-ish 2,540um2, but flicker WL + near-ground CM risk; only if chopped flicker/trim proves it.
- Recycling / gain-boosted FC: larger than baseline, rejected in analysis/CONSTRAINTS.md.

## Area truth
clean029 gate 4,960, fold+pcas=74%. Per-OTA budget incl comp <=9,102um2 (OptionC reserve90) / <=11,164 usable;
E floorplan+comp x6 OTAs ~142.7k vs ledger 73.4k (+69k excess). Keepout A dead regardless (non-OTA AFE alone > A usable).
FC-mid gate 3,100 -> floorplan estimate must be redrawn (D signalflow clusters), not claimed fit.
Trim DAC 1.5-3k/OTA [E], shared bias gen strip 13.6k [M034], chopper counted separately.

## Precision gates before physical (next, in order)
1. FC-mid + chop switches/clamps/trim/gen034c bias integrated deck; OP saturation margins all corners, CM freeze.
2. D settling nominal+MC trimmed (<=500uV), gain/PM/UGB with switches (PM here optimistic: no chop/clamp/PEX).
3. Noise: sampled chopped evidence fnoicor=1, referral freeze; offset sigma/trim coverage; PSRR/CMRR/slew/swing/startup/excursion.
4. Only then D-signalflow floorplan redraw at FC-mid sizes -> layout DRC/LVS/PEX/post-layout.
20mV SNDR: no topology fixes sampled noise 3.09uV vs 0.795 budget; PGAx8 referral / lower UGB path retained.
