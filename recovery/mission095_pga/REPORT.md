# Mission095-A — PGA fold/THD/MC re-run at Rf=16.186k, real clockgen+driver
2026-12-26. GF180MCU 3.3 V smart-meter PGA only, schematic only, no layout,
no AFE PVT/MC, no push, production HOLD, ≤105 °C. ngspice-42
(`~/workspace/tools/ngspice42/usr/bin/ngspice`). Candidate: w1.25 switches,
Rf=16.186 kΩ, R1=2 kΩ, Cfb=47 pF, real `clockgen093` (iref=12.5 µA,
cunit=180 fF, copied to `src/`, sha256-identical to 093) + real bootstrap
driver (DRV090). Labels: [M] measured, [E] arithmetic/model on measured,
[U] idealised/unqualified/scenario. 81 decks, all rc=0, no error/abort/
timestep lines in logs (`scripts/run095.py` stages nominal/noise/realres/
thd/mc/ratio + `scripts/analyze095.py` → `results/results095.json`;
raw/ 422 MB regenerable, excluded from MANIFEST.sha256).
Prior: 093 clockgen integrated gain −0.27…+0.34 %, asym ≤0.399 %, ripple
26–32 mVpp at Rf16.186k/iref12.5 µA, fold/THD/MC + resistor-ratio MC owed;
091 fold 0.5189 µV / THD 0.124–0.126 % / transistor MC at Rf16.510k.

**Headline: pre-registered gate ALL_PASS at Rf16.186k with real
clockgen+driver [M+E] — fold 0.5198 µV (≤0.55), asym max 0.399 % (≤0.5),
|gain err| max 0.342 % (≤2), SNDR20 86.69 dB (≥85). Nominal corners
replicate 093 exactly. With real ppolyf_u resistors the gate still passes
(gain −1.001…+0.558 %, asym ≤0.379 %, fold 0.5076 µV) but corner gain
spread widens 0.61→1.56 pp — the Rf recentre was tuned on ideal resistors.
Bounded combined MC (n=3/corner, transistor mismatch incl. clockgen+driver
+ real resistors + resistor-mismatch scenario): no gain/asym sample fails,
asym max 0.429 % (ssm40), offset sd 71–197 µV in-ref retained. THD
25.6 kHz: 0.049 % @5/20 mVpk tt27, 0.157 % @50 mVpk, 0.089 % ss105
@20 mVpk [M+E, corrected estimator — Hann leakage artifact 1.1 % retained
below]. NOT production-qualified: resistor Pelgrom coefficient is not in
the open PDK (scenario only), n=3 MC is not yield, true switching fold
(PSS/PNoise) and 50 Hz THD NOT_RUN, ff oxide bound 3.62 V retained.**

## 1. Nominal corners, ideal R, dv ±20/0 mV [M]
Mean of last 2 chop periods, 24.41 µs tran (093 replication):
| corner | gain err % | asym % | ripple mVpp @+20/0 | offset µV | Idd mA | oxide bound V |
|---|---:|---:|---:|---:|---:|---:|
| ss105 (3.0 V) | −0.251 | 0.258 | 27.18 / 10.09 | −4.0 | 0.361 | 3.044 |
| ssm40 (3.0 V) | +0.342 | 0.399 | 25.85 / 11.18 | +1.9 | 0.365 | 3.130 |
| tt27 (3.3 V) | −0.098 | 0.076 | 29.43 / 15.44 | −0.5 | 0.373 | 3.313 |
| ffm40 (3.6 V) | −0.270 | 0.025 | 31.81 / 19.15 | −4.2 | 0.390 | **3.620** |
Identical to 093 `pga_clk2i12p5rf16186` to all printed digits — deck
replication verified. Boxcar (1-period) residual 0.022–0.146 mVpp [E on M];
synchronous averaging still required. Integrated clock edges rel. cmdA
fall [M]: divA +19.9…+21.3 ns, cmdB guard +51.4…+56.1 ns, divB
+66.6…+72.0 ns, chbr lag +57.6…+63.0 ns, chbr_b +63.8…+70.1 ns
(093 standalone iref12.5: guard 50.7–55.8, lag 51.5–63.0 — consistent).
Bootstrap plateau (decile median) chn 3.883/4.081/4.152/4.407 V
(lift +0.81…+1.08 V over Vdd), chp_b −0.62…−0.88 V; clock range settled
−1.51…+4.92 V. ff oxide bound 3.62 V ≈ 3.6 V TG limit — retained risk
(bound method, as 093; startup chn 5.05 V ff from 093 unchanged, NOT_RUN
here).

