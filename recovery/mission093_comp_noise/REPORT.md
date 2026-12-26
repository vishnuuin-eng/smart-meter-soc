# Mission093-C — comparator MC/kick/CMFB + tran-noise/.noise system
2026-12-26. GF180 3.3 V, schematic only, layout gated, NO push, production
HOLD, gates ≤105 °C, none relaxed, fnoicor policy retained (f1 = worst-case
flicker FAIL evidence where it fails, f0 = interim). Candidate: 091
cmfb_half+b1p (dual-pair CMFB, Ccomp 15 pF adopted here), fresh seeds
930xxx–934xxx. 836 decks, `scripts/run093.py` → `results/results093.json`.
Labels [M] measured deck, [E] arithmetic/estimate, [U] unqualified.
No owner spec exists for comp offset/kick/noise; PASS language is vs
provisional gates only.

**Headline: offset/kick/CMFB statistics now bounded at larger n and hold;
system SNDR20 estimate 86.70 dB (f1) / 87.24 dB (f0) at ss105 [E RSS] —
but this excludes comparator decision noise, which is NOT negligible
unless integrator gain to the comparator is ≥~16 (see §3, new quantified
risk). True device tran-noise is not available in ngspice-42 [M proof];
calibrated TRNOISE preamp sampling cross-checks .noise within ~30 %.
Failures retired: 0 fully qualified. NOT_QUALIFIED overall.**

