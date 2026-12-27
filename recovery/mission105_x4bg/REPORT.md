# Mission105 x4-core BG flicker: sim, PPA, SNDR20
2026-12-27 GF180 3.3V schematic only, layout gated, NO push, production
HOLD, <=105C gates, no spec relaxation. Budget frozen Mission103:
SNDR20>=85dB incl BG multiplicative noise; BG total <=38.9uVrms
(0.1-500Hz, fnoicor=1) with PGA fold w1.25 0.5076uV + other 0.413uV;
target <=34.2, ceiling <=68.4uVrms; energy gate passes.
Verdict: x4-core averaging circuit-proven (static ratio 0.4997 [M],
tran chain clean all corners) but flicker NOT closed: total
35.8-39.4uV tt27 / 37.8-41.6uV ss105 [E], SNDR20 84.96-85.22dB tt27 /
84.80-85.07dB ss105 [E] - range straddles 85dB gate, worst-case
(dynamic-removal low end) FAILS. 0 fully qualified. Failures retired:
1 schematic-level (x4 averaging unproven). AFE NOT closed.
Cost is real: Idd tran 499uA tt27 (1.65mW BG chain), area ~273k um2 [E]
vs dual 256uA/~160k, single 135uA/~103k.

## 0. Anchors reproduced first [M]
x1 static tt27 104.025uV Idd 121.36uA; x2 static 73.479uV ratio 0.7064
Idd 242.71uA; x2 tran chain vout 110.89uVpp hold 16.42uVpp Idd 256.50uA
mean shift +619.8uV - all Mission104 exact. Only then x3/x4.

## 1. Design (what is duplicated/shared)
Each core: full duplicate sin15+mir15+servo-chop BG (103 candidate) +
own wide trim DAC code128 + own PTAT standk3.7 + own Cnt20px2 + own
ibp/ibn/icp1/icn2 diode loads. Shared: vdd, DEM/servo clock nets,
SC-notch hold cap Ch20p, chop2 buffer + post-notch (104 candidate,
eff 6.1-8.8uV [E]). DEM rotations A=123 B=231 C=312 D=123; servo-chop
A/C straight, B/D opposite. Notch: 3xCs5p per core (12 caps x4) sample
DEM middles, share Ch20p once/period. No external cap.

## 2. Static noise [M] (switches frozen, fnoicor=1, 0.1-500Hz)
| cores | tt27 uV | ratio | Idd uA | ss105 uV | ff-40 uV |
|---|---:|---:|---:|---:|---:|
| x1 | 104.03 | 1.000 | 121 | 110.26 | 101.60 |
| x2 | 73.48 | 0.706 | 243 | - | - |
| x3 | 60.02 | 0.577 | 364 | - | - |
| x4 | 51.99 | 0.4997 | 485 | 55.10 (ratio 0.4997) | OP degenerate [U] |
Averaging is ideal 1/sqrt(N) within 0.1% at tt27 and ss105 [M]:
cores are noise-independent, Ravg 100k noise negligible.
x4 ff-40 static OP collapsed to 0.707V (gmin/source stepping failed,
nb 0.71V vs 1.485V x1; .ic/nodeset/gmin variants did not recover):
solver degenerate OP, NOT circuit evidence - x4 ff-40 tran chain
settles vrefA mean 1.2011V (below). x4 ff static [E] from x1 ff
101.60uV x 0.4997 = 50.8uV.

## 3. Tran chain [M] 24 cycles, last 12, gate load only
| deck | Idd uA | vout pp uV | hold pp uV | mean shift uV | core spread uV |
|---|---:|---:|---:|---:|---:|
| x2 tt27 (anchor) | 256.5 | 110.9 | 16.4 | +620 | 0.01 |
| x4 tt27 | 499.3 | 105.5 | 11.1 | +666 | 0.15 |
| x4 ss105 | 505.7 | 96.2 | 12.6 | +484 | 8.2 |
| x4 ff-40 | 509.0 | 149.7 | 50.1 | +741 | 2.1 |
Ripple share-spike dominated; x4 does not worsen it (hold ripple
improves tt/ss; ff-40 hold 50uVpp retained, buffer corner effect).
Mean shift +0.48..+0.74mV trim-absorbed at tt, corner spread retained.
Identical cores in tran decks (no mismatch) [U]; passive vout
gate-load only + ADC charge dump retained from 102/104.

