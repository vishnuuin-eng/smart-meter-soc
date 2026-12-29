# Mission136 BG area shrink — options + implemented PTAT-rot90 repack
2026-12-29 GF180MCU variant D 5LM MIM-B, production HOLD, NO push,
staged local. AFE not closed, 0 fully qualified. No device size /
cap / resistor value change. Drawing (no fills, verified PNG
1762x1620): `bg136_x2_nofill.png/.svg`, also `~/workspace/bg136_nofill.png`.

## Result [M]
| | Mission134 | **Mission136** | delta |
|---|---|---|---|
| bbox | 1004.9x796.5um = 800,392um2, fill 79.0% | **881.1x810.0um = 713,763um2, fill 88.6%** | **-86,629um2 (-10.8%)** |
| DRC variant D | 54 density, geometry 0 | **48 density, geometry 0** | DCF.1a 46->41, PL.8 gone |
| LVS deep 5LM | match | **match** | 94 top ports, same augmented topology |

Width -123.7um, height +13.5um (rotated PTAT is taller). Aspect
1.262 -> 1.088 (nearer square, better for total-analog envelope).

## Search proof (search136.py) [M model]
Symmetric shelf rows (A/B mirror pairs + centre NOTCH, all partitions/
orders = 541 layouts) + column stacks, escape rules R1-R7 (CONST/
NOTCH bottom for south escapes, PTAT top for north trim, AUX directly
above CORE for 11 nets/side, PTAT/CONST adjacency):
- No rotation: best rule-compliant = current 134 topology
  (CONST+NOTCH / CORE / AUX+PTAT), 802,970um2 model at 134
  allowances — **no symmetry/escape-compliant repack of unrotated
  blocks beats 134**; column stacks >=1.047mm2 model.
- With 90deg rotation allowed (geometry): best = **PTAT rotated
  only**, 718,118um2 model at squeeze allowances; every other
  rotation combination is worse. Implemented below at 713,763 [M]
  (model was conservative on margins).

## Implemented (gen136_bg.py, from gen134_bg.py)
1. **PTAT x2 rotated 90deg**, cell geometry byte-identical instances:
   A `Trans(1,False)` spine north/pin-ends west, B `Trans(1,True)`
   spine north/pin-ends east (exact mirror pair). Footprint
   221.74x146.68 -> 146.68x221.74; top row AUX+PTAT 494.7 -> 416.7um/
   side, width bottleneck moves to bottom row CONST+NOTCH+CONST.
2. PTAT pin access redesigned: via4/M5 taps staggered pitch 1.0um
   along the now-horizontal M4 spine tracks (vref x+6, pg +12,
   vbc +18, t0-5 +24..29, tb0-5 +30..35, vdd/vss +36/+37 rel bbox,
   mirrored for B; all inside track x-ranges). Trim/power escape
   north, pg/vbc south to ch2, vref south to ch1. PTAT has no M5/
   caps (M5 coverage 0% in-cell, M121), so M5 verticals over its
   body cannot short cap plates.
3. CORE_A x=14.0 (was 50.0): bias/ph escape columns rel AUX_A
   210-218um, clear of AUX cap-terminal M3 pads (x196.5/224.5/
   230.5/244.5/254.5) — the M134 icn2-on-terminal short class
   avoided by placement, no jog needed. A/B mirror preserved.
4. Squeeze: GAP 7->4, CH1 10.5->8.6, CH2 15->14.1, MBOT 9->7.6,
   MTOP 13->11.4 (from PTAT top); M3 ch2 pitch 0.75->0.72, top
   tracks pitch 0.68 above PTAT top; power trunks M4 w2.0->1.8.
   Two M4.2a spacing hits in first DRC (0.13/0.15um, top-track pad
   vs vss trunk; ch2 first-track pad vs core stub) fixed by track/
   trunk respacing above — final geometry 0 [M].

## DRC / LVS [M] verbatim
Same decks/options as M134 (`run_verify136_bg.sh`):
- DRC: `DRC RESULT: FAILURE (48 violation(s))` — all density:
  DCF.1a x41, DCF.1b, M1.4/M2.4/M3.4/M4.4/M5.4, MT.3. **Geometry=0.**
- LVS: `INFO : Congratulations! Netlists match.`
- Routing self-check violations: 0.
Rerun: `klayout030-venv/bin/python search136.py; .../python
gen136_bg.py; ./run_verify136_bg.sh; .../python draw136_bg.py`

## Electrical impact
- No schematic/device/value change; M121 PEX anchor (vout 1.216399V,
  ripple 98.2uVpp, Idd 257.4uA tt27) remains circuit evidence.
