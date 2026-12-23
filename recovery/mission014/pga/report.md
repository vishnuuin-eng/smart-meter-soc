# MISSION014 pga — packet-comp corner robustness + flicker fnoicor

**Verdicts: (1) Fixed tt packet trim FAILs across corners — residual
−372 µV/µs ss125, −72 ff−40, −653 ss−40; ss−40 uncompensated drift
sign-flips to −130 µV/µs, so trim must be BIPOLAR, measured span
−1.27…+5.11 fC/cycle. Packet transfer itself is corner-invariant
(−522…−524 µV/µs) and tt ±20% sensitivity is linear
(5.23 µV/µs per 1%). Trimmed packet remains PASS screen
only; MOS packet switches unmeasured. (2) fnoicor=1 flicker FAILs
SNDR20 estimate at tt 84.72 / ss125 83.72 / ss−40 84.66 dB
(ff−40 85.40 marginal PASS est., f0 not run). No spec relaxation.
CHOPPED_NOISE_BLOCKED / SNDR_NOT_QUALIFIED retained. ngspice
12/12 counted. Production NOT approved, no push.**

Base: mission013 (tt drift +523.7 µV/µs, packet 5.115 fC resid
+0.40, servo/reset FAIL) + mission012 (gain 8.000, nd/SNDR method,
tt/ss125 fnoicor=0, tt fnoicor=1). Those decks reused, not re-run.
Labels [M] measured · [E] estimate · [P] proposal · [U] unknown.
Corners (012 def.): tt typical/27 °C/3.3 V, ss125 ss/125/3.0,
ff−40 ff/−40/3.6, ss−40 ss/−40/3.0 — process/temp/supply confounded,
attribution to temperature alone is not supported except ss125 vs
ss−40 (same process/supply). Ideal chop/reset/packet switches;
Cs8p/Cf1p/Csv0.25p, vin=vcm, reset preset 0–2 µs, 60 µs tran.

## 1. Packet compensation robustness (8/12 sims)

Fixed packet = mission013 b2 verbatim: Ccomp 31 fF, vhi=vcm+165 mV,
Q=5.115 fC/cycle into n1. ±20% at tt via swing 132/198 mV [M].

| corner | uncomp drift µV/µs | resid fixed-tt-pkt | pkt effect | Q_req fC/cyc | % of tt | swing_req mV@31fF | 20 ms excursion fixed mV | power mW |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| tt27 | +523.7 | +0.4 | -523.3 | +5.11 | +100% | +165 | +8 | 0.483 |
| ss125 | +149.9 | -372.3 | -522.3 | +1.46 | +29% | +47 | -7447 | 0.438 |
| ffm40 | +451.2 | -72.3 | -523.5 | +4.41 | +86% | +142 | -1446 | 0.527 |
| ssm40 | -130.1 | -653.5 | -523.4 | -1.27 | -25% | -41 | -13069 | 0.438 |
(20 ms excursion = linear extrapolation resid×20 ms; output would
rail long before at ss corners — magnitude shows fixed trim is
unusable, not a predicted waveform. tt row: mission013 d1/b2 reused [M]; ff125 prior drift ≈+385 µV/µs
[012] ⇒ Q_req ≈3.76 fC, inside span.)

Findings:

- **Drift is strongly corner-dependent and sign-flipping [M]:**
  +524 tt, +451 ff−40, +150 ss125, **−130 ss−40** µV/µs. A
  unipolar packet DAC cannot cover ss−40; required swing at 31 fF
  is −41…+165 mV about vcm (bipolar), span 6.38 fC.
  Per-device-only trim at room temp is insufficient in principle:
  ss process alone moves +150 (125 °C) to −130 (−40 °C), so
  temperature-tracking (sampled trim servo, 013 [P]) or temp-
  calibrated trim is mandatory, not optional.
- **Packet transfer is corner-invariant [M]:** fixed packet shifts
  drift by −522.3/−523.5/−523.4 µV/µs at ss125/ff−40/ss−40
  (tt −523.3 implied), i.e. charge delivery/settling of the ideal-
  switch packet does not degrade at corners; all corner failure
  is drift-source variation, not packet delivery. MOS-switch
  packet (charge injection, Ron, clock feedthrough) remains [U]
  and could break this invariance.
- **Sensitivity linear [M]:** tt −20% ⇒ resid +105.06, +20% ⇒
  −104.24 µV/µs; interpolated 0% resid +0.41 vs b2 measured
  +0.40 (closure check PASS). Sensitivity 5.23 µV/µs
  per 1% packet = 102 (µV/µs)/fC [E from M].
- **Trim resolution [E]:** quantisation residual ≤ target over
  measured span 6.38 fC (no MC/margin included — real DAC
  needs headroom beyond span, [U]):

| max resid µV/µs | 20 ms excursion mV | Q step ≤ fC | swing step ≤ mV@31fF | steps/span | bits |
|---:|---:|---:|---:|---:|---:|
| 5.0 | 100 | 0.0978 | 3.153 | 66 | 7 |
| 1.0 | 20 | 0.0196 | 0.631 | 327 | 9 |
| 0.5 | 10 | 0.0098 | 0.315 | 654 | 10 |
  Excursion scales with trim-update interval (resid × T_update);
  a per-mains-cycle sampled servo at ≤1 µV/µs resid bounds
  excursion to ≤20 mV/cycle [E]. Ripple with packet 5.3–6.2 mVpp
  [M], power unchanged by packet (behavioral switches) 0.438–
  0.527 mW by corner [M]; packet drive power [U].
