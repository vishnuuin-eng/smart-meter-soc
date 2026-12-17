# 1st-order SC sigma-delta modulator top (2026-12-17/18, scheduled step 13)

Milestone 5l: closed-loop 1st-order modulator (sd_mod1.spice) —
bandgap-biased ota_fc_v2 SC integrator + double-tail comparator +
SR hold latch + delayed-feedback DAC, clocks from clkgen_no at
fs = 819.2 kHz. All bias currents from the step-12 bandgap (no
ideal sources in the bias path). GF180MCU 3.3V devices, ngspice-42
sm141064 tt/ss/ff. Verification: `python3 run_mod1_sims.py`
(DC density at 5 offsets tt, +200 mV at ss/ff, 2 kHz sine tt with
128-sample moving-average decimation).

## Topology / timing
- Integrator: Cs = Cd = 0.5 pF sampling (input, DAC), Cf = 1 pF,
  a = b = 0.5, bottom-plate sampling (step-10 network + DAC cap).
  Ideal switches (ron = 20 ohm, as step 10); transistor switches
  are a later iteration. CL = 1 pF.
- DAC: Vcm +/- 400 mV from a 10 uA resistor divider off VDD
  (125k/40k/40k/125k -> 2.05/1.65/1.25 V, measured exact).
  Production: buffered reference (documented next iteration).
- Comparator evaluates in phi2 (clk1n at phi2 rise, clk2 +20 ns);
  the SR hold latch captures while en = 1 (phi2 delayed ~425 ns,
  width ~140 ns, falls exactly with phi2) and holds the bit
  through the next phi1, where Cd samples the DAC level:
  one-cycle delayed feedback, x[n] = x[n-1] + 0.5*u - 0.5*v_dac'
  with v_dac' the sampled DAC level relative to Vcm.
- Hold latch: cross-coupled NOR2 SR latch (sq = en.d,
  rq = en.db; q = NOT(compoutp) captured). DAC select:
  q -> VdacP, qb -> VdacN. Charge conservation gives the DAC cap
  the SAME sign as the input cap (step-10 measurement), so with
  q = NOT(compoutp) this is negative feedback and the loop
  settles at avg DAC = -(Vin - Vcm): expected q=1 density
  0.5*(1 - u/Vdac). (tb_latch2.spice standalone-verifies capture.)

## Measured results (VDD = 3.3 V, 25 C)
DC density (n = 131 cycles each, q sampled mid-phi1):
- u = 0 mV:      0.496 (expect 0.500)   out 1.11-2.39 V
- u = +100 mV:   0.366 (expect 0.375)   out 1.30-2.45 V
- u = +200 mV:   0.229 (expect 0.250)   out 1.40-2.62 V  (tt smoke)
- u = -200 mV:   0.740 (expect 0.750)   out 0.94-2.09 V
- u = +320 mV:   0.099 (expect 0.100)   out 1.52-2.79 V
All within measurement noise (sigma ~0.04 at n=131); transfer is
linear in u over +/-320 mV (80% of DAC full scale). Corners at
u = +200 mV: ss 0.244, ff 0.237 — loop locks at all corners.
Integrator excursions stay inside the OTA swing (worst 2.79 V at
u = +320 mV); 2nd-order design should re-check headroom.
Sine (tt, 2 kHz, 200 mV amp): 128-sample moving-average output
fits 167.1 mV = -16.4% raw, of which the sinc1 droop at 2 kHz
(x0.846) accounts for -15.4%; droop-corrected amplitude
197.5 mV (-1.2%). Residual RMS 4.0 mV. Fitted offset -9.1 mV
(input-referred +9 mV) — consistent with the OTA systematic
offset ~6-10 mV from step 10 (shaped/calibratable in the loop).
Bias points in-circuit: pb_tail 2.116 V tt (step-10 ideal
2.122 V), pb_t1 1.93 V, pb_t2 0.88 V — bandgap mirrors verified
in the application circuit.

## Iteration history (all measured; final topology above)
1. Latch-enable AND built with an extra inverter (en = NOT(phi2.
   den)): latch transparent through phi1, captured the precharge
   HIGH every cycle, density stuck 1.0, integrator railed.