- Net lengths [M from info json]: total M3 7326->5354um (-27%),
  M4 trunk 8004->7014, M5 23882->23203; pgA M3 340->149um,
  vrefA M3 429->365; PTAT trim M5 66.8->14-24um. Offsetting:
  pg/vbc M5 verticals +51/+58um (south through rotated PTAT),
  bias/ph/sch M5 +17..36um (taller top row). Power trunk w1.8 vs
  2.0 = +11% resistance/um [E], partly offset by -12% trunk length;
  EM/IR still owed.
- [E] PTAT rotation rotates MOS/resistor orientation vs die stress
  and thermal-gradient axes; internal matching/centroids preserved
  exactly, A/B mirror symmetric, but orientation-dependent mismatch
  is not in the MC deck — post-layout MC/PEX rerun owed before any
  PPA/accuracy claim (already owed at 134, not worsened in kind).
- NOT measured: PEX, post-layout MC/noise, EM/IR. No sim claim.

## Options table (saving vs 800,392 unless stated; [M]/[E])
| option | saving | electrical risk | requal | verdict |
|---|---|---|---|---|
| **PTAT rot90 + squeeze (implemented)** | **86,629 [M]** | orientation/stress axis, longer pg/vbc M5 | DRC/LVS done; PEX/MC owed | **DONE** |
| x1 (drop one CORE/AUX/CONST/PTAT) | ~279k [E] bbox ~644x810 | BG noise power x2: SNDR20 85.76->[E] ~84.9-85.0dB vs 85 gate (from 86.69 excl-BG anchor), no PVT/MC margin; Idd ~128uA [E] | full noise/trim MC, owner spec call | REJECT: fails/thin at gate, x2 was chosen for this |
| Share CONST+PTAT DAC (one for A+B) | ~37k [E] vs 136 (core row 826um bottleneck; block sum -107,108) | one servo vr + one PTAT trim for two cores; independent 8b+6b trim lost, core-to-core mismatch/TC uncorrected, trim MC 128/128 invalid | trim MC redo, likely yield loss | REJECT |
| Share NOTCH | 0 — already shared x1 [M] | — | — | already done |
| Share AUX (startup/chop/caps) | ~20k [E] | per-core startup/chop/nt filtering shared = cross-core coupling, startup race | startup/noise MC | REJECT |
| Cnt 20->10pF x2/AUX (+Cvref/Cpg/Cnb halve) | plate -20k [M plate]; bbox ~0 [E] (top-row height set by PTAT 221.7, width by bottom row) | nt1/nt2 filtering, chop charge, flicker/offset | noise/offset sim+MC | REJECT: no bbox gain in 136 floorplan, no sim evidence |
| NOTCH caps halve (Chold20, Cdec20, Cs5x6, Cq10x2) | plate -27.5k [M plate]; bbox 20-40k [E] if NOTCH width -30..50 | kT/C noise x2 power, SC notch ratio/droop, charge injection, vbuf ripple | notch transfer/noise sim+MC | REJECT now: no sim evidence; biggest remaining lever if sim proves it |
| Cgp 8->4pF | plate -2k/side [M]; bbox ~0 [E] | servo gp pole/stability | servo loop sim | REJECT |
| Rref ppolyf_u -> ppolyf_u_3k (L4514->527, field 14,031->~1.2k/side) | bbox ~11k [E] (CONST h309->~240 but bottom row then set by NOTCH 296.7, height -12.6 only) | TC/voltage-coeff/matching/bulk (NWELL vdd -> substrate vss) all change; Rref sets vr TC, box 8.84ppm/K + trim range at risk | TC/trim MC full requal + owner call | REJECT/defer: small bbox gain, high requal |
| CORE spine/band redraw (26-track spine, SIN/SPLOAD empties) | bbox 11-21k [E] (core h -12..24) | matched-half symmetry, thermal, PEX cap | DRC/LVS/PEX/MC | DEFER: next layout-only lever, craft review needed |
| CONST/ATT_SW band redraw | ~10k [E] | segment centroid/matching | DRC/LVS/PEX/MC | DEFER |
| Rotate AUX/CONST/CORE/NOTCH | negative [M search] | spine/escape redesign, cap-plate shorts | — | REJECT: search-proven worse |
| Further squeeze (GAP4->3, MX5->4.5, margins -0.6) | ~3k [E] | EM/IR, spacing margin | DRC/LVS | DEFER: diminishing |

## Retained limits
Density fill die-level (48 items); BG bulk=vss vs DNWELL; EM/IR;
PEX/post-layout MC/noise rerun (incl. PTAT orientation); trim
register/clockgen not drawn; ff-40 nb overshoot POR42 flag;
total-analog envelope refit with 881x810 BG (was 1005x797) owed —
BG height +13.5um vs analog envelope 807.6um tall, width -123.7um
frees east-west room (Mission135 floorplan interaction to check).
Production HOLD, no push.