- Gate-node mean offset vs vcm [M]: tt +2.85, ff−40 +4.63,
  ss125 +1.14, ss−40 +0.76 mV — not monotonic in drift
  (ff−40 highest gate offset, drift < tt); mechanism attribution
  remains [U] as in 013.

## 2. Flicker: fnoicor 0 vs 1 (4/12 sims, stationary noise)

Method = mission012 verbatim [E]: static OTA (chop switches →
100 Ω), AC/noise deck, inoise = input-referred PSD;
chopped_est = inoise(102.4 kHz)·√500, alias_est =
inoise(102.4 kHz)·√(ENBW/819.2), pga_nd = hypot of both,
total_nd adds ADC term 3.25/8 µV, SNDR20 = 20 mVpk sine vs
total_nd. Criteria (012): SNDR20 ≥85 dB, pga_nd ≤0.684 µV max /
0.50 pref. Last SNDR column adds 013 packet kT/C nd 0.140 µV [E].

| corner | fnoicor | inoise@50 nV/√Hz | @500 | @102.4k | stationary 40–500 Hz µV | pga_nd µV | total_nd µV | SNDR20 dB | +pkt kT/C dB | src |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| tt27 | 0 | 242 | 73 | 16.08 | 2.53 | 0.527 | 0.665 | 86.55 | 86.36 | 012 |
| tt27 | 1 | 820 | 242 | 21.79 | 8.53 | 0.714 | 0.821 | 84.72 | 84.59 | 012 |
| ss125 | 0 | 286 | 86 | 20.91 | 2.99 | 0.642 | 0.760 | 85.39 | 85.25 | 012 |
| ss125 | 1 | 961 | 283 | 26.93 | 9.97 | 0.827 | 0.922 | 83.72 | 83.62 | 014 |
| ssm40 | 0 | 258 | 78 | 14.94 | 2.71 | 0.490 | 0.637 | 86.93 | 86.72 | 014 |
| ssm40 | 1 | 880 | 261 | 21.94 | 9.17 | 0.720 | 0.827 | 84.66 | 84.54 | 014 |
| ffm40 | 1 | 727 | 215 | 18.55 | 7.57 | 0.642 | 0.759 | 85.40 | 85.26 | 014 |
Paired f0→f1 [E from M PSDs]: inoise@102.4k ×1.36 tt, ×1.29 ss125,
×1.47 ss−40; excess (√(f1²−f0²)) @102.4k ≈14.7/17.0/16.1 nV/√Hz
tt/ss125/ss−40 — flicker excess is still large AT the chop
frequency, which is exactly where the chopped estimate samples it;
excess PSD exponent α≈1.0–1.1 (50→500 Hz, S∝f^−α). SNDR20 delta
f0→f1: tt −1.83, ss125 −1.67, ss−40 −2.27 dB. Stationary
40–500 Hz inoise 7.6–10.0 µV under f1 shows why unchopped
operation is impossible; chopping is load-bearing, not optional.

Required reduction under fnoicor=1 [E]: total_nd ≤0.795 µV for
85 dB ⇒ pga_nd ≤0.669 µV incl. ADC+packet terms. ss125 pga_nd
0.827 needs −19% voltage (−35% PSD; inoise@102.4k 26.93→≤21.8
nV/√Hz); ss−40 0.720 needs −7%; tt 0.714 needs −6%; ff−40 0.642
already meets it (margin 4%, estimate only). Levers [P, not run]:
larger input pair (flicker ∝1/(WL), but Cg↑ worsens charge
pumping §1 — coupled tradeoff), higher bias/gm, higher fchop
(samples PSD higher up the 1/f slope; drift ∝fchop, packet rate
↑), foundry fnoicor validation (policy C, owner-gated).

**Method limits (explicit):** stationary small-signal PSD with
static switches ≠ cyclostationary chopped noise. The estimate
samples PSD only at fchop, assumes ideal demodulation, no
switch charge-injection/settling noise, no aliasing structure
beyond the ENBW term, no MOS chop switches (FAIL 012), and
fnoicor is a model-correlation flag whose foundry validity is
unconfirmed (f1 may over/under-state real flicker). Therefore
PASS rows are not qualification and FAIL rows are estimate-FAILs
under the f1 model assumption; CHOPPED_NOISE_BLOCKED and
SNDR_NOT_QUALIFIED retained, fnoicor=1 FAIL preserved, no spec
relaxation. Gain ≈7.996–8.000 @50 Hz, BW 252–399 kHz [M] in new
noise decks, consistent with 012.

## 3. Ledger / next

12/12 ngspice: p1_ss125_uncomp, p2_ss125_pkt_tt, p3_ffm40_uncomp, p4_ffm40_pkt_tt, p5_ssm40_uncomp, p6_ssm40_pkt_tt, p7_tt_pkt_m20pct, p8_tt_pkt_p20pct, n1_ss125_fnoicor1, n2_ssm40_fnoicor0, n3_ssm40_fnoicor1, n4_ffm40_fnoicor1 — 8 tran + 4 noise, all rc=0. Decks/logs/scripts/
results in this directory; replay would exceed cap (ledger guard
refuses). Next bounded work [P]: (1) MOS-switch bipolar packet DAC
screen (injection/Ron vs 0.02 fC step budget); (2) sampled trim
servo loop with temp drift ss +150→−130 µV/µs as plant;
(3) flicker lever screen (input-pair WL / bias / fchop) jointly
with drift, since Cg couples both; (4) foundry fnoicor query
(owner-gated, not sent). Production not approved; FAILs preserved:
fixed-trim packet, fnoicor=1 SNDR (3/4 corners), continuous
servo/reset (013), MOS chop (012).
