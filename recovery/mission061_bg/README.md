# Mission061 slice B — BG slow-ramp + ff TC + chopped ripple
# CONDITIONAL / production HOLD / local only, NO PUSH

2026-12-25. GF180MCU 3.3V, ngspice-42
(`~/workspace/tools/ngspice42/usr/bin/ngspice`, not on PATH),
-40..+105C. Baseline: mission057 `bgcompact` (Vref1.216, box TC
tt20/ss16/ff29 FAIL vs <=25, slow-ramp peak 1.80-1.95V FAIL) and
mission052 `bandgap_casc23` chopped (ripple 2.0mVpp Cvref100p
100kHz, mean shift -6mV). Gates provisional engineering gates, NOT
customer/regulatory specs. Measured unless labelled estimate.
Decks in `decks/`, results JSON in `results/`, variants generated
auditable from bgcompact by `scripts/gen_variants.py` -> `src/bg061.spice`.

## Pick: `bg061_donly` (+ `bg061_chop` chopped version)
bgcompact + 3 changes only:
1. **Diode floor on pg**: series diode NMOS W10L1 in servo output
   sink (pg->pgd) and in seed sink (pg->seedm). pg >= ~0.85V abs.
2. **Weak stacked clamp**: 2x PMOS diode W0.5L1 vdd->pg.
3. **TC recentre**: seed2len 280->345u (ppolyf_u_3k W1), r2len
   581->574u. Chopped version adds input+drain cross switches
   W1L1 (was W20 in casc23), fchop100kHz, edge2ns.
Added area estimate: diodes/clamp/switches ~<200um2 MOS, seed2
+65u length; Cvref external cap is the real area trade (below).

