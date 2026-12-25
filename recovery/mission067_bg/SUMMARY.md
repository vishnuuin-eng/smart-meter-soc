# Mission067 slice B — BG ratio-metric curvature generator + mismatch MC
2026-12-25, GF180, ngspice-42, production HOLD, no push/zip. 1687 decks /
1686 logs (1 test deck), `scripts/run067.py` + `run067b_hybrid.py` +
`analyze067.py`, `results/results067.json`, `results/trim_analysis.json`,
`src/bg067.spice`. Measured unless labelled ESTIMATE/diagnostic.
Method: bg061_donly core, OP tt/ss/ff x -40/0/27/60/85/105C, single PTAT
trim at 27C (subtract k*T_K, k set V(27)=1.216; 066 method, T0=300.15K),
box over 145K. Gate: max err <=0.15% (1.824 mV) AND box <=25 ppm/K.
MC: sw_stat_mismatch=1, sw_stat_global=0, .options seed=101..130 (n=30),
par=m on all new devices (existing core already par=m).

## Generators implemented
1. **ratio (behavioral ratio-metric, winner nominal)**: Bcurv injects
   Icurv = C*h(T)*|I_ibp|, h(T)=ln(T/T0)-1+T0/T (TlnT shape, zero at 27C),
   I_ibp = sensed core-replica mirror current (12.07 uA tt27, PTAT/R1).
   Icurv*R2 therefore tracks (R2/R1) resistor ratio: resistor corner/TC
   cancels, no parent subtraction. C=0.05965 calibrated so tt105
   dV=2.283 mV = 066 a*g(105), a=244 uV/K. Icurv ~22 nA max.
   Circuit realization owed: h(T) from a dVbe pair + resistor-ratio V-I;
   here shape coefficient is behavioral, amplitude is ratio-metric.
2. **hybrid (transistor parents + behavioral V-I)**: `bg067_donly_gen`
   = bg061_donly + 0.1x PMOS cascode mirror (W2.4 total, par=m) PTAT
   parent Qp (1x PNP, ~0.52 uA) + Qc 1x PNP with behavioral const bias
   1.495 uA (=e*0.55u, Vref/R_const form with ibp/T resistor tracking),
   ratio I_P/I_C=1/e at 27C for tangent-zero dVbe; Icurv =
   K*(dVbe+VOFF)*|I_ibp|/T, K=766/V, VOFF=27.1825 mV measured
   |dVbe(27,tt)| so Icurv(27)=0 nominal. Const-bias transistor version
   (Vref/R without loading vref / Vgs contamination) not solved here.
3. Controls: base (no curv), fixed (066 fixed Icurv=a*g(T)/102k).

## Nominal PVT (trim 27C): max err mV / box ppm/K
| variant | tt | ss | ff | Idd27 tt/ss/ff uA |
|---|---|---|---|---|
| base | 2.558 / 14.51 | 2.140 / 12.14 | 3.064 / 17.41 | 107.5/89.6/133.9 |
| fixed | 0.338 / 3.56 | 0.684 / 3.88 | 1.257 / 9.06 | same |
| **ratio** | **0.327 / 3.42** | **0.245 / 2.14** | **0.790 / 8.61** | same |
| hybrid | 1.144 / 11.41 | 0.739 / 6.65 | 1.531 / 16.22 | 109.4/91.2/136.4 |
| hybrid_vt0offset (preserved) | 0.232 / 1.31 | 0.667 / 5.03 | 0.583 / 4.80 | — |

Ratio-metric beats fixed at ss (0.245 vs 0.684 mV) and ff (0.790 vs
1.257) as predicted by 066 (fixed current sees R2 corner +22%/-19%);
tt equal. All ratio corners inside gate nominally. Residual ff err is
linear slope (-10.5 uV/K err slope), not curvature amplitude: coef
x0.9/x1.1 ff = 1.017/0.928 mV, no coef fixes ff. Corner slope spread
is the nominal limiter now.
Coef sensitivity ratio x0.8/x1.2: tt 0.732/0.728, ss 0.533/0.703,
ff 1.244/1.127 mV — tolerant, still in gate.
Hybrid FAIL vs ratio (honest): measured dVbe shape distorted —
dVbe(27,tt)=-27.20 mV, rise to -40C +0.89 mV vs (k/q)g=0.70, to 105C
+0.54 vs 0.80 expected. Causes: PNP bf~1.65 tempco (Ie fixed, Ic
varies), Qp mirror lambda, const-bias resistor tracking. Bias-ratio
err +-1% barely moves it (1.13-1.16 mV tt): log sensitivity confirmed,
shape is the problem, not parent mismatch. First-pass hybrid with
+VT0 offset reference looked best (0.232 mV tt) only because a -41 nA
offset current was absorbed by trim slope — preserved as
hybrid_vt0offset, not claimed as design.