## Web basis
- ngspice transient noise exists only as explicit `TRNOISE(NA NT NALPHA
  NAMP)` independent sources; transistor/resistor device noise is not
  added to `.tran`, and there is no periodic-noise analysis — switched
  circuits need noise injected as explicit sources sized from the OP
  (ngspice manual, transient-noise chapter
  https://nmg.gitlab.io/ngspice-manual/analysesandoutputcontrol_batchmode/analyses/transientnoiseanalysis_atlowfrequency.html ;
  https://www.thebricd.org/biomedical-ic-design/part-5/ch30/ ).
  White PSD of TRNOISE: S = 2·NA²·NT.
- Chopped-amp baseband PSD is the odd-harmonic folding sum
  S_out(f)=Σ_odd 4/(π²k²)·[S(kfc−f)+S(kfc+f)]/… i.e. white + flicker
  residue near fc (https://www.thebricd.org/biomedical-ic-design/part-2/ch09/ );
  same weights as 086–091 fold integral used here.
- Static preamp + latch: preamp shields input from latch kickback, latch
  offset/noise divide by preamp gain; comparator noise blurs decisions
  with error prob. Q(|Vid−Vos|/σn)
  (https://www.thebricd.org/biomedical-ic-design/part-3/ch16/ ;
  https://www.omarelsawy.com/notes/analog-design/comparators/comparators/ ).
  Consistent with Chen ISCIT2005 separation principle adopted in 091.

## 1. Comparator offset MC (fresh seeds, mismatch on) [M]
DC method Vos=−Vdiff/A (A measured: 29.18 tt / 24.68 ss105 / 34.17 ff−40
cmfb_half):
| set | n | Vos mean mV | σ mV (95 % CI) | range mV | CM mean/σ |
|---|---:|---:|---:|---|---|
| tt27 cmfb_half | 100 | −0.015 | **0.584** (0.50–0.67) | −1.58…+1.30 | 1.6472 V / 2.54 mV |
| ss105 cmfb_half | 60 | −0.081 | **0.610** (0.50–0.72) | −1.97…+1.30 | 1.6491 / 2.70 mV |
| ff−40 cmfb_half | 60 | +0.028 | **0.585** (0.48–0.69) | −1.35…+1.62 | 1.6460 / 2.61 mV |
| tt27 cmfb (full) | 60 | +0.008 | 0.648 (0.53–0.76) | −1.21…+1.80 | 1.6498 / 1.57 mV |
| tt27 cmfb_half+global | 40 | +0.080 | 0.502 (0.39–0.61) | −0.78…+1.11 | 1.6467 / 2.66 mV |
| tt27 + R-load mismatch σR=0.5 %/load [E scenario, ideal-R PDK decks] | 80 | −0.001 | **0.708** (0.60–0.82) | −1.56…+2.05 | 1.6475 / 2.36 mV |
R-mismatch increment √(0.708²−0.584²)=0.40 mV [E] — exactly the 091
estimate; realistic σ≈0.71 mV, 3σ≈2.12 mV, |Vos|<2 mV ≈99.5 % [E Gaussian].
Tran decision bisection (6 iter, 0.125 mV res.): tt cmfb_half σ0.70 mV
n=16 (mean −0.14, range −1.56…+0.94); ss105 σ0.36 n=8 (small-n, do not
over-read); base no-preamp tt σ1.03 n=8. Preamp improvement retained.
CM σ 2.5–2.7 mV for cmfb_half vs 1.57 mV full cmfb — halved CMFB loop
gain (T0 7.5–7.9 dB vs 12.4–13.0 dB, §2) costs CM accuracy, not offset.

Kick MC (floating 2 pF source, mismatch seeds) [M]:
| set | n | CM peak mean/max mV | CM pp max | diff peak max mV | delay mean/max ns | correct |
|---|---:|---:|---:|---:|---:|---|
| tt Vid5 mV | 32 | 0.167/0.171 | 0.351 | 0.115 | 44.5/46.9 | 32/32 |
| tt Vid1 mV | 16 | 0.175/0.176 | 0.361 | 0.046 | 56.8/63.0 | 16/16 |
| ss105 Vid5 mV | 16 | 0.163/0.166 | 0.325 | 0.101 | 82.4/86.3 | 16/16 |
Kick distribution is tight (σ≈0.002 mV CM) — mismatch does not threaten
the 091 kick retirement (conditional on preamp+bucket adoption).
Idd static 28.20±0.07 µA tt, 27.62±0.08 ss105 [M]; energy in 0.5–1.1 µs
window 91.6 pJ tt / 79.6 pJ ss [M, includes static preamp burn].

## 2. CMFB robustness [M]
OP grid cmfb_half (corners × Rload ±20 % × Vcm 1.0–2.3 V × Vdd 3.0–3.6 V):
output CM 1.6407–1.6575 V (error −9.3…+7.5 mV vs 1.65) excluding vrefcm
shifts; vrefcm ±50 mV → CM tracks to 1.597–1.600 / 1.696–1.698 V
(transfer ≈0.97, vrefcm accuracy still transfers [U source not designed]).
Idd 22.7–33.9 µA over grid (28.2 tt / 27.6 ss / 28.8 ff nominal).
Loop (series injection [E], Ccomp 15 pF): cmfb_half bucket 1 pF
T0 7.5–7.9 dB, UGB 0.32–0.52 MHz, PM 80–93°; bucket 2 pF PM 60–76°;
bucket 0.5 pF PM 95–103° (PM>90 = injection-point artifact, do not cite
as margin). Full cmfb bucket1 PM 54–70°, bucket2 ff−40 PM 40° — bucket
growth is the PM risk for full variant, not for cmfb_half.
Tran: startup ramps 1/10/100 µs tt+ss (+ff 10 µs): CM settles ≤5 mV by
3.4/10.6/100.1 µs tt (i.e. ≤0.6 µs after ramp end for ≥10 µs ramps),
overshoot max 2.13–2.23 V on 1 µs ramp, no latch/oscillation.
Vdd step 3.0→3.6 V: CM excursion 1.638–1.715 V, settle 1.18–1.24 µs.
Vcm step 1.2→2.1 V: dip to 1.583 V, settle 0.90–1.03 µs.
vrefcm step 1.60→1.70 V: settle 1.17–1.25 µs.
**Large overdrive retained risk [M]: Vid=±50 mV saturates preamp, CM
falls to 1.540 V tt / 1.412 V ff−40 (ss105 only 1.645 V); recovery to
≤5 mV after Vid→0 takes 1.33 µs tt / 2.03 µs ff.** If Int2 can present
≥50 mV diff to the preamp, decisions in the ~1–2 µs after overdrive
removal are at shifted CM — system must bound preamp Vid or blank
decisions [U, Int2 swing not frozen].

Area/power [E]: gate area preamp 680 µm² + latch ~460 µm²; resistors
1.93 MΩ total (2×165k loads + 800k/200k divider + 600k rbias) ≈30.9k µm²
@16 µm²/kΩ (15.4k @8, 61.8k @32); Ccomp 15 pF ≈3.0k µm² MOS @5 fF/µm²
(7.5k MIM @2); buckets 2 pF ≈0.4–1.0k. **Total ≈35–41k µm²/ch,
×3 ch ≈105–123k µm²; divider+rbias resistors dominate.** Power
93 µW/ch tt, ×3 ≈280 µW always-on [E on M Idd]. Sharing bias branch
across 3 ch and MOS pseudo-R divider are the area levers [P, not run];
duty-cycling still owed [P]. vrefcm generator area/power not included [U].

## 3. Noise: tran-noise attempt + .noise PSD folding [M+E estimate]
(a) Device tran-noise proof [M]: identical comparator tran deck, seeds
1/2/3, no TRNOISE source → bit-identical waveforms (same hash). ngspice-42
adds no device noise to .tran. (b) Latch+TRNOISE deck aborts
"timestep too small, t=0.5 µs" at the clock edge in every form tried
(E-source, series source+Rser, PWL clocks, gear, reltol 1e-3) [M] —
latch decision tran-noise NOT obtained; do not claim it.
(c) Working calibrated form [M+E]: preamp+bucket only, series
TRNOISE(NA=240 µV, NT=5 ns) sized from .noise white PSD at 100 kHz
(23.95 nV/√Hz f1 tt, S=2·NA²·NT), Rser 1 kΩ, sample diff output at
0.52 µs, refer by gain 29.18. Equivalent input noise σ = 33.6/23.8/29.4 µV
at Vid 0/100/200 µV, n=16 each (pooled ≈29 µV [E]); mean ≈0. Cross-check
.noise integrated 10 Hz–1 MHz = 23.8 µV f1 tt — agreement within ~25 %
given white-only injection + sampling BW [E]. (All trnpre decks abort at
stop time 0.93 µs after data complete to 0.93 µs; sample at 0.52 µs
unaffected.) Flicker is not in the white TRNOISE injection [U].

Comparator preamp .noise (diff, bucket 1 pF) [M]:
| corner/f | spot nV/√Hz @1k/10k/100k/1M | integ µV 1–500 Hz | 10 Hz–1 MHz | 10 Hz–10 MHz |
|---|---|---:|---:|---:|
| tt f0 | 55.9/22.3/14.3/13.1 | 3.88 | 14.26 | 41.40 |
| tt f1 | 180.3/61.6/24.0/14.6 | 12.80 | 23.82 | 46.68 |
| ss105 f0 | 61.6/25.3/16.9/15.7 | 4.26 | 16.88 | 49.66 |
| ss105 f1 | 197.8/67.8/27.0/17.2 | 14.03 | 26.88 | 55.00 |
| ff f0/f1 | —/20.0–56.8/12.2–21.6/11.0–12.5 | 3.59/11.84 | 12.16/21.43 | 34.72/40.04 |
Decision-noise σ≈24–27 µV (f1, 1 MHz integ.) at preamp input. Referred
to meter input through PGA×8 and integrator gain Gint [E scenarios]:
Gint=4 → 0.84 µV (system SNDR20 86.70→82.5 dB, FAIL); Gint=16 →
0.21 µV (→86.3 dB); Gint=64 → 0.05 µV (→86.7 dB). **Gint (Int2 swing
gain to comparator) must be frozen ≥~16 or comparator noise eats the
gate — this term is absent from the 086 behavioural ADC RSS [U].**

PGA .noise (091 template, lift 0.6 V static clocks) [M] + fold [E]:
| corner/f | PSD@fc nV/√Hz | fold µV k≤7 | unchopped 1–500 Hz µV |
|---|---:|---:|---:|
| ss105 f1 | 24.26 | **0.519** (reproduces 091) | 15.55 |
| ss105 f0 | 21.71 | 0.468 | 4.92 |
| tt f1 | 16.43 | 0.360 | 7.69 |
| tt f0 | 15.75 | 0.347 | 2.30 |
Fold k=1→1,3→1..7: 0.488→0.509→0.519 µV ss f1 (harmonics beyond 7
excluded, PSD deck to 3 MHz; tail [U] small by 1/k² weights [E]).

System SNDR20 [E RSS, PGA fold + 086 ADC behavioural select median
91.01 dB ktc2 / 94.94 dB ktc8 at 20 mV g8 → ADC-side 0.398/0.253 µV]:
| case | total µV | SNDR20 dB | ≥85 |
|---|---:|---:|---|
| ss105 f1 ktc2 | 0.654 | **86.70** | pass [E] |
| ss105 f0 ktc2 | 0.615 | 87.24 | pass [E] |
| ss105 f1 ktc8 | 0.577 | 87.78 | pass [E] |
| tt f1 ktc2 | 0.537 | 88.42 | pass [E] |
| ss105 f1 unchopped | 15.55 | 59.18 | **FAIL retained** |
| ss105 f0 unchopped | 4.92 | 69.14 | **FAIL retained** |
Chopping is mandatory at both fnoicor settings; f1 flicker policy FAIL
is retained for any unchopped path. Estimate limits [U]: static-clock
PGA noise (driver/clock jitter/ripple demod not in noise deck), 086 ADC
behavioural median (OTA PSD proxy, ref PSD assumed), comparator noise
excluded (above), bias/ref noise ideal sources, no PEX/layout.

## Failures retired / retained (honest)
- Retired at schematic level (conditional): kick MC spread (max CM
  0.176 mV over 64 mismatch seeds), CMFB CM error ≤9.3 mV over grid +
  MC σ2.7 mV, startup/step recovery ≤~1.2 µs. Offset σ bounded
  0.58–0.61 mV transistor-only, ~0.71 mV with σR=0.5 % scenario [E].
- Retained: large-overdrive CM collapse/recovery 1.3–2.0 µs; vrefcm
  source undesigned; resistor area dominance; comparator decision
  noise vs unfrozen Gint (FAIL if Gint≈4); unchopped flicker FAIL
  f1 (59.2 dB) and f0 (69.1 dB); latch tran-noise unobtainable in
  ngspice-42 (abort [M]); no real Int2 chain deck, no PEX/layout.
- Failures retired fully qualified: **0**. Production HOLD, layout
  gated, nothing pushed.
Next single experiments: freeze Int2 Gint/swing and run real chain deck
(PGA→Int→preamp+latch, Vid bound + blanking); vrefcm generator +
shared-bias/pseudo-R area variant; comparator noise with foundry
fnoicor answer (policy unchanged until then).
