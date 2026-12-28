# Mission110 trim MC + ff startup + x2 vs x4 decision
2026-12-27/28 GF180 3.3V schematic only, layout gated, NO push,
production HOLD, <=105C gates, no spec relaxation. Chosen stack
(Mission109): sin15mir15chop core + const DAC att+stand WL3
standw=10.22u + PTAT att3stand2 standk=7.46.
Verdict: **x2/x4 NOT adopted as-is. Trim gate FAILS 0/128 on chosen
stack** for two independent reasons found here: (1) curvature
compensation Bcurv [B] present in Mission099 stack was dropped in
flicker decks 102-109, cold err -2.89mV systematic; (2) sin15 tail
scaling collapses vref at ff105 mismatch (~15/32 ff seeds).
Fix candidate **sin14mir15chop + Bcurv restored**: subset trim MC
**64/64 gate pass**, ff105 0/32 collapse, static noise +7.6% rms
(SNDR x2 est 85.69dB worst tt). **Decision: x2 with fix candidate**
(PPA half of x4, margin +0.69dB est) pending full 128-die MC +
real curvature circuit (Bcurv is behavioral) + dynamic MC/layout.
x4 fallback if noise-MC yield dominates. 0 fully qualified, AFE NOT
closed. Failures retired: 0 (2 new failures found, fix candidate
schematic-level only).

## 0. Anchor [M]
Chosen OP tt27 1.207451 (109: 1.207452), ss105 1.21282 exact.
Nominal tt -40/27/85/105: 1.20526/1.20745/1.20641/1.20558;
ss105 1.21282, ff105 1.20157, ff-40 1.20385. Idd tt27 121.4uA.
Gains mV/code: gc27 -0.585/-0.583/-0.586, gc85 -0.571 all,
gp27 -0.594/-0.595/-0.592, gp85 -0.705/-0.707/-0.703 (tt/ss/ff).
Const range tt27 +80.4/-70.6mV; PTAT range tt27 +19.1/-18.4,
tt85 +22.7/-21.8mV (standk7.46 slope range adequate, see pc below).

## 1. Full trim MC chosen stack, target 1.2164V [M]
Same sets/seeds/flow as Mission099 (glob_tt 64, mis_ss 32, mis_ff 32;
two-temp 27+85 solve+Newton, const search capped worst-8/set —
disclosed deviation: all 64/32/29 seeds triggered search on
systematic curvature, const search cannot fix shape; worst-8 proof),
verify -40/27/85/105. Gates unchanged max|err|<=1.824mV vs 1.216V,
box<=25ppm/K. Static frozen-phase OP; dynamic mean shift +0.43mV
[M109] not in gate (trim-on-vout or target-0.43 owed).
| set | gate | sat | cc mean/sig [range] | pc mean/sig [range] | err-40 mean/sig mV | err27 mean/sig | maxerr mean/max mV | box mean/max |
|---|---|---|---|---|---|---|---|---|
| glob_tt | **0/64** | 0 | 123.8/9.5 [102,145] | 21.4/4.4 [10,32] | -2.89/0.37 | +0.43/0.24 | 3.94/32.5 | 24.9/187 |
| mis_ss | **0/32** | 0 | 120.1/10.1 [103,142] | 33.7/5.6 [22,48] | -2.89/0.37 | +0.44/0.18 | 4.34/40.3 | 27.2/232 |
| mis_ff | **0/32** | 3 | 145/83 [108,255] | -5/81 [0,23] | -7.6/16 | -3.8/15 | 35/208 | 179/819 |
- Trim range itself healthy: 0 sat glob/ss, cc/pc well inside,
  untrim sigma 4.0/3.8/3.8mV (vs 099 10.4/11.2/11.9 — larger
  sin/mir/DAC devices), pc tail negligible glob/ss. PTAT code
  range recheck PASS (standk7.46 shifts pc mean 41->21 glob,
  ss 53->34: ss tail retired).
- **Cold curvature systematic**: err-40 -2.89mV all sets (excl.
  collapse outliers), box ~23-26ppm/K. Root cause: Bcurv [B]
  behavioral curvature current in 090-099 stack absent in
  102-109 flicker decks; nominal bow -40..105 ~2.2mV + PTAT
  slope trim deepens cold drop. Not a trim-range problem.
