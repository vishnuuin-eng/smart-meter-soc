# C3-3 Bandgap + bias distribution — qualification contract

**Prep only. No deck run, no redesign.** Priority P0 product;
feeds D-31 PSRR and D-07 accuracy budget.

## 1. Current evidence [M]
Opamp-servoed Brokaw, Q1×1 vs Q2×8 PNP 10×10, R1 114/4 ppolyf_u,
R2 1072/4, servo ota_fc_v3 at Ibias 3 µA (bias_gen_lp, Rnb444k —
separate cell, must NOT take F5 values [M Day-2]).
- Vref 1.2162 V tt (1.2203 ss / 1.2179 ff); TC ±29 ppm/K −40..85 °C
  all corners; line +17 mV/V; startup <30 µs; 0.431 mW tt [M CP004].
- Outputs ibp/ibn 12 µA, icp1 24 µA, icn2 18 µA; corner spread
  resistor-dominated, PTAT [M]. Ch-V Int1 differs via bandgap bias
  (nb 1.67 V vs 1.624 cell [M Day-2]) — replica accuracy is real,
  not ideal, in at least one path.
- Vcm/DAC divider 105 µA shared 3ch + 90/45 pF decap; buffered Vcm
  rejected on ringing/PPA (5x) [M]; Vcm ripple 32 mVpp in afe3 tran
  F5 [M Day-2, short-window caveat].
- CONDITIONAL/unmeasured: servo offset mismatch MC not run
  (systematic only); bandgap noise/PSRR transistor-level not measured
  (R-EN supply row derived: 0.28%/100 mV, PSU ±11 mV allocation [M]);
  PNP CC layout not drawn; 6×12 µA mirror mismatch modelled ideal
  in afe3 [M]. D-07: sensor phase/gain + bandgap TC dominate R-EN
  (TC ±0.20% pre-cal class [M register]).

## 2. Interface contract
| Port | Contract |
|---|---|
| Vref 1.216 V | star route + decap [M note]; load = DAC divider + references; DC accuracy after cal vs TC/noise/PSRR separated |
| ibp/ibn/icp/icn | 12/12/24/18 µA nominal [M]; replica mismatch budget TBD [U]; comparator pb_t1/pb_t2 derived here [M] |
| bias_gen_lp | independent of F5 bias_gen; atomic-swap hazard does not apply, accidental swap must be prevented by cell naming/review [M Day-2] |
| Startup | <30 µs [M]; POR/brown-out interaction NOT_STARTED (P1 backlog [M]) |
| Thermal | away from relay/driver heat, digital hot spots [M note]; gradient sensitivity [U] |

## 3. Equations
- Vref = Veb + (R2/R1)·ΔVeb·k-ratio terms (Brokaw form; exact
  coefficient from deck at execution); ΔVeb = (kT/q)·ln(8) for 1:8
  PNP ratio [M geometry]. R2/R1 = 9.4035 length units, non-integer
  ⇒ exact unit CC impossible at current trim; segmented option
  9×114 + 46 µm trim at centroid preserves trim [M CP004 §1.7].
- TC: dVref/dT = 0 at trim T0 by design; residual curvature +
  resistor TC1 −90 ppm/K model [M] ⇒ ±29 ppm/K measured [M] is the
  number to regress against, not the ideal equation.
- Servo offset: ΔVref ≈ Vos_servo·(1+R2/R1)-class gain [E form];
  σ_Vref from MC Vos — currently [U], the missing MC.
- Noise: output PSD = resistor thermal (R1/R2) + servo OTA input
  noise × noise gain + PNP shot; integrate over band relevant to
  DAC/reference sampling (aliasing at fs — fs from deck [U here]).
- PSRR: Vref/VDD transfer; DC line 17 mV/V [M] = −35 dB DC [E
  arithmetic]; AC PSRR(f) unmeasured [U] — C6 owns system roll-up,
  this contract owns the block transfer function.
- Mirror replica: ΔI/I from ΔVth, λΔVds terms; 6 replicas [M].

## 4. Acceptance [P — owner freezes]
| Metric | Provisional | Basis |
|---|---|---|
| Vref tt/ss/ff, TC −40..85 °C | regress vs 1.2162 V / ±29 ppm/K, no regression | [M] |
| Line regulation | ≤17 mV/V regress | [M] |
| Startup | <30 µs regress, incl. slow VDD ramp [P] | [M] |
| Servo MC σ_Vref, σ_TC | reported N≥200 [P], seeds recorded | currently [U] |
| Output noise PSD + integrated | reported; in-band equiv. vs ND budget (OTA ND 4.72 µV [M]) | [U→M] |
| AC PSRR 10 Hz–10 MHz [P range] | reported dB(f); system limit set in C6 | [U→M] |
| Replica ΔI/I 6× | reported σ; effect on OTA OP vs sat margin +218 mV ss worst [M] | [E] |
| Power/area | 0.431 mW tt regress [M]; layout est. ~0.075 mm² single estimate [E/U] — largest keepout uncertainty | C5 |

## 5. Regression benchmarks
1. DC/TC/line/startup identical-condition rerun vs CP004 numbers.
2. Servo+PNP+resistor mismatch MC (failing-first: state σ budget
   before running); trim-range coverage vs ±20% poly Rsh corners
   [M PDK corners Day-2].
3. Noise .noise + transient sampled-noise alias check.
4. AC PSRR + supply-step transient; divider/Vcm path included.
5. Replica mirror MC + afe3 OP delta with real mirrors vs ideal.
6. Resistor fold/CC layout prep only (segmented R2 [M]); ppolyf_u_1k
   primitive not DRC/LVS qualified [M] — primitive qual in C5.

## 6. Bounded proposal [P — owner approval]
≤36 decks incl. MC batches capped in advance; acceptance = §4 filled.
Stop: TC/noise/PSRR miss requiring topology/trim architecture change
⇒ owner decision (spec/PPA), not silent redesign. AEIC: bandgap
equation set is P2 backlog item 13 [M]; register only with
measured-vs-model error.
