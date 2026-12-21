# Flicker chopping / auto-zero feasibility — Day-2 prep (analysis only)

**Status: FEASIBILITY ANALYSIS ONLY. No implementation, no sizing, no
RTL change, nothing pushed. Any chopping/auto-zero architecture study
implementation is owner-gated (approval A5: spec/architecture change;
it would also invalidate the RTL freeze candidate). 85 dB SNDR/500 Hz
retained unrelaxed; fnoicor=1 FAIL and 20 mV FAIL retained throughout
— §2 proves 20 mV cannot be closed by these techniques.**

Labels: **[M]** measured / verified in files · **[E]** estimate with
stated assumptions · **[P]** provisional · **[U]** unknown.
SNDR figures are estimated (behavioural, from measured ngspice noise
density ND) per CP005–CP008 method [M method].

## 1. Baseline numbers (F5, Day-1)

| Quantity | Value | Label |
|---|---|---|
| fs / phi width | 819.2 kHz / 534 ns | [M] |
| Int1 caps Cs=Cd / Cf, NG | 2 pF / 4 pF, NG=2 | [M] |
| Int2 caps Cs=Cd / Cf, NG | 0.25 pF / 1 pF, NG=1.5 | [M] |
| Flicker ND fnoicor=0 / =1 (tt) | 4.717 / 15.92 µVrms | [M] |
| Total ND f0 (analytic SNDR 87.89 dB) | 5.730 µVrms | [M] |
| Non-flicker ND √(5.730²−4.717²) | 3.25 µVrms | [E derived] |
| SNDR 201 mVpk f0 / f1 (tt) | 88.11 / 78.94 dB, 32/32 / 0/32 | [M est.] |
| SNDR 20 mVpk f0 (tt) | 67.90 dB, 0/32 FAIL | [M est.] |
| Total ND budget for 85 dB @201 mVpk | ≤7.99 µVrms | [E derived] |
| Total ND budget for 85 dB @20 mVpk | ≤0.80 µVrms | [E derived] |
| OTA offset σ tt/ss/ff | 0.565/0.623/0.585 mV | [M MC] |
| ew / GBW / PM (tt) | 13.22 nV/√Hz / 24.97 MHz / 31.0° | [M] |
| Dominant flicker source | NMOS fold current sources (110/7.9, 60 µA/side), **not** input pair | [M CP006] |
| fnoicor semantics | 0 = as-extracted default, 1 = worst-case; NOIA ×10.9 n / ×12.5 p; no percentile/lot stated | [M PDK] |

Correction of record (carried from Day-1 flicker report): CP002
"standalone chopping rejected" was measured on the superseded raw-bit
FFT metric for offset/idle-tone locking. It is **not** evidence about
chopping for flicker suppression and must not be cited as such.

## 2. Residual budget — what a technique must achieve [E]

If a technique removed flicker entirely and added nothing, total ND
would fall to the non-flicker 3.25 µVrms ⇒ SNDR ≈ 92.8 dB @201 mVpk
[E]. The technique's own residuals (residual flicker + ripple +
injection + added sampled noise + folding) therefore have budget:

- Bare pass (85.0 dB): residual ≤ √(7.99² − 3.25²) = **7.30 µVrms [E]**
- Design target (≥88 dB, ~3 dB margin, matching f0 class):
  residual ≤ **3.5 µVrms [P]** (total ≈4.8 µVrms ⇒ ≈89.4 dB [E])

**20 mV disproof [E]:** budget 0.80 µVrms total < non-flicker
3.25 µVrms alone. Chopping/AZ cannot close 20 mV; it remains a
dynamic-range / spec-amplitude definition issue for owner disposition.
No technique below is scored against 20 mV.

Sizing-only comparison [M/E Day-1]: closing f1 by area needs ×5.3
flicker-PSD reduction beyond F5 (fold area ×~5, ≈2,500 µm²/side gate)
— PPA-implausible and still unquantified vs real die-to-die spread
(no statistical flicker model in PDK [M]).

## 3. The topology problem (decisive, often missed)

Textbook input chopping (commutators at OTA input/output) suppresses
**input-pair** offset/flicker. Here the dominant flicker is the
**fold current sources** [M], inside the OTA, below the nd1/nd2
nodes. Consequences for this single-ended folded-cascode OTA
(mirror load, no differential output, no CMFB):

