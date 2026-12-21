# Day 2 Shared-Bias Qualification — F5 vs Rnb111k Baseline

**Verdict: CONDITIONAL_PASS (bounded research) for F5 as a matched
OTA+bias pair across all six AFE OTAs; FAIL on resistor low-side
tolerance under stress; OWNER_APPROVAL_REQUIRED. NOT adopted, NOT
signoff/freeze, production HOLD, nothing pushed.**
F5 = preferred research candidate (Day 1): Win130/1.8, fold110/7.9,
mirror 30/2+120/4, bias fold ref 22/7.9, Rnb140k. Baseline BASE =
production A: Win120/2, fold50/2, mirror 30/2+120/4, bias fold ref
10/2, Rnb111k. Identical ngspice conditions (GF180MCU, Day-1/CP008
harness methods); thresholds preserved: SC dx err ≤500 µV, PM ≥28°,
SNDR 201 mV fnoicor0 ≥85 dB. fnoicor=1 FAIL and 20 mV FAIL retained
for both. 238 cell decks + 800 MC trials + afe3 OP/comp/tran.

## Headline (measured ngspice unless noted)

| metric | BASE (R111k) | F5 (R140k) |
|---|---|---|
| Int1 SC dx err µV tt/ss/ff | 90/175/370 | **11/11/11** |
| Int1 SC stress µV ff+125°C / V3.6 / ff+V3.6 | 1090/2453/2623 FAIL | **138/26/210 PASS** |
| Int2 SC single-transfer resid µV max (tt/ss/ff/ffT125/ffV3.6/V3.6, up+dn) | 65 | 84 PASS (≤500) |
| Int2 alternating-harness dx err | ~104–128 mV, out CM ~0.45–0.55 V | ~103–118 mV, out CM ~0.40–0.51 V (both FAIL vs 500 µV — see Int2 note) |
| Worst sat margin mV tt/ss/ff (follower OP) | +48/**−92**/+203 (xmnc1) | **+368/+229/+507** (xmtail) |
| na−nd1 mV tt/ss/ff | 173/63/326 | 519/366/672 |
| nb_cascn V tt/ss/ff | 1.966/1.972/1.960 | 1.624/1.626/1.621 |
| Gain dB / GBW MHz / PM° tt | 69.15/23.92/33.4 | 69.47/24.97/31.0 |
| PM° ss/ff; ff+V3.6 gain/PM | 34.6/33.3; 55.09 dB/42.0° | 30.5/29.1; 69.65 dB/29.3° |
| Flicker ND µV f0 tt/ss/ff; f1 tt | 13.092/13.936/12.261; 43.29 | **4.717/5.039/4.422; 15.92** |
| ew nV/√Hz tt f0 | 15.67 | 13.22 |
| SNDR est. 201 mV f0 tt/ss/ff (pass/32) | 80.53/79.93/81.03 (0/32) FAIL | **88.11/87.61/88.55 (32/32) PASS** |
| SNDR est. 201 mV f1 tt; 20 mV f0 tt | 70.28; 60.47 FAIL | 78.94; 67.90 FAIL retained |
| Offset σ mV tt/ss/ff (MC N=200/100/100, fresh) | 1.183/1.209/1.131 | **0.614/0.492/0.573** |
| Follower 100 ppm ns tt/ss/ff | 165/146/163 | 178/166/174 |
| Power mW/OTA+bias tt | 0.5154 | 0.5123 |
| Gate area µm² OTA+bias (resistor excl.) | 2640 | 4474 (+69% vs BASE; −28% vs candB 6240) |

BASE/F5 cell numbers reproduce Day 1 exactly where overlapping
(SC, PM, noise, SNDR), confirming identical conditions.

## All six AFE OTAs (afe3, 3ch × Int1/Int2)

