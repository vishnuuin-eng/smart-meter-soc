# Mission136A LDO area shrink — ppolyf_u_3k conversion
2026-12-29 GF180MCU variant D 5LM MIM-B, production HOLD, NO push,
staged local. AFE not closed, 0 fully qualified. Candidate only:
schematic resistor-type change, needs requal before adoption.
Drawing (no fills): ldo136_nofill.png/.svg, also
~/workspace/ldo136_nofill.png (verified exists, 52,918 B).

## Result [M]
| | LDO134 | LDO136 | delta |
|---|---|---|---|
| bbox | 556.1x448.4 um | **322.1x377.7 um** | -234.0 x -70.7 um |
| area | 249,355 um2 | **121,657 um2** | **-127,698 um2 (-51.2%)** |
| DRC geometry | 0 (16 density) | **0 (16 density)** | same count |
| LVS deep 5LM | match | **match** | — |
| PSRRmin tt27/ss105/ff-40 | 35.82/34.46/43.15 dB | 35.78/34.45/43.42 dB | -0.04/-0.01/+0.27 dB |
| vout tt27/ss105/ff-40 | 2.492296/2.492122/2.492797 V | identical to 1 uV | 0 |
Height is now MOS-column bound (COMP top 376.9 um); west resistor
field top 363.4 um. Spine 21 tracks, 30 nets, same MOS devices/
fingering/cap values as LDO134.

## What changed
Converted to **ppolyf_u_3k W1 pitch2.3** (POR132/AUX121 primitive:
POLY ext 0.64, PPLUS end blocks 0.82, SAB ext 0.1/0.28, RESMK +
RESISTOR (62,0) marker, substrate bulk **vss**, no NWELL/ntaps —
vs ppolyf_u NWELL bulk vdd):
- Divider R1 994,140 ohm 21x15.78 / R2 946,800 ohm 20x15.78
  (unit segments, ratio exactly 21:20, dummy segs both ends).
- Attenuators RA1 699,930 (14x16.665) / RA2 500,010 (14x11.905);
  RB1 683,970 (14x16.285) / RB2 515,970 (14x12.285) — equal segment
  count/rows per pair, adjacent columns, dummies.
- Mega Rgpd/Rcpu 3.30 Mohm each, 50x22.0, adjacent columns.
Kept **ppolyf_u unchanged type/value**: Rz 100k, Rgc 20k,
Rsense 4k, Rg 1k (compensation zero / clamp / sense TC preserved;
keeping Rz costs only ~0.8k um2 [E] since height is MOS-bound).
Nominal ohms = LDO134 values (L=R/3000; grid rounding <=0.02%).
Repack: MOS column XO 312->78, east caps -234, spine 535->301,
RES2A band eliminated (RA2/RB2 west), Cgpre0/1/2 overlaid on MEGA
field (bottom plate vsw shields, drops in inter-column corridor,
strip-routed) instead of east y374/400/426.
Two routing fixes root-caused during verify: west channel M3 buses
clashed MOS channel buses (ATTA/ERRNC, RZ/PRE3, RGC/PRE4 —
GDRV|GPRE|VDD|VPRE LVS short + M3.2a x3), fixed by +2.5 um west
stack spacer; V1.3a VIA1 at strap top edge, fixed by always drawing
the M1 connector bar (DFS already reserved that rect).

## Options evaluated
PDK model (~/workspace/pdk/gf180mcuD/libs.tech/ngspice/
sm141064.ngspice): ppolyf_u tc1=-90 ppm/K tc2=0.70e-6, sheet
350, corner +20/-20%; ppolyf_u_3k tc1=-1670 ppm/K tc2=3.74e-6,
sheet 3000, corner +25/-25%. vc1=vc2=0 both. TC factor vs 25C:
3k +12.44% @-40C, -10.96% @105C; u +0.88%, -0.27%.
Sheet x TC combined: 3k ss105 +11.3%, ff-40 -15.7% (TC partly
cancels sheet corner); u ss105 +19.7%, ff-40 -19.3%.
- **Divider pair 3k: adopted.** Ratio cancels TC/sheet first-order
  (same type/W/rows); absolute current 1.29 uA nominal varies
  -11%/+12% over temp (tt sheet) — fb impedance/noise shift only.
- **Attenuator pairs 3k: adopted.** Ratio (na=0.417 vpre,
  nb=0.430 vsw) cancels; source impedance ~292k/344k shifts
  +/-12% temp, comparator/OTA gate inputs, kickback settling owed.
