# C0 Foundry query pack — GF180MCU flicker noise corner (fnoicor)

**Status: PREPARED ONLY — NOT SENT. No external contact approval; owner
must approve recipient/channel and send (or authorize sending).**
Prepared 2026-12-22 under owner-approved flicker policy C (cap 50
ngspice + 8 behavioural). Policy A (design to as-extracted fnoicor=0)
is the interim design point; adoption/freeze HOLD; fnoicor=1
(~78.8 dB est. SNDR) and 20 mV FAIL retained dual-reported.

## Context to include when sending

- Process/PDK: GF180MCU, open PDK `gf180mcuD`, ngspice models
  `sm141064.ngspice` (open_pdks), BSIM4 level 54, fnoimod=1.
- Circuit: smart-meter AFE switched-capacitor integrator OTA
  (folded cascode, 3.3 V devices `nfet_03v3`/`pfet_03v3`), in-band
  25–500 Hz input-referred flicker noise dominates the ADC SNDR
  budget (85 dB @ 201 mVpk needs total ND ≤ 7.99 µVrms).
- Measured in simulation (C05 sizing): flicker ND fnoicor=0
  4.80 µVrms → est. 87.8 dB PASS; fnoicor=1 16.21 µVrms → est.
  78.7 dB FAIL (ratio ×3.38). Breakeven: design passes iff true
  flicker ND ≤ 1.52× the as-extracted value. Sizing-only closure at
  fnoicor=1 needs ×5.3 PSD reduction (PPA-implausible); chopping is
  the only credible circuit closure but is a major redesign, so the
  corner semantics decide the architecture.
- Key geometries: PMOS input 130/1.8 µm (~48 µA/side), NMOS fold
  current sources 110/7.9 µm (~60 µA/side), PMOS mirror source
  30/2 µm, PMOS mirror cascode 120/4 µm, NMOS cascode 40/4 µm.
  Dominant flicker shares (fnoicor=1, in-band PSD): input 54%,
  fold 34%, mirror source 11%.

## Questions (numbered for reply mapping)

1. **Semantics/percentile:** `design.ngspice` calls fnoicor=0
   "as-extracted" and fnoicor=1 "worst case". What statistical
   definition is fnoicor=1 — percentile, +Nσ, max over lots/wafers,
   or a guard-band factor? What is fnoicor=0 — mean, median, or a
   specific extraction die/lot?
2. **Qualification envelope:** Over how many lots/wafers/dies, what
   geometry range (W, L, area), bias (Id, Vgs−Vth, Vds), and
   temperature range was the flicker model (NOIA/NOIB/NOIC, ef)
   extracted and qualified for `nfet_03v3`/`pfet_03v3`? Are our
   geometries/biases above inside the qualified envelope?
3. **NOIA values:** As-extracted NOIA is identical for nfet_03v3 and
   pfet_03v3 (3.2e41), rising ×10.9 (n) / ×12.5 (p) at fnoicor=1,
   NOIB unchanged, NOIC pfet ×2. Is the identical as-extracted n/p
   NOIA a real extraction result or a shared/placeholder value?
   Which device type is actually worse in silicon at our geometries?
4. **Corner interaction:** One noise parameter set serves all process
   corners (tt/ss/ff) and temperatures. Is fnoicor=1 intended to be
   combined with ss/ff + temperature extremes (stacked worst case),
   or is it a standalone corner to be used at nominal PVT only?
5. **Recommended design policy:** For a production metering AFE with
   an 85 dB SNDR specification, does GlobalFoundries recommend
   designing to fnoicor=1, to fnoicor=0 with a stated guard-band
   factor, or to a statistical (Monte Carlo) flicker model if one
   exists under NDA? What yield/ppm does each choice imply?
6. **Test-structure data:** Can flicker test-structure measurements
   (PSD vs frequency, geometry, bias, temperature, lot) at or near
   the geometries above be shared (NDA acceptable), including
   die-to-die and wafer-to-wafer spread? Is there a flicker PCM /
   process-monitor specification with limits?
7. **Model updates:** Is there a newer model revision (beyond the
   open-PDK sm141064) with revised flicker parameters or a
   statistical flicker model, and what is the route to obtain it?
8. **Breakeven check:** Given our breakeven of 1.52× as-extracted
   flicker ND, can GF state whether silicon at our geometries is
   expected to stay within 1.52× (in ND, i.e. 2.3× in PSD) of the
   as-extracted model at production yield targets — and if not,
   what multiplier should be budgeted?

## Decision mapping (pre-agreed, from proposal)

- Answer bounds true flicker ≤ breakeven-equivalent (k ≤ 1.52 ND):
  policy A evidence-closed; f1 FAIL dispositioned by foundry data.
- Answer mandates fnoicor=1 as design corner (k ≈ 3.37): stop;
  owner chooses policy B (chop/headroom redesign) or spec disposition.
- No/ambiguous answer: f1 + 20 mV FAIL retained, adoption HOLD;
  C1–C3 model-consistency evidence stands but cannot close f1/yield.

## Attachments to include when sent (owner-approved only)

- This pack; C1–C3 ratio/share tables from `REPORT.md` (this folder);
  geometry/bias table above. No RTL/layout/IP beyond the above.