Static OP (rst follower, clocks off; tt/ss/ff, V3.0/V3.6, ff+125 °C):
all six F5 OTAs sit at the cell OP — nb_cascn 1.624 V tt (1.626 ss,
1.621 ff), pb_fold 0.898 V, na−nd1 519 mV tt / 366 ss (ch-V Int1,
bandgap-fed bias: 493 tt, nb 1.67 V — bandgap ibp/ibn ≠ exactly
12 µA), worst-device sat margin **+367 mV tt / +218 ss / +505 ff**
vs BASE +39/−101/+181. At V3.6 F5 margin +400 mV (BASE +51); V3.0
+219 (BASE +21); ff+125 °C +232 (BASE +115). Channels I/N and
Int1/Int2 are identical to <1 mV (same cell, ideal 12 µA replicas);
only ch-V Int1 differs via bandgap bias. vcm/vdac/vref unchanged
(1.650/2.049/1.251/1.216 V tt both). Static-OP Idd is **not** used:
hold-latch bit node is metastable (1.47 V) with en=0/comp precharged,
giving ~5.31 mA crowbar in both variants (Δ −6 µA F5) — harness
artifact, identical BASE/F5. Cycling tran (tb_afe3 timing, tt, 120 µs, avg last 40 µs): BASE 1433 µA / 4.729 mW, F5 1430 µA / 4.718 mW (−0.2%); bit densities identical (0.122/0.939/0.29); vcm ripple 33 vs 32 mVpp. Short window + rst pulse at 100 µs contaminate swing/density absolute values — used only as BASE-vs-F5 equality/power check.

Int2 note: Int2 caps (Cs=Cd=0.25 pF, Cf=1 pF) vs OTA input Cp
(~0.73 pF) make the Day-1 alternating open-loop harness collapse
output CM to ~0.45 V with dx ≈97 mV vs 200 mV ideal for **both**
BASE and F5 (F5 marginally smaller error). That is a
coefficient/CM harness diagnostic, not dynamic settling, and not an
F5 regression; closed-loop x2 swing is bounded by the loop
(sd_mod2 header |x2|≤450 mV behavioural; tran swing ranges not used, see above).
Settling completeness by single-transfer residual (out at phi2+530 ns
minus out at +2120 ns, from reset): Int1 max 20 µV BASE / 22 µV F5;
Int2 max 65 µV BASE / 84 µV F5 over tt/ss/ff/ff+125/ff+V3.6/V3.6
up+down — PASS ≤500 µV both, F5 slightly larger residual but
~6× margin. Follower settling likewise PASS both.

## Comparator reverify under F5 bias

Comparator bias pb_t1/pb_t2 comes from bandgap icp/icn + diode loads,
**not** bias_gen: afe3 OP pb_t1/pb_t2 identical BASE vs F5 to 4
decimals (1.9410/0.8773 V tt; 1.7929/0.9942 ss; 2.0889/0.7607 ff).
Decision tran (tb_comp conditions, pb from afe3 tt OP): correct
polarity at Vid ±5/±20 mV, tt/ss/ff, **identical BASE/F5**; delay
from clk2: tt 86.5 ns (±5 mV) / 80.7 ns (±20 mV), ss 253.3/237.1,
ff 40.3/36.3. PASS, no F5 effect. Comparator offset/noise MC not
re-run (bias unchanged; prior σ retained).

## Cross-swap hazard (shared-bias adoption constraint)

OTA fold sizing and bias fold ref are a matched pair; partial
adoption breaks the AFE:
- **X1 bias-only** (A OTA + F5 bias): fold current ~104 µA (vs 60),
  Idd 243 µA/OTA (+56%, 0.802 mW), ss sat margin −192 mV, Int1 SC
  ss **726 µV FAIL**, flicker ND tt 19.31 µV (worse than BASE
  13.09), PM 40.8°. FAIL.
- **X2 OTA-only** (F5 OTA + A bias): fold starved, follower offset
  +539 mV tt, gain 10.31 dB, GBW 0.54 MHz, SC dx err ~154–194 mV,
  single-transfer resid ~37 mV. Catastrophic FAIL.
