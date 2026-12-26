# Mission 091-A — PGA bootstrap transition-charge/droop fix, driver integrated
2026-12-26. Isolated `mission091_pga/`, schematic only, NO layout, NO push,
production frozen/HOLD, temp ≤105 °C. Candidate w1.25 switches, Rf=16.510 kΩ
(090 ideal-clock candidate), real bootstrap driver integrated in every tran
deck. Same pre-registered gate: fold ≤0.55 µV (ss105, f1) AND asym ≤0.5 %
(all tran corners) AND |gain err| ≤2 % AND system SNDR20 ≥85 dB (086 ADC
RSS). 126 decks, all rc=0, no error/timestep aborts in logs
(`scripts/run091.py` + `scripts/analyze091.py` → `results/results091.json`).
Labels: [M] measured ngspice, [E] arithmetic/model on measured,
[U] idealised/unqualified, [paper] literature technique mapping.

**Headline: ALL pre-registered gates PASS with the real driver integrated
[M+E] — the 090 integrated FAIL (gain −18…−23 %) is retired. Root cause was
timing, not plateau level: driver gate edges ran 74–88 ns early vs the fixed
chbr demodulator (inverted-signal window every transition) and the divider
reset stepped before link disconnect on turn-off. Fix is clock sequencing
only — no larger caps, no stronger devices, no Rf change. Failures retired:
1 (driver-integrated gain/asym/ripple). NOT production-qualified: startup
oxide margin thin (ff driver 4.92 V vs 5 V), clock-skew tracking, triple-well,
resistor-ratio mismatch, layout/PEX remain open (below).**

## Papers — applicable techniques [paper, paraphrased, PDFs not republished]
- Drung & Storm, TIM 2011 (10.1109/TIM.2011.2114030): adjustable
  compensation charge injected at each clock edge to cancel input-chopper
  switching spikes; output chopper held hi-Z for a 230 ns guard band after
  each edge so transients dissipate before demodulation; input RC/spike
  filtering. → Applied here: guard-band principle (chbr lag retained +
  extra non-overlap, §3). Dummy/comp-charge variant tested and rejected
  (§3) — compensation charge is the fallback if skew budget fails.
- Pertijs & Kindt, JSSC 2010 (10.1109/JSSC.2010.2060253): ping-pong
  auto-zero + chop at f_AZ/2 (slow-settling nulling loop) gives ripple-free
  output without extra transients; dedicated settling phases short the
  stage output after phase transitions so settling transients never reach
  the output/nulling loop; chopper switches toggle while the stage is
  disconnected. → Applied here: settling/guard phase analogue (extended
  non-overlap before chbr demodulates) was the decisive asym fix.
  Ping-pong AZ itself NOT adopted: doubles input stage (area/power/fold
  re-qualification) and is unnecessary — ripple is already nulled by
  synchronous boxcar demod [E, §4].
- Kim & Jang, ACCESS 2025 (10.1109/ACCESS.2025.3583830): reference-driver
  flicker noise transfers unshaped to the DSM output (like input noise);
  they upsize reference-generator devices instead of chopping it, and chop
  the first integrator at fs/2 after sampling. → Analogue here: bootstrap
  plateau is a "reference" for Ron; upsizing driver/caps (v2) was tested
  and made asym worse (more injected charge), so plateau impedance is not
  the limiter at this fchop. Bias/reference noise itself is NOT in these
  decks (ideal current sources) [U] — ref-noise budget still owed at
  system level, per Kim's warning.

