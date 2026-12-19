# Hierarchical transistor-level Monte Carlo (milestone 5aw, 2026-12-19)

User decision (option B, 2026-12-19): transistor-level spec/MC first,
hierarchical circuit development (OTA -> integrator -> comparator ->
modulator -> 3ch), before any SNDR re-spec or loop redesign. This step
measures the real mismatch distributions and re-runs the 5av
behavioural verdict with measured (not assumed) sigmas.
Script: `run_transistor_mc.py`, log `transistor_mc_5aw.log`;
behavioural injection `run_mc_measured.c` / `mc_measured_5aw.log`;
energy `mc_energy_measured_5aw.log`; OTA noise `ota_noise_5aw.log`.

## PDK mismatch exists -- and a model trap

GF180MCU ngspice models carry Pelgrom mismatch
(`sm141064.spice` `.lib fets_mm`: par_vth pfet 6.66 mV.um,
nfet 7.148 mV.um, agauss delvto/mulu0), gated by `sw_stat_mismatch`
(design.ngspice default 0 = OFF; all prior sims ran mismatch-off).

Trap: the mismatch subckt computes Pelgrom area from ONE finger
(`par_weff = par*(w-par_w)`, par defaults to 1) and ignores `m=`.
Our blocks use w=10u m=N fingers everywhere, so naive
`sw_stat_mismatch=1` overstates per-device sigma by sqrt(m)
(input pair m=12: 3.5x). `par=m` makes the Pelgrom area the total
finger area and is electrically inert (feeds only p_sqrtarea).
Measured: OTA offset sigma 3.09 mV naive vs 1.23 mV corrected.
Design files updated to par=m in 5aw (ota_fc_v3, comp_latch,
bias_gen, bias_gen_lp, bandgap); nominal mismatch-off offset
identical before/after (-0.0040 mV, Idd 156.2 uA). agauss is
evaluated at parse time -- ngspice seed commands do not reproduce a
trial; each trial is a fresh process, distributions only
(sigma standard error ~1/sqrt(2N)).

## Block distributions (tt, corrected, mismatch on)

| block | metric | result | 5av assumption |
|---|---|---|---|
| OTA follower | input offset, N=400 | mean -0.014 mV, **sigma 1.23 mV**, p5/p95 -1.94/+2.04, max +5.13 | sigma 2 mV |
| OTA ss / ff | offset, N=200 each | sigma 1.29 / 1.21 mV | -- |
| OTA | Idd, N=400 | 156.0 +/- 1.5 uA (p95 158.6) | 156 uA nom |
| SC integrator Int1 (2p/4p) | offset step/cycle, N=60 | mean +0.022, sigma 0.553 mV/cycle (=1.11 mV input-referred at a1=0.5, consistent with OTA) | -- |
| SC integrator | step at +200 mV, N=60 | 100.09 +/- 0.60 mV (ideal 100; coeff sigma ~0.23% after removing offset-step variance) | cap mismatch 0.15% |
| Comparator stage-1 | input-referred offset (va-vb at clk2, gain -1.29), N=200 | sigma 1.17 mV (early-sample upper bound, see below) | -- |
| Comparator total | decision probit Vid -3..+3 mV, N=80/pt | **sigma 0.72 mV, mean -0.03 mV**; P(high)=0 at -2 mV, 0.988 at +2 mV | sigma 5 mV |
| OTA noise | .noise follower, integrated 1 Hz-100 MHz | onoise_total 218 uV rms; white ~15.5 nV/rtHz @1 MHz | 100 uV/sample |

Comparator note: stage-1 sigma (1.17 mV) exceeds total probit sigma
(0.72 mV) because va-vb is sampled at clk2 rise while stage-1 keeps
developing during latch regeneration -- effective gain at decision
is larger than the -1.29 measured at clk2. Probit total is the
authoritative comparator offset. No hysteresis term exists in this
dynamic latch (precharged/reset every cycle); 5av hysteresis lever
was already benign/dead.

## Modulator / 3-channel (mismatch on, tt, dither on)

sd_mod2, N=6 per input, 70-bit density window, time-weighted Idd
(sample-averaging i(vdd) over non-uniform solver timesteps biases
Idd +8% -- measured; earlier sample-averaged numbers in the log
are superseded):
- Vin=+200 mV: density 0.243 in all 6 trials (expect 0.250,
  nominal 5as 0.243), Idd 498.9 +/- 3.1 uA, out1 range
  0.65-2.61 V (no clipping/limit cycle).
