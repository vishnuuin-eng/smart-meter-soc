# 3-channel AFE replication (milestone 5ap, 2026-12-19)

`afe3.spice` + `run_afe3_sims.py`: V / I-phase / I-neutral
2nd-order SC sigma-delta channels (`sd_channel` = sd_mod2 loop)
sharing ONE bandgap, ONE Vcm/DAC divider+decap, shared comparator
bias diode nodes. All channels switch simultaneously (V/I phase
coherence). Bias gens 2-6 fed by ideal 12uA sources modelling the
production bandgap mirror extended to 6x12uA; comparator bias
extra 48uA sink / 36uA source likewise. All counted in Idd.
Inputs at distinct DC offsets (+200/-200/+100 mV), density over
132 cycles (1 count = 6.06 mV recovered).

## Shared-reference trade (tt, measured)

| variant | divider | decap vcm/vdac | density err v/i/n (mV) | Idd | P |
|---|---|---|---|---|---|
| div35 | 35uA (1ch current) | 90p/45p (x3) | +6.1/-6.1/+3.0 | 1431uA | 4.72mW |
| div105, bias diodes 1x W | 105uA | 90p/45p | 0.0/0.0/+3.0 | 1494uA | 4.93mW |
| div105, bias diodes 3x W | 105uA | 90p/45p | 0.0/-6.1/+3.0 | 1444uA | 4.77mW |

- div35 shows a systematic ~3% gain error (recovered 206mV for
  200mV in, sign flips with input sign): the 3x sampling load
  droops the DAC span through the 35uA divider. Scaling divider
  current x3 (105uA, Rth/3, same Rth*C tau as 1ch) removes it.
  Cost +70uA divider current, decap 180pF total (~0.018mm2 MOS
  decap est, inside the 0.33mm2 south keepout).
- Comparator bias diodes must scale W x3 with the 3x diode
  current: at 1x W, pb_t1 pulled down (OP 1.48V) and every
  comparator tail inflated; 3x W saves 50uA and restores the
  1-channel bias voltages.
- vcm disturbance at decision instant (en rise): div105/3xW
  -3.9..+3.8mV, vcm window 1.641-1.659V -- no limit cycle, no
  channel crosstalk visible at density resolution.

## PPA correction

Measured 3-channel AFE = 1444uA / 4.77mW tt, NOT the 4.0-4.3mW
arithmetic estimate (130.5 + 3x387.5uA). The per-channel
incremental estimate understated bias-generator internal
branches and comparator tails. Headline AFE power for reporting
is now 4.77mW tt (ss/ff below). Still small vs meter supply
budget; next PPA lever is OTA/comparator bias scaling, not the
divider.

## Corners (div105, diodes 3x W)

| corner | density err v/i/n (mV) | Idd | P | vcm@dec err |
|---|---|---|---|---|
| tt | 0.0/-6.1/+3.0 | 1444uA | 4.77mW | -3.9..+3.8mV |
| ss | 0.0/-6.1/+3.0 | 1434uA | 4.73mW | -3.1..+4.6mV |
| ff | 0.0/0.0/+3.0 | 1525uA | 5.03mW | -3.0..+5.0mV |

All densities within 1 count of expected at every corner --
also closes the 5x gap (ss/ff DC after the divider re-trade,
now with 3 channels loading the shared reference).

## Limits

- Ideal 12uA bias replicas + ideal comparator-bias extras model
  the extended bandgap mirror; mirror mismatch/PSRR not yet
  simulated (Monte Carlo step).
- Ideal SC switches (ron=20ohm) as all prior modulator sims;
  transistor switches + charge injection still open.
- Density resolution 6mV/count; SNDR/ENOB FFT is the next
  analog step and will resolve gain/offset properly.
- No layout yet; decap/keepout area is an estimate.