- **ff105 collapse**: err105 outliers glob 4/64, ss 2/32,
  ff 15/32 (vref 1.01-1.21V at 105C, tran-confirmed real state,
  DC-sweep repair does not recover). Gradual above 85C (seed703:
  85C 1.2165, 95C 1.198, 105C 1.146). Isolation [M]: base109 DAC
  same collapse; bg102 core fine; sin15 alone fine, mir15 alone
  fine, chop alone fine, **sin15+mir15 collapses; sin15 tail
  unscaled fine** -> servo tail-current scaling (tailw 7->10.5u)
  is culprit (fold/cascode headroom at ff105 mismatch [E]).

## 2. Fix candidate sin14mir15chop + Bcurv [M]
Screen ff105 seeds703/706/709/719/701/702: s12m12, s12m15, s13m15,
s14m15, tail7 all clean; s15m12 collapses (sin/tail lever).
Static noise tt27/ss105 uV: chosen 84.84/93.89, s12m15 111.1/118.9,
s13m15 100.1/107.6, **s14m15 91.34/99.25 (+7.6%)**, tail7 135.3/-
(ss105 noise-deck OP solver collapse, retained). s14m15 ff105
all 32 ff seeds: vref 1.1931-1.2092, **0 collapse**.
Subset trim MC (glob 501-532, ss 601-616, ff 701-716; Bcurv [B]
restored exactly as 099, s14 core): **64/64 gate pass**
(glob 32/32 maxerr max1.21 box max4.5 err-40 +0.51/0.37;
ss 16/16 max1.38/4.1 +0.64/0.43; ff 16/16 max1.18/4.8 +0.51/0.36;
0 sat, cc 91-134, pc 17-57). Pooled err27 +0.39/0.21mV.
Bcurv is behavioral: real curvature circuit still owed [U];
subset not full 128, dynamic shift +0.43mV would move err27
mean to ~+0.82mV (still inside gate [E], trim-on-vout preferred).

## 3. ff-40 startup x1/x2/x4 [M]
Full chain DEM+notch+chop2 buffer, clocks running, discharged
caps, vdd ramps 1/50/1000us (x1 also 5000), x2 mismatch seeds
801-808 r50, x2 ss-40/ss105 r50. **All 20 decks started**,
core vref final 1.2037-1.2086 (nominal codes), **nb+ max 46.6mV
<=50mV gate** (x2 r1 worst; r1000 8.3-33.4, r5000 11.1),
st episodes 5-7 fast ramp (seed re-arm cycling, self-recovering),
1 slow ramp. Idd final x1 138 / x2 261 / x4 509uA ff-40;
peak x4 r1 2.27mA. **Vout chain settle is the limit**: fast-ramp
vout pp 21-87mV at ramp+400us (notch/buffer charging from 0,
precharge owed); x2 r50 long deck settles 1mV at **555us**,
pp 0.09mV after. bias_valid dwell must cover ~0.6ms or precharge
added. Slow ramp r1000 vout pp 0.10-1.82mV settled.

## 4. x2 vs x4 decision [M+E]
| | x2 fix-cand | x4 fix-cand |
|---|---|---|
| SNDR20 worst tt [E s14 adj] | 85.69dB (+0.69) | 86.11dB (+1.11) |
| SNDR yield CV10% [E,U] | ~82% | ~93% |
| Idd / area [E] | ~250uA / ~145k um2 | 499uA / ~289k um2 |
| trim err27 sigma avg [E] | 0.147mV | 0.104mV |
| startup peak ff-40 r1 | 1.14mA | 2.27mA |
| collapse exposure | 2 cores | 4 cores (any-core drag) |
**Decision: adopt x2 + sin14mir15 + curvature circuit as next
candidate; x4 fallback.** Rationale: PPA halves, SNDR margin
positive worst-case, trim/startup per-core identical, fewer
collapse-exposed cores. Yield estimate is [U] (CV10% assumed,
107); if measured noise MC shows CV>=10% and yield gate >90%,
revisit x4. Neither adopted into production: full 128 MC at fix,
real curvature circuit, dynamic-chain MC, fold tail, layout/PEX,
foundry fnoicor query unsent, clock gen, ADC charge dump owed.
Next one-by-one: curvature circuit design (replace Bcurv [B]),
then full trim MC 128 at s14+curvature, then fold tail.
Rerun: python3 scripts/run110.py anchor|trim|trim_bcurv|startup
then python3 scripts/analyze110.py. Decks/logs/results included;
raw tran/noise CSV excluded from ZIP (regenerable).
