# Foundry query pack — GF180MCU flicker noise corner (fnoicor) — CORRECTED DRAFT

**Status: PREPARED ONLY — NOT SENT. Private / NDA channel only;
`public_safe=False` (contains product and sizing detail). No recipient
has been selected and no external contact is authorised by this draft.
Every `OWNER_FILL` field must be completed and approved by the owner
before any send.**

- Sender (person / organisation / role): `OWNER_FILL`
- Recipient organisation + named contact / ticket route: `OWNER_FILL`
- Customer / NDA status (open-PDK only vs foundry customer vs via
  aggregator): `OWNER_FILL`
- Confidentiality marking + NDA reference: `OWNER_FILL`
- Reply deadline + escalation contact: `OWNER_FILL`
- Volume / timeline context to disclose (none / range / exact): `OWNER_FILL`
- PDK revision string approved for disclosure: `OWNER_FILL`
  (internal record held separately; confirm exact revision wording)

Interim design point: policy A (design to as-extracted fnoicor=0).
Adoption/freeze HOLD. fnoicor=1 estimated SNDR 78.7 dB and the 20 mV
amplitude case FAIL are retained and dual-reported; neither is closed
by this query.

## Context

- Process/PDK: GF180MCU, open PDK `gf180mcuD`, ngspice models
  `sm141064.ngspice`, BSIM4 level 54, fnoimod=1, tnoimod=0,
  ef=0.95 (nfet_03v3) / 1.12 (pfet_03v3). Model file version/date as
  approved for disclosure: `OWNER_FILL`.
- Simulator: ngspice version `OWNER_FILL` (confirm version string to
  disclose; internal record held separately).
- Circuit: smart-meter AFE switched-capacitor integrator OTA
  (folded cascode, 3.3 V devices `nfet_03v3`/`pfet_03v3`), in-band
  25–500 Hz input-referred flicker noise dominates the ADC SNDR
  budget.
- **Provisional spec pair:** 85 dB SNDR @ 201 mVpk, needing total
  noise density ND ≤ 7.99 µVrms. This amplitude/specification pair is
  provisional and internal; it is **not** a customer or regulatory
  specification.
- Noise definition: flicker ND = 2× in-band (25–500 Hz)
  input-referred e_n, per the switched-capacitor integrator transfer
  used in our simulations. Non-flicker ND allowance 3.25 µVrms is an
  internal estimate [E], not a measured silicon value; its basis is
  `OWNER_FILL` if disclosure of the derivation is approved.
- Simulated (C05 sizing, typical corner, 27 °C, Vdd 3.3 V): flicker
  ND fnoicor=0 4.80 µVrms → est. 87.8 dB; fnoicor=1 16.21 µVrms →
  est. 78.7 dB FAIL. Ratio f1/f0 = 3.374 at typical/27 °C; across
  tt/ss/ff × −40/27/125 °C the ratio mean is 3.371, range
  3.340–3.396. Breakeven: the design passes the provisional spec iff
  true flicker ND ≤ 1.52× the as-extracted value (k* = 1.520).
  Sizing-only closure at fnoicor=1 needs a dominant-flicker-device
  area factor of ×4.92 at k=3.371 (basis: area ∝ (k/k*)² at constant
  W/L and current, PSD ∝ 1/area; lower bound only — capacitors,
  settling, matching and layout are not scaled), which is
  PPA-implausible; chopping is a major redesign, so the corner
  semantics decide the architecture.
- Dominant flicker shares of in-band PSD, typical corner, fnoicor=1,
  both extraction methods stated (method1 = per-device noise vectors;
  method2 = const-W/L area×4 perturbation):
  input 54.2% (method1) / 51.9% (method2); fold 34.4% / 33.5%;
  mirror source 11.4% / 11.8%. Mirror cascode share ≈ 0%.

## Device geometries and bias (simulated operating point)

Finger width 10 µm throughout the simulated deck; `m` = finger
multiplicity. Bulk ties are as simulated (Vsb = 0 by construction
where bulk is tied to the source node).

| device | type | W/L (µm) | m×10 µm | bulk tie | Id |
|---|---|---|---|---|---|
| input pair (each) | pfet_03v3 | 130/1.8 | m13 | source node (tail node) | ~48 µA/side [E, representative] |
| fold current sources (each) | nfet_03v3 | 110/7.9 | m11 | vss | ~60 µA/side [E, representative] |
| mirror source (ref + out) | pfet_03v3 | 30/2 | m3 | vdd | `OWNER_FILL` — not recorded, see below |
| mirror cascode (each) | pfet_03v3 | 120/4 | m12 | its source node | `OWNER_FILL` — not recorded |
| NMOS cascode (each) | nfet_03v3 | 40/4 | m4 | its source node | `OWNER_FILL` — not recorded |
| tail source | pfet_03v3 | 80/2 | m8 | vdd | `OWNER_FILL` — not recorded |

