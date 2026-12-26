# Mission 088 — analog: decouple Ron from charge (short-L vs boosted gate)
2026-12-25. Isolated `mission088_analog/`, NO push, production frozen/HOLD.
112 ngspice-42 decks (`scripts/run088.py`, copy-modified from 087; 069 PGA
template hash asserted = 087's), all rc=0, 416 s. Labels [M] measured,
[E] arithmetic/model, [U] unqualified/idealised. Same pre-registered gate as
087: fold resid ≤0.55 µV (ss105, f1) AND asym ≤0.5% (all tran corners) AND
|gain err| ≤2% AND system SNDR20 ≥85 dB (086 ADC select RSS, as 087).
**Verdict: NO candidate passes all gates. Failures retired: 0. But the two
levers split cleanly — short-L and boost both fix fold+SNDR; only boost fixes
asym; both break gain err worse than baseline (below).**

## Setup
inW2 (input m48, as 087) + input TG switches w=1.5 µm (087 best) ×
{base L=0.5, short L=0.28, short L=0.30, boost L=0.5 +0.9 V}. Boost [U]:
ideal split clocks, n on=Vdd+0.9/off=0, p on=−0.9/off=Vdd, same 30 ns
edges/timing as chop; no bootstrap cap/driver/level-shifter, no signal
tracking (not a true bootstrap). Noise ss105 f1 static-phase; chopped tran
±20/0 mV × ss105/ss−40/tt27/ff−40 (087 method, last-2-period mean);
Ron vs Vcm 0.2–3.1 V step 0.1, Vds=10 mV, 4 corners; standalone TG
injection (on→off into 1 pF, Vcm 0.5/1.45/2.5, ss105/ff−40),
feedthrough (off, ±100 mV src step, 1 pF), leakage (off, Vds=±100 mV).
Baseline reproduces 087 swi1.5 exactly (fold 0.6242 µV, asym 1.716%,
gain −2.344%, SNDR20 85.62) [M] — deck identity verified.

## 1. PDK-qualified min L for nfet/pfet_03v3: 0.28 µm [M, file evidence]
- Model `sm141064.ngspice` (sha256 69a7ab87…): `.subckt nfet_03v3/pfet_03v3`
  default `l=2.8e-7`; all 16 bins (each corner section) `lmin=2.8e-7`,
  first L bin 0.28–0.5 µm, wmin=0.22 µm.
- DRC `klayout/.../drc/rule_decks/poly2.rb` (sha256 e7539c43…): PL.2_LV
  gate width (channel length) = 0.28 µm. 3.3 V devices are non-dualgate
  (`comp.rb`: comp_3p3v = not v5_xtor/dualgate; dualgate = 5/6 V thick
  gate), so PL.2_MV (0.6/0.5/0.7/0.55 µm, 5/6 V only) does not apply.
- L=0.28 and L=0.30 are both model-qualified; L=0.28 is exactly at the
  DRC/model minimum (no margin — layout grid/OPC not checked [U]).

## 2. Gate table [M + E SNDR]
| cand | PSD@fc ss105 nV/√Hz | fold µV ≤0.55 | asym max % ≤0.5 | gain err max % ≤2 | SNDR20 dB ≥85 | ALL |
|---|---:|---|---|---|---|---|
| base L0.5 | 29.10 | 0.624 ✗ | 1.716 ff−40 ✗ | 2.344 ff−40 ✗ | 85.62 ✓ | FAIL |
| short L0.28 | 23.12 | **0.494 ✓** | 2.208 ss−40 ✗ | 3.882 ff−40 ✗ | 86.96 ✓ | FAIL |
| short L0.30 | 23.64 | **0.505 ✓** | 2.066 ss−40 ✗ | 3.629 ff−40 ✗ | 86.84 ✓ | FAIL |
| boost +0.9 L0.5 | 22.52 | **0.481 ✓** | **0.417 ss−40 ✓** | 4.088 ff−40 ✗ | 87.10 ✓ | FAIL |
Unchopped flicker unchanged (15.60 µV all) [M]; Idd 326–330 µA all [M]
(boost driver power not included [U]). SNDR20 ktc8 variant: 86.44/88.12/
87.97/88.31 dB [E]. 201 mV control unchanged from 087 (94.11 dB, PGA
bypassed assumption) — not re-run.

## 3. Chopped tran detail [M] (gain err% / asym% / ripple mVpp @+20 mV)
| cand | ss105 | tt27 | ss−40 | ff−40 | offset in-ref range µV |
|---|---|---|---|---|---:|
| base | −1.07/0.56/36.7 | −1.56/1.18/45.7 | −1.00/0.36/50.4 | −2.34/1.72/53.3 | −4.7…+15.6 |
| short L0.28 | −2.27/1.04/52.9 | −2.89/1.20/60.1 | −2.43/**2.21**/48.7 | −3.88/0.92/67.3 | −0.9…+9.5 |
| short L0.30 | −2.05/1.09/49.8 | −2.65/1.38/56.9 | −2.24/**2.07**/47.6 | −3.63/1.22/64.5 | −1.5…+9.3 |
| boost | −2.98/**0.39**/60.7 | −3.34/**0.35**/65.3 | −3.77/**0.42**/66.8 | −4.09/**0.20**/68.8 | +9.9…+21.5 |
- **Short-L falsified as a complete fix**: fold/SNDR pass with margin, but
  asym and gain err get *worse* than baseline at every corner and ripple
  grows ~1.3×, despite standalone injection charge halving (§5). Lower Ron
  alone does not decouple the tran error — faster/more complete charge
  transfer into the gate nodes apparently dominates the period-mean error.
- **Boost is the only asym fix so far**: asym ≤0.42% all corners (vs
  1.72% base), consistent with flatter Ron(Vcm) (§4). But gain err
  −3.0…−4.1% (all corners) and ripple 61–69 mVpp fail/worsen. Gain-err
  corner spread is 1.11 pp (boost) vs 1.34 pp (base) / 1.61 pp (L0.28):
  a single-point gain cal at tt would leave ≈±0.75 pp residual [E] — but
  the pre-registered ≤2% uncalibrated gate FAILs; gate not moved.
- Settling/distortion proxy [M, DC tran only, THD NOT_RUN]: end-of-phase
  sample deviation from period mean, in-ref, worst corner: base 450 µV,
  L0.28 645 µV, L0.30 627 µV, boost 631 µV; sample spread ≤2.23 mV.
  No candidate settles cleaner; asym above is the distortion proxy.

## 4. Ron vs Vcm [M, Vds=10 mV, single TG w1.5]
Ron @Vcm=1.45 V (Ω): ss105 base 9327 / L0.28 3430 / L0.30 3880 / boost 2971;
tt27 3692/1717/1889/1830; ff−40 1870/1002/1082/1196; ss−40 7954/2388/
2740/1852. Short-L cuts Ron 2.7× ss105 (more than L ratio 1.79× — bin
change), boost 3.1×. In-rail Ron max/min (ss105): base 21.1k/2.58k = 8.2×
(peak @1.8 V), L0.28 7.39k/1.62k = 4.6×, boost 6.80k/2.08k = 3.3× —
boost flattens Ron(V) most, matching the asym result. Full 0.2–3.1 V
curves in results088.json; Vcm>Vdd points include bulk-diode conduction,
not Ron [flagged in data].

## 5. Standalone TG [M]
- Injection on→off into 1 pF, ΔV (mV = fC): @Vcm1.45 ss105 base −0.321 /
  L0.28 −0.273 / L0.30 −0.283 / boost −0.342; ff−40 −0.788/−0.376/−0.411/
  −0.854. @Vcm2.5 ss105 +1.959/+1.027/+1.111/+2.525; @0.5 ss105 −1.294/
  −0.678/−0.729/−1.498. Short-L ≈ halves injected charge at signal
  extremes (area ∝L ✓); boost *increases* it (larger gate swing) yet
  still fixes asym in-circuit — asym is Ron(V) driven, not charge driven.
- Feedthrough (off, 200 mV src step, 1 pF): ΔV ≈0.3 µV ss105 / 0.9 µV
  ff−40, identical all candidates — model overlap-cap floor, not
  discriminating [U]; clock feedthrough is inside the injection numbers.
- Leakage (off, Vds=±100 mV): ≤0.9 pA all candidates/corners, identical
  values (1e-13 A increments) — gmin/model floor, not resolved [U].
  No leakage penalty is *demonstrated* for short-L, and none can be
  claimed absent below ~1 pA from these decks.

## 6. Boost oxide check vs 3.6 V [M bound, U startup]
Simultaneous clock-vs-switch-terminal |Vgs/Vgd| bound from tran node
voltages: settled (last 2 periods) boost worst 3.27 V ff−40 (ss105 2.67,
tt27 2.98) — **< 3.6 V PASS settled**. All-time bound 4.66 V FAIL, but
driven solely by t≈0 .ic/uic inconsistent initial solution (g nodes jump
to 3.56–3.76 V for <0.5 ns; baseline shows the same artifact, 3.85 V).
Excluding t<10 ns, boost ff−40 bound = 3.07 V. Real power-up sequencing
with boosted clocks is NOT qualified (no POR/ramp deck) — oxide is
settled-pass, startup-unproven, and a clamp/sequencing requirement if
boost is adopted. Clock extremes −0.9…+4.5 V at ff−40 also exceed rails
for any real driver device [U].

## 7. Next single experiment (quantified, NOT run)
Boost fixes fold+asym+SNDR; only gain err/ripple fail, both ∝ injected
charge/ripple. Boost has fold margin (0.481 vs 0.55) to spend on smaller
W: **boost × w{0.75, 1.0} L0.5** (charge ∝W, Ron still ≤ base w1.5 by
§4 scaling [E]) and/or **boost +0.5 V × w1.5**, same gate, ss105 noise +
4-corner tran. Short-L alone is falsified (§3); short+boost not
recommended until gain-err mechanism (ripple→period-mean) is attacked,
e.g. ripple filter/sampled demod — architecture change, owner-visible.
Advanced-clock (bottom-plate) timing remains untested.

## Retained FAIL / NOT_RUN
FAIL retained: all-candidate ALL_PASS (gain err every candidate; asym
base/short; fold base). NOT_RUN: MC/mismatch, THD/sine tran, device
tran-noise/PSS (ngspice-42 limit, as 087), bootstrap driver circuit +
its power/oxide/startup, layout/DRC/LVS of L0.28 switches, ref-buffer
noise (086 assumption carried), full-chip. Evidence: decks/ 112,
logs/ 113, raw/ 193 MB regenerable (excluded from manifest),
results/results088.json, MANIFEST.sha256. No push, production HOLD.