- **Mega 3k: adopted.** Pulldown 1.0 uA @3.3V nominal, corner/TC
  range 0.90-1.19 uA [E]; startup/brownout/reverse requal owed.
- **Rz 3k: rejected.** Zero fz=1/(2pi Rz Cc) would move -11%
  @-40C / +12% @105C (Rz TC alone) into the Mission108 PSRR/
  peaking trade; area saving ~0.8k um2 [E] not worth it.
- **Pseudo-resistor: rejected.** Nonlinear/leakage/startup,
  no proven primitive/LVS, larger requal than 3k for similar area.
- **Layout-only split RES2A: superseded.** -6.7k um2 [E, M134]
  vs -127.7k measured here.
Matching: model global MC agauss rsh sigma 2.05% (3k) vs 1.73% (u)
[derived]; **no per-device Pelgrom/mismatch term in the 3k model**
(mis_r exists only on ppolyf_u) — local matching UNKNOWN from PDK
files, divider/attenuator mismatch MC owed (scenario-based).
Noise: model kf 2.62e-26 af1 (3k) vs 2.4e-23 af1.79 (u); thermal
same at same R; flicker PSD ratio ~0.01 [E, model-form + WL area
8.57x smaller] — noise sim owed, do not claim.
Bulk change NWELL/vdd -> substrate/vss: poly on field oxide, fox
cap to substrate in model; drawn area 8.57x smaller, substrate
coupling into fb/na/nb to check in PEX/noise.

## DRC / LVS [M] verbatim
Foundry DRC variant D: `DRC RESULT: FAILURE (16 violation(s))` —
all density: DCF.1a x8, DCF.1b, PL.8, M1.4/M2.4/M3.4/M4.4/M5.4,
MT.3. **Geometry = 0.**
LVS deep 5LM/mim-B/mim_cap=2/11K/poly_res=3k/combine/top_lvl_pins/
check_ports: `INFO : Congratulations! Netlists match.`
Extracted 3k values exact vs augmented (R1 994140, R2 946800,
RA1 699930, RA2 500010, RB1 683970, RB2 515970, Rgpd/Rcpu
3300000, bulk VSS); Cgpre extracted 5pF VSW-GPRE over mega field.

## Sim [M] (sim/sim136.py, ngspice42, real ppolyf_u_3k model)
Anchor = Mission108 candidate deck reproduced exact
(35.82/34.46/43.15 dB). Candidate: divider/attenuator/mega as
ppolyf_u_3k instances at drawn L/W, Rz/Rgc/Rg/Rsense ideal as
anchor. v3.3, iload 5mA, PSRRmin 100Hz-10MHz.
| cond | PSRRmin anchor->136 | vout anchor->136 | Iq uA | na/nb delta |
|---|---|---|---|---|
| tt27 | 35.82 -> 35.78 dB | 2.492296 -> 2.492295 V | 532.5->532.3 | +0.37/+0.23 mV |
| ss105 | 34.46 -> 34.45 dB | 2.492122 -> 2.492122 V | 526.7->525.9 | +0.36/+0.22 mV |
| ff-40 | 43.15 -> 43.42 dB | 2.492797 -> 2.492797 V | 535.1->535.7 | +0.39/+0.24 mV |
gpre ~2/6/2 uV both. PSRR@819.2kHz 37.85->38.03 / 34.79->34.88 /
48.56->48.78 dB. Ratio-pair cancellation confirmed in sim;
absolute-current TC/corner shift does not move PSRR/vout here.
NOT simmed: startup inrush, brownout/backfeed/latch, load step,
noise, mismatch MC, peaking/loop, PEX. Ideal Vref/bias fixtures.

## Retained requal / limits
Density fill die-level (16 items, PL.8 returned vs 134);
divider/attenuator mismatch MC (no PDK Pelgrom — scenario only);
post-layout PEX + MC/noise (substrate coupling, Cgpre-over-resistor
parasitics, tighter routing); startup/brownout/reverse with mega
corner/TC range; EM/IR (spine/trunks unchanged width, shorter);
trim/bootstrap/Cmid reserve, inrush 58.9mA board limit, bulk
body/gp dynamic wells — all as LDO134. Craft accept pending owner
drawing review. Production HOLD, no push, AFE not closed,
0 fully qualified.
Rerun: klayout-venv python gen136_ldo.py; ./run_verify136_ldo.sh;
python draw136_ldo.py; python3 sim/sim136.py