1. **Input-gate chopping alone does nothing useful** — there is no
   differential output to demodulate, and fold noise is not modulated.
2. **Branch chopping** (swap nd1↔nd2 connections to the cascodes
   *and* swap input gates, synchronously): input pair + fold sources
   are modulated; PMOS mirror load (msrc/mcasc) is not. Mirror flicker
   contribution was ≤0.3 µV class in CP006 scaling tests [M], so
   unmodulated mirror residual is plausibly within the 3.5 µV target
   [E] — but this must be re-measured per-device, not assumed [U].
   Switches sit at nd nodes: node impedance ≈1/gm_casc ≈ 6.6 kΩ
   [E from gm_ncasc 151 µS, M]; switch Ron must be ≪ that
   (≤100–300 Ω [P]) at nd voltage ≈0.8–0.9 V [E], and switch charge
   injection lands on nd capacitance (est. 0.5–2 pF [E/U]).
3. **Fully differential OTA conversion** enables textbook chopping
   but is a major redesign: CMFB, 2× integrator caps or differential
   SC network, comparator interface, area/power re-trade. Not
   feasible as a bounded tweak; listed for completeness only.
4. **Auto-zero / CDS** samples the *total* input-referred offset
   (input pair + fold + mirror contributions) and subtracts it —
   topology-agnostic, works single-ended. This is AZ's structural
   advantage here.
5. **Ping-pong AZ** (two OTAs alternating amplify/auto-zero) removes
   the dead-time problem (§5) at ~2× OTA gate area
   (3,766→~7,500 µm²/OTA [M gate, E doubling]) ×6 OTAs, plus
   output multiplexing glitches. Power ≈ unchanged if duty-cycled
   [E], area +0.03–0.05 mm² layout class [E] vs 0.33 mm² keepout.

## 4. Chopping (branch-chop variant) assessment

Candidate chop frequencies [P]: fs/8 = 102.4 kHz, fs/4 = 204.8 kHz,
fs/2 = 409.6 kHz (alternate every cycle). All ≫500 Hz band; choice
interacts with CIC decimation nulls and 50 Hz harmonic intermodulation
— decimation ratio/notch placement vs fchop is **[U]** in current
records and must be pinned before any study.

- **Residual flicker [E]:** ideal modulation moves fold/input flicker
  to fchop ± band; demodulation + CIC/decimation rejects it.
  Residual set by switch mismatch and demod timing skew, not by
  flicker magnitude — in principle f1-proof. Est. residual flicker
  ≪1 µVrms if demod rejection ≥40 dB at fchop [E, unverified — the
  CIC rejection at 102–410 kHz is U].
- **Ripple [E]:** offset σ 0.565 mV [M] becomes a square wave at
  fchop at the OTA output, integrated by Cf. Ripple amplitude at
  integrator output est. Vos·NG·(duty/settling factor) — order
  0.3–1.1 mV pk at 1σ, ~3× at 3σ [E]. It consumes integrator swing
  headroom (output CM already low-side sensitive [M Day-1]) and any
  demod/CIC leakage folds a fraction into band: 40 dB rejection of
  1 mV ripple ⇒ 10 µV in-band — **over budget**; 60 dB ⇒ 1 µV, OK
  [E]. Ripple rejection is therefore a first-order feasibility
  variable, not a detail. Ripple-reduction loop / notch at fchop is
  the standard cure and adds its own design task.
- **Charge injection / clock feedthrough [E/U]:** switch design does
  not exist yet (D-27: all sims ideal ron=20 Ω [M]). ΔQ mismatch
  est. 1–10 fC for Ron≤300 Ω switches at 180 nm [E/U] ⇒ output step
  ΔQ/Cf = 0.25–2.5 µV per chop event [E], input-referred ~half that
  at NG=2 [E]; periodic at fchop, so it behaves like ripple, not
  white noise — same rejection requirement. Clock feedthrough via
  overlap capacitance est. 1–5 fF [E/U] × 3.3 V swing into n1
  (Cp≈733 fF [M] + caps) ⇒ mV-class spikes that must settle within
  the phi window [E].
