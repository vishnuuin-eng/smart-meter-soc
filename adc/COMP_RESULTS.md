# Comparator + non-overlap clocks (2026-12-17, scheduled step 11)

Milestone 5j: ADC AFE block 3 of ADC_SPEC.md — double-tail dynamic
latch comparator (comp_latch.spice) + two-phase non-overlapping
clock generator (clkgen_no.spice), GF180MCU 3.3V devices,
ngspice-42 sm141064 tt/ss/ff. Verification:
`python3 run_comp_clk_sims.py` (regenerates tb_comp_*/tb_clkgen_*
decks + raws; note ngspice must be installed — the .deb is kept in
the goal hidden_files because /usr/bin does not survive VM
replacement).

## Comparator (double-tail)
- Stage 1: PMOS input pair (W40u L2u) + NMOS diode loads
  (W10u L4u), PMOS tail pb_t1=2.15V (~25uA tt), clk1n enable.
- Stage 2: NMOS pair (W40u L1u) driven by va/vb (CM ~1.0V) +
  cross-coupled PMOS (W30u), small tail pb_t2=0.95V (~15uA tt),
  clk2 delayed 20ns after clk1n; PMOS precharge to vdd.
- Polarity correct at tt/ss/ff for Vid = +/-200mV, +/-20mV, +/-5mV
  (Vcm=1.65V) and at Vcm=1.2V / 2.1V (Vid=+20mV, tt).
- Output rails: HIGH 3.29-3.30V, LOW 0.00-0.13V at all corners.
- Decision delay (clk1n edge -> |outp-outb| > 1.65V): tt 75ns
  (200mV) to 111ns (5mV); ss 148-226ns; ff 50-69ns. Worst case
  ss/5mV = 226ns, inside the ~400ns phi2 budget (clk1n must be
  placed early in phi2; modulator top timing must respect this).
- Systematic offset (tt, 1mV sweep): threshold in (-1, 0] mV --
  |Vos_sys| < 1mV. Random mismatch offset not simulated (no
  Monte Carlo in this flow); input pair is large (W40u L2u).
- Eval current (both stages on, TB fixed-voltage biases):
  tt ~27uA, ss ~11uA, ff ~50uA. Production biases are mirrored
  currents (bandgap step), which equalise corner currents to the
  ~40uA design point. Energy/decision at tt with a 250ns evaluate
  pulse: ~22pJ (27uA x 3.3V x 250ns); x3 channels x 819.2kHz
  ~ 55uW. Reset-phase current ~0 (tails off; latch precharged).
- Iteration history (all measured, documented in comp_latch.spice):
  single-tail v1 rail-driven tail -> mA clamp; v2 weak precharge
  -> latch held state through reset; v3 bias tail + nt-reset ->
  5.1mA reset fight + 561uA eval bypass path; double-tail NMOS-in
  -> correct everywhere but latch LOW parked at 1.3V (stage-2 nt2
  headroom), plain/Schmitt buffers drew ~400-500uA crowbar;
  final PMOS-in stage 1 drops va/vb CM to ~1.0V so the latch
  reaches both rails natively. Simultaneous stage clocking also
  latched wrong at tt/ss -- clk2 delay (20ns) is required.

## Non-overlap clock generator
- NOR-based: phi1 = clk AND NOT(phi2d), phi2 = clkb AND NOT(phi1d);
  each feedback path = 80k poly R + 400fF MIM C (tau=32ns) + 2 weak
  sharpening inverters.
- 819.2kHz in -> phi1/phi2 high widths 567-573ns, dead time
  39-41ns at tt/ss/ff, zero overlap samples. (Dead time is set by
  the ideal R/C in simulation; poly/MIM corner spread moves it
  roughly +-30%, still >>15ns.)
- Supply: 11.6uA (ss) / 16.3uA (tt) / 23.1uA (ff) = 38-76uW.
  Weak sharpeners cut crowbar ~3x vs strong inverters (slow RC
  edges). Earlier topologies measured: NAND+INV deadlocks at
  startup; inverter-only delay chains gave 0.5-2ns dead time.

## PPA (this step)
- Comparator: 18 transistors, ~500um2 active -> ~0.0015-0.002mm2
  laid out (est). Eval ~22pJ/decision (tt, 250ns pulse); ~0 static.
- Clock gen: 18 transistors + 2x 80k poly + 2x 400fF MIM ->
  ~0.006-0.008mm2 (est, poly resistors dominate). 54uW at tt.
- Combined AFE so far (OTA+bias 0.51mW + comparator/clocks
  ~0.11mW dynamic at fs, 3 channels comparator eval): ~0.62mW
  analog front-end estimate, excluding bandgap.

## Files
comp_latch.spice, clkgen_no.spice, run_comp_clk_sims.py,
COMP_RESULTS.md (this file); generated tb_comp_*/tb_clkgen_*
decks and comp_*/clkgen_* raws.
Next: bandgap reference feeding Ibias (+ comparator pb_t1/pb_t2
mirrors), then 1st-order modulator top sim (OTA + SC integrator
+ comparator + delayed-feedback DAC), then 2nd-order + decimator
integration, then RTC/UART/SPI/LCD/relay peripherals.
