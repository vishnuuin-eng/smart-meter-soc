# Mission045 — schematic closure slice A: PGA×8 ripple / dynamic gain / sampled noise / MC (2026-12-24)

Baseline Mission044 resistive chopped PGA×8: R1=2k Rf=16k Cfb47p Cmid10p,
bulk=vss, Vcm1.45 (CM≤1.70), fchop409.6kHz, Fs819.2kHz, GF180MCU ngspice,
VDD ss3.0/tt3.3/ff3.6, −40..+105°C. Gates unchanged: SNDR20 ≥85 dB
(≤0.795 µVrms in-ref, 10–500 Hz), no spec weakening. Production HOLD.
No zip/push (parent). Restarted after previous agent error; all prior
results re-read, three extraction/estimator defects found and corrected
below (§5). 259 decks/logs in pga/ (raw 1.4 GB, regenerable, parent
decision to prune).

Verdict: **Ripple closes two ways, but only one also closes noise.
(1) Transistor SC 2-sample canceller (Cs4p×2, TG w4/w8): held ripple
≈0.1–0.2 µVpp (from 42–64 mVpp), held gain error −0.60% ss105 /
−2.11% ff−40, BUT sampled-noise ESTIMATE fails ss105/ff105
(1.01/0.83 µV, 82.9/84.6 dB) — buffer MHz noise aliases through the
instant sampler. Adding series-R aperture (12.5kΩ, τ≈62 ns) fixes the
estimate (0.724 µV, 85.8 dB ss105) with held gain −0.51%/−1.98%.
(2) Passive RC LPF 100k/31.8p (fc50k): ripple 0.31–0.37 mVpp @±20 mV,
noise estimate 0.602 µV incl. LPF-R noise (87.4 dB ss105) — best noise,
but residual ripple sampled at Fs aliases to a phase-dependent offset
up to ~±23 µV in-ref, and 31.8–79.6 pF cap area is unpriced.
Dynamic gain error is chop-timing/charge-injection, not loop gain
(nochop −8.0000 exact); calibration residuals after tt27 1-pt cal
≤0.91% (base) / ≤0.83% (SC), temp-table ≤1.34%/≤0.89% — process
spread dominates, per-die cal required, asymmetry 0.6–2.6% is NOT
calibratable by a gain coefficient. Mismatch MC (n=11): offset
σ_out 1.15–1.29 mV (σ_in 144–161 µV, screen |mean|+3σ 440–505 µV
in-ref) — untrimmed PGA offset FAILS any 500 µV-class budget at
ss−40 and needs system offset cal; gain σ only 0.024–0.112%.
Tran-noise kT/C validation now passes quantitatively (§4).**

## 1) Ripple: spectrum, sync sampling, SC canceller, RC LPF

Base corner table (period means, last 8 chop periods; SC = clean held
window §5):

| corner | base gain / err% / asym% | offset out µV | ripple pp mV @0/+20 | SC held gain / err% / asym% | SC offset µV | held pp mV |
|---|---|---|---|---|---|---|
| ss105 | −7.8619 / −1.73 / 1.21 | +44 | 17.1/42.4 | −7.9524 / −0.60 / 0.77 | +509 | 0.0001 |
| ss−40 | −7.8362 / −2.05 / 1.02 | −12 | 16.9/46.7 | −7.9321 / −0.85 / 0.60 | +319 | 0.0001 |
| ff105 | −7.7370 / −3.29 / 1.68 | +230 | 20.6/56.5 | −7.8649 / −1.69 / 1.13 | +192 | 0.0002 |
| ff−40 | −7.6831 / −3.96 / 2.63 | +214 | 20.0/55.6 | −7.8315 / −2.11 / 1.75 | +14 | 0.0002 |
| tt105 | −7.7900 / −2.63 / 1.83 | +130 | 19.1/50.2 | −7.9040 / −1.20 / 1.17 | +340 | 0.0001 |
| tt−40 | −7.7323 / −3.35 / 2.38 | +142 | 19.2/51.9 | −7.8624 / −1.72 / 1.54 | +191 | 0.0001 |
| tt27 | −7.7655 / −2.93 / 2.08 | +128 | 19.4/50.6 | −7.8866 / −1.42 / 1.39 | +255 | 0.0001 |

IDD 0.328–0.330 mA, 0.99 mW ss / 1.09 tt / 1.19 ff (excl. sampler/LPF,
both passive). Period-mean std 7–12 µV out.