- **White-noise folding [E]:** chopping folds OTA white noise from
  fchop harmonics; with ew flat to GBW/NG ≈12.5 MHz closed-loop [E
  from M], incremental white ND est. +10–40 % on the 3.25 µVrms
  non-flicker term [E] — SC sampling already aliases (modelled in
  baseline), so increment is the *additional* folding. Worst case
  +40 % ⇒ 4.55 µVrms, still inside bare-pass budget if residuals
  ≤6.5 µVrms [E], but eats the 3 dB design margin.
- **Input impedance / kickback [E]:** if any commutator touches the
  sensor side, Cs=2 pF switched at fchop ⇒ Zin ≈ 1/(2·fchop·Cs)
  ≈ 1.22 MΩ @204.8 kHz [E] (SC input already ≈305 kΩ at fs [E]).
  Branch-chop keeps switches internal (nd nodes) — sensor interface
  unchanged, a point in its favour. Sensor divider source impedance
  is [U]; kickback interaction unquantified either way (D-27/D-31).
- **Settling [E]:** branch switches add Ron·Cnd time constant
  (300 Ω × ~1 pF ≈ 0.3 ns [E]) — negligible vs 534 ns phi [M];
  real cost is injection/feedthrough transient settling and the
  demod sign-flip transient each chop edge. F5 follower 100 ppm
  178 ns tt [M] leaves headroom, ff SC margin is the constraint.
- **Parasitics [E/U]:** switch junction/gate caps on nd1/nd2 add to
  the nd-node pole (est. 42 MHz [M est.]) and to mirror doublet
  behaviour; PEX-only quantity today. Layout symmetry of the two
  branch paths becomes a matching-critical structure.
- **RTL impact [M]:** chop clock generation + demod sign control in
  adc_timing ⇒ invalidates freeze candidate CP005-FREEZE-CANDIDATE-1
  (hash rule [M]). Owner must choose: defer freeze, or scope chop
  study after A0 campaign on current candidate.

## 5. Auto-zero / CDS assessment

Variants: (a) CDS embedded in SC integrator (offset sampled on Cs/Cf
network during phi1, subtracted phi2); (b) dedicated AZ phase with
storage cap Caz at OTA input; (c) ping-pong (§3.5).

- **Residual flicker [E]:** CDS transfer |1−z⁻¹| high-passes flicker;
  at 50 Hz with T=1.22 µs suppression factor ≈2πfT ≈ 3.8×10⁻⁴ in
  amplitude [E] — low-frequency flicker essentially eliminated,
  including fold contribution. Residual dominated by flicker near
  fs/2 aliasing, injection, and kT/C — all budgetable below.
  Note baseline ND model already includes e2−e1 differencing [M];
  incremental CDS benefit must be modelled against that, not double
  counted [E caution].
- **kT/C sampled noise [E]:** √(kT/C) at 300 K: 2 pF→45 µVrms,
  4 pF→32 µVrms, 0.25 pF→129 µVrms per sample. Decimated over
  OSR≈819 (fs/1 kHz [E]) ⇒ in-band ≈1.6 µVrms for Caz=2 pF,
  ≈4.5 µVrms for 0.25 pF [E, white-aliasing approximation].
  **Caz ≥1–2 pF required [P]**; Int2's 0.25 pF scale caps are too
  small for AZ storage. Cap area: 2 pF MIM unit ≈750 µm²/pF derived
  [E] ⇒ ~1.5 kµm²/OTA + switches, ×6 OTAs ≈9 kµm² [E] — affordable
  vs keepout, unlike ping-pong.
- **Finite-gain residual [E]:** AZ residual offset ≈ Vos/A_ota
  ≈0.565 mV / 10^(69.5/20) ≈0.19 µV [E from M gain] — negligible.
  Charge-injection residual is the real term: same ΔQ class as §4
  [E/U], but *static* (same every cycle) ⇒ appears as residual offset
  (HPF-protected for energy [M]) plus a sampled-noise component,
  rather than ripple. Est. 0.25–2.5 µV output-referred [E].