## Monte Carlo mismatch (n=30/corner, trim 27C) — YIELD FAIL retained
| variant_corner | yield gate | V27 mean/sigma mV | maxerr mean/sigma/max mV | box mean/sigma/max ppm/K |
|---|---|---|---|---|
| base_tt | 0/30 | 1215.9 / 9.61 | 4.16/1.49/8.67 | 27.5/13.8/71.1 |
| fixed_tt | 14/30 | 1215.9 / 9.61 | 2.18/1.55/6.41 | 23.2/16.7/69.6 |
| ratio_tt | 14/30 | 1215.9 / 9.61 | 2.17/1.53/6.32 | 23.2/16.8/69.7 |
| ratio_ss | 15/30 | 1221.3 / 9.91 | 2.29/1.64/6.74 | 24.4/17.9/72.1 |
| ratio_ff | 14/30 | 1213.3 / 9.17 | 2.09/1.51/6.63 | 22.5/16.6/72.9 |
| hybrid_tt | 11/30 | 1216.0 / 8.81 | 2.20/1.55/7.56 | 23.3/17.5/84.8 |
| hybrid_ss | 11/30 | 1220.8 / 9.09 | 2.25/1.54/7.31 | 23.3/17.4/81.8 |
| hybrid_ff | 12/30 | 1213.8 / 8.44 | 2.25/1.55/7.80 | 24.0/17.7/87.4 |
(Trim k sigma ~32 uV/K tt,
V27 range tt 1192.7-1237.4 mV: trim DAC range >= +-29 mV for 3 sigma.)

**Generator choice is second-order in MC** (fixed≈ratio 14/30 tt).
Limiter is core mismatch: V27 sigma 9.6 mV (consistent 063 sigma
11.44 mV) is mostly constant-voltage-type offset; single PTAT trim
converts it to slope (err sigma at -40/105 = 2.44/2.68 mV ≈
0.25-0.28 x V27 sigma, matching 1-T/T0 factor). Curvature correction
itself works per-seed: diagnostic trim actuators on same MC data
(`trim_analysis.json`, post-hoc ESTIMATE): const-offset trim ratio
tt 30/30 (mean err 0.444 mV, box 4.42), ff 28/30, ss 7/30 (ss corner
slope systematic not fixed by const trim); two-point offset+slope
trim 30/30 all corners (mean err 0.11 mV, box 0.70) — residual after
offset+slope removal is tiny, i.e. per-seed shape is correct.
So: nominal curvature closed by ratio-metric generator; MC yield
FAIL is offset/trim-architecture, not curvature. Next: chopped-core
MC (servo offset removal, bg061_chop tran MC or offset decomposition
by device group), trim actuator choice (const-current DAC vs PTAT
R-ratio vs two-temp), device upsizing for V27 sigma. No BG block
closed, production HOLD.

## Ripple (chopped core, tran 200-300u, Cvref 47p ext)
base vs +ratio generator: tt27 125→125, ss105 110→109, ff-40 73→73
uVpp. DC ratio injection does not degrade ripple; mean shift at
ss105/ff-40 = +2.28/+2.00 mV (curvature correction, expected), tt27
zero (h(27)=0). Notch still not implemented (066 bolt-on FAIL stands).

## Verdict
Ratio-metric generator verified nominal PVT (max err <=0.79 mV,
box <=8.61 ppm/K, in gate) and ripple-neutral; transistor hybrid
dVbe shape FAIL preserved with mechanism. MC yield vs 0.15%/25ppm
gate FAIL ~47-50% for ratio (14-15/30) due core mismatch offset x
PTAT-trim interaction — honest FAIL retained, next slice is
chopped MC + trim architecture, not more curvature.
