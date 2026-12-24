# Mission 046 — Papers synthesis for GF180 smart-meter OTA / AFE / AEIC

Date: 2026-12-24. Scope: summary and engineering assessment only. No text, figures,
or tables are reproduced from the sources; all descriptions below are paraphrased
and numbers are cited as reported facts for comparison. Restricted-access PDFs
must not be redistributed or committed to a repo.

Context judged against: FC-mid chopped OTA (Mission 036–039), per-die trim,
flicker (`fnoicor=1`) and 20 mV SNDR failures retained, D ≤ 500 µV gate,
ss tail-triode / CMRR / ss105 settling open, AFE area over keepout, PGA×8 path,
Mission 045 rules R45-1…R45-5. Temperature gates ≤105 °C.

## 1. Provenance table

| # | File in `workspace/user/files/` (SHA-256, first 12) | Paper (paraphrased identification) | Venue / DOI | Evidence | Process / supply | Access note |
|---|---|---|---|---|---|---|
| P1 | `journal_tiis_9-8_TIISVol9No8-21.pdf` (`de023c5f7c9b`) | Lee et al., single-phase energy-metering chip with built-in calibration | KSII TIIS 9(8), 2015; 10.3837/tiis.2015.08.021 | Silicon + lab meter | 0.18 µm, 3.3 V, 9.84 mW, die ≈2.31×2.34 mm | Publisher copyright; summary only |
| P2 | `367fa8f94e5c403b_1798135251.pdf` (`f7709e061eca`) | Nam et al., chopper zero-drift amp, SAR-assisted automatic offset calibration loop (AOCL) | IEEE Access 11, 2023; 10.1109/ACCESS.2023.3340427 | Silicon | 0.18 µm, 1.8 V, 130 µA, 0.86 mm² active | CC BY-NC-ND 4.0 as printed; summary only here |
| P3 | `22706d40f35f49d9_1798135206_0_46us.pdf` (`2e74de8fc020`) | Pham et al., 1.2 µW chopper CCIA, auto-zero offset-cancellation loop (A-OCL), 41 dB ripple attenuation | Electronics 11, 1149, 2022; 10.3390/electronics11071149 | Post-layout simulation only | 0.18 µm, 1 V, 1.21 µW, 0.09 mm² | CC BY 4.0 as printed |
| P4 | `86dca9815ce4a32b_1798135152.pdf` (`204ba3d8126c`) | Pertijs & Kindt, 140 dB-CMRR current-feedback IA, ping-pong auto-zero + chopping | IEEE JSSC 45(10), 2010; 10.1109/JSSC.2010.2060253 | Silicon, >300 samples | 0.5 µm, 3–5.5 V, 1.7 mA, 2.5 mm² | IEEE copyright; scanned copy, summary only |
| P5 | `7cf02d060b1dcd68_1798135111.pdf` (`60a40f5db236`) | Srivastava et al., Python gm/ID design methodology for bio-sensing CCIA | IEEE BioCAS 2024; 10.1109/BioCAS61083.2024.10798363 | Silicon (CCIA+PGA) | 65 nm, 1.2 V, 2.6 mA AFE, 0.18 mm² | IEEE copyright; summary only |
| P6 | `a4340ef4b3230681_1798135066_1_dxuv.pdf` (`2f9b23a98f7ca`) | Cortez et al., low-power ADC buffer, Python gm/ID methodology | IEEE ICECS 2025; 10.1109/ICECS66544.2025.11270766 | Simulation + PEX only | 180 nm, 1.2 V, 1 pF load, 400 kS/s 10-bit target | IEEE copyright; summary only |

Reading note: P4 is image-only (rendered and read visually); P2 text extraction
interleaves columns, so its results were cross-checked on rendered pages.
Headline numbers below are as reported by each paper, not independently verified.

## 2. Per-paper synthesis: applicable / not applicable

### P1 Lee — metering system and calibration (system-level, not OTA)

What it does, in brief: two PGA + 3rd-order ΣΔ channels (1.024 MHz sampling),
CIC decimation + FIR droop compensation to 8 kHz, DC-removal high-pass and a
low-pass for line-frequency measurement, hardwired computation engine sharing
multipliers/divider/square-root by time-division multiplexing (TDM), and a
built-in gain/phase calibration engine. Reported: <0.1 % error over 1000:1
current range, ΣΔ SNR 88 dB / peak SNDR 78 dB, gate-count savings ≈34 %
(computation) and ≈27 % (calibration) versus duplicated arithmetic; analog
takes 8.74 mW of the 9.84 mW total.

