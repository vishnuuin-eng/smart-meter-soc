# MISSION012 analog — MOS chopper switches, R/MC sensitivity, inI1.5 Pareto, PGA Cf1p

**Verdict: MOS chopper switches FAIL catastrophically (011 all-corner PASS
was ideal-switch only); poly-R ±20% and 3 foundry-MC draws PASS but MC shift
exceeds nominal margin; inI1.5 −18% power with ss−40 margin 26 µV; PGA gain
8.000 measured, nd est 0.527 µV / SNDR20 est 86.6 dB tt (011 85.8 rescale
refuted as estimate) but fnoicor=1 FAILs estimate, and intrinsic chop drift
514 µV/µs makes the digital servo FAIL as drawn. Sims 24/24, all counted
(`ledger.json`). ngspice (~/workspace/tools). No push, no reserved gates.
Write scope: this directory only.**

Prior (011): inI2 + diode-tracking nb D tt187/ss125 298/ff125 408/ff−40
434/ss−40 251 µV, gate |D|≤500 µV, ideal R/switches, no MC; PGA dig-servo
nd est 0.603 µV, SNDR20 est 85.8 dB, startup/leak FAIL, CHOPPED_NOISE_BLOCKED.

## 1. Chopper MOS switches — FAIL both sizes

TG per switch (assumed sizing, bulks to rails, rail-to-rail chop gates, no
clock driver/dummy/compensation; integrator SC switches remain ideal
ron20, disclosed): large nfet w20/l0.5 + pfet w40/l0.5, small w5/w10.

| deck | D µV | gate | power mW | nb pk-pk mV |
|---|---:|---|---:|---:|
| tt large | −12,435 | FAIL 25× | 0.889 | 75 |
| ff−40 large | −21,297 | FAIL | 0.970 | 76 |
| ss−40 large | +132,381 | FAIL (settling collapse, ripple pk 18.5 mV) | 0.802 | 78 |
| tt small | +19,759 | FAIL, opposite sign | 0.888 | 70 |

Sign flip with size = Ron/settling vs charge-injection tradeoff at the
cascode/input-gate nodes; no robust TG size demonstrated, and corner spread
(ss−40) rules out a tt-tuned crossing. **011 chopper PASS is not realizable
as drawn.** Next design space (not run, cap): chop only input pair +
mirror, dummy/compensation switches, slower edges, reduced branch-switch
count, or higher branch current during chop transitions.

## 2. Poly-R sensitivity — PASS (assumed envelope)

Rnb ±20% lumped process+tempco, **assumed, not foundry poly model**,
worst-direction corners, ideal switches: ff−40 R+20% (25.2 kΩ, nb 1.114 V)
D +429 PASS; ss−40 R−20% (16.8 kΩ, nb 1.242 V) D +51 PASS; ff125 R+20%
(nb 1.046 V) D +349 PASS. Lower nb generally improves D until the ss−40
starve cliff (011: nb 1.15 V D −559).

## 3. Mismatch MC sensitivity — draws PASS, yield NOT qualified

Foundry GF180 statistical mismatch (`sw_stat_mismatch=1`, agauss
delvto/mulu0; `.options seed` verified to vary draws), ideal switches:
tt seed12345 D +92, seed777 D +18 (nominal +187); ff−40 seed12345 D +345
(nominal +434). Shift magnitude 89–169 µV in 3 draws **exceeds the ff−40
nominal margin (66 µV)** — favorable direction in these draws only; n=2 tt,
sigma/yield not qualified. Deterministic assumed sensitivity: cascode
mnc1 gate +1 mV equiv-Vth ⇒ D +9.2 µV, asym +1.0 mV (small; MC shift is
dominated by other devices).

## 4. inI1.5 vs inI2 Pareto (diode nb, ideal switches)

| corner | inI1.5 D µV / mW | inI2 D µV / mW (011) |
|---|---|---|
| tt27 | +318 / 0.725 PASS | +187 / 0.889 |
| ff−40 | +230 / 0.792 PASS | +434 / 0.970 |
| ss−40 | +474 / 0.657 PASS margin 26 µV | +251 / 0.802 |

