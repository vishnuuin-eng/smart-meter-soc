# Mission 090 workstream A — PGA gain recentre / ripple / THD / MC / bootstrap driver
2026-12-26. Isolated `mission090_pga/`, schematic only, NO layout, NO push,
production frozen/HOLD, temp ≤105 °C. Baseline 089 boost+0.9 V w1.0, same
069 template (hash asserted in `scripts/run090.py`), same pre-registered gate:
fold ≤0.55 µV (ss105, f1) AND asym ≤0.5 % (all tran corners) AND
|gain err| ≤2 % AND system SNDR20 ≥85 dB (086 ADC-select RSS).
101 decks, all rc=0 (`scripts/run090.py` stages recentre/cfb/bootstrap/
variant/thd/mc + `scripts/analyze090.py` → `results/results090.json`).
Labels: [M] measured ngspice, [E] arithmetic/model on measured,
[U] idealised/unqualified, [web] literature.

**Headline: w1.25 switches + Rf recentre passes ALL pre-registered gates
under ideal boosted clocks [M+E] — first all-gate pass in this chain.
But the real bootstrap driver, integrated, FAILS badly (gain −18…−23 %),
so the failure is NOT retired for a manufacturable PGA: ideal-clock pass,
driver-integrated fail. Failures retired: 0 (driver/oxide-startup remain).**

## Web research [web]
- Bootstrapped switches give signal-independent Vgs/Ron, but clock boosting
  beyond Vdd raises oxide-reliability concerns and needs thick-oxide devices
  (JSSC 2025, DOI 10.1109/JSSC.2025.3606117); gate-oxide transient overstress
  in bootstrapped SC circuits degrades lifetime (IEICE 2008,
  DOI 10.1093/ietele/e91-c.3.378). → driver here uses 5 V devices, all-terminal
  oxide checked incl. startup.
- Chopper ripple: ripple-reduction loop (RRL) reported 26 dB ripple rejection
  with SC notch LPF (Analog ICs & Sig. Proc. 2018, DOI
  10.1007/s10470-018-1214-5); AC-coupled RRL creates a notch at fchop and
  relaxes output-LPF requirements (Appl. Sci. 2020, DOI 10.3390/app10010348).
- Gain set by resistor ratio: ratio tolerance/drift limits uncalibrated gain
  accuracy to ~±0.1 % class even before circuit systematics; factory trim or
  digital scaling per gain setting is standard (US Pat. 7,202,805).
- Mismatch: Pelgrom σ(ΔVth)=AVT/√(WL); foundry statistical models are the
  fitted source — used here via GF180 `sw_stat_mismatch=1` [web + PDK].

## 1. Gain recentre [M]
Rf 16 kΩ → 16.470 kΩ (+2.938 %, = 089 tt27 correction), w1.0, ideal clocks:
| corner | gain err % | asym % | ripple mVpp | offset µV in-ref |
|---|---:|---:|---:|---:|
| ss105 | +0.466 | 0.401 | 55.7 | +3.1 |
| ss−40 | −0.333 | **0.509 ✗** | 65.1 | +12.1 |
| tt27 | +0.020 | 0.427 | 62.4 | +15.0 |
| ff−40 | −0.800 | 0.362 | 67.6 | +16.5 |
Fold 0.5186 µV ✓ (PSD@fc 24.25 nV/√Hz), SNDR20 86.70 dB [E] ✓, gain ✓ —
but asym ss−40 regressed 0.486→0.509 % ✗. Smaller recentre Rf=16.43 kΩ
(+2.69 %) does not fix it (asym 0.507 %, gain +0.221/−0.577/−1.043 %).
**Decisive variant w1.25 + Rf=16.510 kΩ (+3.19 %):**
| corner | gain err % | asym % | ripple mVpp |
|---|---:|---:|---:|
| ss105 | +0.407 | 0.413 | 58.4 |
| ss−40 | −0.409 | 0.488 | 65.7 |
| tt27 | −0.008 | 0.408 | 63.6 |
| ff−40 | −0.811 | 0.295 | 68.0 |
Fold 0.4962 µV ✓ (PSD@fc 23.22 nV/√Hz), SNDR20 86.94 dB [E] ✓.
**ALL_PASS (ideal clocks [U])**, asym margin thin (0.488 vs 0.5, ss−40).
Rf/R1/Cfb in deck are ideal components [U] — ratio mismatch/TC not included.