Applicable to us:
- Phase-calibration sensitivity argument: calibrating phase near PF = 1 is
  ill-conditioned (a 0.1 % PF error maps to ≈2.56°), while PF = 0.5 maps it to
  ≈0.066°. Their fix rotates the voltage by a known angle (e.g. 60°) digitally
  so a purely resistive load can be used. Directly relevant: our energy study
  already found sensor phase dominates and phase calibration is mandatory.
  Adopt the conditioning principle in firmware calibration design; validate
  against our CT/shunt phase spread and 50 Hz (theirs is 60 Hz examples).
- Calibration as an on-chip, iterative, tolerance/max-iteration-bounded loop
  with stored gain/delay coefficients — a good template for our gain/phase/trim
  coefficient handling, including keeping last-good coefficients as initial values.
- TDM arithmetic sharing as an area lever if metrology ever moves from MCU
  firmware to hardware assist; CIC + compensation-filter pairing is already
  consistent with our processed-SNDR chain.

Not applicable / caution:
- Hardwired-only architecture: we need DLMS-COSEM, security, event handling —
  an MCU remains necessary; do not copy the no-processor choice.
- Their ΣΔ peak SNDR (78 dB) is below our provisional 85 dB target; their AFE
  power (8.74 mW) is far above our 3-channel 4.77 mW tt figure. Not a PPA model.
- Resistive-load-only calibration is explicitly less accurate than a precision
  source; for BIS type testing it can supplement, not replace, reference-source
  calibration. No OTA/chopper/flicker content.

### P2 Nam — SAR coarse trim + multipath chopper + auto-zeroed ripple loop (highest relevance)

What it does, in brief: multipath zero-drift amp — chopped low-frequency path
(LFP) sets DC precision, folded-cascode class-AB high-frequency path (HFP) sets
bandwidth (UGBW 0.875 MHz), nested-Miller compensation. Before operation, a
6-bit SAR loop with current-steering DAC coarsely nulls offset in both paths
(±5 mV range, ±0.88 µA); residual LFP ripple is removed by a ripple-reduction
loop (RRL) whose integrator is itself auto-zeroed to avoid secondary offset.
Dummy switches in the choppers limit charge injection/clock feedthrough.
Reported silicon: offset 4.6 µV, drift 53 nV/°C, noise 25.6 nV/√Hz
(66.2 nV/√Hz at 1 Hz), NEF 11.2, 130 µA at 1.8 V, 0.86 mm².

Applicable to us:
- Layered offset strategy is the key transferable idea: coarse digital trim
  first (bounded range, startup/external-request only, code then frozen), then
  continuous chopping + RRL only has to handle the residual. This matches our
  per-die trim + chop direction and directly attacks ripple amplitude, which
  scales with the offset being modulated. Their simulation: MC offset
  209.4 µV → 3.6 µV with SAR AOCL; RRL alone cut 1 mV-offset ripple to 78 µV;
  combined residual ripple ≈7.7 µVpp.
- Trim-range sizing method: set DAC range well beyond simulated 3σ (±1 mV)
  to cover layout mismatch/gradient not in MC (±5 mV chosen). Copy this
  margining rule for our trim DAC; it is exactly the failure class MC misses.
- Auto-zero the correction loop itself: any RRL/integrator we add must budget
  its own offset, or it re-injects secondary ripple/offset. Also their check
  that AOCL noise is negligible only because the LFP stabilises it — verify,
  don't assume, in our topology.
- Offset vs common-mode and vs temperature characterisation (theirs rises
  sharply above ≈0.9 V CM and with temperature) — add CM-swept offset to our
  qualification, given our CM = 1.65 V ss tail/CMRR problems.

Not applicable / caution:
- Whole-amp adoption: 0.86 mm² and 234 µW for one amp does not fit our AFE
  keepout/strip; NEF 11.2 is unremarkable. Borrow the calibration layering,
  share SAR/comparator logic with the MCU/ADC where possible, and keep our
  FC-mid core.
- Calibration needs a quiet interval at power-up or on request — must be
  sequenced with our POR/bias_valid gating; never calibrate during metering.
- 1 Hz noise is still 66 nV/√Hz: chopping at 64 kHz did not give a flat
  25.6 nV/√Hz to DC. Do not cite the white floor as in-band metering noise.

### P3 Pham — A-OCL ripple loop + T-network capacitor (weakest evidence)

