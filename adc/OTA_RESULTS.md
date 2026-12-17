# OTA design + ngspice verification (2026-12-17, scheduled step 9)

Milestone: ADC AFE block 1 of ADC_SPEC.md — folded-cascode OTA on
GF180MCU 3.3V devices, single-ended output for the SC integrator.

## Design (ota_fc.spice)
- PMOS input pair (eff. W=120um, L=2um, m=12x10um fingers), tail 105uA
  (pb_tail), NMOS fold current sources 64uA/side (pb_fold), NMOS+PMOS
  cascodes (L=4um), output branches 11.8uA (pb_out mirror pair).
- Widths are w*m with w=10um base: the PDK BSIM4 bins cap single-device
  W (~100um) and nf does not scale total width in ngspice (verified).
- Bias voltages (tt, ideal sources here; production uses diode-mirror
  replicas from bandgap Ibias): pb_tail=2.10, pb_fold=0.82,
  nb_cascn=1.93, pb_cascp=1.95, pb_out=2.3053.
  NOTE: pb_out balance window is ~1mV wide open-loop (Rout ~100s Mohm);
  in the SC loop the integrator feedback sets output CM. Mirror
  biasing (all currents from one Ibias) is required for PVT tracking.

## Verified results (ngspice-42, GF180MCU sm141064, tt corner)
- Supply current 128.9uA -> 0.43mW @3.3V.
- Open-loop gain (single-ended, CL=1pF): 95.4dB (spec >60dB PASS).
  Hand check gm*Rout: 103.6dB calc (539Mohm||1236Mohm) — consistent.
- GBW: 27.6MHz (spec >10MHz PASS). Phase at GBW -131deg (PM ~49deg,
  lowish — watch in SC loop).
- Closed-loop follower (100mV step, CL=1pF): settle 1% 33ns,
  0.1% 62ns PASS; 0.01% (100ppm) 918ns FAIL vs 610ns SC half-period
  at fs=819.2kHz. Slow tail ~1us independent of CL (0.5pF: 1145ns).
  Overshoot 11mV (11%).
- Corners ss/ff with tt ideal voltage biases: gain collapses
  (expected — voltage biasing does not track). Re-verify corners
  with the mirrored bias generator (next step with SC integrator).

## PPA
- Power 0.43mW @3.3V (129uA). Active device area ~0.002mm2
  (sum W*L ~1760um2), ~0.006mm2 with layout overhead (est).
- Meets gain/GBW spec with margin; settling tail is the open item:
  next iteration raises GBW (tail/input gm) and improves PM
  (target settle 100ppm < 300ns at CL=1pF).

## Files
- ota_fc.spice (subckt), tb_ota_op.spice + op.log (bias point),
  run_ota_sims.sh (AC+tran all corners), tb_ota_follow.spice
  (follower settling), ota_ac_*.raw / ota_follow_tt.raw (data).
