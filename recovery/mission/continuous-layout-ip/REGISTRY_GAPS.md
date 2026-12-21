# AEIC equation-registry gaps — switches / bandgap / comparator

**Register-ready specs only. NOT registered. No registry file touched,
no equation added, no live run.** Registration requires, per existing
discipline (C3 contracts, IP_BACKLOG P2-15): measured-vs-model error
reported first, domain fences, failing-first holdout, abstention
outside the fence. Context: smart `a0eaeda`, AEIC `6daca23` (per
task); REG248 / AZ60 / blind18 proposals **NOT approved** — the
holdout plans below spend nothing until an owner budget exists.
Sources: `../continuous-prep/C3_SWITCHES_CONTRACT.md`,
`C3_BANDGAP_CONTRACT.md`, `C3_COMPARATOR_CONTRACT.md`,
`../continuous-c7c8/IP_BACKLOG.md` (P2-15 order: bandgap, comparator,
SC integrator, sigma-delta loop, reference buffer, switches — note
this slice specs switches first because D-27 is the product-critical
unmodelled error term, not because registry order changed).

Gap IDs below (`GAP-*`) are local spec labels, **not** registry IDs.
Each spec: form · variables/units · domain fence (outside ⇒ abstain)
· assumptions that can void it · failing-first holdout plan · error
metric + provisional threshold [P, owner freezes] · evidence needed.

Common holdout discipline (all rows): fit set and holdout set disjoint
by construction (different geometry/corner/Vin points, not random
split of one sweep); holdout evaluated blind — model frozen and
hashed before holdout decks run; identical-condition comparison vs
ngspice; FAILs retained; regime-dependent uncertainty reported
(precedent: LUT triode p95 1.18% vs sat 0.32% [M, IP_BACKLOG P2-12]);
router must abstain outside fence, never extrapolate.

---

## A. Sampling switches + level shifters (D-27) — no transistor switch exists yet [M]

All modulator sims use ideal ron=20 Ω [M]; loads Int1 Cs=Cd=2 pF,
Cf=4 pF; Int2 0.25/1 pF; Vcm 1.650 V, Vdac 2.049/1.251 V tt;
| x1|≤680 mV, |x2|≤450 mV behavioural worst [M]. **These equations
cannot be registered before a switch is designed** — the gap is
design + characterisation, in that order.

### GAP-SW-01 TG on-resistance Ron(Vin)
- Form: Ron = 1/[kn(Vgsn−Vthn) + kp(Vsgp−|Vthp|)], kn,p = µCox(W/L),
  evaluated over full Vin sweep, not only Vcm.
- Variables: W/L per device (µm), Vin (V), VDD 3.0/3.3/3.6 V, corner
  tt/ss/ff, T −40/27/125 °C. Output Ω.
- Fence: Vin within Vcm±(input+DAC step) as contracted; 3.3 V domain
  devices only; no forward-biased junction incl. startup sequencing.
  Outside ⇒ abstain.
- Voids if: body effect / velocity saturation regime differs from fit
  geometry class; gate drive not full-rail (level-shifter output
  resistance in series — GAP-SW-05 coupling).
- Holdout: fit on tt/27 °C Vin sweep at 2 geometries; holdout =
  ss/hot + ff/cold Vin sweeps at a third geometry, blind. Failing-
  first: predict Ron ≤30.1 kΩ Int1 budget [E, arithmetic corrected
  2026-12-21; superseded text said ≤30 Ω, 1005× error] at ss/hot.
- Metric: max |Ron_model − Ron_sim|/Ron_sim over Vin; provisional
  ≤10% [P] and no sign error on budget pass/fail.

### GAP-SW-02 Settling residual (switch + OTA in series)
- Form: τ = Ron·Cs; ε = exp(−t_phase/τ); requirement
  Ron ≤ t_phase/(Cs·ln(1/ε_req)); ε_req=2.5e-4 ⇒ Ron ≤ **30.1 kΩ**
  at t_phase≈500 ns, Cs=2 pF [E arithmetic corrected 2026-12-21;
  superseded ~30 Ω preserved in correction note]. OTA settling adds in series — this
  equation alone must never certify SC ≤500 µV.