Adoption, if ever approved, must swap all six OTAs **and** all six
bias_gens atomically. Bandgap servo bias_gen_lp (Rnb444k) is a
separate cell and must **not** be changed to F5 values.

## Resistor absolute tolerance / TC prep

Rnb sweep (F5, Int1 SC µV; nb tt; ss worst margin):
112k (−20%): ff 296 PASS, ff+125 762 **FAIL**, ff+V3.6 1992 **FAIL**,
nb 1.956 V, ss margin −80 mV. 126k (−10%): ff 115, ff+125 37 PASS,
ff+V3.6 1295 **FAIL**, nb 1.790, margin +74. 140k: 11/138/210 PASS,
nb 1.624, +229. 154k (+10%): 11/11/116 PASS, nb 1.458, +229.
168k (+20%): 11/11/13 PASS, nb 1.294, +210.
BASE for comparison: R88.8k ff 2249 FAIL, R111k 370, R133.2k 12 —
same supply-tracking nb mechanism; F5 shifts the window, does not
remove it. PDK poly Rsh corners are ±20% (ppolyf_u_1k/2k) to
+25/−25% (3k), so −20% is a realistic corner, not a tail: **nominal
stress PASS is not a tolerance PASS.** Low-R + high-VDD is the
binding combination (nb = VDD−I·Rnb tracks VDD).
TC prep: ppolyf_u model tc1=−90 ppm/K, tc2=+0.7 ppm/K² ⇒ R_eff
141.2k at −40 °C / 139.7k at 125 °C; SC ff unchanged (11 µV Int1 at
−40, 138 µV at ff+125 with TC-scaled R). TC is negligible vs
absolute tolerance. Production fix remains a regulated nb_cascn
bias (separate proposal, owner-gated); alternatively Rnb nominal
must move up — but measured R123.2k (154k×0.8) ff+V3.6 = 1483 µV
FAIL and R134.4k (168k×0.8) = 730 µV FAIL, so no resistor-only
nominal in the swept range passes −20% + ff+V3.6; nominal would
need ≥175k (140k/0.8), whose +20% corner (210k, nb≈0.78 V) is
unqualified and likely fold-headroom-limited. Resistor area/type
not yet chosen (140k = 140 squares at 1k/sq, 47 at 3k/sq; area
excluded from gate-area numbers).

## PASS / FAIL / BLOCKED

- **PASS:** F5 matched pair, all six OTAs: Int1 SC ≤210 µV every
  matrix+stress row; Int2 settling residual ≤84 µV; headroom margin
  ≥+218 mV ss / ≥+367 tt (BASE negative ss); gain/GBW/PM ≥28°
  tt/ss/ff incl ff+V3.6; SNDR 201 mV f0 ≥85 dB tt/ss/ff (est.);
  flicker/ew, offset σ, power better than BASE; comparator
  identical/correct ±5 mV; TC effect negligible.
- **FAIL retained:** fnoicor=1 SNDR (F5 78.94 dB tt, D-30);
  20 mV SNDR (67.90 dB); BASE SNDR f0 and stress SC; Int2
  alternating-harness dx/CM both variants (pre-existing coefficient
  diagnostic); X1/X2 partial swaps; **Rnb −10%/−20% under
  ff+V3.6 (and −20% ff+125 °C)**.
- **BLOCKED / owner:** adoption (atomic 6×OTA+6×bias swap only);
  regulated nb bias vs resistor-tolerance disposition; flicker
  corner policy (D-30); 20 mV spec disposition; OTA/bias layout+PEX
  and resistor type/area; silicon correlation; RD-012/G0/Python3.13
  unchanged. No signoff/freeze/tapeout/compliance claim.

## Files

`REPORT.md`, `metrics.json`, `results.json` (238 cell decks + MC +
predict), `afe3_comp_results.json`, `afe3_tran_results.json`,
`scripts/` (day2, mc_predict, afe3_comp, summarize, harness2),
`decks/`, `logs/`, `MANIFEST.sha256`. Raw waveforms deleted after
metric extraction (regenerable from decks+scripts).