- Simulated conditions: Vdd 3.3 V; corners typical/ss/ff;
  temperatures −40/27/125 °C. Supply operating range to disclose:
  `OWNER_FILL` (flicker decks were run at 3.3 V only).
- Recorded node voltages, typical/27 °C/3.3 V follower operating
  point: output 1.650 V, NMOS cascode bias 1.458 V, fold bias
  0.898 V, tail bias 2.122 V; total supply current 149.8 µA.
- **Not recorded in existing simulation logs — do not guess:**
  per-device Vgs−Vth, Vds, and mirror/cascode/tail branch currents.
  These require a fresh operating-point extraction, which needs
  separate owner approval, or owner-supplied values: `OWNER_FILL`.
  Question 2 below is only partly answerable until this is filled.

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
   pfet_03v3 (3.2e41), rising ×10.9 (n, to 3.5e42) / ×12.5 (p, to
   4.0e42) at fnoicor=1; NOIB unchanged (1.2e20 n / 1.8e20 p);
   NOIC pfet ×2 (3.0e9 → 6.0e9), nfet NOIC unchanged (6.0e8). Is
   the identical as-extracted n/p NOIA a real extraction result or a
   shared/placeholder value? Which device type is actually worse in
   silicon at our geometries?
4. **Corner interaction:** One noise parameter set serves all process
   corners (tt/ss/ff) and temperatures. Is fnoicor=1 intended to be
   combined with ss/ff + temperature extremes (stacked worst case),
   or is it a standalone corner to be used at nominal PVT only?
5. **Recommended design policy:** For a production metering AFE with
   a provisional 85 dB SNDR target (see disclaimer above), does
   GlobalFoundries recommend designing to fnoicor=1, to fnoicor=0
   with a stated guard-band factor, or to a statistical (Monte
   Carlo) flicker model if one exists under NDA? What yield/ppm
   does each choice imply?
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
9. **Aging / RTS:** Does flicker noise drift with bias-temperature
   aging (BTI) for these devices, and is there guidance or data on
   RTS / popcorn-noise incidence at our geometries and bias?
10. **Variance split / correlation:** How does flicker variance split
    die-to-die vs wafer-to-wafer vs lot-to-lot, and what spatial
    correlation should be assumed between the two devices of a
    differential pair (relevant to input-pair flicker)?
11. **Geometry binning:** Is NOIA (and NOIB/NOIC/ef) qualified per
    geometry bin, and is there L-dependence or finger-multiplicity
    dependence beyond the 1/(W·L) area law in the model?
12. **NOIB/NOIC/ef qualification:** Are NOIB, NOIC and ef extracted
    and qualified to the same standard as NOIA, including their
    bias dependence, or are they default/fitted values?
13. **Statistical model access:** Explicitly: does a statistical
    flicker model exist, what does it cost, who is eligible, and
    what is the NDA / access route?
14. **Errata / escalation:** What is the errata/changelog route for
    the open-PDK noise models, and the support escalation path if a
    first answer does not address Q1/Q8?

## Decision mapping (pre-agreed; disposition owner: `OWNER_FILL`)

- **k ≤ 1.52:** answer bounds true flicker at or below breakeven —
  policy A evidence-closed; f1 FAIL dispositioned by foundry data.
- **Intermediate, 1.52 < k < 3.37:** guardband / sizing / chopping
  trade must be re-run at the stated k (dominant-area factor
  (k/1.52)²: k=1.75 → ×1.33, 2.0 → ×1.73, 2.5 → ×2.71, 3.0 →
  ×3.90; unguarded estimated SNDR 84.0 / 82.9 / 81.2 / 79.7 dB).
  No automatic adoption; owner picks sizing guardband, policy B
  (chop/headroom redesign, fresh approval), or spec disposition.
- **k ≈ 3.37 mandated (fnoicor=1 is the design corner):** stop;
  owner chooses policy B or spec disposition.
- **Partial answer** (e.g. Q1 answered, Q6 refused, or Q8 answered
  without Q1): only the answered questions are dispositioned; every
  unanswered question keeps its FAIL/HOLD status. A partial answer
  never closes f1 or yield by implication. Escalation per Q14 with
  Q1+Q8 as the minimum viable answer.
- **Answer applies to production PDK but not the open PDK** (or vice
  versa): treated as *not* closing the open-PDK design point until
  the owner approves a PDK-route change; record which PDK the answer
  binds to before any disposition.
- **No/ambiguous answer by the deadline:** f1 + 20 mV FAIL retained,
  adoption HOLD, policy A interim only; fallback ladder (guardband /
  chop / spec / test structures) is an owner decision, never
  inferred from silence.

## Attachments approved for send (owner-approved only)

- This pack plus `ANNEX_C1_C2_C4.md` (clean ratio/share/breakeven
  tables extracted for external use). Attachment list confirmed by
  owner: `OWNER_FILL`.
- Do **not** attach any internal report, results file, ledger, deck
  or register. No RTL/layout/IP beyond the above.
