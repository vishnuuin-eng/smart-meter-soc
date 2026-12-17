# SC integrator + mirrored bias generator (2026-12-17, scheduled step 10)

Milestone 5i: ADC AFE block 2 of ADC_SPEC.md — switched-capacitor
integrator (coefficient 0.5, bottom-plate sampling) using a
PVT-tracking mirrored bias generator instead of the tt-tuned ideal
voltage biases of step 9.

## Bias generator (bias_gen.spice)
- Two diode reference branches at Ibias=12uA (production: mirrors of
  the bandgap Ibias): PMOS ref at pb_tail (also pb_out — OTA mirrors
  scale by W: tail m8, output m1), NMOS ref at pb_fold (fold m5).
- Cascode biases from replica stacks (diode cascode + 1x cs mirror),
  each anchored by a resistor to the rail (111k nb_cascn side,
  162k pb_cascp side): two current sources in series leave the
  replica node under-determined (measured: solver lands at
  pb_cascp=0.77V, OTA output collapses) — the resistor sets the
  stack current and anchors the voltage; cascode bias tolerance
  is loose (+/-150mV keeps saturation).
- Measured bias voltages: tt pb_tail 2.122 / pb_fold 0.832 /
  nb_cascn 1.966 / pb_cascp 1.837; ss 1.981/0.947/1.972/1.752;
  ff 2.263/0.717/1.960/1.896. Total supply 153-155uA at all corners
  (step-9 fixed-voltage OTA collapsed at ss/ff).

## OTA v2 (ota_fc_v2.spice)
Re-ratioed mirrors for the common PMOS gate node (tail 96uA,
48u/side input; fold 60uA/side; output branch 12uA).
- Differential gain ~65dB at tt/ss/ff (spec >60dB PASS; less margin
  than v1's 95dB at its hand-tuned CM). Measured by L-servo diff
  drive (inductor holds follower DC point, AC-open above ~10kHz);
  the naive follower A=T/(1-T) under-reads (43-46dB) because
  single-ended CM feedthrough (A_cm ~ -400) pollutes T — verified
  on the v1 OTA too. Band max near 16kHz is L-servo peaking.
- GBW 29-31MHz (spec >10MHz PASS). Phase margin ~38deg at beta=1
  (low; follower overshoot ~14%) — integrator beta~0.4 operation
  is well behaved (below); cascode-pole improvement is the known
  next OTA iteration if margin is needed.
- Follower settling (100mV step, CL=1pF): 100ppm in 63ns tt,
  63ns ss, 85ns ff — vs v1 918ns tt and corner collapse. PASS vs
  the 610ns SC half-period budget at all corners.
- Systematic input offset ~6-10mV (single-ended mirror imbalance:
  common-gate PMOS out-branch vs NMOS cascode side). Harmless for
  the SD loop (offset-shaped, calibratable); it does eat ~3% of
  the charge packet at the small 200mV test step (below).

## SC integrator (tb_sc_int.spice)
Cs=0.5pF, Cf=1pF (coefficient 0.5), CL=1pF, ideal switches
(ron=20ohm), fs=819.2kHz, non-overlap clocks (100ns dead times),
bottom-plate sampling, Cf reset only at t=0.
- Step per cycle after Vin step (+200mV): +97.1mV tt, +96.7mV ss,
  +97.1mV ff vs 100mV ideal -> coefficient error -2.9%/-3.3%/-2.9%
  (realised coefficient 0.486 vs 0.5 design). Dominated by the OTA
  systematic offset shifting the virtual ground (~10mV at a 200mV
  test step); finite-gain error is <0.2% at A~65dB, beta~0.4.
  A 3% integrator-coefficient error is absorbed by the SD loop;
  at full-scale signal the offset fraction shrinks ~5x.
- Settling residual at end of phi2: <=0.006% of step (60ppm) at
  all corners — inside the 490ns available settling window. PASS.
- Two TB traps found and fixed (documented in the deck):
  (1) a per-cycle Cf reset switch destroys the accumulated charge
  — real integrators never reset Cf during cycling;
  (2) ngspice PULSE width PW is the time at the SECOND value, so
  PULSE(3.3 0 ...) reset stayed on almost always and silently
  shorted Cf (integrator output perfectly flat at Vcm).

## PPA (this step)
- OTA+bias generator: 154uA total @3.3V = 0.51mW (v1 OTA alone
  0.43mW; the generator adds ~36uA of reference/replica branches
  but buys corner operation). Active area ~0.003mm2 (OTA) +
  ~0.001mm2 (bias gen, est). Integrator caps 1.5pF ~0.0015mm2
  MIM (est, ~1fF/um2). No digital cells.
- Verification: python3 run_bias_sc_sims.py (ngspice-42, GF180MCU
  sm141064 tt/ss/ff; regenerates tb_v2_* decks + raws).

## Files
bias_gen.spice, ota_fc_v2.spice, tb_sc_int.spice,
run_bias_sc_sims.py, SC_RESULTS.md (this file).
Next: comparator (dynamic latch) + non-overlap clock generator,
bandgap reference feeding Ibias, then modulator top-level sim.