## 2. Ripple mitigation [M+E]
Ripple unchanged by recentre/w1.25: 55–68 mVpp, rms 5.0–6.8 mV @+20 mV.
- **Boxcar/synchronous demod [E on M waveform]:** 1-chop-period moving
  average nulls ripple exactly for periodic waveform; window-length error
  ±1 % leaves 0.41–0.55 mVpp, 5 % leaves 0.89–1.12 mVpp. End-of-phase
  sampling spread 0.55–2.07 mV. → ADC synchronous averaging is the cheapest
  ripple killer if timing is locked to fchop (architecture decision).
- **Passive RC tap fc≈5 kHz (R=318 kΩ, C=100 pF) [M]:** lpf-node ripple
  1.67 mVpp ss105 / 1.18 mVpp ff−40 in tran, but settling-contaminated
  (τ=31.8 µs > deck length, mean still 11 mV off) — upper bound only.
  Analytic penalty [E]: resistor noise 72.6 nV/√Hz at output =
  0.203 µVrms in-ref in 500 Hz band (vs fold budget 0.55 µV), cap area
  ≈50,000 µm² @2 fF/µm² MIM. **Not viable** as drawn.
- **Cfb increase [M]:** 47→220 pF: ripple pp 55.7→50.9 mV ss105, rms
  5.03→4.58 mV, but fold 0.519→0.647 µV ✗ (PSD@fc 29.9 nV/√Hz, BW 39.8 kHz),
  gain shifts −0.58 pp. 470 pF: gain err −7.6/−8.1 % ✗✗. **Rejected.**
- RRL/notch [web]: 26 dB reported rejection would leave ~3.4 mVpp [E
  scenario]; circuit NOT_RUN. No pre-registered ripple gate exists.

## 3. THD [M waveform, E demod]
Chopped, period-mean demod, fin=25.6 kHz (fchop/16), 20 mVpk:
tt27 THD 0.195 % (−54.2 dB, H2 −54.8 dBc dominant), ss105 0.205 %
(−53.8 dB). Static-clock core THD @500 Hz, 20 mVpk: −130 dB (numerical
floor) → distortion is chop/asym-driven, not core nonlinearity, at 20 mVpk.
At 100 mVpk THD ≈12 % chopped / 14 % static, fund only 0.67–0.69 Vpk —
output stage saturates; linear range ≪100 mVpk at gain ×8. THD at
50 Hz chopped NOT_RUN (tran length); 25.6 kHz result is the proxy [U].

## 4. Monte Carlo [M, bounded]
Transistor mismatch only (`sw_stat_mismatch=1`, global=0, seeds 1001+),
recentred w1.0, chopped tran ±20/0 mV: tt27 n=6, ss105 n=4.
tt27: gain err mean +0.05 % sd 0.07 %, asym mean 0.435 % sd 0.036 %
(max 0.482), offset in-ref sd 147 µV, ripple 62.2±1.1 mVpp.
ss105: gain +0.49±0.003 %, asym 0.399±0.017 %, offset sd 214 µV.
Limits [U]: n small (no yield claim), Rf/R1/Cfb ideal so resistor-ratio
mismatch (the dominant gain-spread term per [web]) excluded, fold/PSD MC
NOT_RUN, w1.25 MC NOT_RUN. Offset sd ~150–210 µV in-ref is large vs the
3–19 µV systematic offset — mismatch charge injection/switch mismatch
needs a bigger-n run on the w1.25 candidate.

