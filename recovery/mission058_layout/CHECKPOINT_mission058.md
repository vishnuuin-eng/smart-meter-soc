# Mission058 remaining layout — CONDITIONAL / production HOLD / local only, no push

2026-12-25 overnight local-only. Remaining blocks after Mission055
(OTA core/comp/BG/bias): OTA chop/trim/aux, PGA, driver x2, integrator
caps/switches, ref hybrid, LDO. Real schematics Mission044–054 found at
`goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery/`
(copies in `src/`). An earlier assumed-schematic attempt (Mission053
framework) was discarded once the real sources were located; no assumed
sizing remains except where labelled below.

## Method
gen058.py = gen055 framework (unit finger W10, ABBA paired rows, end
dummies, per-row tap rails, M2 stubs/M3 buses/M4 trunks, dummy fill)
extended with W-per-row for small devices (chop TG W2/W3, trim W0.6,
sampler W4/W8, int TG W2) and row pitch > bus-top (M2 stub overlap
short found by LVS, fixed; M2 stub width 0.4 for L<1, M1.2a/M2.2a fixed).
KLayout 0.30.14 foundry decks, gf180mcuD variant D deep DRC + LVS.

## Layout drawn (MOS only; caps/resistors NOT drawn, bounds below)
| block | source | bbox µm | area µm² | fingers | DRC core | DRC fill | LVS |
|---|---|---|---|---:|---|---|---|
| aux chop/trim/clamp/gen034c | 044 deck | 252.9×340.4 | 86,087 | 217 | 23 | 13 | PASS |
| PGA×8 core+chop+sampler | 044/045 | 212.4×274.7 | 58,346 | 166 | 10 dens | **0** | PASS |
| driver x2 | 054 ota_drv2_chop_x2 exact m | 480.3×270.9 | 130,113 | 462 | 10 dens | **0** | PASS |
| int switches 14×tg049 | 049 exact list | 138.6×108.6 | 15,052 | 92 | 9 dens | 2 dens | PASS |
| ref hybrid k0.5 | 049 refbuf_b scaled* | 122.6×178.1 | 21,835 | 71 | 10 dens | **0** | PASS |
| LDO pass200/buf8+err core | 054 ldo054 fp2 | 200.8×242.3 | 48,654 | 326 | 10 dens | **0** | PASS |

LVS PASS = vs as-laid augmented schematic (dummies incl., bulk as laid),
interconnect proof only. Areas are sparse row/trunk geometry (east trunk
street dominates, esp. aux 31 tru nets + driver), NOT block PPA/floorplan.
Density (core→fill): COMP aux 2.4→22.0%, pga 10.9→27.4, driver
21.8→33.7, int 4.9→17.9, ref 15.7→29.1, ldo 23.8→34.2; POLY fill
9.6–22.2%. Core DRC violations are die-density only (DCF/M*.4/MT.3/PL.8)
except aux DF.14/DF.16_LV ×6 each (dummy-fill geometry, retained) and
int_fill DCF.1b+PL.8 (poly-min density, retained). Zero geometry/via/
contact/well violations in all core DRC.

## NOT drawn (labelled, area bounds [E] MIM 2 fF/µm², poly-R 1k/sq)
- aux: Cnb 10 pF (~5,000 µm²), trim bus clamp terminations, sel decoder
  (per-unit selL/R/D bussed to sel_l/r/d — decoder not drawn).
- PGA: R1 2k/Rf 16k, Cfb 47 pF (~23,500 µm²), Cmid 10 pF, Cs 4 pF×2,
  series-R 12.5k. Sampler TG count assumed 8 TG (045 "TG w4/w8").
- driver: Cl/Ck external/TB, bias gen.
- int: caps Cs=Cd=2 pF, Cf=4 pF, Cs2=Cd2=0.25 pF, Cf2=1 pF (9.5 pF
  total, ~4,750 µm²), OTA cores (055), DAC.
- ref: divider 47.2k/47.2k, Cdec 10 pF, Cc 2 pF/Rz 2k. *k0.5 scaling
  assumed: core fingers halved, pass m5, sink m1 (054 k0.5 pick).
- LDO: R1 1.05M/R2 1M (poly-R area dominant, ~2,050 µm length at
  W=1 µm/1k sq [E]), Cc 5 pF, Cfb 1 pF, Cff 10 pF, Rz 5k, Rg, Ibuf
  current source, Cout 33 nF external.
Bulk discrepancies as 055: NCASC bulk=vss (schem nd1c/nd2c); Rnf
0.01 Ω nd1a-nd1b links not drawn (nets separate).

## Cap-PEX (estimate only)
Routing geom area (M2+M3+M4, info_*.json): aux 20,657 / pga 10,351 /
driver 22,548 / int 5,441 / ref 3,112 / ldo 7,594 µm². At assumed
0.04 fF/µm²: ~826/414/902/218/124/304 fF total routing cap [E].
Magic cap-PEX NOT_RUN this slice; no RC PEX (044 BLOCKED stands).

## Post-layout subset (ngspice-42, tt27, real blocks + lumped PEX cap)
- driver follower Vin1.81 Cl22p: out 1.80917 V (err −0.83 mV), Idd 441 µA.
- LDO fp2 params, 5 mA, Cout33n+ESR0.5: out 2.49075 V (target
  1.215×2.05=2.49075), Idd 5.18 mA incl. load.
- ref follower: out 1.21504 V into 47.2k/Cdec10p, Idd 205 µA (incl. bias049).
- int tg049 Ron: ns 1.82165 V, Ron ≈1.65 kΩ [derived].
- PGA core open-loop AC Cl3p: gain 106.4 dB, UGB 10.8 MHz, Idd 124 µA.
- aux trim unit at guessed pb_trim_p=2.6 V: 1.15 nA — NOT 256 nA nominal;
  bias guess wrong, trim current NOT qualified in this subset (retained).
PVT/MC post-layout NOT_RUN. Schematic FAILs from 044/045/049/051/054
unchanged (PGA offset/ripple-noise, Int2 ff drift, ref peak/periodic-ff,
LDO PSRR-min/idd, chop ripple/mean shift).

## Retained / next
1. Caps/resistors floorplan (PGA Cfb47p, LDO divider, Cnb10p) — P0 area.
2. Compaction: trunk-street areas are not PPA; aux/driver especially.
3. Aux DF.14/16 dummy-fill + int poly density; sel decoder + clamp terms.
4. Magic cap-PEX + PVT post-layout; as-laid-bulk electrical rerun.
5. Trim bias operating point in subset deck (real gen034c bias).
Production HOLD. Nothing pushed.
