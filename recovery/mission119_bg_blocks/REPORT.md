# Mission119 BG blocks one by one compact proper
2026-12-28 GF180MCU, production HOLD, NO push, staged local.
Owner: remaining BG blocks odd, lots room, layout agents perfect
plan each (LAYOUT_AGENT_PLAN.md: sizing, matching/CC/dummy/guard,
signal-flow floorplan + AR justification, density before commit,
routing plan, alternatives rejected, drawing before area claim).

## Results [M bbox]
| block | 118 um2 | 119 size um | 119 um2 | delta | AR | DRC geom | LVS |
|---|---|---|---|---|---|---|---|
| AUX x2 | 71,660 | 266.0x202.4 | 53,838 | -24.9% | 1.31 | 0 (9 dens) | PASS |
| DAC const x2 | 100,137 | 241.13x309.31 | 74,583 | -25.5% | 0.78 | 0 (9 dens) | PASS |
| DAC PTAT x2 | 43,135 | 221.74x146.68 | 32,525 | -24.6% | 1.51 | 0 (8 dens) | PASS |
| NOTCHBUF x1 | 147,326 | 386.5x296.7 | 114,676 | -22.2% | 1.30 | 0 (8 dens) | PASS |
| core115 x2 | 97,778 | 409.8x238.6 | 97,778 | 0 | 1.72 | clean* | PASS |
Device sizes/matching/dummies preserved; compaction placement/
routing only. Per-block plans+drawings: aux/REPORT_AUX119.md,
dac/REPORT_DAC119.md, notchbuf/REPORT_NOTCHBUF119.md;
~/workspace/bg119_{aux,dac,notchbuf}_nofill.png.

## PEX + post-layout sim [M, honest scope]
- AUX: wire-cap PEX est 26 caps 938.6fF (Magic segfaults on 118+119
  GDS, env failure not pass); ngspice tt27 startup trips, clamp/
  chop/vbc correct, PEX within ~1% schematic. No PVT/MC/closed-loop.
- DAC: analytic PEX const 3,574fF PTAT 2,137fF; tt27 DC unchanged
  (gp 2.511612 vr 1.216100), PTAT i(vdd) -3.657 vs -3.646uA.
- NOTCHBUF: Magic .ext PEX vnotch 256->165fF, clock adjacency to
  sensitive 0.0um (clock load +22..81fF trade); tt27 vbuf 1.216001V
  IDD 12.97uA gain@1k 0.999997, @100k 0.99362 vs 118 0.99393.
No signoff RC/DSPF, no PVT/MC post-layout, no EM/IR/antenna.

## Complete BG x2 re-placement [E arithmetic, routing not drawn]
Same A|centre|B shelf as 118 with 119 sizes, 10um gaps:
961.8x806.5um = 775,701um2 (0.776mm2), block sum 632,124um2,
fill 81.5%. Vs 118 placement 893,215um2: -13.2%. Still 52% of
1.50mm2 AFE keepout for BG alone; 117 floorplan still does not
fit. Inter-block routing/pin escape/power not drawn (lower bound).

## Retained
4LM MIM vs core 5LM stack decision; bulk=vss as-laid vs schematic
DNWELL/body-effect; density fill not drawn; Cnt single plates;
Cs centroid offset; clock driver edge-rate check; trim register/
clockgen not drawn; AFE NOT closed, 0 fully qualified.
Next bottom-up one by one with layout-agent plan each: PGA, then
Int1/Int2/COMP, LDO, POR/bias/clockgen; then floorplan real sizes.
