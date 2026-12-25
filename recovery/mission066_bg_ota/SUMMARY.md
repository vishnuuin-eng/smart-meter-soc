# Mission066 slice B — BG curvature/notch + OTA ks1.10 reverify
2026-12-25, GF180, ngspice-42, production HOLD, no push. 104 decks/logs,
`scripts/run066.py`, `results/results066.json`. Measured unless ESTIMATE.
Inputs: mission061_bg `final_op_donly` TC, mission063_batch2 `run063b.py`
(OTA RC-flat ks screen, ss105 only), mission065 Ge analysis.

## 1. BG curvature correction (Ge single-trim architecture)
Quadratic fit V=a+b(T-25)+c(T-25)^2 on 061 6-pt OP data:
c = tt -0.3965 / ss -0.3990 / ff -0.3990 uV/K^2 (corner-consistent,
fixed-ratio correctable), b = +1.9/+27.1/-13.0 uV/K, fit residual max
76-79 uV (higher-order term floor). Single PTAT trim = subtract
k(T+273.15), k set V(25)=1.216 exactly (065 method).

| corner | no curv: max err / box | +ideal fixed c=-0.3982: max err / box | +TlnT shape (tt amp): max/box |
|---|---|---|---|
| tt | 2.57 mV / 14.6 ppm/K | **0.13 mV / 1.18** | 0.19 mV / 2.09 |
| ss | 2.14 mV / 12.1 | **0.51 mV / 5.48** | 0.37 mV / 3.64 |
| ff | 3.09 mV / 17.5 | **0.54 mV / 5.35** | 0.68 mV / 7.19 |

Analytic (on measured OP data): curvature+single trim brings corner
max err to 0.011-0.045% — inside Ge 0.15% and 25 ppm/K gate with large
margin. Residual is now corner linear-slope spread (b), not curvature.
Correction-ratio error sensitivity: +10% ratio => max err
0.23/0.77/0.57 mV, box 1.8/6.0/5.4; +20% => 0.49/1.02/0.74 mV — tolerant.

Sizing (ESTIMATE): dV/dI at vref = R2+Vt/Iq3 ~96 kohm tt;
Icurv(T)=0.398uV/K2*(T-25)^2/96k = 17.5 nA @-40, 0 @25, 26.5 nA @105
= max 0.48% of 5.5 uA core. **Mismatch trap:** if Icurv is the difference
of ~5.5 uA PTAT/CTAT parents, 0.5% parent mismatch = 104% of the whole
correction (FAIL by construction). Parents must be scaled ~x0.1
(0.55 uA: 0.5% mismatch = 10% curv err, acceptable per table above)
or ratio-trimmed. This, not the shape, is the design risk.

Transistor core + behavioral Icurv injection into vref (bg061_donly,
OP tt/ss/ff x -40..105, decks `bg_curv_*`): after same single trim
max err tt 0.13 / ss 1.19 / ff 0.96 mV, box 1.29/6.88/6.53 ppm/K —
still PASS vs 0.15%/25ppm but ss/ff worse than analytic because a
*fixed* current sees R2 corner spread: implied dV/dI measured
tt 101-104k, ss 122-125k (+22%), ff 81-83k (-19%) ohm. Conclusion:
generate Icurv ratio-metrically (derived from core current / same-type
resistor, Ge-style) so Icurv*R2 cancels resistor corner; then analytic
table applies. Fixed-current version preserved as bounded FAIL vs
analytic (not vs gate).
Not covered: mismatch MC of correction generator, trim range
(063 MC sigma 11.44 mV still dominates trim DAC sizing), chop offset
interaction, startup with correction branch. No BG block closed.

## 2. In-loop synchronous notch — transistor attempt FAIL, behavioral bound
Variant `src/bg066_notch_*.spice`: bg061_chop + Cs (0.1/0.5/1 pF)
switched synchronous with chop between servo comp node pg and vdd
(in-loop, not output filter; Ge integrator position approximated).
Tran tt25, Cvref 47p ext, ripple 200-300u:
base 135 uVpp, Cs0.1p 146, Cs0.5p 152, Cs1p 167 uVpp — **FAIL, worsens
monotonically** (switch injection into pg > sampled-charge cancellation;
mean shift <+17 uV, no latch). Best (0.1p) at ss105 110 vs base 110,
ff-40 89 vs 73 uVpp — no corner helps. Bolt-on sampling cap is not
Ge's SC integrator: true version replaces Cpg compensation with a
two-cap SC integrator in series in the servo path (sna->pg), a servo
redesign with its own stability/startup qualification — not done here.
Behavioral synchronous-averaging bound (ESTIMATE): cap mismatch
0.1/1/5% => ripple attenuation -66/-46/-32 dB if a true integrator
notch is implemented; injection suppressed by loop gain only in that
topology. Current chopped ripple 73-135 uVpp already small vs Cvref
area trade; notch priority below curvature generator + trim MC.

## 3. OTA ks1.10 reverify (RC-flat PEX, Cl=3p, CM=1.65, bias049 kscale)
AC PVT tt/ss/ff x -40/27/105 x ks1.0/1.10 (18 decks, 063b method).
Reproduces 063b exactly: ss105 ks1.0 7.935 MHz/52.6deg/123.7 uA,
ks1.10 8.365/52.8/136.1; tt27 ks1.0 9.451 MHz.
ks1.10 vs 1.0, all 9 PVT points: UGB +5.3..5.5% (worst ss105
7.94->8.37 MHz; best ff-40 11.36->11.96), PM +0.2..0.3 deg
(range 51.6-53.8 deg ks1.10), gain -0.0..0.09 dB (107.8-109.3 dB),
Idd +10.0% (123.2-123.9 -> 135.6-136.3 uA). No PM/gain regression.

Settling (unity follower, 1.55->1.75 V step, Cl3p, 18 tran):
worst ss105 ks1.0: 1% 140.8 / 0.1% 205.8 / 0.01% 271.8 ns;
ks1.10: 132.8/194.3/256.8 ns (-5.5%). All corners ks1.10 0.01%
185-257 ns < 407 ns mux slot. Slew 7.7-9.5 V/us ks1.10.
Caveat: follower 200 mV step != CGA gain-8 large-step (065 slew FAIL
stands); ks1.10 does not close that.

Noise (follower onoise, unchopped ota_I, tt27/ss105, ks both):
tt27 ks1.0 fnoicor0 5.13 uVrms 1-500Hz, f1 17.30; ks1.10 5.24/17.64
(**+2% worse**, bias-current noise outweighs gm; preserve).
ss105 ks1.0 5.79/19.39, ks1.10 5.90/19.75 uVrms. Flicker f1 FAIL
retained unchanged; ks is a bandwidth/settling lever only, paid
+10% Idd, no noise benefit.

## Verdict
BG: curvature+single-trim quantitatively closes corner TC (analytic
box <=5.5 ppm/K, err <=0.54 mV) IF correction is ratio-metric with
scaled parents; generator transistor design + MC is next slice.
Notch bolt-on FAIL preserved; true SC-integrator servo redesign only
if ripple budget demands. OTA ks1.10 verified PVT: +5.4% UGB/settling,
PM/gain held, +10% power, +2% noise — adopt only where slot margin
needs it. Production HOLD, nothing pushed.