## 5. Bootstrap driver [M]
Real circuit replacing ideal clocks: per-clock bootstrap cap (600/800 fF) +
capacitive-divider lift (300/200 fF n, 400/100 fF p) + cascode precharge
with bootstrapped gate (1.5 pF) + link/pull devices, all 5 V
(`nfet/pfet_05v0`, L=0.7 µm; L=0.5 µm is below model bin — deck error).
Negative-node nfet bulk=u assumes triple-well/deep-nwell isolation [U].
Standalone (4-TG gate load, Vcm=1.45):
| corner | chn plateau V | chp plateau V | driver Idd | driver oxide max | TG oxide max |
|---|---:|---:|---:|---:|---:|
| ss105 (Vdd3.0) | 3.832 (+0.83) | −0.653 | 0.6 µA | 4.32 V | 2.80 V |
| tt27 (Vdd3.3) | 4.103 (+0.80) | −0.625 | 1.0 µA | 4.50 V | 3.05 V |
| ff−40 (Vdd3.6) | 4.361 (+0.76) | −0.580 | 4.0 µA | 4.74 V | 3.28 V |
Boost short of ±0.9 V ideal, droop over phase (peak 4.50/−1.19 tt27).
Driver oxide <5 V nominal all-terminal incl. transitions (ff margin
0.26 V); TG oxide <3.6 V ✓ settled and all-time standalone.
Startup (Vdd ramp 5 µs, clocks low, enable 6 µs): chn peak 4.72 V tt /
4.93 V ff, driver oxide max 4.72/4.93 V (<5 V, ff margin 0.07 V — thin),
TG oxide max 3.27/3.48 V (<3.6 V, ff margin 0.12 V — thin) [M].
Ron with driver (staircase Vcm 0.5–2.5, per TG): ss105 3.64 kΩ@0.5 V →
12.35 kΩ@2.5 V (ratio 3.39), @1.5 V 5.50 kΩ vs 4.63 kΩ ideal-boost w1.0;
tt27 ratio 2.60. Flatness similar, Ron higher (lower boost).
**Integrated into PGA [M]: FAIL.** Gain err −21.4 % ss105 / −23.3 % tt27 /
−17.7 % ff−40, asym 1.9–3.8 %, ripple 90–146 mVpp, settle dev
2.3–2.7 mV in-ref. Plateau levels/timing look correct in waveform;
failure is transition charge/edge-rate + droop + chbr misalignment, not
DC level. Driver is NOT qualified; ideal-clock gate pass does not transfer.

## PPA [M+E]
PGA+buffer Idd 0.326–0.330 mA → 0.98 mW ss105 / 1.09 mW tt27 / 1.19 mW
ff−40 (ideal clocks). Driver adds 0.6–4 µA standalone [M], caps total
13.8 pF ≈ 6,900 µm² @2 fF/µm² MIM [E] (13,800 @1 fF/µm²), switches small.
w1.25 vs w1.0: no Idd change, ripple +~1 mVpp, fold −0.022 µV.
Passive-RC LPF area/noise and Cfb area above make both PPA-negative.

## Retained FAIL / NOT_RUN
FAIL retained: driver-integrated PGA (gain/asym/ripple), w1.0-recentred
asym ss−40, Cfb220 fold, Cfb470 gain, THD @100 mVpk, startup oxide margins
thin (not failed). NOT_RUN: w1.25 MC + fold MC, RRL/notch circuit,
50 Hz chopped THD, trim packet circuit, resistor-ratio mismatch/TC,
layout/DRC/LVS/PEX, ADC kickback interaction, foundry SOA for 5 V devices
and triple-well availability. Evidence: decks/ 101, logs/, raw/ ~493 MB
regenerable (excluded from manifest), results/results090.json,
MANIFEST.sha256. No layout, no push, production HOLD.

## Next single experiment
Fix driver transition charge: stronger/faster link + smaller droop
(larger Cb, lower divider impedance), align chbr to actual gate edges,
re-run integrated tt27/ss105 dv±20/0 — gate is gain/asym back to
ideal-clock values (w1.25 candidate). In parallel: w1.25 MC n≥30 with
resistor-ratio mismatch scenario, since asym margin is only 0.012 pp.
