# Candidate A — per-die trim injection surviving demodulation (offline design, 0 sims)

Labels [M]/[E]/[P]/[U] as README. All sizes [P] bounded; nothing simulated.

## A1. Injection point and why it survives demodulation

Signal path [M deck]: inp/inn → input TG chop (g1/g2) → mp1/mp2 →
merged fold nd1a/nd2a → **bridge demod Xswm1–4** → cascode sources
nd1c/nd2c → Xmnc1/2 → na (diode mpc1) / out (mpc2).

- Inject at g1/g2 or nd1a/nd2a: the injected DC is chopped by the bridge
  into AC at fchop; pair-mean D cancels it to first order. **Rejected.**
- Inject at na/out: high-Z nodes; disturbs output CM and na diode bias,
  adds cap directly on out (settling). **Rejected.**
- **Inject differential DC sink current at nd1c/nd2c [P preferred]:**
  downstream of demodulation, fixed polarity to output in both chop
  phases, low-Z node (≈1/(gm_mnc+gmb) [E few kΩ]) so voltage disturbance
  is ΔI·Z ≈ 0.5 µA·3 kΩ ≈ 1.5 mV max, cap loading second-order.
  Input-referred shift ΔD = ΔI_diff / gm_in (sign per A3).

## A2. Circuit (per OTA) and connection table

Unit-element current-steering DAC, sign + 5-bit magnitude (31 units).
Reference side runs at 16× unit current for strong-inversion matching;
output mirror divides 16:1 [P]. Shared bias/reference generator serves
all OTAs (layout_ledger.md); per-OTA part is array + steering + mirrors.

| Instance | Type / size [P] | Connections (drain, gate, source, body) | Notes |
|---|---|---|---|
| Xtr_u[0..30] | nfet_03v3 w0.6u l6u m1 | d=tr_ref_bus, g=pb_trim, s=vss, b=vss | unit sink, 256 nA nominal at ref side |
| Xtr_swL[0..30] | nfet_03v3 w0.6u l0.5u m1 | d=tr_mirL_in, g=selL[k], s=tr_ref_bus_k, b=vss | steering to left mirror input |
| Xtr_swR[0..30] | nfet_03v3 w0.6u l0.5u m1 | d=tr_mirR_in, g=selR[k], s=tr_ref_bus_k, b=vss | steering to right mirror input |
| Xtr_mirL_in | nfet_03v3 w0.6u l6u m16 | d=g=tr_mirL_in, s=vss, b=vss | diode mirror input, 16× |
| Xtr_mirR_in | nfet_03v3 w0.6u l6u m16 | d=g=tr_mirR_in, s=vss, b=vss | diode mirror input, 16× |
| Xtr_mirL_out | nfet_03v3 w0.6u l12u m1 | d=nd1c, g=tr_mirL_in, s=vss, b=vss | output sink to nd1c, long-L for leakage/λ |
| Xtr_mirR_out | nfet_03v3 w0.6u l12u m1 | d=nd2c, g=tr_mirR_in, s=vss, b=vss | output sink to nd2c |
| Xtr_clL / Xtr_clR | nfet_03v3 w0.6u l0.5u m1 | d=tr_mirL_in/R_in, g=clamp_b, s=vss, b=vss | pull mirror gate to vss at code 0 (leakage control) |
| Shared: Xtr_ref | nfet_03v3 w0.6u l6u m16 + Rset to vref | generates pb_trim | Iref = 16×256 nA = 4.096 µA nominal [P]; Rset from bandgap vref, value [U] pending vref/Rpoly tempco |

Steering rule: code c ∈ [−31,+31]; |c| units steered to one mirror input,
0 to the other; sign bit selects L or R. Unselected units steered to a
dummy diode bus (not shown, same size as mirror input) so pb_trim loading
and unit Vds stay constant vs code [P]. Decoder: 6-bit register → 31
thermometer lines ×2 sides; shared decoder + per-OTA register, or
per-OTA decoder if routing thermometer lines across AFE is worse [U layout].

## A3. Sign, gain, resolution, range

- gm_in estimate [E]: tail ≈8×24 µA diode mirror ≈170–200 µA, Id_in≈90 µA,
  mp w130/l1.8 ⇒ Vov≈0.22 V, gm_in≈0.6–1.0 mS (nominal 0.8). **gm must be
  extracted before freezing unit current** — unit current is the bounded
  parameter that absorbs gm error.
- Unit output current Iu = 16 nA nominal [P, bounded 12–20 nA].
  LSB_D = Iu/gm_in = 20 µV nominal, bounded 16–27 µV over gm range.
  Range ±31·LSB = ±620 µV nominal (496–827 bounded).
- Required range [M+E]: calibrate at 27 °C, target D_tgt = −193 µV
  (= tt nominal −301 + centre shift +108). Per-die D(27) mean −301,
  σ≈94 assumed from ff paired MC [E — tt σ unmeasured, U]; shift needed
  at ±3σ = [−174, +390] µV. Range ±620 covers ±3σ with ≥230 µV margin
  for lot-mean shift [U] and gm error. If gm_in = 1.0 mS (range 496),
  margin shrinks to ~106 µV — still covers, flagged.
