# Mission153 — NE audit first, then proven optimisation
2026-12-31. Owner: audit NE hierarchy first, then optimise only what
audit proves. Preserve features, no ISA/RV32E, BG x2 unchanged,
candidate isolated, no push, production HOLD, 0 fully qualified.
DRT NOT closed (274 violations iter3); best remains Mission147 218
after continuation, but 153 iter3 beats Mission145 iter3 504.

## Audit correction [M]
NE 445,215um2/58.3% is NOT flat CPU: cone attribution meter
261,468 (58.7%), droop 60,724, CICs 73,887 = 89.0% of NE; CPU only
12,515 in NE. Flops 165,419 (37.2%), xor/maj 91,296. Repair+tie in
NE 20,598; tap/endcap excluded 23,454 (true row occ 61.4%).
Post-CTS+antenna NE 461,986 (60.5%), so 50% post-antenna needs
80,058 removed, not 63,400. Detail audit/report.md.

## Implemented Tier1 only (no latches)
Meter 64b banks->49b exact WINDOW=12800, serial multiplier
direct-to-acc (100cy/sample vs 1562 budget), HPF serialize,
sat/v_prev/period17; meter_post narrow+de-latch; soc_top de-latch
p_cal + thresh 50b SATURATING; droop exact smalls; CIC sync reset
+ explicit 23b. Changed RTL only cic/droop/meter_post/metrology/
soc_top. Risks retained: creep thresh live-read race during 17cy
compute, period saturates f<0.049Hz, CIC needs mclk during reset,
sample_valid dropped if <103cy spacing (budget 1562).

## Verification [M]
Golden/directed PASS: CIC reset, period sat, thresh soc, droop
256 vectors bit-exact, soc_top PASS base+candidate, meter/post/
CIC golden logs candidate/logs/. Synth harness chip_top
1,267,008 -> 1,127,580um2 (-11.0%), DFF 6882->6385, latches 1
(pre-existing). soc_top 406,610->280,637.

## PnR [M] RUN153, same floorplan/PDN as 151
- GPL uniform density 0.490 (151: 0.540)
- DPL NE 11,637 cells 343,498um2 occ 45.0%
  (151: 15,159/445,215/58.3%); incl tap 48.0%. Target exceeded:
  -101,717um2 NE vs -63,400 needed.
- Logic total DPL 1,074,397um2. PDN same config/class as 151
  (AVDD/AVSS separate; exact PSM recount not claimed).
- GRT congestion 153 (M2 93/M3 9/M4 50/M5 1) vs 151:530,
  152:3104, 145:371. Wirelength 6.532Mum vs 151:6.886M.
- STA tt post-CTS setup +53.82ns, hold WNS/TNS 0 (placement
  parasitics, RCX owed).
- Antenna repair: 3320 diodes, 27 violations remain (151: 6 nets;
  units differ, retained).
- DRT iter0 5727 -> iter1 1373 -> iter2 1163 -> iter3 274
  (145 iter3: 504; 147 continuation: 218). Second DRT call in
  step stopped by bound; checkpoint drt-run-0 odb retained.
  Iter3: Short223/Spacing37/SpacingRange8/NS4/Cut2; M2 251/274;
  NE 90, NW 121, East 59 — hotspot moved NW (CPU side).
  Not DRC-clean, no routed GDS claim.

## Verdict / next
Tier1 candidate is a real NE/routing improvement, not closure.
Next: DRT continuation from 274 checkpoint (147-style), then
antenna/RCX/STA, analog assembly, fill after routing. Tier2
latches (-42.7k harness) only with latch STA/DFT plan if needed.
Run dir candidate/runs/RUN153 local only, excluded from ZIP.