- Vin=0: density 0.505 +/- 0.007 (expect 0.500),
  Idd 502.6 +/- 3.8 uA, out1 1.22-2.09 V.
Density resolution (1/70) cannot resolve the 1.23 mV offset sigma
(density sigma 0.0015); this stage proves loop lock, excursion
headroom and Idd spread under mismatch, not offset.

afe3 (first 3ch sim with 2 pF caps + dither; 5as left it queued),
N=4 mismatch trials: densities V 0.229 / I 0.768 / N 0.389
(expect 0.250/0.750/0.375), Idd 1383.8 +/- 5.2 uA time-weighted
(4.57 mW; nominal 5ap 1444 uA sample-averaged, not directly
comparable). Trial-to-trial sigma <=0.007 (1 count) -- mismatch
spread is small, but the MEAN density error (up to 0.021 =
17 mV recovered) is systematic. Nominal controls (mismatch off, same deck/window): dither ON
0.229/0.771/0.386 (same systematic pattern -- NOT mismatch),
dither OFF 0.257/0.757/0.371 (within 1 count). Sub-window
analysis shows rational pattern locking over 70-90 bit windows
(dither-off second half equals dither-on densities); a 70-bit
window cannot resolve density to better than ~1.5 counts, so
this is pattern/window resolution, not evidence of a DC gain
error -- behavioural long-window DC density is exact and 1ch
transistor density is 0.243. Longer-window 3ch density
verification remains queued; what this stage does prove is
mismatch spread <=1 count/channel and Idd spread 5 uA on
1384 uA. First afe3 MC attempt in the log (Idd 3118 uA) was a
deck bug -- dither PWL source naming left dit pins floating --
fixed and rerun; ignore those lines.

## Verdict vs 5av: unchanged, now grounded in silicon models

Behavioural SNDR500 MC (M=512, 225 Hz, as-built non-idealities)
with measured sigmas OTA 1.23 mV / comp 0.72 mV:
201 mV lock 79.3%, SNDR500>=85 dB in 4.9%, median 68.8 dB;
99 mV lock 91.2%, spec 0.8%. (5av assumed 2/5 mV: lock 81.2%,
spec 3.9%, median 69.0 dB -- same verdict.) With measured OTA
noise 218 uV/sample instead of 100: lock 77.1%, spec 1.0% --
real OTA noise does not break the locking either, consistent with
5av's 400 uV test. Zero-offset control: lock 39.6%, spec 54.3%,
median 86.4 dB -- the good state remains a measure-zero special
case; real offset sigma is 1.23 mV, three orders above the ~10 uV
that already collapses SNDR500 in the model.

Energy accuracy at measured sigma (run_mc_energy, OTA sigma
1.23 mV/channel): P err with metrology HPF mean -0.3436%,
sd 0.0003%, p95 0.3440% -- identical to zero offset. Without HPF
sd 0.0087%. The -0.34% is flat gain for factory calibration.

Conclusion for the pending decision: transistor-level evidence
confirms 5av. SNDR >= 85 dB in 500 Hz is not met (~5% of dies) and
no measured randomisation mechanism (mismatch, comparator offset,
OTA noise) rescues it. Options remain: (A) re-spec to
energy-accuracy criteria (met with margin, HPF mandatory), or
(C) loop redesign (3rd order / OSR256 / multibit, PPA cost
quantified at 5ar) if SNDR500 is contractual. No circuit change
this step beyond the par=m model fix; hierarchical blocks all meet
their individual specs (OTA offset sigma 1.23 mV < 5 mV target at
3 sigma = 3.7 mV; comparator sigma 0.72 mV; integrator coeff
sigma ~0.23%).

PPA unchanged: die 3.3x3.3 mm, logic ~1.03 mm2, SRAM 3.109 mm2,
AFE keepout 0.33 mm2, AFE 4.77 mW tt (OTA Idd sigma 1.5 uA on
156 uA -- mismatch power spread negligible). DRT: 5av resume died iter0 90% 5,668 violations (VM restart,
log stale 2026-12-19); relaunched detached 5aw
(pnr/run_5aw_drt.log), convergence + SRAM PDN still unproven.
Next: SNDR re-spec decision (A vs C), DRT convergence,
analog layout+LVS/PEX, post-route STA ss/ff + DRC/LVS,
EM/IR+DFM, SPI overlay + SET/block/event.
