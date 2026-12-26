# Mission 089 — analog workstream A: boost × smaller-W / lower boost
2026-12-26. Isolated `mission089_analog/`, NO layout, NO push, production
frozen/HOLD. 69 ngspice-42 decks (`scripts/run089.py`, copy-adapted from 088;
069 PGA template hash asserted; + `scripts/ripple_fullspectrum.py`
post-analysis), all rc=0, 690 s. Labels [M] measured, [E] arithmetic/model,
[U] unqualified/idealised. Same pre-registered gate as 087/088: fold resid
≤0.55 µV (ss105, f1) AND asym ≤0.5% (all tran corners) AND |gain err| ≤2%
AND system SNDR20 ≥85 dB (086 ADC select RSS).
**Verdict: NO candidate passes all gates; failures retired: 0.
boost+0.9 V × w1.0 is the best point so far — fold/asym/SNDR pass, only
uncalibrated gain err fails (−3.65% worst), and that error is mostly a
systematic offset: tt-cal / design-recentre arithmetic leaves ≤0.82%
residual at all corners [E, re-sim owed].**

## Setup
inW2 (input m48) + input TG L=0.5 µm × {boost+0.9 V w0.75, boost+0.9 V w1.0,
boost+0.5 V w1.5}. 088 boost+0.9 w1.5 imported as reference (not re-run).
Boost [U]: ideal split clocks n on=Vdd+boost/off=0, p on=−boost/off=Vdd,
30 ns edges, no bootstrap cap/driver/level-shifter, no signal tracking.
Noise ss105 f1 static-phase; chopped tran ±20/0 mV × ss105/ss−40/tt27/ff−40
(last-2-period mean, as 087/088); Ron vs Vcm 0.2–3.1 V, Vds=10 mV, 4 corners;
standalone TG injection into 1 pF (ss105/ff−40, Vcm 0.5/1.45/2.5).
TG feedthrough/leakage NOT_RUN (088: model floor, non-discriminating).

## 1. Gate table [M + E SNDR]
| cand | PSD@fc ss105 nV/√Hz | fold µV ≤0.55 | asym max % ≤0.5 | gain err max % ≤2 | SNDR20 dB ≥85 | ALL |
|---|---:|---|---|---|---|---|
| ref088 boost+0.9 w1.5 | 22.52 | 0.481 ✓ | 0.417 ✓ | 4.088 ✗ | 87.10 ✓ | FAIL |
| **boost+0.9 w1.0** | 24.32 | **0.520 ✓** | **0.486 ss−40 ✓** | 3.654 ff−40 ✗ | **86.69 ✓** | FAIL (gain only) |
| boost+0.9 w0.75 | 25.90 | 0.554 ✗ (thin) | 0.478 ss−40 ✓ | 3.303 ff−40 ✗ | 86.33 ✓ | FAIL |
| boost+0.5 w1.5 | 23.83 | 0.509 ✓ | 1.024 ss−40 ✗ | 3.734 ff−40 ✗ | 86.80 ✓ | FAIL |
Unchopped flicker 15.60 µV all [M]; Idd 326 µA noise / 0.326–0.330 mA tran
all [M] (boost driver power excluded [U]). SNDR20 ktc8 variant:
87.77/87.31/87.91 dB (w1.0/w0.75/+0.5) [E].
- Smaller W spends fold margin exactly as predicted (Ron↑): w0.75 fold
  0.554 µV FAILs by 0.004 µV — no margin, treat as fail, gate not moved.
  w1.0 keeps fold pass with 0.030 µV margin; asym margin is thin
  (0.486 vs 0.5, ss−40).
- Lower boost (+0.5 V) keeps fold/SNDR but **loses the asym fix**
  (0.60–1.02% vs 0.35–0.49% at +0.9 V): asym needs the full +0.9 V
  Ron(V) flattening. Boost voltage is not a free knob to trade down.
- Gain err improves monotonically with smaller W (4.09→3.65→3.30% worst)
  but no W in {0.75,1.0,1.5} reaches ≤2% uncalibrated.

## 2. Chopped tran detail [M] (gain err% / asym% / ripple mVpp @+20 mV)
| cand | ss105 | tt27 | ss−40 | ff−40 | offset in-ref range µV |
|---|---|---|---|---|---:|
| boost+0.9 w1.0 | −2.42/0.39/55.8 | −2.85/0.41/62.5 | −3.20/0.49/65.2 | −3.65/0.35/67.6 | +3.2…+16.1 |
| boost+0.9 w0.75 | −2.06/0.35/52.2 | −2.51/0.41/62.0 | −2.79/0.48/64.7 | −3.30/0.40/68.8 | +0.2…+13.5 |
| boost+0.5 w1.5 | −2.32/0.60/54.9 | −2.85/0.71/60.9 | −2.99/1.02/60.7 | −3.73/0.62/66.6 | +3.3…+16.9 |
Settling proxy [M, DC tran, THD NOT_RUN]: end-of-phase deviation in-ref
worst corner w1.0 562 µV, w0.75 514 µV, +0.5 V 591 µV (088 w1.5: 631 µV) —
smaller W settles slightly cleaner; no candidate is clean.
Oxide bound settled [M]: w1.0 3.28 V, w0.75 3.28 V, +0.5 V 2.87 V — all
<3.6 V PASS settled; all-time bound 4.3–4.8 V is the t≈0 .ic artifact
(as 088), startup sequencing still NOT qualified [U].