- Fence: t_phase from adc_timing deck at execution [U here — do not
  assume fs]; Cs ∈ {2 pF Int1, 0.25 pF Int2} classes.
- Holdout: predict SC dx err degradation vs ideal-20 Ω baseline
  (F5 11/11/11 µV, stress max 210 µV [M]) before Int1 harness run.
- Metric: predicted vs measured dx err; provisional within 2× [P],
  budget verdict (≤500 µV) must match.

### GAP-SW-03 Charge injection ΔV(Vin) + dummy compensation
- Form: ΔV = α·Qch/Cs, Qch = W·L·Cox·(Vgs−Vth), α≈0.5 split [E,
  layout/clock-slope dependent]; distortion term is d(ΔV)/dVin;
  dummy Qdummy ≈ Qch/2 nominal [P], residual measured not assumed.
- Fence: clock slope range as designed; bottom-plate timing as
  contracted (opens first [P]); Cs classes above. α is a fit
  parameter with regime label, not a constant of nature.
- Holdout: fit α on tt Vin sweep, dummy off; holdout = dummy on,
  ss/ff, second clock slope. Failing-first: signal-dependent
  residual ≤2 µVrms in-band equiv. [P budget from ND headroom].
- Metric: residual ΔV(Vin) curve error; provisional ≤20% of residual
  or ≤10 µV absolute, whichever larger [P].

### GAP-SW-04 Clock feedthrough + leakage droop
- Forms: ΔV_ft = Cgd_ov/(Cgd_ov+Cs)·ΔVclk (differential residual =
  pair-matching limited); ΔV_leak = Ileak·t_hold/Cs, junction +
  subthreshold separate, at 60 °C and 125 °C.
- Fence: ΔVclk = 3.3 V domain swing; t_hold from timing deck [U].
- Holdout: fit overlap cap on one geometry; holdout geometry +
  125 °C leakage. Provisional: droop ≤100 µV over hold [P];
  feedthrough budget TBD owner [U] — equation registers the
  transfer, not a limit.
- kT/C term √(kT/Cs)=45 µVrms/sample at 2 pF [E] is arithmetic, not
  a registry candidate; it must enter the ND budget itemised, not
  double-counted with OTA ND 4.72 µVrms f0 [M].

### GAP-SW-05 Level-shifter delay / skew / crowbar
- Form: delay vs gate+routing load; skew vs 76 ns non-overlap [M];
  crowbar charge per transition vs supply sequencing state.
- Fence: 1.8→3.3 V crossing, load range as sized; gates default OFF
  with either rail absent [P contract].
- Holdout: fit on nominal load; holdout = max load + slow-ramp
  sequencing. Metric: delay error ≤15% [P]; skew verdict vs 76 ns
  and en-budget allowance ≤~50 ns [E] must match.

## B. Bandgap + bias distribution (D-31 feeder) — block exists, three transfers unmeasured [M]

Evidence [M]: Brokaw Q1×1:Q2×8 PNP 10×10, R1 114/4, R2 1072/4
ppolyf_u, servo ota_fc_v3 at 3 µA (bias_gen_lp, Rnb444k — separate
cell, must not take F5 values); Vref 1.2162 V tt, TC ±29 ppm/K
−40..85 °C, line +17 mV/V, startup <30 µs, 0.431 mW tt; outputs
12/12/24/18 µA. Unmeasured: servo offset MC, noise, AC PSRR, PNP CC
layout, 6× mirror mismatch (ideal in afe3) [M].

### GAP-BG-01 Vref + TC (Brokaw form)
- Form: Vref = Veb + (R2/R1)·ΔVeb·k-terms, ΔVeb=(kT/q)ln 8,
  R2/R1=9.4035 non-integer (segmented 9×114+46 µm trim [M]);
  dVref/dT=0 at trim T0, residual curvature + resistor TC1
  −90 ppm/K model [M]. Regress against measured ±29 ppm/K, not the
  ideal equation.