## 1. Slow-ramp startup — FIXED (overshoot), POR blanking still mandatory
Root cause measured (diag decks, 200u ramp tt): at Vdd~1.4-1.6V
fold sinks outrun the starved PMOS input tail (nt2=1.08-1.47V,
input CM exceeded), servo output rails pg->0.02V, mirrors max,
Vref peak 1.922V tt / 1.954 ff-40 (reproduced). This is the
third-degenerate-state mechanism of self-biased BG + opamp servo
(clamp-feedback startup literature, e.g.
https://eureka.patsnap.com/patent-CN109917842B ;
overshoot suppression options https://eureka.patsnap.com/patent/CN118409622A).
Derivation: diode floor pg>=Vgs_diode~0.85V => mirror
Vsg <= Vdd-0.85; at Vdd=1.56V Vsg<=0.71V < normal 0.93V, so
mirrors cannot overdrive during the invalid-servo window; at
normal pg=2.37V diode drop ~0.85V leaves ncasc Vds adequate
(servo err <=30uV ff105, Vref shift -0.29mV vs bgcompact ff105).
Measured peak Vref, 200u ramp, bg061_donly (final_ramp_donly.json):
tt -40/25/105: 1.225/1.218/1.215V; ss: 1.252/1.223/1.223;
ff: 1.230/1.215/1.211. All lock, worst 1.252V ss-40 < 1.276V
provisional (+5%). tt 1u/20u/2ms ramps peak <=1.218V (ibd decks;
donly tt2ms 1.217). Brownout dip 3.3->1.8V hold->3.3: recovery
peak 1.217 tt / 1.222 ss105, no latch; Vref during dip invalid
(1.155V ss105 at 1.8V) — **POR/bias_valid blanking remains
mandatory** (POR42 owner-reserved), overshoot removal does not
make the reference valid at intermediate Vdd.
Rejected paths (preserved FAILs):
- Independent resistor-fed servo bias alone: 1.922->1.499V tt200u,
  still FAIL. Independent bias + diode floor: **ff-40 latch FAIL**
  (stuck Vref0.53V, pg3.30V, all ramps 20u-2ms; ffm40_dbg.json) —
  ncasc bias stack starves at ff-40. Do not combine.
- Single PMOS diode clamp W5L1: normal-op Vref collapse 0.86V
  (clamp current ~2uA > servo sink). Stacked clamp W5: ff105
  subthreshold leakage, servo err 212uV, Vref -2.0mV FAIL;
  W0.5 fixes (err 30uV). Clamp alone (W20 stacked) only
  1.499->1.489V — diode floor is the effective element.

## 2. ff TC — FIXED by slope recentring, curvature comp rejected
Base slopes (endpoint -40..105): tt -21, ss +8, ff -46 uV/K;
corner slope spread is inherent (resistor/BJT corner), all knobs
(seed2, R2/R1, diffused segment) shift slope near-uniformly, so
optimum centres the spread. Sensitivities measured (tc_stage1):
seed2 dSlope/dlnL ~ +124uV/K, dV/dlnL ~ +25mV; R2 +2.5uV/K/um,
+0.82mV/um; diffused pplus_u segment (tc1=+1375ppm/K, Brokaw Rb
curvature idea https://patents.justia.com/patent/4808908) fd=0.10
of R2 ohms: slope +74uV/K but ss box worsens (fd026 max box
25.5 ss; fd05-10 combos ss 33-37 FAIL) — curvature term helps ff
(14-18) at ss expense. Rejected.
Pick seed2=345u/r2=574u measured 6-pt box TC (final_op_donly):
**tt 13.3, ss 22.0, ff 20.9 ppm/K — PASS <=25 all corners**
(was 20/16/29). Vref tt25 1.21685V (+0.7mV, trim absorbs),
PVT range 1.2107 ff105 .. 1.2227 ss60. Servo err <=30uV.
PSRR AC (final_ac): 100kHz 48.1-51.4dB, 1MHz 41.1-41.3dB
tt/ss105/ff105 PASS >=40 (DC >100dB is cancellation, do not
over-claim, as 057). Idd tt25 106.8uA (bgcompact 108), PVT
71.7 ss-40 .. 165.7 ff105 uA.

## 3. Chopped ripple — FIXED by switch shrink, notch/RC rejected
Charge injection Q~W*L*Cox*(Vgs-Vth) dominates: casc23 switch
W20->10->5->2 (100kHz, Cvref100p): ripple 3.28m->1.15m->0.70m->
0.166mVpp, mean moves +6.6mV toward unchopped (chop_stage1;
base 3.28 vs 052's 2.0mVpp = meas window/step difference,
relative trend is the evidence). TG halves: no help (838 vs
872uV). Slow edges: casc23 50ns helps (323uV @W5), bg061 hurts
(overlap shorting nt1/nt2: W2 Cv7 418uV@2ns -> 1876uV@50ns).
fchop 400k: 168uV but mean -4.3mV (injection current ~fchop).
SC notch unbuffered: FAIL 2.6mVpp, mean -5.8mV (equiv R
1/(fC)=1Mohm loading + sampled ripple; buffered notch in
literature https://analog-ic.com/Z_Assets/Reference/2017_A_Low_Noise_Output_Capacitor-less_Low_Dropout_Regulator_with_a_Switched-RC_Bandgap_Reference.pdf
needs buffer/area, not built). RC post 10k/47k+100p: ripple
330/183uV but mean drop 14/18mV measured — rejected.
Pick bg061_chop W1L1, 100kHz, edge2ns (final_chop_donly):
Cvref_ext47p (total 54p): ripple **134uVpp tt25, 104 ss105,
73 ff-40**, mean 1.21708V (shift +0.23mV vs unchopped pick).
Cvref_ext7p (total 14p): 331uVpp tt25. Fine-step 2ns recheck
(ibd variant): 58uVpp — not a timestep artifact. Area trade:
47p MIM plate ~23.5k um2 vs 7p ~3.5k; choose per ripple gate
(<0.5mVpp expectation from 052 passes even at Cv7ext).
casc23 with W2/edge50ns/Cv100p: 144uVpp tt, 103 @200kHz —
same fix retrofits casc23 if that core is retained.
Chopped noise/flicker NOT re-measured (052 analytic estimate
stands, tran-noise NOT_RUN); W1 Ron effect on servo settling/
offset MC NOT_QUALIFIED.

## Retained FAIL / NOT_QUALIFIED
FAIL retained: independent-bias+diode ff-40 latch; clamp W>=5
hot leakage; diffused-curvature ss TC; SC-notch/RC post-filter;
slow-edge chop on bg061; trim TC penalty at large codes (057);
reference invalid during ramp/dip (POR blanking mandatory).
NOT_QUALIFIED: MC (mismatch/global), noise/flicker tran,
layout/DRC/LVS/PEX of added devices, chop clock gen/power,
switch Ron/mismatch, line regulation re-run (topology DC
unchanged, 057 value stands), load transient/ref-buffer,
bias-output PVT accuracy (as 057), Cvref MIM area if 47p chosen.
Production HOLD. Nothing pushed.
Next: (1) MC + tran-noise on bg061_chop; (2) layout update
(diode/clamp/switches, Cvref size decision); (3) POR42 interface
(dwell after Vdd valid); (4) trim-code TC recheck at new centre.
