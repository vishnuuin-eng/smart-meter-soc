# Bandgap reference + bias distribution (2026-12-17, scheduled step 12)

Milestone 5k: ADC AFE block 4 of ADC_SPEC.md — opamp-servoed Brokaw
bandgap (bandgap.spice) supplying the regulated bias currents for
bias_gen (12uA PMOS/NMOS refs) and the comparator tails (24uA /
18uA), replacing the ideal current sources / fixed voltages of
steps 10-11. GF180MCU 3.3V devices, ngspice-42 sm141064 tt/ss/ff.
Verification: `python3 run_bandgap_sims.py` (power-up transient
operating points at every PVT point — plain .op lands on the
degenerate zero-current solution; generated tb_bg_* decks + raws).

## Topology (final, iteration 4)
- Servo: ota_fc_v2 (step-10 OTA, ~65dB) forces nt1=nt2.
  Q1 x1 diode (nt1) vs Q2 x8 parallel behind R1 (nt2):
  I = Vt*ln(8)/R1 (PTAT). Q3 x1 behind R2: Vref = Veb3 + I*R2.
- Area ratios use parallel instances: `par=` does NOT scale Is
  in this PDK ngspice PNP subckt (measured par=8 == par=1).
- Resistors ppolyf_u (350 ohm/sq tt, TC1=-9e-5/K): R1=110u/4u
  (9.6k, trimmed for Icore=6.0uA), R2=750u/4u (65.6k, trimmed
  for zero TC). Servo opamp bias: bias_gen with resistor-fed
  reference diodes (179k/204k) — breaks the bandgap<->bias_gen
  circularity; cascode replicas already resistor-anchored.
- Startup: 2M seed resistor VDD->nt1 (ppolyf_u_1k). Locks in
  <30us on a 20us VDD ramp at all corners (tran-verified).

## Measured results (VDD=3.3V)
- Vref = 1.143V (tt, 25C); 1.160V ss; 1.148V ff.
- Tempco vs 25C, -40..85C: within ±76 ppm/K endpoint at all
  corners (tt: -76 ppm/K @-40C, -58 ppm/K @85C). At 125C the
  servo degrades (tt +51mV, ss +143mV; ff clean) — outside the
  -10..60C meter range in ADC_SPEC.md; known limit, root cause
  suspected opamp gain/CM at hot (follow-up if 125C needed).
- Line sensitivity (tt, 25C): Vref 1.160V @3.0V -> 1.131V @3.6V
  (-48mV/V). Dominated by the resistor-fed servo bias + mirror
  lambda; core PTAT current itself is VDD-independent.
- Output currents (mirrors of Icore=6.0uA unit): ibp sink 12uA,
  ibn source 12uA, icp1 sink 24uA (comp stage-1 design 25uA),
  icn2 source 18uA (comp stage-2 design 15uA, +20% documented).
- Integration (bandgap -> bias_gen -> ota_fc_v2, 25C):
  pb_tail 2.083/1.977/2.169V (tt/ss/ff; ideal-source step-10:
  2.122/1.981/2.263), pb_fold 0.848/0.947/0.758 (ideal:
  0.832/0.947/0.717) — bias points reproduced by real currents.
  Cascode replicas land within ~0.2V of step-10 values (tt
  nb_cascn 1.960 vs 1.966 ideal — the R1 trim below was needed
  because the servo OTA's systematic offset ~+9.5mV inflates
  Icore +16% over dVbe/R1; measured i(vibn)=14.2uA before trim).
- SC integrator (real application config, bandgap-fed):
  per-cycle step +102.1mV tt / +101.2mV ss / +101.6mV ff vs
  100mV ideal (step-10 ideal-bias: +97.1mV tt) — coefficient
  error +2% absorbed by the SD loop; steps perfectly uniform
  cycle-to-cycle (settling complete each phi2). NOTE: OTA in
  unity follower (beta=1) shows -62mV offset and a slow tail
  under bandgap biases vs -5.8mV/63ns under ideal biases —
  follower is not the application config (integrator beta~0.4
  verified above); cascode-bias sensitivity of the follower
  operating point is a known OTA item, not a bandgap defect
  (bias voltages themselves match step-10 within ~25mV at tt).
- Startup: settled by 30us at tt/ss/ff (ramp 20us); no latch-up
  of the degenerate point in any PVT tran.

## Failed iterations (all measured, in bandgap.spice history)
1. Cap-coupled startup (Cst+Rst+NMOS): gst only reached
   slew*tau*t_ramp ~47mV on a 20us ramp — core never started.
2. Separate Mp0+Rsu reference: Icore set by Rsu/Mp0 (flat vs T),
   Vref TC -1480 ppm/K; also par=8 no-op (dVbe=0).
3. Common-top nt1=nt2 (no opamp): only Ie1+I_R1 constrained by
   mirrors (measured Ie1=4.15uA vs I_R1=6.41uA @125C) — branch3
   current flat, same -1480 ppm/K.
4. Diode-connected Mp1 (no opamp): biases at Mp1 load-line
   current ~176uA (mA supply), not dVbe/R1 — the opamp forcing
   nt1=nt2 is what creates the PTAT current.
Also fixed en route: PMOS-source/NMOS-sink output directions
were backwards in iteration 1 (dead outputs at rails).

## PPA (this step)
- Supply (bandgap alone, tt 25C): ~256uA @3.3V = 0.84mW
  (ss 210uA, ff 326uA). Dominated by the servo OTA at its
  step-10 design bias (~154uA incl. its bias_gen). NEXT
  iteration (documented, not done here): scale servo bias
  4-6x down (Ibias 12u->2-3u; servo needs only ~kHz BW) ->
  total ~120uA / 0.4mW. Core+m mirrors alone are ~90uA.
- Area (est): PNPs 10x ~0.006mm2; poly resistors ~16k um of
  4um serpentine (Rseed 2M dominates) ~0.065mm2; servo OTA
  ~0.003mm2; mirrors ~0.002mm2. Total ~0.075mm2 (est).
  Layout optimization: ppolyf_u_3k (3k/sq) for Rseed.
- AFE running total with bandgap: OTA+bias 0.51mW + comp/clk
  ~0.11mW + bandgap 0.84mW = ~1.46mW (servo scaling brings
  bandgap to ~0.4mW -> ~1.0mW total).

## Files
bandgap.spice, run_bandgap_sims.py, BANDGAP_RESULTS.md (this
file); generated tb_bg_* decks + raws.
Next: 1st-order modulator top sim (OTA + SC integrator +
comparator + delayed-feedback DAC, all bandgap-biased), then
2nd-order, then RTC/UART/SPI/LCD/relay peripherals, PnR.
