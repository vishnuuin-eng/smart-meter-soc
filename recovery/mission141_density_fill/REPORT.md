# Mission141 — Cautious density fill, analog + clock keepouts (candidate only)

Owner: "Go ahead fill cautiously on analog side and clock signals."
Correction applied: **top-level routing first, fill after. Reserve routing
channels, do not block.** These fill GDS are CANDIDATES to prove the policy;
they must be regenerated after top-level/assembly routing with routed nets as
keepouts. No push. Production HOLD. AFE not closed, 0 fully qualified.

## Policy (fill141.py)
- Dummy datatype 4 only: COMP 22/4, POLY 30/4, M1-M5 34/36/42/46/81 /4.
  No circuit geometry/device/net changed (LVS match 9/9).
- Routing reserve: 12 um perimeter channel inside every block bbox (15 um CLK)
  + pin-escape corridors from every top-level label to nearest bbox edge
  (8 um wide, clock nets 10 um). Fill excluded from reserve; reserve drawn as
  M1-M5 BLK markers datatype 5 so the router can consume them.
  Reserve fraction of bbox: BG 5.8%, LDO 14.0%, PGA 15.5%, INT1 25.8%,
  INT2 29.2%, COMP 25.5%, POR 26.7%, BIAS 35.8%, CLK 38.4%.
- Sensitive keepouts: no fill within 10 um of clock-net labels, 7 um of
  sensitive-analog labels.
- Metal dummy 2.6x2.6 um, pitch 4.2, skew 0.9, per-layer origin offset;
  >=2.5 um to same-layer circuit metal (deck DM.3 = 2 um), CLK >=3.5 um;
  **>=0.5 um to adjacent-layer circuit metal on every block** (adopted after
  test: adjacent overlap 11,987 um2 -> 0 in BG at same coverage);
  >=6 um FuseTop/MIM plate, >=2 um CAP_MK/RES_MK.
- COMP dummy 4x4 pitch 6.8 skew 1.45; >=4 um circuit COMP, >=2 um POLY,
  well-boundary ring +-2 um excluded, >=4 um RES_MK, >=3 um CAP_MK/BJT/diode.
- POLY dummy 6x6 only over a selected 4x4 COMP dummy; >=4.5 um COMP,
  >=6.5 um POLY, >=21 um RES_MK, >=6 um CAP_MK, >=3 um M1/M2.
- Per-block proxy targets COMP>=27/POLY>=15.5/M1-M5>=32% (deck minima
  COMP>=25, POLY>=14, metals>30) — density rules are DIE-level; per-block
  is only a proxy.

## Results (coverage % after fill; DRC categories; LVS match all 9)
| block | COMP | POLY | M1 | M2 | M3 | M4 | M5 | DRC residual |
|---|---|---|---|---|---|---|---|---|
| BG140x2 | 24.33 | 15.50 | 10.27 | 7.84 | 12.50 | 26.88 | 23.59 | DCF.1a x36, DCF.1b, M1.4-M5.4, MT.3 |
| LDO140 | 26.03 | 12.79 | 13.28 | 9.06 | 13.51 | 20.53 | 17.20 | DCF.1a x12, M1.4-M5.4, MT.3, PL.8 |
| PGA134 | 26.14 | 15.33 | 10.92 | 6.34 | 12.09 | 35.36 | 32.59 | DCF.1a x9, M1.4, M2.4, M3.4 |
| INT1 | 25.47 | 12.08 | 13.42 | 9.23 | 15.01 | 22.93 | 17.77 | DCF.1a x2, DCF.1b, M1.4-M5.4, MT.3, PL.8 |
| INT2 | 29.67 | 14.50 | 13.78 | 8.64 | 12.87 | 22.30 | 16.87 | DCF.1a x4, M1.4-M5.4, MT.3, PL.8 |
| COMP | 17.74 | 12.55 | 14.97 | 6.70 | 10.27 | 32.00 | 30.25 | DCF.1a, DCF.1b, M1.4, M2.4, M3.4, M5.4, MT.3, PL.8 |
| POR | 7.34 | 19.45 | 12.19 | 4.80 | 7.61 | 3.65 | 3.43 | DCF.1a, DCF.1b, M1.4-M5.4, MT.3 |
| BIAS | 11.08 | 7.15 | 7.83 | 1.48 | 3.73 | 37.98 | 35.71 | DCF.1a, DCF.1b, M1.4-M3.4, PL.8, MT.2a x2 PRE-EXISTING in BIAS134 (not fill-caused) |
| CLK | 16.53 | 3.41 | 13.29 | 12.30 | 10.84 | 21.39 | 8.55 | DCF.1a x11, DCF.1b, M1.4-M5.4, MT.3, PL.8 |

All residual DRC is density-class (DCF/Mx.4/MT.3/PL.8) except pre-existing
BIAS MT.2a. No dummy-spacing/geometry violation introduced. LVS match 9/9.

## Die-level density budget (the honest picture)
Analog drawn bbox total 1.504 mm2 of 10.89 mm2 die. Analog coverage
before->after: COMP 19.1->24.1%, POLY 13.3->14.5%, M1 8.1->11.4%,
M2 3.8->7.7%, M3 7.1->12.3%, M4 22.5->27.4%, M5 20.1->23.9%.
Compact analog blocks cannot cautiously reach 30% M1-M3 per block.
For die-level minima, the rest of the die (digital/SRAM/empty, after
routing) must average: COMP 25.1%, POLY 13.9%, M1 33.0%, M2 33.6%,
M3 32.8%, M4 30.4%, M5 31.0%. Feasible only with aggressive fill outside
sensitive analog/clock areas — that is the post-routing fill job.
DCF.1a is local (COMP gaps must be dummy-filled); routing reserve raises
its polygon count; refill reserve remnants after routing if space remains.

## PEX / coupling — honest limit
Magic extraction (BG/LDO/CLK filled) is blind to datatype-4 dummy and BLK
markers: extracted caps do not include fill. No PEX pass is claimed for
fill coupling. Mitigation by construction: adjacent-layer overlap = 0 um2
on all 9 blocks (>=0.5 um adjacent keepout), same-layer spacing >=2.5 um
(CLK >=3.5 um), sensitive/clock label keepouts 7/10 um. Residual coupling
is fringe-only; signoff RC with dummy-aware extraction still owed after
routing. Earlier overlap-allowed variant bound was ~480 fF total floating
pool in BG at 0.04 fF/um2 [E] — rejected for the zero-overlap policy.

## Next (sequence)
1. Top-level/assembly routing using BLK reserve channels.
2. Regenerate fill with routed nets as keepouts; refill reserve remnants.
3. Die-level density closure mainly outside analog/clock; dummy-aware
   signoff RC, EM/IR, assembly DRC/LVS/PEX.