- Fence: T −40..85 °C qualified range (125 °C = extrapolation,
  abstain or label); Rsh ±20% poly corners; trim state explicit.
- Holdout: fit curvature on tt; holdout ss/ff TC curves + one Rsh
  corner. Metric: Vref error ≤2 mV, TC error ≤5 ppm/K [P].

### GAP-BG-02 Servo-offset → σ_Vref
- Form: ΔVref ≈ Vos_servo·(1+R2/R1)-class gain [E form]; σ_Vref
  from MC Vos — currently [U], the missing MC (N≥200 [P], seeds
  recorded).
- Fence: servo OTA candidate frozen (ota_fc_v3 @3 µA); mismatch
  model as in PDK; PNP/resistor mismatch terms separate, not lumped.
- Holdout: predict σ_Vref from Vos σ measured on standalone servo
  MC; holdout = full bandgap MC. Metric: σ within 25% [P]; mean
  shift reported separately (systematic ≠ random).

### GAP-BG-03 Output noise PSD + sampled aliasing
- Form: PSD = resistor thermal (R1/R2) + servo input noise × noise
  gain + PNP shot; integrate over DAC/reference sampling band —
  aliasing at fs, fs from deck [U here].
- Fence: load = DAC divider + decap as contracted (105 µA shared,
  90/45 pF decap [M]); Vcm ripple 32 mVpp short-window caveat [M]
  is not a noise measurement.
- Holdout: predict integrated in-band equiv. vs ND budget (OTA ND
  4.72 µV [M]) before .noise + transient sampled-noise run.
  Metric: PSD within 3 dB per decade band [P].

### GAP-BG-04 PSRR(f) + line regulation
- Form: Vref/VDD transfer; DC line 17 mV/V = −35 dB DC [E arith.];
  AC PSRR 10 Hz–10 MHz [P range] unmeasured [U]; divider/Vcm path
  included (DAC divider on VDD ~1.0× input-referred [M, D-31]).
- Fence: supply spectrum assumption register (C6) is an input, not
  an output; equation registers transfer only. System limit set in
  C6, not here.
- Holdout: fit pole structure on tt AC sweep; holdout ss/ff +
  supply-step transient. Metric: |PSRR| error ≤3 dB [P] in band.

### GAP-BG-05 Mirror replica ΔI/I (6 replicas)
- Form: ΔI/I from ΔVth, λΔVds terms; nominal 12/12/24/18 µA [M];
  Ch-V Int1 nb 1.67 V vs 1.624 V cell shows replica error is real
  in at least one path [M].
- Fence: ΔVds range as in afe3 OP; layout environment per MOS
  template (PRIMITIVE_QUAL_MATRIX §4) — schematic MC without layout
  environment is a lower bound, labelled as such.
- Holdout: predict OTA OP delta (vs sat margin +218 mV ss worst
  [M]) with real mirrors vs ideal before afe3 re-run.
  Metric: σ_ΔI/I within 25% [P].

## C. Comparator (double-tail) — delay measured, noise/metastability/kickback unmeasured [M]

Evidence [M]: PMOS in W40/L2 m4, diode loads W10/L4, stage-2 NMOS
W40/L1 m4 + cross-coupled PMOS W30; polarity ±5 mV tt/ss/ff,
systematic offset <1 mV, probit σ_offset 0.72 mV, ~22 pJ/decision
tt; delay ss 253.3 ns @5 mV inside 381 ns en budget; bias pb_t1/
pb_t2 bandgap-derived, identical BASE/F5. σ0.72 mV is offset-class —
do not relabel as noise [M].

### GAP-CMP-01 Delay vs Vid (regeneration fit)
- Form: ΔV(t)=ΔV0·exp(t/τ), τ=Cnode/(gm,eff−gds,eff);
  t_d = t_pre + τ·ln(Vlogic/(A_pre·Vid)). Two measured Vid points
  (5/20 mV) cannot fit τ and A_pre credibly — log sweep 0.1–50 mV
  required [M contract].
