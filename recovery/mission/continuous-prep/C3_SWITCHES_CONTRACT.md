# C3-1 Sampling switches + level shifters — design contract (D-27)

**Prep only. No switch designed, no deck run.**

> **ARITHMETIC CORRECTION 2026-12-21 (flagged to owner, acceptance freeze
> still owner-gated):** §3/§4 previously stated Ron ≤ ~30 Ω. Its own
> formula gives 500 ns/(2 pF·ln 4000) = **30.1 kΩ Int1** (241 kΩ Int2
> at 0.25 pF) — a 1005× arithmetic error, superseded below and preserved
> here for audit. This corrects arithmetic only; it does **not** freeze
> acceptance, relax any product spec, or authorize switch design/live
> decks. Caveats: series-switch count, switch pole inside OTA loop
> (τ≈8.4 ns ⇒ ~19 MHz at Wn=1 µm [E]), and DAC/reference path remain
> [U] and must be measured under a separately approved budget. Sizing
> driver is charge injection/feedthrough, not Ron. See
> `continuous-d27/SWITCH_ANALYTIC_SIZING.md` §1 and
> `continuous-d27-correction/CORRECTION_NOTE.md`. Priority P0 product:
largest analog gap; blocks AFE integration [M defect register].

## 1. Current evidence
- All modulator sims use ideal switches ron=20 Ω [M CP004 §1.2]; no
  transistor switch exists: Ron(Vin), charge injection, clock
  feedthrough, leakage, bottom-plate timing all unverified [M].
- CP001 behavioural injection benign 48–52% — explicitly **not** a
  switch design [M]. Silicon SNDR/tone claim BLOCKED until D-27 closes.
- Loads [M]: Int1 Cs=Cd=2 pF, Cf=4 pF; Int2 Cs=Cd=0.25 pF, Cf=1 pF;
  dither caps 15 fF; Cf reset + DAC-select switches also ideal today.
- Timing [M]: adc_timing PASS 353 checks; phi stagger/dead time 76 ns;
  SC residual acceptance sampled phi2+530 ns (Day-2 harness); OTA SC
  dx err acceptance ≤500 µV preserved.
- Level shifters NOT_STARTED [M]: 1.8/3.3 V crossing for
  phi1/phi2/clk2/en/dit into 3.3 V switches; driver sizing, crowbar,
  supply sequencing undesigned. Skew budget generous (76 ns) [M].
- Signal range: Vcm 1.650 V, Vdac 2.049/1.251 V tt [M]; input
  provisional 201 mVpk qual amplitude [M/P]; excursions |x1|≤680 mV,
  |x2|≤450 mV behavioural worst-case [M CP004].

## 2. Interface contract (to freeze before design)
| Port | Domain | Contract |
|---|---|---|
| phi1/phi2 (+_b) | 1.8 V logic → 3.3 V gate drive | non-overlap ≥76 ns preserved; bottom-plate switch opens first [P]; rise/fall into total gate+routing load TBD by sizing, budget ≤10% of phase [P] |
| clk2/en/dit | 1.8→3.3 V | en budget 381 ns total incl. comparator delay ss 253 ns @5 mV [M] ⇒ driver+skew allowance ≤~50 ns [E] |
| Analog nodes | 3.3 V | Vin range Vcm±(input+DAC step); no forward-biased junction over PVT incl. startup/power-down sequencing [P] |
| Supplies | AVDD 3.3 V nom, corners 3.0/3.6 V used in OTA stress [M] | sequencing: gates must default OFF with either rail absent [P]; crowbar current budget TBD [U] |

Any interface change vs adc_timing ⇒ RTL change ⇒ freeze impact,
owner gate. Confirm interface freeze first (CP006 note [M]).

## 3. Equations (design/qualification model)
- TG on-resistance: Ron(Vin) = 1/[kn(Vgsn−Vthn)+kp(Vsgp−|Vthp|)],
  kn,p = µCox(W/L); worst at ss/hot/Vin extremes — evaluate over full
  Vin sweep, not only Vcm.
- Settling: τ = Ron·Cs; residual ε = exp(−t_phase/τ) (+ OTA settling
  in series). Requirement form: Ron ≤ t_phase/(Cs·ln(1/ε_req)).
  With Cs=2 pF, ε_req=2.5e-4 (≈500 µV on 2 V step [E]) ⇒ ln≈8.3;
  if t_phase≈500 ns [E from harness sampling], Ron ≤ **30.1 kΩ** at
  ss/hot [E arithmetic, corrected 2026-12-21; superseded text said
  ~30 Ω]. Ideal 20 Ω in sims is ~1500× inside this switch-only
  settling budget; sizing must still prove Ron(Vin), injection,
  feedthrough and OTA-loop interaction at worst corner.
