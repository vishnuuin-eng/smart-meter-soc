# Mission150 — cap optimisation, usable area (candidate isolated)
Owner: optimise caps, get area from blocks to utilise. BG x2 unchanged,
no push, production HOLD, 0 fully qualified, no spec relaxed.

## Result: real bbox saving 65,380 um2 (0.065 mm2)
| block | change | plate save | bbox before -> after | bbox save |
|---|---|---:|---|---:|
| PGA x3 | Cfb 45drawn/47schem->20p, Cnb/Cbnb 10->2p ea, Cmid 10p ADDED (was missing) | 15,500/ch (20,500 vs corrected) | 101,294 -> 82,844 /ch | 18,450/ch, 55,350 x3 |
| LDO | Cff 10->5p, Cgpre 5->2.5p + repack | 3,750 | 123,772 -> 117,729 | 6,043 |
| BIAS | Cnb 10->5p (2.5p rejected noise) | 2,500 | 15,001 -> 11,014 | 3,987 |
| Total | | 52,750 (61,500 vs corrected PGA) | | 65,380 |

Drawn analog ~1,504,561 -> ~1,439,181 um2 (-4.3%) [E sum, LDO140 base].
Smaller PGA caps pass screen but save zero extra bbox (RES+guard floor),
so Cfb20/Cnb2 is usable-area optimum with margin, not minimum cap.

## Proof summary
PGA: PVT 9/9 PASS gain +0.184..+1.042%, asym max 0.114%, ripple
<=28.05mVpp (+4.8% ss105 vs base, no gate, preserved); MC16 gain/asym
16/16, fold MC max 0.5399uV <=0.55 16/16 (thin); settling better;
DRC geometry0, LVS match incl Cmid, fresh PEX PASS tt/ss/ff.
LDO: PSRR worst combo 31.53dB (base31.07), fresh PEX 31.75dB PASS,
PM 88-90deg, step/start/brownout/noise/MC equal-or-better paired;
DRC0/LVS match. BIAS DC/PVT/MC/startup/noise unchanged, DRC0/LVS.
Retained FAILs: Cout100n/ESR0.01 ss-40 PSRR 28.73dB (pre-existing,
improved from 27.85); brownout solver timeouts; Cnb noise @819kHz
22.6->43.4nV/rtHz fold transfer unproven; PGA bias-noise/PSS fold,
Rf recentre, density fill, signoff RC/EM/IR owed. Detail pga/REPORT.md,
ldo_bias/REPORT.md.

## How freed area can be utilised [E floorplan arithmetic]
Envelope does NOT shrink automatically: BG height 810um and channel
column width (INT2+COMP 328.7um) / middle CLK width bind M137 envelope.
Freed area is internal voids: 54.6um-wide strip beside each PGA
(x341um, x3), LDO/BIAS strips in middle stack.
- Best use: guarded routing channels + decap + slow/interface logic
  voids (Option1 style), NOT noisy logic beside PGA inputs.
- If all 65,380um2 becomes logic-usable free area: density
  1.272/(2.274+0.065)=0.544 vs 0.560 base; stacked on Option1 0.540
  approx 0.525. That is 24% of the +0.269mm2 needed for 0.50 density.
  DRT benefit unproven until placement/GRT/DRT rerun with new
  obstructions; NE hotspot is far from south voids (M146/147), so
  expect congestion relief, not direct NE violation removal.
- Alternative: repack channels/middle to shrink envelope width, then
  give strip to east logic/NE spreading. Needs floorplan slice.