## 2. Fold noise / SNDR20 [M+E, static-plateau U]
ngspice has no PSS/PNoise, so switching fold cannot be simulated directly:
static-clock noise at conservative lift 0.6 V (measured plateau lift
0.81–1.08 V, §1), fnoicor=1 as 089–091, fold = odd-harmonic weighted PSD
around fc=409.6 kHz integrated 1–500 Hz (091 method):
| deck | PSD@fc nV/√Hz | fold µV | AC gain50 / BW |
|---|---:|---:|---:|
| ss105 f1 ideal-R | 24.31 | **0.5198 ✓** | 8.091 / 158.5 kHz |
| ssm40 f1 | 14.91 | 0.3274 | 8.093 / 177.8 kHz |
| tt27 f1 | 16.46 | 0.3606 | 8.093 / 177.8 kHz |
| ffm40 f1 | 12.79 | 0.2818 | 8.093 / 177.8 kHz |
| ss105 f1 real ppolyf_u | 23.57 | **0.5076 ✓** | 8.118 / 141.3 kHz |
| tt27 f1 real ppolyf_u | 15.31 | 0.3359 | 8.092 / 177.8 kHz |
| ss105 f0 ideal-R | 21.75 | 0.4693 | — |
| ss105 f1 mismatch MC n=4 | 23.93±0.67 | 0.513±0.013, max 0.529, 0 fails | OP 1.448–1.461 V |
Fold at Rf16.186k ≈ 091 value at 16.510k (0.5189 µV) — recentre does not
move fold. Real resistors slightly lower fold (lower BW at ss sheet).
SNDR20 [E, RSS with 086 ADC side 0.3981 µV, same as 091]: **86.69 dB
ideal-R / 86.82 dB real-R ✓** (≥85). Unchopped in-ref 1–500 Hz noise
15.58 µV ss105 f1 (flicker-dominated, chopping essential). Bias/reference
noise not in decks (ideal current sources) [U, Kim warning retained].

## 3. Real resistors (ppolyf_u) — corner spread widens [M+E]
Geometry W=4 µm, L_R1=22.227 µm (88.9 µm²), L_Rf=182.286 µm (729 µm²),
sized 2 kΩ/16.186 kΩ at tt sheet 350 Ω/sq incl. 30 Ω terminal resistance.
Sheet corners ss420/ff280 move absolute R ±20 %; ratio shifts only via the
non-scaling terminal term [E]: ss ratio +0.224 %, ff −0.323 %. Measured
tran (6 chop periods, mean last 2; settled by period 4 in nominal [M]):
| corner | gain err % real-R (ideal-R) | asym % | ripple mVpp |
|---|---:|---:|---:|
| ss105 | +0.248 (−0.251) | 0.252 | 24.93 |
| ssm40 | +0.558 (+0.342) | 0.379 | 24.02 |
| tt27 | −0.076 (−0.098) | 0.087 | 29.12 |
| ffm40 | **−1.001** (−0.270) | 0.094 | 32.54 |
Gate still passes, but spread 1.56 pp vs 0.61 pp ideal-R: absolute-R
corner moves Cfb pole/BW (ss105 BW 158→141 kHz) and chop charge balance,
not just ratio. **Rf16.186k recentre must be re-centred if/when the
resistor type/geometry is frozen** — e.g. tt-centred geometry would leave
ss ≈+0.3 / ff ≈−0.9 % [E]; factory trim/digital scaling removes centre.
Rf/R1 = 8.093 is not an integer unit ratio (8 units + 186 Ω trim, or
unit=2.023 kΩ with R1=0.989 unit) — unit/common-centroid layout owed.

## 4. MC — transistor + resistor-ratio scenario, bounded [M+U]
Foundry resistor mismatch: open-PDK `ppolyf_u` has `mis_r=0` default and
no Pelgrom coefficient, so ratio MC is a labelled scenario [U]:
σ_R1=0.10 % assumed at 88.9 µm², σ_Rf=0.035 % by Pelgrom area scaling,
σ_ratio=0.106 %, independent per-instance `mis_r` draws (seeded,
`results/mc_resistor_draws.json`, ratio draws −0.230…+0.131 %).
Combined with transistor mismatch everywhere (PGA+buffer+driver+clockgen,
`sw_stat_mismatch=1`, global=0, seeds 9501–9503 paired across dv),
real ppolyf_u, 4 corners × 3 seeds × dv ±20/0 = 36 decks:
| corner | gain err % mean±sd (min…max) | asym % mean±sd (max) | offset µV sd | ripple mVpp |
|---|---|---|---:|---:|
| ss105 | +0.179±0.136 (+0.099…+0.336) | 0.266±0.046 (0.296) | 197 | 25.4±0.7 |
| ssm40 | +0.535±0.190 (+0.321…+0.682) | 0.385±0.039 (**0.429**) | 73 | 24.6±0.6 |
| tt27 | −0.127±0.115 (−0.243…−0.013) | 0.103±0.043 (0.133) | 77 | 29.4±0.3 |
| ffm40 | −0.960±0.030 (−0.986…−0.927) | 0.016±0.013 (0.028) | 71 | 33.6±1.2 |
No gain/asym sample fails (12/12). ssm40 asym margin: max sample 0.429 %
vs 0.5 gate; mean+3sd ≈ 0.50 [E] — margin is thin and n=3 cannot prove
yield. Gain sd 0.03–0.19 % includes the σ_ratio=0.106 % scenario draws.
Offset spread (sd 71–197 µV in-ref) remains large vs systematic offset
(≤4.2 µV) — mismatch charge injection, as 090/091; no offset gate exists,
calibration/AZ decision owed. Deterministic ratio sensitivity [M] tt27:
Rf ±0.2 % → gain err −0.277/+0.134 % (vs −0.098 nominal), i.e.
≈1.03 pp gain per 1 % ratio [E], asym 0.089–0.093 % (≈unchanged).
Scenario table [E]: σ_ratio 0.05/0.106/0.20/0.30 % → gain 3σ
0.15/0.32/0.60/0.90 % uncalibrated.