- **Dead time / settling [E, binding constraint]:** AZ needs a
  sampling sub-phase. Options: steal from phi1 (OTA must hold Cf
  charge / output state while auto-zeroing — disconnecting breaks
  hold; leakage droop on 4 pF and comparator timing [U]), steal from
  phi2 (534 ns window, F5 SC error already quasi-static-sensitive
  [M]; est. AZ settle needs 150–250 ns [E] ⇒ phi2 integration time
  −30–45 % ⇒ settling re-qualification at ff, likely FAIL without
  GBW/power increase), or raise fs (changes modulator/CIC/RTL —
  architecture change). Ping-pong avoids dead time at area cost.
  **This is AZ's main feasibility risk**, mirror of chopping's ripple.
- **Input impedance [E]:** AZ switches at OTA input add gate-side
  capacitance (Cgg,in 0.76 pF [M]) modulation; sensor-side impact
  only if Caz connects to input node during sampling — kickback
  est. similar class to SC sampling today [E/U].
- **Feedthrough/parasitics [E/U]:** AZ clock edges near the summing
  node n1 (Cp 733 fF [M]) — same feedthrough class as §4; dummy
  switches / bottom-plate timing required, undesigned (D-27).
- **RTL impact [M]:** new AZ phase timing in adc_timing ⇒ same
  freeze-candidate invalidation as chopping.

## 6. Side-by-side vs residual budget [E]

| Term (µVrms in-band) | Branch-chop | AZ/CDS (Caz=2 pF) | Ping-pong AZ |
|---|---|---|---|
| Residual flicker f1 | ≪1 if demod ≥40 dB [U] | ≪1 (CDS HP) | ≪1 |
| Ripple / injection | 1–10, rejection-dependent [U] | 0.25–2.5 static [E/U] | 0.25–2.5 + mux glitch [U] |
| Added kT/C | — | ~1.6 | ~1.6 |
| White folding increment | +0.3–1.3 on 3.25 base | +0.2–0.8 (aliasing) | +0.2–0.8 |
| Est. total ND | 3.6–10.6 (ripple-dominated) | ~3.9–4.6 | ~3.9–4.8 |
| vs 7.99 bare / ~4.8 target | pass only if rejection ≥~55 dB | pass / near target | pass / near target |
| Binding risk | ripple rejection + CIC nulls [U] | dead time vs ff settling | area + mux glitch |
| OTA topology change | branch switches only | switches + Caz | 2× OTA + mux |
| RTL/freeze impact | invalidates candidate | invalidates candidate | invalidates candidate |
| Area increment (6 OTAs) | switches est. 2–6 kµm² [E] | ~9–15 kµm² [E] | +0.03–0.05 mm² [E] |
| Power increment | clocking est. +1–3 % AFE [E/U] | clocking est. +1–2 % [E/U] | ~neutral duty-cycled [E] |

All totals are pre-design estimates with [U] terms; none is a
simulation result. AZ/CDS looks budget-feasible on noise and
area; chopping is feasible only contingent on ripple rejection
evidence that does not exist yet; both are blocked on D-27 switch
design and owner architecture approval before any implementation.

## 7. Recommendation and owner gates

1. **Decide flicker-corner policy first** (Day-1 recommendation
   stands): foundry definition of fnoicor=1 / silicon test structures
   is the cheapest evidence. If f1 need not be met by design, neither
   technique is justified — F5/candB f0 sizing + stated residual risk.
2. If f1 must be met by design: commission a **bounded feasibility
   study** (not implementation): per-device flicker contribution
   re-measure (mirror residual), CIC rejection at candidate fchop,
   behavioural branch-chop vs CDS residual/ripple model with
   injection sweeps, AZ dead-time settling analysis at ff.
   Proposed cap [P]: ≤60 solver/deck evaluations, ≤3 h, acceptance =
   residual budget table with measured (not assumed) rejection and
   injection terms; stop if either technique's [U] terms cannot be
   bounded within budget. Owner approval required to start.
3. Either technique ⇒ new RTL timing ⇒ freeze candidate decision
   (defer freeze vs A0-first) is an owner gate, sequenced explicitly.
4. 20 mV FAIL and 85 dB spec disposition remain separate owner items;
   no technique here changes them.

**Verdict: CONDITIONAL feasibility [E] — AZ/CDS preferred on current
estimates, branch-chop contingent on ripple evidence, fully
differential chop and ping-pong not recommended on PPA. BLOCKED on
corner policy (A4), architecture approval (A5), D-27 switches.**
