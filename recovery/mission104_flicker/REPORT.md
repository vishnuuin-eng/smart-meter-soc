# Mission104 Flicker slice: buffer chop, dual-core BG averaging, PGA w1.75
2026-12-27 GF180 3.3V schematic only, layout gated, NO push, production
HOLD, <=105C gates, no spec relaxation. Budget frozen Mission103:
SNDR20>=85dB incl BG multiplicative noise; BG total <=38.9uVrms
(0.1-500Hz, fnoicor=1) with current PGA/ADC noise, target <=34.2,
ceiling <=68.4uVrms; energy gate passes.
Verdict: buffer co-dominance retired at schematic level (26.1 -> 6.1-8.8uV
eff [E]); dual-core averaging circuit-proven (static ratio 0.706 [M]);
PGA w1.75 REJECTED (fold win, asym/THD loss). Flicker NOT closed:
dual-core total 49.3-54.9uV [E], SNDR20 83.8-84.2dB [E] vs 85 gate.
0 fully qualified. Failures retired: 2 schematic-level (buffer noise,
dual-averaging unproven). AFE NOT closed.

## 0. Anchors reproduced first [M]
buf102 tt27 noise 26.067uV/offset +591uV/Idd 17.84uA (102/103 exact);
BG sin15+mir15+servo-chop static 104.025uV, Idd 121.36uA (103 exact);
PGA w1.25 ss105 gain +0.555%, asym 0.199%, ripple 22.06mVpp, fold
0.5076uV (096 exact). Only then grids.

## 1. Buffer: symmetric branch + chop + SC post-notch (adopted candidate)
Root cause found by decomposition [M] tt27: anchor var 679uV^2 =
pfet 187 (27%) + nfet 491 (72%) + mosoff 2. W&Lx2 scaling shares sum
only ~27% (input 1.6%, mirror 4.6%, fold 18.7%, casc ~0%, tail 2.4%):
dominant term is bias-gen noise made differential by the asymmetric
x4 output branch (mnf m5/m9, mnc m1/m4, mpout/mpc x4).
- Symmetric branch (mnf m5/m5, mnc m1/m1, mpout m1, mpc m3/m3) [M]:
  static 26.07 -> 14.31uV tt27, offset +591 -> -90uV, Idd 17.84 ->
  13.61uA. Drive strength drops x4 -> x1 (1uA class-A): load is now
  post-notch caps + downstream gates only (see load limits).
- Chop v2: branch swap (mp+mnf drains d1/d2 -> nd1/nd2) + output swap
  (mnc drains e1/e2 -> na/out), fchop=25.6kHz synchronous, transitions
  3T/8,7T/8. Chops input pair, fold sinks, cascodes; mirror load, tail,
  bias-gen not chopped. Static (frozen) 14.31/16.57/12.29uV
  tt27/ss105/ff-40 [M], offset -89/-148/-30uV, Idd 13.61/13.39/13.90uA.
- 2-cap SC averaging post-notch: Cq10p x2 sample vbuf at chop half
  middles T/8,5T/8, share Ch20p at 8.5-11.5us, small TG switches
  (wn1/wp2) + dummies. Tran [M] gate load: vout ripple 105.5/98.1/
  108.7uVpp tt/ss/ff (share-spike dominated), hold-window ripple
  10.8/10.8/10.9uVpp, offset +166/+147/+189uV (trim absorbs tt mean,
  42uV corner spread retained), Idd tran 13.68/13.45/14.00uA.
  vbuf itself: 3.9mVpp chop spikes, settled offset +89uV both phases.
- Effective noise [E]: unchopped var from sym scaling shares mirror
  20.0 + tail ~0 [lo] .. +bias 40.3 [hi, bias deck OP shifted, cautious]
  uV^2; chopped residual PSD(25.6k)=0.0512uV/rtHz x sqrt(500)=1.15uV;
  post-notch kT/C (Cq10p) 4.02uV in 500Hz. Buffer eff = 6.1-8.8uVrms
  << 26.1uV anchor. Dynamic residual is [E/U]: no PNoise in ngspice.
- Load limits [M, retained]: vout is passive hold node. 100Mohm load:
  mean -53.7mV, ripple 23.4mVpp (droop, as Mission102 passive
  falsification). 1uA DC load: collapses (mean -1.57V offset). Gate-only
  load required; ADC charge dump / DC load need downstream buffers or
  stronger class-AB stage at integration (retained from 102, worse now
  with x1 output branch).
Falsified variants preserved:
- Chop v1 (input+fold swap on asymmetric buf102): decomp bounds eff
  >22uV (nfet/bias downstream of swap); tran vbuf offset +543uV not
  flipped, vout mean -53mV with 100M load. REJECTED.
- AZ input-cap storage (Caz20p, inn=vnotch, g1=out): positive feedback
  (inp->out gain positive), vbuf rails 3.26V mean tt27. REJECTED;
  correct AZ needs aux pair or SC-amp topology (not attempted, chop
  path decisive). Static AZ decks show floating-g1 OP 1.65V [U].
- Fold W&Lx2 scaling: noise 24.17uV but offset +6.24mV, Idd 19.07uA
  (OP shift). REJECTED as lever.