**Ripple is edge spikes, not fchop fundamental** (FFT of one period,
+20 mV): ss105 harm mVpk 0.44@fchop, 0.90@2f, 0.19@3f, 0.93@4f …
1.55@10f; ff−40 0.31/1.90/0.13/1.26…1.27. Even-harmonic comb from
both chop edges. Consequences: (a) MA2/sync-average notch at odd
harmonics does not cancel it — synchronous 2-sample average residual
swept over phase: worst 13.5 mV ss105 / 20.1 ff−40 @+20 mV, best-phase
still 0.11/0.002 mV with sensitivity 6.5/6.9 mV per 10 ns — **sync
sampling alone falsified** (single-sample worst 27–35 mV).
(b) RC LPF attenuates far more than −18 dB@fchop arithmetic: predicted
from harmonic sum 0.315 mVpp ss105, measured 0.311 — exact.

**SC canceller** (Cs1/Cs2 sampled T/2 apart in spike-free windows
0.35–0.75 / 1.57–1.97 µs, charge-share 2.05–2.35 µs, held to next
cycle): held ripple 0.1–0.2 µVpp all corners (droop negligible),
held gain error roughly halves vs period-mean, offset shifts
+14…+509 µV out (sampler TG injection; ss105 worst, 64 µV in-ref).
Variants ss105: Cs8p gain −7.9378/offset +251 µV; Cs4p+1p load
−7.9481/+403; small TG (w2/w4) ff−40 −7.8162/+75 (worse gain).
Sampler loading is part of the measured gain — ADC input load on the
held node is NOT included (1p proxy only).

**RC LPF** (feedback before RC; rerun with .ic+97.7 µs, §5):
fc50k (100k/31.8p): ripple pp @0/+20 mV = 0.028/0.311 ss105,
0.088/0.365 ff−40, 0.065/0.318 tt27; gain −7.886/−7.719/−7.797
(err −1.42/−3.52/−2.54%, loading shifts mean vs base), offset
−4/+169/+86 µV. fc20k (100k/79.6p): ripple 0.015/0.134 ss105,
0.038/0.154 ff−40, same gain/offset. SC-after-LPF falsified:
sampler charge-sharing loads the 100k node (τ=0.4 µs vs 0.4 µs
window), gain err −1.17% ss105 / −3.31% ff−40, asym 2.43%.
LPF settling τ=3.2/8.0 µs (50k/20k) vs signal band fine; cap area
31.8–79.6 pF unpriced (density unconfirmed), R100k area likewise.

## 2) Dynamic gain: diagnosis + calibration

Variants (gain err% ss105/ff−40, base −1.73/−3.96): nochop
−0.003/−0.002 (gain −8.0000, offset −9/+11 µV, ripple 0) ⇒ error is
entirely chop-dynamic, not loop gain/resistors. Cfb10p −1.69/−3.77,
Cfb100p −1.74/−4.01 (weak). Buffer ×2 −1.86/−5.86, IDD 0.32→0.60 mA
(worse, rejected). fchop/2 −10.2/−9.3 (much worse — per-cycle
injection/ripple rectification, not settling). Amplitude 5/10/20 mV:
err −1.68/−1.68/−1.73 ss105, −4.16/−4.07/−3.96 ff−40 (weak).
**Chop edge rate is a first-order sensitivity**: edges 30n→5n
err −8.25/−11.12%, 30n→100n −18.90/−14.26%, ripple 42→66/89 mVpp
ss105. The 30 ns deck edge sits near an optimum of injection vs
overlap; real driver edge variation over PVT is an unqualified risk
and a design lever (edge/delay trimming) — NOT a free parameter to
assume. (Edge decks change effective duty/overlap too; labelled.)
Interaction owed: slice-B PSRR candidate (input TG w6/branch w9)
will move injection/ripple/dynamic gain — PGA re-qual on that core
is mandatory before adoption, not run here (cross-slice).

Calibration residuals (gain err% after coefficient): base 1-pt tt27:
ss105 +1.24, ss−40 +0.91, ff105 −0.37, ff−40 −1.06, tt105 +0.32,
tt−40 −0.43. Base temp-table (tt −40/27/105 interp): ss +0.92/+1.34,
ff −0.68/−0.64. SC held 1-pt: ss +0.83/+0.58, ff −0.28/−0.70,
tt105 +0.22, tt−40 −0.31; SC temp-table: ss +0.61/+0.89,
ff −0.50/−0.39. tt tempco +51.5 ppm/°C (base). Process spread
(~±1%) dominates temperature; per-die 1-pt cal at known temp leaves
~0.3–0.9% over temp/process — energy-accuracy budget must absorb or
temp-table per die. Asymmetry (+20 vs −20 gain split 0.6–2.6%,
ff−40 worst) produces 2nd harmonic, not removable by gain cal.