- Fence: Vid 0.1–50 mV, tt/ss/ff, VDD 3.0/3.3/3.6; input CM from
  afe3 OP at execution [U here]; |x2|≤450 mV behavioural [M].
- Holdout: fit τ/A_pre on tt sweep; holdout ss/ff delay curves.
  Metric: delay error ≤10% [P]; en-budget verdict must match.

### GAP-CMP-02 Metastability rate
- Form: P(err) ≈ P(|Vid|<Vmeta)·exp(−t_resolve/τ), τ from
  GAP-CMP-01; margin 381−253=128 ns ss [M arithmetic].
- Fence: extrapolation to low rates labelled extrapolated, never
  measured; τ uncertainty propagates exponentially — report band,
  not point.
- Holdout: predict error rate at shortened t_resolve (measurable
  regime) before running; holdout = longer t_resolve points.
  Metric: log10 P(err) within 0.5 decade in measurable regime [P].

### GAP-CMP-03 Input-referred noise vs offset separation
- Form: P(out=1)=Φ((Vid−Vos)/σn); σ_total²=σ_offset²+σ_noise²
  separated by probit per MC instance (offset) vs repeated
  decisions per instance (noise); ≥1000 decisions/point [P].
- Fence: clock slope / precharge strength as designed; supply
  sensitivity separate row (delay/offset vs VDD 3.0–3.6).
- Holdout: predict loop-level SNDR-est delta via behavioural
  injection vs 88.11 dB F5 baseline [M] before injection run;
  fnoicor=1 / 20 mV FAILs retained, not re-litigated.
  Metric: σ_noise within 20% [P]; no invented limit — limit comes
  from loop injection, then owner freezes.

### GAP-CMP-04 Kickback charge into Int2
- Form: ΔV_int2 = Qkick/Cf2, Cf2=1 pF [M]; Qkick vs Vid and clock
  slope; budget vs Int2 residual ≤500 µV, Day-2 residual max
  84 µV F5 headroom [M]; provisional ΔV ≤100 µV [P].
- Fence: real Cf2 + OTA output impedance model stated; precharge
  ablation only if budget exceeded = redesign, owner gate.
- Holdout: fit Qkick(Vid) tt; holdout ss/ff + clock-slope variant.
  Metric: ΔV error ≤20 µV absolute [P].

### GAP-CMP-05 Energy/decision + supply sensitivity
- Form: E_decision (22 pJ tt [M]) vs Vid/corner; power = E·fs·3ch
  once fs from adc_timing deck [U here]; delay/offset vs VDD.
- Holdout: ss/ff E predicted from tt + corner factors before run.
  Metric: E within 20% [P]; PPA table gate vs layout area separate.

---

## Registration order + what blocks each

| Order [P] | Set | Blocked on | Live evidence needed (unapproved) |
|---|---|---|---|
| 1 | GAP-BG-01/02/05 | nothing for spec; MC for evidence | bandgap contract ≤36 decks incl. MC [P proposal] |
| 2 | GAP-CMP-01/03/04 | Vid sweep + probit batches | comparator contract ≤30 decks + probit [P] |
| 3 | GAP-SW-01..05 | **switch design itself (D-27)** | switches contract ≤40+40 decks [P] |
| 4 | GAP-BG-03/04, GAP-CMP-02/05 | fs/spectrum inputs [U], τ fit | C6 spectrum register + AC/noise decks |

None of these budgets is approved; REG248/AZ60/blind18 remain
unapproved proposals and are not spent or repurposed here. When a
budget opens: freeze model + hash → run fit set → blind holdout →
register only rows whose holdout metric passes, with fence +
uncertainty + FAIL rows preserved. A row that fails holdout stays a
gap with a recorded negative result — that is the registry working,
not a paperwork problem.