## 2. Dual-core BG averaging (circuit-simulated)
Exactly what is shared/duplicated: each core is a full duplicate of
sin15+mir15+servo-chop BG core + own wide trim DAC (code128) + own
PTAT (standk3.7) + own Cnt20p x2 + own ibp/ibn/icp1/icn2 diode loads.
Shared: vdd, DEM clock nets, servo-chop clock nets, SC notch hold cap,
buffer chain. Core B DEM rotation offset by one step (ph pins permuted
ph2/ph3/ph1) and servo-chop opposite polarity (schb/sch). Averaging:
6xCs5p (3 per core, sample DEM middles T/6,T/2,5T/6) share onto common
Ch20p vnotch once per DEM period -> chop2 buffer + post-notch -> vout.
- Static noise [M] tt27 fnoicor=1 (resistor-averaged vavg deck,
  Ravg 100k x2): single 104.025uV, dual 73.479uV, ratio 0.706
  (=1/sqrt2 within 0.2%; averaging-resistor noise negligible).
  Idd OP 121.36 -> 242.71uA. Note vavg OP shift -0.60mV in resistor
  deck (BG output impedance loading); SC averaging tran mean shift
  dual +620uV vs single +604uV total chain (extra +16uV only).
- Tran [M] tt27, 24 cycles, last 12: single chain vout ripple
  106.8uVpp / hold 12.4uVpp, rmsdev 6.47uV, Idd 135.09uA; dual chain
  vout 110.9uVpp / hold 16.4uVpp, rmsdev 6.99uV, Idd 256.50uA,
  vrefB-vrefA mean -0.01uV (identical cores, no mismatch in deck [U]).
  Ripple is share-spike dominated in both; dual does not worsen it.
- Effective total [E, 103 formula]: BG eff dual 49.0-54.2uV
  (dyn removal 0.559-0.459), + buffer 6.1-8.8 => total 49.3-54.9uV.
  vs 38.9uV gate: FAIL by +10.4..+16.0uV. SNDR20 incl BG (PGA fold
  w1.25 0.5076uV + other 0.413uV): 83.8-84.2dB vs 85 FAIL.
  Single-core same chain: 69.7-77.4uV, 82.1-82.7dB (was 74-81uV /
  81.8-82.3dB in 103 with old buffer; buffer fix gains ~0.4dB).
  Energy [E]: dual power err 0.0037-0.0042% rms/1s PASS F-ENERGY.
- x4-core extrapolation [E, NOT simulated]: total 35.8-39.4uV,
  SNDR 85.0-85.2dB borderline at Idd ~500uA. Next binding constraint
  is BG core flicker itself, not buffer/averaging.

## 3. PGA switch w1.75 tran (REJECTED, keep w1.25)
Real-resistor, iref15uA, Rf scale1.0, clockgen093+bootstrap (096 deck):
| corner | gain err % | asym % | ripple mVpp | offset uV | Idd mA |
|---|---:|---:|---:|---:|---:|
| ss105 | +0.538 | 0.227 | 22.38 | -3.6 | 0.365 |
| ssm40 | +0.829 | 0.341 | 22.01 | -1.4 | 0.370 |
| tt27 | +0.262 | 0.049 | 26.47 | -1.8 | 0.379 |
| ffm40 | -0.563 | 0.072 | 29.98 | -6.0 | 0.395 |
vs w1.25 (096): gain -0.505..+0.805 -> -0.563..+0.829 (wider),
asym max 0.242 -> 0.341% (margin 0.258 -> 0.159pp), ripple <=29.8
-> <=30.0mVpp, oxide bound ff 3.634V (was 3.641).
Fold [M static-plateau]: ss105 0.4706uV (was 0.5076, 103 est 0.470
confirmed), ssm40 0.2873, tt27 0.3096, ffm40 0.2359.
THD 25.6kHz 20mVpk [M]: tt27 0.081%, ss105 0.070%, ssm40 0.096%
(was 0.042/0.049/0.068% at w1.25) - worsened, H2 up (injection).
Decision: REJECT w1.75 as default. Fold margin win (MC max est
0.548 -> 0.508uV [E]) is not binding while BG flicker dominates
SNDR; asym/THD/gain-spread costs are real. Revisit only if BG closes
and fold MC becomes binding, with w1.75 MC owed then.

## 4. PPA [M Idd / E area]
Idd tt27 tran: single chain 135.1uA, dual chain 256.5uA (+121.4uA
second core; buffer chain 13.7uA, was 17.9uA in 102).
Area [E]: BG drawn ~28.3k um2/core (099) x2 = 56.6k + sin/mir gate
delta ~2k; caps MIM 2fF/um2: notch 50p=25k, post-notch 40p=20k,
Cdec 20p=10k, Cnt 80p=40k um2; buffer gate ~6k (sym smaller).
Total dual chain ~160k um2 drawn/cap estimate, no external cap.
Clock generation (DEM/servo/buffer-chop/post-notch phases from Fs/32)
area/power owed [U].

## 5. Retained / next
Retained: flicker FAIL vs 38.9uV/85dB (dual 49.3-54.9uV [E]),
dynamic residual [E/U] no PNoise/tran-noise, passive vout gate-load
only + ADC charge dump, buffer x1 drive, dual-core mismatch/MC/PVT
not run (identical cores), trim MC at 1.2164V, startup precharge,
clock gen, corners for dual chain, layout/PEX, foundry fnoicor query
unsent (owner gate, 3.4x lever from 103), <0.1Hz drift budget.
Next decisive options: x4-core averaging sim (borderline [E],
Idd ~500uA), wl6 core + dual, or foundry fnoicor answer; then AFE
PVT/MC. Do not relax spec.
Rerun: python3 scripts/run104.py anchor|bufscale|buffer|buffer2|dual|pga
then python3 scripts/analyze104.py. Raw excluded from ZIP (153MB,
regenerable).