## 1. Root cause, falsified stepwise (tt27, w1.25, Rf 16.510 k) [M]
| variant | gain err % | asym % | ripple mVpp | offset µV |
|---|---:|---:|---:|---:|
| base = 090 driver+timing | −23.314 | 1.321 | 113.0 | +8.6 |
| diag = base, chbr shifted −75 ns only | −0.992 | 0.990 | 68.9 | +0.9 |
| v1 = cmd re-aligned, div=cmd+25 ns both edges | −1.558 | 0.395 | 60.9 | +2.0 |
| v2 = v1 + link/pre ×2.7 W, Cb/div/Cpg ×3 | −1.669 | 0.472 | 61.2 | −0.7 |
| v3/v3b = v1 + divider lift ratio up | −1.61/−1.63 | 0.39/0.40 | 60.9/61.0 | +0.8/+1.0 |
| v1p5/p8/p11/p15 = v1 + cmd shift +5/+8/+11/+15 ns | −0.48/+0.10/+0.56/+1.21 | 0.31/0.33/0.29/0.26 | 56.0/52.6/48.8/43.2 | — |
- diag proves misalignment is ~22.3 pp of the 23.3 pp gain loss.
- v1 sequencing: lift step AFTER link connect, divider reset AFTER
  disconnect+pull (090 reset before disconnect, dragging the gate through
  partial conduction). Plateau unchanged (chn 4.06→3.99 V droop 72 mV,
  chp_b −0.59→−0.53 V; lift ≈+0.71/−0.56 V vs ±0.9 ideal) yet gain
  recovers to −1.56 %.
- v2 stronger/larger: plateau +20 mV only, asym worse — injected charge
  scales with device width. Rejected (also +caps area).
- v3 lift trim: peak up (4.72/4.81 V, oxide worse), plateau identical —
  plateau is leakage/clamp-set, not divider-set. Rejected.
- Gain sensitivity to cmd↔chbr skew ≈ +0.18 pp/ns [E on M]: timing is the
  gain-setting element. Optimum tt shift ≈ +8 ns.

## 2. Asym ss−40 fix — guard/settling phase [M]
v1p8 corners: gain −0.83…+0.72 % ✓ all, but asym ss−40 0.602 % ✗
(ideal clocks 0.488 % — margin was already thin). Shift +11 ns does not
move it (0.601 %). Tested at tt27/ss−40:
- dummy half-TG charge comp (Drung analogue): asym ss−40 0.603 %,
  offset +21 µV worse. Rejected.
- weaker link (w6→3, slower edges): tt asym 0.004 % but ss−40 0.684 %.
  Rejected.
- **vnonov = v1p8 + B-phase delayed extra 10 ns (non-overlap 32→42 ns,
  Pertijs settling-phase analogue): asym ss−40 0.380 %, tt 0.158 %,
  gain +0.31/+0.47 %, ripple down. Adopted as candidate.**

## 3. Candidate vnonov, integrated, all corners [M]
w1.25, Rf 16.510 kΩ, 090-size driver devices/caps, cmd shift +8 ns,
div = cmd +25 ns, B guard +10 ns, chbr unchanged.
| corner | gain err % | asym % | ripple mVpp (@+20/0 mV) | offset µV | Idd mA |
|---|---:|---:|---:|---:|---:|
| ss105 (3.0 V) | +0.904 | 0.307 | 48.5 / 15.8 | −7.0 | 0.327 |
| ss−40 (3.0 V) | +0.314 | 0.380 | 50.0 / 16.9 | +1.2 | 0.329 |
| tt27 (3.3 V) | +0.466 | 0.158 | 48.0 / 18.5 | +2.5 | 0.332 |
| ff−40 (3.6 V) | −0.242 | 0.008 | 47.2 / 20.1 | −2.2 | 0.334 |
Fold (static clocks at conservative lift 0.6 V, ss105 f1): 0.5189 µV ✓
(PSD@fc 24.26 nV/√Hz; lift-0.9 ideal was 0.4962 µV). SNDR20 86.70 dB
[E, 086 ADC RSS] ✓. **Gate: fold ✓ asym ✓ (max 0.380) gain ✓ (max 0.904)
SNDR ✓ → ALL_PASS, driver integrated.**
Ripple 47–50 mVpp raw; 1-chop-period boxcar demod residual <0.05 µVpp
[E on periodic M waveform] — synchronous averaging still required.
End-of-phase settle dev 383–547 µV in-ref [M] (sampled value ≠ mean;
boxcar/end-phase timing remains an architecture constraint).

## 4. Oxide / startup / Ron [M]
- Driver (5 V devices) gate-terminal max, integrated: 4.32 ss105 /
  4.33 ss−40 / 4.50 tt27 / 4.74 ff−40 V — <5 V ✓ (ff margin 0.26 V).