## 3. Ron / injection [M]
Ron @Vcm=1.45 V ss105 (Ω): w1.0 4543, w0.75 6010, +0.5 V w1.5 4103
(088: boost w1.5 2971, base w1.5 9327). In-rail Ron max/min ss105:
w1.0 10.29k/3.15k=3.3×, w0.75 13.47k/4.17k=3.2×, +0.5 V 9.32k/2.26k=4.1×
— +0.5 V flattens Ron(V) less, matching its asym fail.
TG injection @Vcm1.45 ss105 into 1 pF (fC): w1.0 −0.229, w0.75 −0.172,
+0.5 V −0.338 (088 boost w1.5 −0.342) — charge ∝W as expected; gain err
improvement with smaller W is charge/ripple-driven, fold degradation is
Ron-driven. The two meet near w1.0.

## 4. Gain-cal feasibility [E from measured corners]
Gain err is mostly systematic (all corners −2.1…−3.7%), corner spread only
1.32 pp (w1.0). Per candidate (w1.0 / w0.75 / +0.5 V / ref088 w1.5):
- Correction needed: +2.48…+3.79 / +2.10…+3.42 / +2.37…+3.88 /
  +3.07…+4.26 % (one-sided: gain must only be increased).
- **Single-point cal at tt27** (production room-temp trim): residual at
  other corners max |0.82| / 0.82 / 0.91 / 0.78 % (ff−40 worst, ss105
  +0.45/+0.46/+0.55/+0.37) — inside a 2% band with >2× margin, *if* a
  post-cal gate is adopted (owner decision; pre-registered uncalibrated
  gate still FAILs, not moved here). Temp slope ss: ~0.7–0.8 pp/145 °C.
- **Design recentre** (resistor-ratio +2.94% for w1.0, = tt correction):
  arithmetic residual ≤0.82% all corners uncalibrated [E hypothesis —
  assumes shift applies equally; noise/ripple/asym after recentre
  NOT_RUN, re-sim owed before any gate claim].
- Trim/packet range: corner-only one-sided 0…+3.8% (w1.0); recentred
  design needs only ±0.66% for corner spread. With +2 pp margin for
  MC/mismatch/ageing (NOT_RUN — real range must exceed corner-only):
  nominal-centred ±5.8% or recentred ±2.7%. LSB: 0.2%/step → quant
  residual ≤0.1%, 39 codes/6 bit (±3.8% range); 0.1%/step → ≤0.05%,
  77 codes/7 bit; 0.05%/step → ≤0.025%, 153 codes/8 bit. Recentred ±2.7%
  at 0.1%/step = 55 codes/6 bit. Packet/trim circuit itself NOT simulated
  [U]; cal fixes mean gain only, not asym or ripple.

## 5. Ripple: LPF / canceller estimate [M spectrum + E filtering]
Ripple pp barely moves (52–69 mVpp all candidates/corners @+20 mV;
15–19 mVpp @0 mV) — smaller W / lower boost do **not** fix ripple pp.
Spectrum [M]: pp is chop-edge spikes — k1–7 harmonics (fchop=409.6 kHz)
hold only 14–27% of ripple energy; rms 4.8–6.7 mV, p1–p99 29–42 mVpp.
Full-spectrum Butterworth filtering of the measured waveform [E]
(worst corner ff−40, w1.0; other candidates within ~10%):
| filter | resid mVpp out | resid µVpp in-ref | droop @500 Hz | phase @50 Hz |
|---|---:|---:|---:|---:|
| 1-pole fc=10 kHz | 0.198 | 24.7 | −0.125% | 0.29° |
| 1-pole fc=5 kHz | 0.099 | 12.4 | −0.496% | 0.57° |
| 1-pole fc=2 kHz | 0.040 | 5.0 | −2.99% | 1.43° |
| 2-pole fc=5 kHz | 0.001 | 0.1 | −0.005% | 0.81° |
| 2-pole fc=10 kHz | 0.004 | 0.5 | ~0% | 0.41° |
An LPF kills ripple magnitude easily (fchop/band ratio ~800×); the real
costs are 50 Hz phase (energy phase cal already mandatory), 500 Hz droop
(calibratable if stable), settling, and driving the SC ADC input
(kickback interaction NOT_RUN [U] — LPF topology/buffer is an architecture
decision, owner-visible). Synchronous canceller/notch [E scenarios]:
36.6 dB depth needed for 1 mVpp out, 52.5 dB for 0.16 mVpp; 30 dB depth
leaves 2.14 mVpp (267 µVpp in-ref), 40 dB leaves 0.68 mVpp — far worse
than a 1-pole 5 kHz LPF on magnitude, and spike-phase sensitive.
No pre-registered ripple gate exists; targets above are illustrative.

## 6. Next single experiment (quantified, NOT run)
**boost+0.9 w1.0 + gain recentre +2.94%** (feedback ratio), same gate,
ss105 noise + 4-corner tran: [E] predicts gain err ≤0.82% all corners with
fold 0.520 / asym 0.486 / SNDR 86.69 carried over — first candidate with a
credible all-gate pass path. Risks: recentre may move ripple/asym/fold
slightly; asym margin thin (0.014 pp); MC/mismatch still NOT_RUN.
In parallel (architecture, owner-visible): LPF fc 5–10 kHz 1–2 pole
between PGA and ADC + phase cal, vs sampled demod; bootstrap driver
circuit + startup oxide sequencing remain unbuilt [U].

## Retained FAIL / NOT_RUN
FAIL retained: all-candidate ALL_PASS (gain err every candidate; fold
w0.75; asym +0.5 V). NOT_RUN: MC/mismatch, THD/sine tran, tran-noise/PSS,
bootstrap driver + power/oxide/startup, gain-recentre re-sim, LPF/canceller
circuit, packet/trim circuit, layout/DRC/LVS, ref-buffer noise (086
assumption carried), full-chip. Evidence: decks/ 69, logs/ 71, raw/ 159 MB
regenerable (excluded from manifest), results/results089.json,
MANIFEST.sha256. No layout, no push, production HOLD.