What it does, in brief: capacitively-coupled chopper IA for biopotentials,
folded-cascode first stage + common-source second stage, fchop = 10 kHz,
40 dB closed-loop gain set by capacitor ratio, 800 Hz bandwidth. An offset
loop senses first-stage offset and adjusts transconductance to cancel it,
aiming to avoid extra output loading; a T-network capacitor synthesises a
small feedback capacitance for area. Reported (simulation only): ripple
attenuation >41 dB (7 mV → 61 µV spike at fchop, 5 mV injected offsets),
IRN 1.8 µVrms over 200 Hz, noise floor 121 nV/√Hz, THD −56.2 dB at 2 mV/100 Hz,
1.21 µW at 1 V, 0.09 mm², NEF 5.4.

Applicable to us:
- Concept only: sense-and-cancel offset at the first stage without loading
  the output is the same family as Nam's RRL; if we implement an RRL, the
  no-extra-output-load constraint is worth keeping (our Cl = 3 pF budget).
- T-network capacitance as an area idea for PGA feedback caps — but only with
  mismatch/parasitic analysis (below).

Not applicable / caution:
- Simulation-only, biopotential bandwidth (800 Hz), 1 V supply, and a
  121 nV/√Hz floor with −56 dB THD: none of these meet metering linearity/
  noise needs (20 mV SNDR, harmonics). Pseudo-resistor biasing and 980 nA
  biasing will not survive our PVT/105 °C/settling gates unchanged.
- Ripple attenuation quoted against injected 5 mV offsets in a spectrum plot
  is not a D-metric or sampled-ripple guarantee; our Mission 045 finding
  (even-harmonic edge comb, sync sampling falsified) means spectrum-spike
  reduction alone cannot close ripple for a sampling ADC.
- T-networks amplify capacitor mismatch and parasitic sensitivity by the
  same factor they save area; in GF180 with our density/PEX history this is
  a liability unless Monte Carlo + PEX prove otherwise. Rank last.

### P4 Pertijs & Kindt — ping-pong auto-zero + slow chopping (timing lesson, not topology)

What it does, in brief: current-feedback IA where two ping-pong input stages
alternate between auto-zeroing (offset sampled onto a nulling integrator
driving a small auxiliary transconductor) and amplifying, with extra settling
phases so switching transients never reach the output. The nulling loop is
deliberately slow, confining auto-zero noise-folding to below fAZ/2; the amp
is then chopped at fAZ/2 (not above fAZ, as in earlier combinations), moving
that folded noise away from DC without adding new transients. Reported
silicon (0.5 µm, 348 samples): typical offset 2.8 µV, drift 3 nV/°C,
CMRR ≈140–142 dB, PSRR 138 dB DC, noise 27 nV/√Hz white, GBW 800 kHz,
1.7 mA, 2.5 mm².

Applicable to us:
- Frequency-planning principle: place chop relative to the auto-zero/trim
  update rate so folded noise lands out of band, and band-limit the
  correction loop so its noise occupies a known, small bandwidth. Directly
  usable when we combine per-die trim updates, chopping, and ΣΔ sampling —
  the three clocks must be planned together, not independently.
- Settling phases / blanking: hide switching transients from the sampled
  output by timing, echoing our delayed-branch-chop win (Mission 015) and
  R45-2/R45-3. Their analysis that chopping a CFIA modulates the full signal
  (signal-dependent glitches, gain error from mismatched time constants)
  is a warning to measure our chop gain error vs signal level and driver PVT.
- Trimming alone cannot reach µV offset over drift and does nothing for 1/f —
  supports keeping chop + trim layered (as in Nam), not trim-only.
- CMRR by isolation + balancing in a current-feedback structure explains why
  resistor-network IAs cap out far lower; useful framing for our ss CMRR fail,
  though our fix is in the FC core, not a topology change.

Not applicable / caution:
- Ping-pong duplication (2× input stages, 2.5 mm², 1.7 mA in 0.5 µm) is
  incompatible with our AFE area/power. Do not adopt the CFIA topology,
  rail-inclusive CM range, or 5 V operating point.
- 27 nV/√Hz at that power/area is not competitive for our strip; the value
  is the clocking/noise-folding method, not the PPA.

### P5 Srivastava — gm/ID CCIA methodology (method transfer, AEIC-relevant)

