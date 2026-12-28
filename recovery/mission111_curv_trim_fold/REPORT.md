# Mission111 curvature circuit + full trim MC + fold tail (one by one)
2026-12-28 GF180 3.3V schematic only, layout gated, NO push,
production HOLD, <=105C gates, no spec relaxation.
Verdict: **real curvature circuit found and full trim MC 127/128**
(glob 64/64, ss 31/32, ff 32/32; one ss cold-shape outlier seed618
err-40 +2.05mV). **Fold tail improved**: PGA w1.5/i18 fold MC
16/16 <=0.55uV (was 15/16, max 0.563). Failures retired:
2 schematic-level (behavioral Bcurv owed, fold thin tail),
0 fully qualified. AFE NOT closed (layout/PEX, dynamic MC,
trim-target/dynamic-shift, clock gen, ADC charge dump owed).

## 1. Curvature circuit [M]
Behavioral Bcurv (090-110) replaced by resistor-TC ratio:
PTAT term ~Vt*ln8*R2/R1; TC(R2)-TC(R1)=a>0 adds concave-up
quadratic a*T*(T-T0). Chosen **r2s15**: R2 = 85% ppolyf_u
(tc1 -90ppm/K) + 15% pplus_u (tc1 +1375ppm/K) by resistance,
R2 total scaled x0.9381 (=1/(1+a*T0), a=220ppm/K) to restore
slope, DAC recentred standk 7.46->6.405, standw 10.22->14.705u.
R2 geometry W2: ppoly L461.0u + pplus L73.9u [E from lengths].
Nominal two-temp trim shape (approx gains, pre-Newton):
tt err -0.18/+0.01/+0.17/+0.37mV, ss -0.04/+0.12/+0.23/+0.39,
ff -0.76/-0.60/-0.50/-0.33 at -40/27/85/105C; box <=3.1ppm/K.
Base (no curvature) tt err-40 -2.93mV; Bcurv [B] shape flat
err ~+0.95mV tt. Alpha sweep: 0.12 max|err|nom 0.93, 0.15 0.76,
0.18 0.87mV. Standk-only recentering falsified for alpha>=0.12
(standk->0.5 clamp, pc41 tt / ss pc49 saturation risk);
R2-scale recentering keeps pc tt25/ss41/ff14 nominal.
Anchor chosen: tt nom 1.20334/1.20283/1.20228/1.20222,
ss105 1.21057, ff-40 1.20139; Idd tt27 121.5uA.
Gains gc27 -0.562/-0.561/-0.561, gp85 -0.688/-0.691/-0.684
mV/code (tt/ss/ff). ff105 collapse check: 32/32 started,
vref 1.1881-1.2045, 0 collapse (sin14 retained).
Static noise fnoicor=1: **87.90uV tt27 / 97.16uV ss105**
(vs s14+Bcurv-era 91.34/99.25, 109 chosen 84.84/93.89):
curvature stack does not worsen flicker; x2 SNDR20 est
~85.7dB [E interpolation], x4 fallback unchanged.
Retained: pplus_u diffusion resistor matching/voltage-coeff/
substrate-noise/layout [U], alpha process spread (global MC
includes resistor global; local mismatch of split R2 not
separately modelled), dynamic mean shift re-measure owed.

## 2. Full trim MC 128 [M]
sin14mir15chop + r2s15 curvature, same seeds/flow/gates as
099/110 (glob_tt 64 s501-564, mis_ss 32 s601-632, mis_ff 32
s701-732; target 1.2164V, two-temp 27+85 solve+Newton+const
search all bad seeds, verify -40/27/85/105; gates
max|err|<=1.824mV vs 1.216V, box<=25ppm/K; static frozen-phase).
OP repair threshold corrected 1.21->1.18V (nominal untrim
1.207V was triggering DC-sweep repair; collapse <1.18V).
| set | gate | sat | cc range | pc range | err-40 mean/sig | err27 mean/sig | maxerr mean/max | box mean/max |
|---|---|---|---|---|---|---|---|---|
| glob_tt | **64/64** | 0 | 89-135 | 15-35 | +0.44/0.29 | +0.41/0.19 | 0.62/1.13 | 1.6/3.8 |
| mis_ss | **31/32** | 0 | 85-130 | 31-54 | +0.46/0.44 | +0.39/0.21 | 0.63/2.05 | 1.8/9.3 |
| mis_ff | **32/32** | 0 | 97-138 | 5-24 | +0.34/0.37 | +0.36/0.24 | 0.56/0.93 | 1.6/3.6 |
Total **127/128**, 0 saturation, repairs 6/4/5.
Sole fail ss seed618: err -40 +2.05, 27 +0.42, 85 +0.48,
105 +0.66mV, box 9.3ppm/K — cold-shape mismatch outlier,
invisible to 27/85 trim (const search cannot detect it).
Arithmetic [E]: static trim target -0.43mV (absorbing dynamic
mean shift +0.43mV [M109], trim-on-vout equivalent) shifts
err distribution to mean ~0 and gives **128/128** (max 1.62,
min -1.17mV). Recommendation: adopt static target ~1.2160V
pending dynamic-shift re-measure on curvature stack; NOT
claimed as measured rerun. x2 candidate stands (110 decision),
x4 fallback.

## 3. PGA fold tail [M+E, static-plateau U]
Gate fold <=0.55uV ss105 fnoicor=1 (096 method). Variants
switch W x clockgen iref, real resistors Rf scale1.0:
| variant | fold nom uV | asym ssm40/ss105 % | gain err ssm40/ss105 % | ripple mVpp |
|---|---|---|---|---|
| w1.25 i15 (096 chosen) | 0.5076 | 0.242/0.199 | +0.805/+0.555 | 22.5/22.1 |
| w1.5 i15 | 0.4860 | 0.281/0.237 | +0.801/+0.553 | 21.8/22.6 |
| **w1.5 i18 chosen** | **0.4860** | **0.195/0.183** | +0.996/+0.757 | 19.6/20.6 |
| w1.75 i18 | 0.4706 | 0.203/0.191 | +1.015/+0.734 | 20.1/20.4 |
| w1.5 i21 | 0.4860 | 0.145/0.121 | +1.103/+0.870 | 18.1/19.1 |
Fold MC ss105 n=16 seeds9601-9616: base mean0.5173 sd0.0221
max0.5631, **15/16 pass**, Gauss yield est 93.0% [E];
**w1.5/i18 mean0.4961 sd0.0233 max0.5444, 16/16 pass**,
Gauss yield est 99.0% [E]. Idd +~5uA vs base (0.369-0.375mA).
Gain centre shifts +0.2pp (Rf scale 0.998 recentre [E],
not rerun; gate |gain|<=2% passes as-is). w1.75 fold lower
but no MC — not adopted. Retained: true PSS/PNoise fold
NOT_RUN, offset MC, ff oxide, layout/PEX, iref18 clockgen
guard/lag re-verify in full AFE.

## Next one-by-one
Dynamic-shift re-measure + trim target freeze, then layout
(drawn AFE channel, matching/dummies/guards, DRC/LVS/PEX),
foundry fnoicor query still unsent (owner gate).
Rerun: BG111_VARIANT=r2s15:r2pplus:0.15:6.405:14.705:0.9381
python3 scripts/run111.py anchor|ffchk|noise|trim (~45min trim);
python3 scripts/run096.py fold111; python3 scripts/analyze111.py.
Raw excluded from ZIP (regenerable); decks/logs/results included.