## 4. Mismatch MC [M] n=16 seeds tt27, tran-settle method
OP-solver MC invalid: 12/16 seeds degenerate-collapsed (all cores
0.45/0.63V) while tran settle of seed10501 reaches 1.2073V - solver
bistability, preserved as finding. Tran-settle 400u MC (mismatch only,
fixed DAC128, no re-trim): core vref sigma 3.26mV (64 core samples),
averaged vavg sigma 2.17mV, ratio 0.665 (ideal 0.5; n=16 sigma
estimate noisy, not yield). Raw offset averaging works; per-core
trim + averaged trim yield still owed. Idd ~485uA all seeds.

## 5. System SNDR20 / energy [E, Mission103 formula]
Dyn removal 0.459-0.559 [E/U] + PSD(fdem) residual + buffer 6.1-8.8uV.
| candidate | total uV | SNDR20 dB | vs 85 | energy %/1s |
|---|---:|---:|---:|---:|
| x2 tt27 | 49.7-54.9 | 83.79-84.18 | FAIL | 0.0038-0.0042 |
| x3 tt27 | 41.0-45.2 | 84.53-84.84 | FAIL | 0.0031-0.0034 |
| x4 tt27 | 35.8-39.4 | 84.96-85.22 | straddle | 0.0027-0.0030 |
| x4 ss105 | 37.8-41.6 | 84.80-85.07 | straddle | PASS |
| x4 ff-40 [E static] | 35.0-38.5 | 84.99-85.25 | straddle | PASS |
x4 buys +1.04..+1.17dB over dual, exactly as 104 extrapolated
(85.0-85.2dB). It does NOT decisively close: worst-case end fails
at every corner, ss105 is binding. The straddle is the [E/U]
dynamic-residual uncertainty, not static noise [M].

## 6. PPA [M Idd / E area]
Idd tran tt27: x1 135uA (104), x2 256uA, x4 499uA; ss105 506, ff-40
509uA. BG chain power x4 = 1.65mW tt27. Area [E]: drawn 28.3k/core
(099) + sin/mir ~1k/core + Cnt 20k/core + notch Cs 7.5k/core +
Chold/post-notch/Cdec/buffer 46k shared = x1 ~103k, x2 ~160k,
x3 ~216k, x4 ~273k um2. No external cap/pin. Clock-gen area/power
owed [U]. x4 vs x2: +243uA (+0.80mW), +113k um2 for +1.1dB SNDR.

## 7. Retained / next
Retained: flicker FAIL worst-case (SNDR straddle), dynamic residual
[E/U] no PNoise/tran-noise, x4 ff static OP solver degeneracy,
trim MC at 1.2164V + per-core trim interaction, mismatch n=16 only,
passive vout/ADC charge dump, startup precharge, clock gen, layout/
PEX, foundry fnoicor query unsent (owner gate, 3.4x lever),
<0.1Hz drift. Decision options (owner): (a) accept x4 cost and
measure dynamic residual (tran-noise/PNoise-equivalent) to resolve
straddle before AFE PVT/MC; (b) x4 + extra lever (mirror WL,
PGA fold, other-noise) for margin; (c) foundry fnoicor answer first
(cheapest, may retire x4 need). Recommend (c)+(a) in parallel:
do not freeze x4 into floorplan until dyn residual measured.
Rerun: python3 scripts/run105.py anchor|static|corners|tran|tranff|mc
then python3 scripts/analyze105.py. Raw excluded from ZIP (23MB,
regenerable); logs excluded.