What it does, in brief: open-source Python gm/ID flow (PyGMID + notebook)
sizing a chopped current-reuse CCIA: noise budget split between thermal and
flicker, input cap chosen from area fraction, gm/ID swept for IRN including
the gate-capacitance noise-gain penalty, flicker corner vs gm/ID and NMOS/
PMOS length ratio, settling constraint Tsettle < 1/(2·fchop), dual-loop
biasing to hit optimum gm/ID at low supply with thick-oxide devices.
Reported silicon (65 nm, CCIA+PGA): 2.07 nV/√Hz at 1 kHz with 1.28 MHz chop,
55.6 dB max gain, 2.6 mA, 0.18 mm², NEF 3.12.

Applicable to us:
- The optimum is shallow and interior: IRN-optimal gm/ID ≈15–20 because
  higher gm/ID inflates Cg, raising noise gain η = (Cin+Cfb+Cg)/Cin and
  undoing the thermal-noise win. Our AEIC sizing must include Cg/η and
  chop-switch Ron (R45-1) in the same sweep — a gm/ID LUT without parasitics
  will pick the wrong point. This is a concrete upgrade to our 40,986-point
  GF180 LUT usage.
- Flicker corner falls with gm/ID and with longer NMOS (LN/LP ≈1.4 knee in
  their 65 nm data; NMOS dominates fc there). Test the same knee in GF180
  before assuming input-pair upsizing is the only flicker lever; length
  ratio may buy fc cheaper than area. (Their numbers do not transfer;
  the sweep structure does.)
- Settling-before-chop inequality and fchop > fc planning, plus allocating
  IRN budget fractions up front, are ready-made AEIC pre-checks.
- Current-reuse complementary input (gm doubling at same current) and
  dual-loop separate biasing are candidate PGA/OTA variants if headroom at
  CM = 1.65 V allows — evaluate, don't assume (our tail-triode fail says
  headroom is already the binding constraint).

Not applicable / caution:
- 65 nm, 1.28 MHz chop, 11.6 pF Cin, 2.6 mA: absolute noise/power/area do
  not transfer to GF180 metering; bio-signal input-impedance boosting is
  out of scope for shunt/CT sensing. Notebook/LUT method still needs our
  holdout qualification (RD-011B discipline) before AEIC trusts it.

### P6 Cortez — ADC buffer stability in old nodes (conditional: PGA/ADC driver)

What it does, in brief: unity-gain buffers driving a 1 pF SAR sampling cap
(400 kS/s, 10-bit, 0.5 µs sampling), splitting input range between NMOS and
PMOS buffers with a polarity-swap bit. Key argument: in 180 nm, a conventional
two-stage OTA with Miller compensation cannot place the non-dominant pole
high enough at low current (pole capped near ft/intrinsic-gain), so PM
collapses; placing the dominant pole at the output (load cap does the work)
plus a symmetric-load first stage (lower output impedance via partial
negative resistance, mirror ratio B ≤ 0.9 for mismatch safety) restores PM.
Gain is kept only as large as the error budget needs (≈60 dB). Reported
(simulation/PEX, 180 nm, 1.2 V): symmetric-load design 21.25 µA vs 88.5 µA
conventional, PM 56.4°/48.4° (typ/worst) vs 45.5°/37.7°, PEX PM drops
≈5–7° in both, settling ≈0.40–0.50 µs.

Applicable to us:
- If/when we need a discrete PGA→ADC buffer or a two-stage variant, this is
  the right stability framing: budget slew vs linear settling fractions of
  the sampling window, target PM ≈70° for optimal settling, and do not
  over-design DC gain — excess gain in 180 nm directly costs PM/power.
- PEX PM degradation (≈5–7°) is a planning margin to apply to our own
  pre-layout PM claims (our PM 39–57° range has no such margin at the low end).
- gm/ID choices justified by headroom (input pair 18, output device 19 to
  preserve swing) mirror our CM/headroom trade-offs; same reasoning template.

Not applicable / caution:
- Our OTA is a folded cascode driving a ΣΔ/PGA load, not a two-stage SAR
  buffer; do not import the topology or the split-range swap scheme (offset
  discontinuity at swap, extra digital reconstruction) into the metering path.
- Symmetric-load negative resistance is a mismatch/PVT hazard: B must stay
  safely below 1 across corners or the pole goes right-half-plane. Any AEIC
  candidate using it needs a B-margin falsifier test. Simulation-only paper;
  worst-corner PEX PM 43.9° still misses a 70° settling optimum.

## 3. Cross-paper synthesis (ranked for Mission 047+)