Sine dynamic (20 mVpk, 4.096 kHz = 100 chop periods/cycle, DFT of
held sequence, 2nd cycle): ss105 held gain 7.9508, THD 0.19%
(2nd 0.302 mVpk), resid 0.48 µVrms out; ff−40 gain 7.8289,
THD 0.45% (2nd 0.695 mVpk), resid 1.12 µV. Period-mean sequence:
gain 7.8613/7.6839, THD 0.31/0.67%. Held gain matches DC SC gain —
no extra sine-frequency dynamic error at 4.1 kHz (band edge 500 Hz
not directly run; 20 ms period infeasible, labelled).

## 3) Sampled noise — ESTIMATE (not tran-noise), corrected

Method as 044: fnoicor=1 static-phase PSD, square-wave chop folding,
measured A(f), β(f) incl. Cfb, alias sum, 10–500 Hz, in-ref /8.
**Correction (§5): buffer noise is NOT shaped by the 170 kHz PGA
pole** (buffer sits after Cmid); 045 first pass understated buffer
alias 0.716→0.088 µV ss105. Corrected totals (µVrms / SNDR20 dB):

| corner | no-LPF Fs | LPF50k Fs | SC instant Cs4p | SC τ50ns Cs4p |
|---|---|---|---|---|
| ss105 | 0.998/83.0 FAIL | 0.588/87.6 | 1.010/82.9 FAIL | 0.724/85.8 |
| ss−40 | 0.788/85.1 | 0.427/90.4 | 0.797/85.0 FAIL | 0.528/88.6 |
| ff105 | 0.819/84.7 FAIL | 0.446/90.0 | 0.834/84.6 FAIL | 0.566/88.0 |
| ff−40 | 0.632/87.0 | 0.316/93.0 | 0.644/86.8 | 0.403/90.9 |
| tt27 | 0.761/85.4 | 0.412/90.7 | 0.774/85.2 | 0.518/88.7 |

Buffer alias dominates no-LPF/SC-instant (0.50–0.72 µV); OTA
0.37–0.67, resistors 0.13–0.17, kT/C (Cs4p avg-of-2) 0.12–0.16.
LPF50k + LPF-R noise (100k thermal alias, 0.127 µV in-ref ss105):
**0.602 µV / 87.4 dB ss105** (tt27 0.427/90.4, ff−40 0.331/92.6).
LPF20k noise identical to 50k (0.588) — alias already LPF-limited.
SC+Rser12.5k aperture: τ=(12.5k+Ron3.1k+Rout)·4p ≥62 ns, so τ50ns
model is conservative; measured held gain −7.9589/−7.8412
(err −0.51/−1.98%), offset +640/−306 µV, held ripple 0.1–0.2 µVpp.
τ100ns estimate 0.671 µV/86.5 dB ss105 (Rser≈22k, settling window
0.4 µs = 4τ, gain/memory cost unmeasured — not run).
Excluded: ADC noise/referral (SC-pin ×4 question open), sampler
injection noise, LPF cap dielectric, layout PEX, slice-B core change.
**85 dB at 20 mV: estimate-pass only via LPF50k/20k (87.4 dB) or
SC+Rser aperture (85.8 dB, thin); SC alone FAILS. NOT qualified.**

## 4) Tran-noise kT/C validation — PASS (quantitative)

First two attempts aborted (timestep-too-small at clock source with
trnoise). Fix: method=gear + reltol0.003/vntol10µ/abstol10p.
Sampler alone (Rsrc2k + TG w4/w8 + Cs, 0.5 µs period, n=230):
source PSD calibrated S0=2σ²τ (50 µV/1 ns deck: measured
S0≈5e-18 V²/Hz). TG Ron measured 3.10 kΩ ss105 (DC deck trn2_ron).
Predicted held std sqrt(S0/(4(Rsrc+Ron)Cs)/2): Cs4p 22.15 µV vs
measured **22.05**, Cs8p 15.66 vs **15.14**; lag-1 ≈0.01/0.09;
no-noise control std 0.72 µV (numerical floor), mean offset
+585 µV (injection, consistent with SC offset order). kT/C
arithmetic in §3 validated; full PGA tran-noise still NOT_RUN
(infeasible at 409.6 kHz chop / 10 Hz band, as 044).

