# Mission134 — Optimise all analog layouts

No push. Production HOLD. AFE not closed, 0 fully qualified.
Layout-only compaction: no device size or schematic change in any
block. All areas measured drawn-GDS bbox [M] unless labelled [E].

## Headline
- Drawn analog total 1,890,993 -> **1,716,773 um2 (-174,220, -9.2%)**
- Total floorplan envelope (TARGET_B, INT2|COMP side-by-side channel
  macro, east stack LDO-rot -> CLK-rot far-east shielded -> POR|BIAS,
  gaps 8/10um): 2536.6x994.7=2.523mm2 (M133, fill74.9%) ->
  **2475.4x807.6um = 1.999mm2, fill 85.9%, 0 overlaps asserted,
  fits 2540um core width** (-0.524mm2, -20.8%).
- North core left: 2540x1732.4um = 4.400mm2 vs SRAM12+logic
  ~2.902mm2 (66% fill) — digital fit still unproven, next test.
- Clockgen far-east shielded, not between quiet blocks; PGA/LDO
  pads south, COMP/CLK/POR/BIAS north to digital; identical
  channel macro x3. Placement+channel reservation only, NOT routed
  assembly GDS: no assembly DRC/LVS/PEX claim.

## Per-block [M]
| Block | Before um2 | After um2 | Delta |
|---|---|---|---|
| BG x2 | 834,046 (1025.9x813.0) | 800,392 (1004.9x796.5) | -4.0% |
| LDO | 288,223 (568.6x506.9) | 249,355 (556.1x448.4) | -13.5% |
| PGA /ch | 114,860 | 101,294 (297.5x340.5) | -11.8% |
| Int1 /ch | 44,861 | 34,140 (201.1x169.8) | -23.9% |
| Int2 /ch | 28,938 | 26,244 (145.1x180.9) | -9.3% |
| COMP /ch | 36,306 | 32,879 (175.6x187.3) | -9.4% |
| POR | 37,195 | 31,919 (225.1x141.8) | -14.2% |
| BIAS | 17,270 | 15,001 (104.9x143.0) | -13.1% |
| CLK | 39,370 | 36,343 (92.5x392.9) | -7.7% |

ADC tile Int1|Int2|COMP flattened 517.7x187.3=96,945um2/ch
(shared guards, vdd M5 strap; inter-block signal routing not drawn).

## How (details in sub-reports)
- 134A BG: integration margins/channels/trunk pitch tightened,
  blocks byte-identical. LDO: resistor serpentine pitch 3.2->2.3um
  (same primitive/values), unused track reserve removed, caps
  into empties.
- 134B PGA/ADC: bus pitch 0.8->0.66um, track 0.44->0.38um,
  exact track reservation, level pitch/guard trim, spine to
  MIMTM.1 limit, caps over east empties. Augmented device lines
  byte-identical.
- 134C POR/BIAS/CLK: band nesting, Cnb reshape same plate area,
  exact bus reservation, spine/guard trim.

## Verification [M]
Foundry DRC variant D **geometry 0** on every redrawn cell
(BG, LDO, PGA, Int1, Int2, COMP, ADC tile, POR, BIAS, CLK);
retained violations density/fill class only. Deep LVS 5LM
**netlists match** on all ten. Floorplan script asserts
0 block overlaps + 0 void/block overlaps, fits core.

## Honest limits / retained
No PEX re-run after compaction: prior PEX anchors (BG
1.216399V/98.2uVpp, PGA gain+1.001%/asym0.023%, LDO PSRR-est)
do not automatically carry to tighter routing. Density fill,
EM/IR (narrower trunks), post-layout MC/noise, assembly routing
GDS + pin map, undrawn trim/bootstrap/Cmid/Cl/Vcm reserve
adequacy (free space now 282k um2 fragmented), DNWELL decision,
LDO inrush/brownout, POR42 — all owed. BG still 47% of drawn
analog; next shrink lever is BG block-internal redraw or LDO
pseudo-resistor candidate (needs re-qualification, not done).
AFE not closed, 0 fully qualified, production HOLD.

## Files
mission134a_bg_ldo/REPORT.md, mission134b_pga_adc/REPORT.md,
mission134c_shared_floorplan/REPORT.md (generators, GDS, DRC/LVS
logs in each), mission134_optimise_all/floorplan134_final.py
(reruns standalone, asserts overlaps/core), floorplan134_final.json,
analog134_nofill.png, probe134.py.
Staged local only (121-134 unpushed), push on owner instruction.