1. **Layer offset correction: coarse digital trim → chop → ripple loop.**
   Nam (silicon) + Pertijs (silicon) agree from opposite directions: trim
   alone drifts, chop alone ripples, auto-zero alone folds noise. Our
   trim+chop already follows this; the missing layer is a bounded ripple
   correction whose own offset is auto-zeroed, sized only for the post-trim
   residual. Expected benefit: D and sampled-ripple margin without upsizing
   the input pair. Cost: loop area/power, clock planning, POR sequencing.
2. **Plan all clocks as one frequency plan.** fchop, trim/AZ update rate,
   ΣΔ sampling, and CIC decimation interact (Pertijs fchop = fAZ/2; Srivastava
   Tsettle < 1/(2fchop); Mission 045 edge-comb). No clock changes in isolation.
3. **Size with parasitics in the loop.** Srivastava η/Cg optimum + Cortez PEX
   PM loss + R45-1 switch-Ron pole: AEIC sweeps that omit Cg, Ron, and PEX
   margins systematically overstate noise and PM. Fix the estimator before
   trusting candidate ranking (same lesson as our FFT-estimator defect).
4. **Calibration conditioning is a system spec.** Lee's PF-conditioning and
   Nam's trim-range margining both say: design calibration for the worst
   operating point and for un-modelled mismatch, not the nominal MC point.
5. **Reject:** ping-pong duplication, CFIA topology change, Pham T-cap/
   pseudo-resistor CCIA as-is, hardwired-only metering, split-range buffer
   swap in the metering path. Each fails our area, linearity, or architecture
   constraints regardless of its headline metric.

## 4. AEIC rules (Mission 046, executable)

- R46-1 Layered offset: any OTA candidate must state coarse-trim range/residual,
  chop residual, and ripple-loop residual separately; a single offset number
  without the layer split is rejected.
- R46-2 Trim margin: trim DAC range ≥ 3× simulated 3σ offset (layout gradient
  allowance, per Nam); range/resolution/power reported with the candidate.
- R46-3 Correction-loop self-offset: RRL/AZ integrator offset must be budgeted
  or auto-zeroed; secondary ripple measured with main offset nulled.
- R46-4 Clock plan gate: fchop, trim/AZ rate, ADC sampling, decimation shown
  on one frequency plan; folded-noise and edge-comb alias products must land
  out of the 500 Hz metering band or be quantified in-band.
- R46-5 Settling gate: Tsettle (to ADC resolution) < 1/(2·fchop) and slew/
  linear fractions of the sampling window stated; PM target ≈70° where
  settling-critical, minimum PM reported at worst corner post-PEX.
- R46-6 Parasitic-aware sizing: gm/ID sweeps include Cg noise-gain η, chop
  switch Ron pole, and a PEX PM/noise margin (≥5° PM) before ranking.
- R46-7 Flicker sweep: fc vs gm/ID and LN/LP knee characterised in GF180
  before input-pair area is increased for flicker; fnoicor=1 verdict retained
  until sampled chopped-noise measurement, not spectrum-spike reduction.
- R46-8 Evidence weighting: silicon > PEX sim > schematic sim; simulation-only
  techniques (Pham, Cortez) enter as hypotheses with a named falsifier test,
  never as PPA claims. Headline noise must state frequency (1 Hz vs white).
- R46-9 Calibration conditioning: phase/gain calibration designed at a
  well-conditioned operating point (rotated phase or PF ≈ 0.5 equivalent),
  bounded iterations, last-good coefficients retained, sequenced after
  bias_valid; resistive-load cal supplements, never replaces, reference cal.
- R46-10 Negative-resistance / T-network guard: any B-ratio symmetric load
  (B ≤ 0.9 with PVT+MC margin to B = 1) or T-cap network needs mismatch MC
  + PEX proof before layout; otherwise rejected at architecture review.

## 5. Suggested next experiments (not run here)

1. Post-trim residual → RRL sizing study on FC-mid: how much loop gain/area
   buys D and sampled ripple vs input-pair upsizing (falsifies R46-1 benefit).
2. GF180 fc vs gm/ID and LN/LP sweep from existing LUT + targeted ngspice
   (tests R46-7; may shrink flicker area cost).
3. Clock-plan audit of current fchop / trim update / ΣΔ / CIC chain for
   in-band alias products (R46-4, extends R45-2).
4. Firmware phase-calibration conditioning simulation at 50 Hz with CT phase
   spread, Lee-style rotation vs PF = 0.5 reference method (R46-9).

No simulations were run for this synthesis; no production, spec, or gate
changes are proposed. Flicker and 20 mV failures remain retained.