- Charge injection: ΔV = α·Qch/Cs, Qch = W·L·Cox·(Vgs−Vth),
  α≈0.5 split [E, layout/clock-slope dependent]; signal-dependent
  part d(ΔV)/dVin is the distortion term; constant part = offset,
  absorbed in offset budget only if proven stable over PVT.
  Dummy compensation: Qdummy ≈ Qch/2 nominal [P], residual mismatch
  term to be measured, not assumed zero.
- Clock feedthrough: ΔV = Cgd_ov/(Cgd_ov+Cs)·ΔVclk; differential
  cancellation only as good as pair matching — measure residual.
- kT/C sampling noise: √(kT/Cs) = 45 µVrms/sample at 2 pF, 300 K
  [E arithmetic]; in-band after decimation is a loop-level number —
  must enter ND budget explicitly, not double-counted with OTA ND
  4.72 µVrms f0 [M]. (White-noise equivalence already closed CP005
  [M]; switch contribution still to be itemised.)
- Leakage droop: ΔV = Ileak·t_hold/Cs; evaluate at 60 °C [M CP004
  task] and 125 °C stress; junction + subthreshold terms separate.
- Driver power: P ≈ Cgate_total·VDD²·fs + crowbar; fs from
  adc_timing deck [U here — take from deck at execution, do not assume].

## 4. Acceptance [P — owner freezes numbers before execution]
| Metric | Provisional acceptance | Basis |
|---|---|---|
| Ron(Vin) ss/hot, full Vin range | ≤30.1 kΩ Int1 path; ≤241 kΩ Int2 (corrected arithmetic, owner freeze pending) | §3 settling [E] |
| SC dx err with real switches, tt/ss/ff + ff+125/V3.6 | ≤500 µV (preserved) | Day-2 harness [M] |
| Signal-dependent injection residual | ≤2 µVrms equiv. in-band contribution | ND budget: total for 85 dB @201 mVpk ≈8 µVrms [E]; OTA ND 4.72 [M] leaves limited headroom |
| Feedthrough residual (diff.) | reported µV vs Vin/CM; budget TBD owner | [U] |
| Leakage droop 60/125 °C | ≤100 µV over hold [P] | fraction of 500 µV budget [E] |
| Level-shifter delay/skew/crowbar | skew ≪76 ns; crowbar reported µA | [M/P] |
| Power increment | reported; AFE 4.77 mW tt baseline [M] | PPA priority |
| Area | gate + layout est. separate; prior est. switches+shifters 0.010–0.030 mm² [E] | keepout 0.33 [M] |

## 5. Regression benchmarks (execution, when approved)
1. Failing-first: replace ideal ron=20 Ω with candidate switch in
   Int1 SC harness; identical conditions vs F5 baseline (SC 11/11/11
   µV, stress max 210 µV ff+V3.6 [M]) — degradation itemised, not hidden.
2. Ron(Vin) DC sweep tt/ss/ff, −40/27/125 °C, VDD 3.0/3.3/3.6.
3. Injection/feedthrough transient vs Vin, CM, clock slope; dummy
   on/off ablation.
4. Leakage hold test 60/125 °C; startup/sequencing transient.
5. Level-shifter delay/skew/crowbar into extracted-est. gate load [E].
6. 1-ch closed-loop density + SNDR-est. identical-condition vs ideal-
   switch baseline; fnoicor1/20 mV FAILs retained, not re-litigated.
7. MC mismatch for injection residual (N and seed provenance recorded;
   D-08 seed discipline [M]).

## 6. Bounded proposal [P — owner approval = live budget]
Phase A (characterise): TG sizing sweep ≤40 ngspice decks, acceptance =
Ron/injection/leakage table vs §4. Phase B (integrate): ≤40 decks SC
harness + 1-ch loop. Stop rules: Ron budget unmet at ss/hot without
>2× area est.; injection residual > budget after dummy ablation;
interface change required ⇒ stop, owner/freeze decision. No layout,
no RTL change in either phase. AEIC reuse: register switch equations
(Ron, Qinj, feedthrough) only after measured-vs-model error reported
— equations are prep here, not registry claims.