- TG (3.3 V devices) oxide bound settled: 2.99/3.04/3.22/3.45 V <3.6 ✓.
  All-time bound incl. t=0 uncharged-driver transient: up to 3.86 V ff —
  bound method (any clock vs any terminal) + artificial uic start, not a
  proven device stress; startup-sequence deck is the meaningful check:
- Startup (Vdd ramp 5 µs, logic 0, enable 6 µs, standalone TG load):
  driver oxide max 4.45 ss105 / 4.72 tt27 / **4.92 ff−40 V (<5 V, margin
  0.08 V — thin, retained risk)**; TG oxide max 2.99/3.26/3.47 V
  (<3.6 V, ff margin 0.13 V — thin).
- Ron per TG (staircase Vcm): ss105 2.91 kΩ@0.5 V → 9.88 kΩ@2.5 V
  (ratio 3.40), @1.5 V 4.37 kΩ; tt27 ratio 2.60, @1.5 V 2.55 kΩ.
  Plateau chn ss105 3.78→3.69 V, ff−40 4.33→4.27 V (droop 56–92 mV).
- Negative-node nfet bulk=u assumes triple-well/deep-nwell [U, as 090].

## 5. THD / MC (candidate, driver integrated) [M+E]
- THD chopped 25.6 kHz, 20 mVpk, period-mean demod: tt27 0.124 %
  (−58.1 dB, H3 −60.3 dBc), ss105 0.126 % (−58.0 dB). Better than 090
  ideal-clock 0.195/0.205 %. 50 Hz chopped THD NOT_RUN (tran length).
- MC transistor mismatch only (seeds 2001+, Rf/R1/Cfb ideal [U]):
  tt27 n=8 gain +0.48±0.05 %, asym 0.224±0.060 % (max 0.312),
  offset sd 152 µV; ss105 n=6 gain +0.92±0.05 %, asym 0.301±0.059 %
  (max 0.382), offset sd 303 µV. Gain/asym MC sample passes; offset
  spread remains large (mismatch charge injection) — no yield claim,
  n small, resistor-ratio mismatch + fold MC NOT_RUN.

## PPA [M+E]
Total Idd (PGA+buffer+driver) 0.327–0.334 mA → 0.98 mW ss105 /
1.09 mW tt27 / 1.20 mW ff−40. Driver standalone Idd 0.9–6.2 µA.
Driver caps 13.8 pF total ≈ 6,900 µm² @2 fF/µm² MIM [E] — unchanged
from 090 (fix is sequencing, zero area/power cost vs 090 driver).
Skew budget [E]: gain margin at ss105 (+0.904 vs 2 %) ≈ 6 ns of
cmd↔chbr skew; clock-gen must generate cmd/div/chbr from one tree with
tracking delays — deck uses ideal sources [U], skew/jitter NOT_RUN.

## Retained FAIL / NOT_RUN
FAIL retained: base/diag/v2/v3 variants (above, evidence), dummy-comp
offset, weak-link ss−40 asym, startup oxide margins thin (not failed).
NOT_RUN: clock-gen circuit + skew/jitter/PVT tracking, resistor-ratio
mismatch/TC + trim, fold MC, 50 Hz THD, RRL/notch, ping-pong AZ,
bias/reference noise (Kim), ADC kickback, layout/DRC/LVS/PEX, foundry
SOA + triple-well confirmation. Evidence: decks/ 126, logs/, raw/
~1.3 GB regenerable (excluded from manifest), results/results091.json,
MANIFEST.sha256. No layout, no push, production HOLD.

## Failures retired: 1
Driver-integrated PGA gain/asym/ripple FAIL (090) → ALL_PASS at w1.25 /
Rf 16.510 kΩ with sequencing-only fix. Next single experiment: clock-gen
deck (cmd/div/chbr from one delay tree, PVT + skew sweep ±10 ns) to
qualify the 0.18 pp/ns sensitivity, plus startup oxide clamp if ff
margin must grow; in parallel MC n≥30 with resistor-ratio scenario.
