# Bandgap servo scaling + v3 servo — milestone 5w (2026-12-18)

Top tracked AFE power item since step 12: the bandgap servo OTA ran
at the step-10 integrator bias point (Ibias=12uA, ~154uA of the
bandgap's 256uA supply) although it only holds a DC core. This step
scales the servo bias 4x and adopts the offset-fixed ota_fc_v3
(step 5m) as the servo amplifier, with R1/R2 re-trimmed.
Verification: `python3 run_bandgap_sims.py` (now also senses the
four output currents directly) + sd_mod2 DC/sine regression
(`run_mod2_sims.py dc_tt_p200 dc_ss_p200 dc_ff_p200 sine_tt`).

## Changes
- New bias_gen_lp.spice: bias_gen structure at Ibias=3uA.
  nb_cascn replica resistor 111k -> 444k (replica stack also
  ~3uA, nb_cascn tracks cascode Vgs at the scaled current);
  pb_cascp replica deleted (ota_fc_v3's cascode-mirror load is
  diode-connected internally, step 5m) — saves its stack current
  and ~648k of poly.
- bandgap.spice servo: ota_fc_v2 + bias_gen (12uA) ->
  ota_fc_v3 + bias_gen_lp (3uA: tail 24uA, fold 15uA/side,
  cascode branch 3uA). Feed resistors XRpb/XRnb 179k/204k
  ppolyf_u -> ~716k/816k ppolyf_u_1k (2864u/3264u at W=4u), so
  the 4x resistance costs no extra poly area.
- R1/R2 re-trim for the zero-offset servo (below): R1 128u ->
  114u (~10.0k, Icore=6.0uA), R2 893u -> 1072u (~93.8k,
  R2/R1=9.40).
- Integrator OTAs unchanged (full-bias bias_gen, 12uA — their
  GBW/settling budget is real). Run scripts updated to include
  bias_gen_lp + ota_fc_v3 wherever bandgap.spice is used.

## Measured: the old trim was offset-compensated
With v3 servo at the old R1/R2, nt2-nt1 = 0.01mV tt (v2: +9.5mV)
but ibp fell 12 -> 10.76uA and Vref 1.143 -> 1.079V: the v2
offset had inflated Icore +16% (step 12) and, worse, the offset
itself is PTAT (~+0.055mV/K inferred), so the old R2/R1=6.98
only zeroed TC by riding the offset slope. With a true
zero-offset servo that ratio gives TC -444 ppm/K; the correct
ratio is 9.40, landing Vref at the textbook ~1.216V. Servo
error nt2-nt1 <= 0.26mV at tt/ss/ff and all temps -40..125C
(v2: +9.5mV at tt/25C, degrading hot).

## Measured results (VDD=3.3V, power-up tran)
- Supply: tt 130.5uA / 0.431mW (was 256uA / 0.84mW, -49%);
  ss 107.7uA (was 210), ff 164.9uA (was 326).
- Vref = 1.2162V tt / 1.2203 ss / 1.2179 ff (25C).
- Tempco vs 25C, -40..85C: within ±29 ppm/K at all corners
  (tt +11/-24, ss -24/-24, ff +5/-29) — was ±76 ppm/K.
  At 125C: tt/ff -24/-39 ppm/K; ss +60 ppm/K (+7.3mV; was
  +143mV servo collapse in step 12 — outside meter range,
  now merely the worst corner, not a failure).
- Line sensitivity tt: 1.2111V @3.0V -> 1.2212V @3.6V
  (+17mV/V; was -48mV/V).
- Output currents tt/25C (now sensed directly): ibp 11.95uA,
  ibn 11.59uA, icp1 23.81uA, icn2 17.38uA (targets 12/12/24/18).
  Corner spread is resistor-corner dominated (ibp ss 9.96 /
  ff 14.98uA at 25C) and PTAT over temperature (9.45uA @-40C ->
  14.23uA @85C tt) — inherent to dVbe/R1 biasing, already the
  operating regime the modulator corners were verified in.
- Startup: locks <30us on the 20us VDD ramp (Vref settled by
  the 30us sample), same as step 12 despite 4x less servo bias.
- Integration unchanged: bandgap -> bias_gen pb_tail 2.122V tt
  (step-10 ideal-source value), bandgap-fed SC integrator steps
  +102.1/+101.2/+102.1 mV/cycle tt/ss/ff (identical to step 12).

## Modulator-level regression (sd_mod2, digital timing)
DC +200mV density identical to step 5v at every corner
(tt 0.252, ss 0.260, ff 0.252) with supply tt 533uA / 1.76mW
(was 664uA / 2.19mW, -20%), ss 499uA / 1.65mW (was 609 / 2.01),
ff 603uA / 1.99mW (was 773 / 2.55). Integrator excursions and
pb_tail unchanged. Sine 2kHz tt: fitted 167.3mV raw (197.7mV droop-corrected,
-1.1%, identical to step 5v), offset +0.6mV, resid 3.1mV rms,
Idd 552uA / 1.82mW (was 684uA / 2.26mW).

## PPA
- Bandgap 0.431mW tt (was 0.84mW). AFE running total:
  modulator-level number above is the system figure.
- Area: feed resistors area-neutral (ppolyf_u_1k); pb_cascp
  replica poly deleted; R2 +179u of 4u poly (~0.0007mm2).
  Bandgap ~0.075mm2 est unchanged (Rseed 2M still dominates;
  ppolyf_u_3k for Rseed remains a layout optimisation).
- Remaining AFE items: Vcm/DAC divider 50uA + buffered-Vcm
  option, second bias_gen replica fed by ideal sources in the
  mod2 TB (production: extend bandgap mirror), level shifters.

## Limits
- Random mismatch / Monte Carlo still not run (servo offset is
  systematic-only; input pair at 12uA/side, W120u — Pelgrom
  offset will exceed the 0.01mV systematic, layout matching
  required, same caveat as step 5m).
- ibp corner/temperature spread above: if a future block needs
  tighter bias, add cascoded output mirrors (lambda) — resistor
  corner spread needs trim, not topology.