2. DAC polarity backwards (positive feedback): charge
   conservation gives the DAC cap the input cap's sign (verified
   against step-10 data) — swapped DAC levels.
3. TG D-latch v1 (weak long-L feedback): TG charge injection at
   en fall kicked the high-impedance qx node across threshold;
   latch settled wrong every cycle (bit stuck 1, standalone
   testbench caught this in 0.6 s).
4. TG latch v2 (TG m4 + inv_g-strength feedback + 300 fF hold
   cap): standalone PASS, but in-circuit en clamped at 1.06 V —
   a 1-ohm probe measured 1.6 mA flowing into the latch load:
   with en = 0 the TG NMOS sees sustained Vgs ~ -3.3 V (gate low,
   compoutp at rail) and this PDK ngspice deck draws mA-level
   gate current there, also pumping compoutp above the rail
   (3.47 V). Replaced by the SR NOR latch (no TG; d/db drive
   ordinary gate inputs). Real-silicon gate tunneling at 3.3 V
   is negligible, but the SR latch is robust in both.
5. Bandgap comparator-bias outputs left floating in sd_mod1
   (icp1/icn2 never wired to pb_t1/pb_t2): both comp tails off,
   outputs floating at precharge and drifting to 3.57 V,
   sq = rq = 1 during en (SR forbidden state, metastable release
   -> density 0.45 garbage). Fixed with 0 V ties (same pattern
   as the bias_gen ties); pb_t1/pb_t2 then measure 1.93/0.88 V.
Also fixed en route: a single large RC for the ~400 ns enable
delay left its node mid-rail (inv_w crowbar, en rise at 127 ns =
before the ss decision) — replaced by a 4-stage RC+inv_w chain
(tau = 120 ns/stage, even inversion count), measured en delay
425 ns after phi2, width 140 ns, falls with phi2. Its slow-edge
crowbar still costs ~100 uA (clkgen alone 20 uA vs 122 uA with
engate, measured) — production fix is a digital counter-based
enable from the master clock (documented below).

## PPA (this step, full modulator incl. bandgap)
- Supply (tt, DC tests): 590-633 uA = 1.95-2.09 mW @3.3 V.
  ss 459 uA / 1.51 mW; ff 769 uA / 2.54 mW.
- Breakdown (tt, from steps 9-12 + this step): bandgap 256 uA
  (servo OTA at full bias dominates; scaling it 4-6x down ->
  ~120 uA is the documented next iteration), OTA+bias_gen
  154 uA, clkgen 20 uA, enable-delay chain ~100 uA, comparator
  eval + SR latch + divider ~60-100 uA dynamic.
- Area (est): caps 2.0 pF MIM ~0.002 mm2; OTA/comp/latch active
  ~0.008 mm2; clkgen+engate poly R/C ~0.010 mm2; bandgap
  ~0.075 mm2 (step 12). Modulator total ~0.10 mm2 est.
- AFE running total was ~1.46 mW (step 12, blocks only); the
  closed modulator measures 1.95 mW tt including the enable
  chain and latch/comparator dynamics. With servo scaling and
  a digital enable the same loop targets ~1.2 mW.

## Known items / next
- Enable delay chain crowbar ~100 uA: replace with a digital
  counter/phase-decode enable from the master clock (also
  removes the RC PVT spread on the 425 ns delay).
- Ideal SC/DAC switches -> transistor switches (charge
  injection/clock feedthrough then need bottom-plate timing
  care already in place); Vcm/DAC divider -> buffered reference
  from the bandgap.
- Bandgap servo OTA bias scaling (step-12 item, ~0.4 mW saving).
- 2nd-order modulator (two integrators, feedforward CIFB) on
  these verified blocks, then sinc3 decimator integration
  (rtl/cic_decimator.v exists), then RTC/UART/SPI/LCD/relay
  peripherals and PnR.

## Files
sd_mod1.spice, run_mod1_sims.py, tb_latch2.spice,
MOD1_RESULTS.md (this file); generated tb_mod1_* decks + raws.
Next: 2nd-order modulator top, then peripherals, PnR.