## 5. THD, real clockgen+driver [M+E]
Chopped, fin=25.6 kHz (fchop/16), period-mean demod over exactly 32 chop
periods = 2 cycles, rectangular DFT (exact integer cycles):
| deck | fund gain | THD % (dB) | H2/H3 dBc | 091-method % | raw-LS % |
|---|---:|---:|---:|---:|---:|
| tt27 5 mVpk | 7.841 | 0.049 (−66.2) | −70.8/−73.8 | 0.149 | 0.042 |
| tt27 20 mVpk | 7.844 | **0.050 (−66.1)** | −77.4/−72.0 | 0.124 | 0.024 |
| tt27 50 mVpk | 7.880 | 0.157 (−56.1) | −70.2/−56.7 | 0.161 | 0.220 |
| ss105 20 mVpk | 7.822 | **0.089 (−61.1)** | −62.8/−79.4 | 0.130 | 0.064 |
Fund gain 7.82–7.88 at 25.6 kHz is Cfb-pole rolloff, not DC gain error.
**Estimator correction retained:** Hann window on the same raw gives
THD 1.10–1.22 % (H2 −38.5…−39.3 dBc) — fund leakage into H2 at k1=2
(symmetric Hann, 2-cycle record), an artifact falsified by rect-DFT and
raw-waveform LS agreement. 091-method (31-period Hann) on this raw gives
0.124–0.161 %, matching 091's 0.124/0.126 % — no THD regression at
Rf16.186k/real clockgen; the corrected THD is lower. 50 mVpk H3 rises
(core nonlinearity onset); 100 mVpk saturation from 090 retained, not
re-run. 50 Hz chopped THD NOT_RUN (tran length), 25.6 kHz is proxy [U].
No pre-registered THD gate exists.

## PPA [M+E]
Idd (PGA+buffer+driver+clockgen) 0.361–0.390 mA nominal → 1.08 mW ss105 /
1.23 mW tt27 / 1.40 mW ffm40; THD decks 0.383–0.407 mA (sine drive).
Resistor area ≈818 µm² + spacing/dummies [E]; clockgen ≈1.5–2k µm² and
driver caps 13.8 pF ≈6.9k µm² as 093/091 [E]. No area/power change vs 093
candidate except resistors now explicit.

## Verdict / retained FAIL / NOT_RUN
- **Gate ALL_PASS** (fold/asym/gain/SNDR20) nominal ideal-R and real-R,
  real clockgen+driver, Rf16.186k. Owed 093 items closed at bounded
  level: fold (+fold MC n=4), THD amplitudes, combined MC sample,
  resistor-ratio scenario + sensitivity.
- Retained risks: ff oxide bound 3.62–3.63 V; ssm40 asym MC margin thin
  (max 0.429 %, mean+3sd≈gate [E]); offset sd up to 197 µV; real-R corner
  gain spread 1.56 pp (ff −1.001 %) eats ±2 % budget before trim;
  Hann-THD artifact (estimator, not circuit).
- NOT_RUN / unqualified: foundry resistor Pelgrom + trim circuit, MC
  n≥30 yield, true switching fold (PSS/PNoise), 50 Hz THD, bias/reference
  + iref/v16/master-clock source noise/PVT, DLL/calibration, startup
  oxide re-run, ADC kickback, triple-well confirmation, layout/DRC/LVS/PEX.
- Failures retired: 0 fully qualified (bounded schematic evidence only).
  Production HOLD, layout gated, nothing pushed.
Next: freeze resistor type/geometry + re-centre Rf on real-R corners,
larger MC (n≥30 ssm40 asym + offset) once foundry mismatch data exists,
iref/v16 source design, then full AFE PVT/MC.