inI1.5 = −18% power, PASS 3/3 measured (ss125/ff125 not run, cap spent on
MOS-switch sensitivity). Binding constraint moves to ss−40, where the
26 µV margin is smaller than observed MC shift magnitude — inI1.5 is the
Pareto point only if MC/corner completion confirms ss−40.

## 5. PGA corrected Cf1p — gain/noise measured, estimate corrected

Cs8p/Cf1p/Csv0.25p, sv AC-ground, Rf 10 TΩ DC model, base bias (nb 1.231 V
tt, not inI2/diode), 0.483 mW tt. **Gain 8.000 flat 1 Hz–5 kHz measured**
(BW 317 kHz tt), confirming 011 cap accounting correction.

| deck | inoise@102.4k nV/√Hz | pga nd est µV | SNDR20 est dB |
|---|---:|---:|---:|
| tt | 16.08 | 0.527 | 86.55 |
| ss125 | 20.91 | 0.642 | 85.39 |
| tt fnoicor=1 | 21.79 | 0.714 FAIL >0.684 max | 84.72 FAIL |
| tt MOS-switch static | 16.78 | 0.546 | 86.35 |

011's 0.603 µV/85.8 dB rescale is **refuted as an estimate**: inoise is
already input-referred; Cf correction changes noise-gain/signal-gain ratio
only 12/10.667 → 9.25/8 (+2.7%), not ×10.667/8. tt estimate PASSes
0.684 max, FAILs 0.50 pref; ss125 marginal; **fnoicor=1 flicker still
significant at 102.4 kHz and FAILs**. All values are stationary-PSD
estimates (011 method): **CHOPPED_NOISE_BLOCKED retained, stationary ≠
chopped proof, SNDR_NOT_QUALIFIED.**

## 6. PGA reset / leakage / servo — reset PASS, servo FAIL as drawn

Chopped tran (102.4 kHz chop, ideal switches unless stated), reset switch
across Cf 0–2 µs + sv preset 1.65 V:

- **Reset startup PASS:** tt offset +787 µV in-ref (matches 010 +788),
  ripple 6.4 mVpp pre-step / 5.3 mVpp post, +20 mV step response inverting
  ≈−8× with drift superimposed. ff125 railed IC (out/n1 = 0.31 V) recovers
  to normal cycle mean by cycle 1 (~10–20 µs), ideal reset switch.
- **Intrinsic chop drift dominates leakage:** out drifts +5.02 mV/chop-cycle
  tt (**514 µV/µs**, equiv. 514 pA into Cf, 5.0 fC/cycle — chopped input
  bias current ~Cg·2·Vos·fchop) and +3.76 mV/cycle ff125 (385 µV/µs).
  Injected leakage 10 pA tt / 1 pA ff125 (analytic droop 10 / 1 µV/µs) is
  not separable and negligible in comparison. 011 leakage framing superseded.
- **Servo disturbance verified, rate FAIL:** sv +40 mV step ⇒ out −10 mV
  (dout/dsv = −0.25 as analytic), but tracking 0.514 mV/µs drift to
  <100 µV disturbance needs correction every **0.19 µs** (sv ramp
  −2.06 mV/µs), ~500× tighter than 011's 100 µs analytic. Digital servo as
  drawn FAILs; needs high-rate charge packets, continuous servo (sign
  problem, 011), larger Cf, lower fchop, or drift compensation.
- **MOS chop switches in PGA FAIL** consistently: drift −44 mV/cycle,
  ripple 48–57 mVpp, offset −7.42 mV in-ref (MOS reset TG included).

## 7. Ledger / next

24/24: chop MOS 4, Rnb 3, inI1.5 3, MC/mismatch 4, PGA AC/noise 4, PGA
tran 6. One pre-sim PATH error invoked no simulator (not counted, disclosed
in `results.json`). Decks/logs/scripts/results in this directory.

Next (new bounded budget): (1) chopper switch architecture redesign
(input-only chop / compensation / edge-rate) — P0, blocks realizability;
(2) MC n≥30 at ff−40/ss−40 for inI2 and inI1.5 + inI1.5 ss125/ff125
completion; (3) PGA drift compensation / continuous-servo sign-safe
topology + fnoicor=1 flicker mitigation; (4) PGA with inI2+diode-nb bias
integration. Production not approved; FAILs preserved above.