## 5) Defects found on restart (corrected, old numbers superseded)

1. SC held window 2.40–3.30 µs crossed next sample-A (2.791 µs) and
   k=19 ran past tran end: held pp 0.3–2.7 mV and held std
   30–164 µV were artifacts; offsets biased 100–250 µV. Clean
   window 2.40–2.75 µs, k=12–18: pp 0.1–0.2 µV, table §1.
   (results_sc/extra held numbers superseded by finish.sc_clean.)
2. Noise estimator applied 170 kHz pole to buffer noise (§3):
   results_noise sc_ma/nolpf totals superseded by finish2.noise_corr;
   lpf50k totals unchanged (0.588 ss105 reproduces 044).
3. MC first pass σ=0 (sw_stat params before PDK include, PDK reset
   them); rerun with params after include is the §6 table.
4. RC-LPF decks without .ic / short tran: fc20k first pass
   (ripple 3.7 mV, offset −802 µV) was settling artifact;
   finish3 (.ic+97.7 µs) supersedes. results.json merged with
   allow_nan=False (old trnoise NaN replaced).

## 6) Mismatch MC (sw_stat_mismatch, seeds101–111, n=11 screen)

Chopped tran dc0/+20 mV, period-mean extraction. Gain = +20 mV
slope only (asym not in MC).

| corner | offset out mean/σ µV | σ_in µV | screen \|mean\|+3σ in-ref µV | gain mean/σ% | ripple pp mean/max mV |
|---|---|---|---|---|---|
| ss105 | −112/1247 | 156 | 482 | −7.9093/0.024 | 43.8/51.6 |
| ss−40 | −172/1290 | 161 | 505 | −7.8771/0.045 | 48.5/54.7 |
| ff105 | +76/1149 | 144 | 440 | −7.8039/0.078 | 57.8/65.2 |
| ff−40 | +41/1165 | 146 | 442 | −7.7874/0.112 | 56.9/64.6 |

Offset σ is the story: chopped PGA+buffer residual offset mismatch
~150 µV in-ref σ, screen 440–505 µV — **untrimmed FAIL vs 500 µV
class budget (ss−40), system offset calibration mandatory** (ADC
offset cal / PGA trim; range must cover ±3σ≈±470 µV in-ref plus
nominal SC injection offset). Same-seed temp drift: offset
Δ(hot−cold) σ 53 µV out ss / 38 ff (6.7/4.7 µV in-ref), corr≈1.0 —
offset cal at one temp largely transfers. Gain mismatch negligible
(σ≤0.112%) vs dynamic/cal residuals §2. MC with SC sampler / LPF /
slice-B core NOT_RUN. n=11 screen, not yield.

## Retained FAIL / NOT_QUALIFIED

FAIL: SC canceller alone noise estimate ss105/ff105/ss−40
(82.9/84.6/85.0 dB); no-LPF alias ss105/ff105; sync-sampling ripple
residual; SC-after-LPF loading; buffer×2; fchop/2; chop edges
5n/100n; untrimmed PGA offset MC screen ss−40 (505 µV in-ref);
dynamic gain asym ff−40 2.63% base / 1.75% SC (2nd harm, uncalibratable).
NOT_QUALIFIED: SC+Rser aperture noise (estimate, τ model + Rout
unmeasured), LPF cap/R area + ADC sampling phase offset, ADC
noise/referral freeze, PGA on slice-B PSRR core (TG w6/branch w9),
chop driver edge PVT, sampler+ADC load, MC with sampler, real
bias/Vref, layout/PEX, yield. Architecture pick owed (parent/owner):
LPF50k/20k (best noise, cap area, ripple-alias offset) vs
SC+Rser (ripple ~0, thin noise margin, sampler offset) vs hybrid
with buffered LPF.

## Files

run045.py (base/sync/sc/diag/noise/trnoise/mc), run045_extra.py
(SC tt + SC-RC + trnoise retry), run045_finish.py (clean SC, FFT,
RCLPF/edge/sine/ff105-noise/trn2), run045_finish2.py (noise corr,
scR, lpf20), run045_finish3.py (LPF .ic rerun); results.json merged
(base/sync/sc/diag/noise/mc/extra/finish/finish2/finish3) +
results_*.json; run045_*.log; pga/decks+logs+raw (259 decks,
raw 1.4 GB regenerable: `PATH=~/workspace/tools/ngspice/bin:$PATH
python3 run045.py …` then finish/finish2/finish3; resumable cache).
No zip/push (parent).