- Sign: predicted — sinking extra current from nd2c (out-side cascode
  source) increases Xmnc2 sink current, pulling `out` down; sinking from
  nd1c raises na-side mirror current, pushing `out` up [E]. Mapping of
  `out` direction to D sign depends on SC extraction convention, so
  **sign is not assumed**: calibration does a 2-point measurement
  (code 0 and +8) and firmware/tester stores the observed slope sign;
  hardware is symmetric so either sign is reachable with the sign bit.
- Residual budget [E]: quantisation ±10 µV, calibration measurement
  ±15 µV (requires D measurement repeatability ≤15 µV — test requirement,
  [U] until measured), actuator temp drift ≤±30 µV over −40…125 °C
  (≤5% of max shift; requires Iref tempco ≤5%/165 K incl. Rset — [U],
  bandgap+Rpoly must be verified), hot leakage differential ≤2 nA
  (≤0.13 LSB) at ff125. Worst-case sum with systematic ±316 ⇒ |D|≲371 µV.
  RSS ⇒ ~318 µV. Both pass **iff budgets hold**; each budget is a falsifier.

## A4. Loading, noise, ripple, power

- Loading: Xtr_mir*_out drain cap at nd1c/nd2c, w0.6 device [E few fF],
  symmetric both sides; bridge transient rectification via cap mismatch
  is the risk — common-centroid pair, dummy drain on the low-code side
  is inherent (both output devices always connected). Pole shift [E <2%].
- Noise: output mirror device noise current referred to input ÷gm_in;
  unit array noise divided by 16:1 mirror. Estimate [E]: mirror out
  gm≈2·0.25 µA/0.3 V≈1.7 µS max code, i_n≈√(4kTγgm)≈0.2 pA/√Hz,
  referred ≈0.25 nV/√Hz — negligible vs OTA. Flicker of trim devices is
  DC offset drift, absorbed in drift budget; CHOPPED_NOISE_BLOCKED
  unchanged, no SNDR claim.
- Ripple: static DC, no switching in normal operation ⇒ no added chop
  ripple [P]. Code changes only during calibration with conversions
  halted (relay/conversion gating per POR rules, owner gates unchanged).
- Power [E]: ref-side current = |c|·256 nA, typical |c|≈11 ⇒ 2.8 µA
  ⇒ ~10 µW/OTA at 3.6 V (+1% of 0.977 mW); max code 7.9 µA ⇒ 28 µW.
  Shared reference 4.1 µA once per AFE. ×6 OTAs typical +60 µW total [E].

## A5. Storage and test/calibration

- Storage: 6 bits/OTA (sign+5 mag) + 1 valid bit; ×3 Int1 OTAs = 21 bits,
  ×6 = 42 bits. OTP/eFuse at final test, or NVM/flash register loaded at
  boot by firmware (preferred [P]: allows re-calibration if drift budget
  fails in characterisation; OTP is the fallback). Parity/CRC on the
  stored word; invalid ⇒ code 0 (untrimmed behaviour = current FAIL
  state, no new hazard).
- Calibration procedure [P]: foreground, inputs shorted to vcm, SC
  integrator in D-extraction configuration (same as autonomy016 decks:
  Cs=Cd=2 pF, Cf=4 pF or on-chip equivalent), measure D at code 0 and
  code +8 (slope+sign), compute c = round((D_tgt − D0)/LSB_meas),
  clamp to ±31, apply, verify |D − D_tgt| ≤ 40 µV, store. Tester or
  on-chip ADC + firmware; on-chip preferred for re-cal option.
- Optional periodic re-cal [P, not required by paired data]: re-measure
  on ΔT > 40 K from cal temperature if a temp sensor exists [U]; paired
  diff σ 7.5 µV says one-time cal should hold — re-cal is insurance,
  not the mechanism.
- Test cost: 3 D measurements/OTA; D measurement averaging time set by
  ±15 µV repeatability requirement [U].

## A6. Falsifiers (future bounded sims, none run here)

1. Nominal ff125/ff−40/tt27 with code {−16,0,+16}: LSB_D within
   16–27 µV and sign as predicted or cleanly inverted; non-monotonic or
   |LSB| outside band ⇒ resize Iu / reject.
2. Code +31 and −31 at ff125: leakage+drift shift vs tt27 ≤30 µV
   equivalent; else Iref tempco redesign or re-cal becomes mandatory.
3. Ripple pk and fold excursion at max code ≤ base +10%; else loading
   redesign (smaller output device / cascode).
4. Paired MC n≥11 seeds 101–111 ff125+ff−40 with per-seed optimal code
   from tt27 measurement: |mean|+3σ ≤500 both corners is the pass gate;
   this is the qualification test A must survive.
