# C3-2 Comparator — qualification contract

**Prep only. No deck run, no redesign.** Priority P0 product
qualification gap (block exists; three metrics unmeasured).

## 1. Current evidence [M]
Double-tail, PMOS input W40/L2 m4, diode loads W10/L4, stage-2 NMOS
W40/L1 m4 + cross-coupled PMOS W30, precharge; clk2 delayed 76 ns.
- Polarity correct ±5 mV tt/ss/ff; systematic offset <1 mV;
  probit σ_offset 0.72 mV; ~22 pJ/decision tt [M CP004 §1.3].
- Delay: worst 226 ns ss/5 mV (CP004) / Day-2 reverify ss 253.3 ns
  @±5 mV, 237.1 @±20 mV; tt 86.5/80.7; ff 40.3/36.3 — inside 381 ns
  en budget [M]. Bias pb_t1/pb_t2 from bandgap icp/icn + diode loads,
  **not** bias_gen; identical BASE/F5 [M Day-2] ⇒ F5 adoption does
  not disturb comparator bias.
- CONDITIONAL/unmeasured: input-referred noise not separated;
  metastability rate not measured; kickback into Int2 output not
  quantified [M]. Offset/noise MC not re-run Day-2 (bias unchanged).

## 2. Interface contract
| Port | Contract |
|---|---|
| va/vb inputs | from Int2 output, \|x2\|≤450 mV behavioural worst [M]; input CM range to state from afe3 OP at execution [U here] |
| clk2/en | 76 ns stagger, 381 ns en budget [M]; level shifting per switches contract (D-27) |
| pb_t1/pb_t2 | bandgap-derived 1.9410/0.8773 V tt (1.7929/0.9942 ss, 2.0889/0.7607 ff) [M]; PSRR path via bandgap — see C6 |
| Output | to hold latch / digital; metastable node observed 1.47 V crowbar artifact in static afe3 OP with en=0 [M] — harness artifact, but output-valid timing contract must exclude sampling during regeneration |
| Supplies | separate decap, distance from Int1 sampling caps [M layout note]; supply-noise sensitivity unmeasured [U] |

## 3. Equations
- Regeneration: ΔV(t)=ΔV0·exp(t/τ), τ = Cnode/(gm,eff−gds,eff)
  of latch; delay t_d = t_pre + τ·ln(Vlogic/(A_pre·Vid)).
  Fit τ and A_pre from measured delay vs Vid (5/20 mV points [M] are
  two points only — execution sweeps Vid logarithmically).
- Metastability: P(err) ≈ P(|Vid|<Vmeta)·exp(−t_resolve/τ);
  report as errors/decision vs t_resolve with τ fitted; extrapolate
  to en-budget margin (381−253=128 ns ss [M arithmetic]) — label
  extrapolated, never measured, at low rates.
- Input-referred noise: probit method — P(out=1)=Φ((Vid−Vos)/σn);
  σ_total² = σ_offset² + σ_noise² separated by repeating probit
  per MC instance (offset) vs repeated decisions per instance (noise).
  Existing σ0.72 mV [M] is offset-class; do not relabel as noise.
- Kickback: ΔV_int2 = Qkick/Cf2 (Cf2=1 pF [M]); measure charge
  returned to va/vb vs Vid and clock slope; budget vs Int2 residual
  acceptance ≤500 µV, Day-2 residual max 84 µV F5 [M] headroom.
- Energy/decision 22 pJ tt [M] ⇒ power = E·fs·3ch once fs taken
  from adc_timing deck [U here]; report ss/ff too.

## 4. Acceptance [P — owner freezes]
| Metric | Provisional | Basis |
|---|---|---|
| Delay ss @5 mV | ≤381 ns en budget, margin reported | [M] current 253 ns |
| σ_offset | ≤1 mV | [M] current 0.72 |
| σ_noise (input-ref.) | reported; loop-level effect via behavioural injection before any limit set | [U] — no invented limit |
| Metastability | τ fitted; P(err) at budget margin extrapolated + labelled | [E] |
| Kickback ΔV on Int2 | ≤100 µV [P] | fraction of 500 µV residual budget [E] |
| Polarity ±5 mV tt/ss/ff, V3.0/3.6 | PASS preserved | [M] |

## 5. Regression benchmarks
1. Delay vs Vid log sweep (0.1–50 mV) tt/ss/ff → τ, A_pre fit +
   residuals; identical-condition vs Day-2 delay points [M].
2. Probit noise: ≥1000 decisions/point [P], Vid grid around offset,
   tt/ss/ff; MC instances for offset separation, seeds recorded.
3. Kickback transient into Int2 cap network (real Cf2, OTA output
   impedance model stated); ablation: precharge strength variants
   only if budget exceeded — that is redesign, owner gate.
4. Supply sensitivity: delay/offset vs VDD 3.0–3.6 + AC PSRR path
   shared with C6 plan.
5. Behavioural loop injection of measured σ_noise/kickback → SNDR-est.
   delta vs 88.11 dB F5 baseline [M]; FAIL boundaries retained.

## 6. Bounded proposal [P — owner approval]
≤30 ngspice decks + probit batches (decision count capped, stated in
advance); acceptance = §4 table filled with measured/extrapolated
labels. Stop: kickback or noise forces topology change ⇒ stop,
architecture decision owner-gated. No layout in this proposal;
layout notes (symmetric latch, CC input pair, shield va/vb [M])
carried to C5.
