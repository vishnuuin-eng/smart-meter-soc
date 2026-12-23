# WITHHELD — readiness BLOCKED (see measurement/READINESS.md); do not send

# DRAFT — Corrected owner request: 4 frozen-deck baseline reproductions

**DRAFT ONLY. NOT SENT, NOT AUTHORIZED, ZERO SIMULATIONS SPENT.**
This draft exists so a corrected request is ready *if and only if* the
Mission 021 readiness gates below pass. **If any readiness gate fails or
is unresolved, this draft is withheld — not sent to the owner, not
executed, and not treated as a pending approval.** Nothing in this file
authorizes a launch or carries over any earlier budget (autonomy016,
Mission 018 diagnostic max-12, Mission 019/020 proposals, or the pending
12-launch proposal, which remains separate and unauthorized).

It supersedes the staged `mission020/feasibility/BASELINE_REQUEST020.md`
as a request vehicle (see `SUPERSEDES_020_REQUEST.md`); that file stays
intact as historical evidence.

## Corrections versus the staged 020 request

1. **Extractor:** validates the Mission 020 measurement path
   (`mission020/measurement/extractor020.py` + `ngspice_reader.py`,
   synthetic-tested 28/28), not the frozen Mission 019 extractor, whose
   sign pattern Mission 020 showed to be exactly inverted.
2. **Polarity is pre-registered and never flipped:** expected retained
   step signs `(+,-,+,-,+,-,+,-)` per `mission020/measurement/POLARITY.md`
   (derived from deck bytes before any raw). An opposite or unmatched
   pattern is a diagnostic that BLOCKS qualification. There is no
   `EXPECTED_SIGNS` parity-flip allowance; a flip would need a new
   pre-registration from deck bytes with the discrepancy disclosed, and
   would never justify an extra launch.
3. **Path disposition is a precondition, not a footnote:** each frozen
   deck hard-codes absolute PDK include/lib paths and an absolute
   raw-write path into the frozen autonomy016 tree. Before this draft
   may be sent, there must be an owner-approved disposition that runs
   the decks byte-identical without overwriting frozen evidence. Editing
   a deck to repoint paths makes it a different deck needing its own
   approval; if no such disposition exists, the draft is withheld.

## Readiness gates (all must hold before sending)

- [ ] Mission 021 lifecycle/readiness verdict: PASS for the exact
      launch path that would be used (not only offline fakes), or the
      draft is withheld.
- [ ] Mission 021 measurement verdict: extractor/reader frozen by hash
      before any launch, polarity pre-registration above unchanged.
- [ ] Absolute-path disposition approved as in correction 3.
- [ ] Deck sha256 values below re-verified immediately before asking;
      any mismatch = do not send.
- [ ] Owner approval, if given, names exactly these 4 launches, one
      attempt each. A general or earlier approval does not count.

## Requested reproductions (exactly 4 decks, one attempt each)

Re-run the named frozen autonomy016 decks **unchanged, byte-identical**:

| # | Deck (relative to `recovery/`) | Corner | Seed | Stored D (µV, signed) | sha256 of deck |
|---|---|---|---:|---:|---|
| 1 | `autonomy016/circuit/decks/pair_core125_s105_ff125.spice` | ff, 125 °C | 105 | **−572.86** | `00d018712c1eba50bf5558950d325e31f6840fde4307d022fda99b165c743444` |
| 2 | `autonomy016/circuit/decks/pair_core125_s109_ff125.spice` | ff, 125 °C | 109 | **−548.01** (pair mean −548.0125) | `dcca34dd23d0be243756edaf2647539fcb4f3c649a95ec2fdec11140bb6840b3` |
| 3 | `autonomy016/circuit/decks/pair_core125_s105_ffm40.spice` | ff, −40 °C | 105 | **+38.09** | `cd21457aeef34b8366a2c400896383420dabb818b73cf2646734fc28c6746f15` |
| 4 | `autonomy016/circuit/decks/pair_core125_s109_ffm40.spice` | ff, −40 °C | 109 | **+86.84** (pair mean +86.835) | `470dc05f57a113701ffd263f44f16547b8bda1d86cdfea7c89b9135eb0030ae6` |

Stored D = mean of the 4 stored `pair_avg_uv` values in
`autonomy016/circuit/results.json` (producer-rounded values −548.01 /
+86.84 for rows 2/4 are not the acceptance targets). These are seen,
selection-biased seeds: diagnostic value only.

Purpose: validate the Mission 020 raw-waveform extraction path against
real waveforms and confirm the stored hot exceedance reproduces from raw
data. It validates extraction/baseline only.

## Hard constraints

- **One attempt each, 4 launches total. No retries, no perturbations:**
  no re-run of a failed/interrupted/invalid launch, no seed/corner/
  sizing/timing/clamp/trim change, no substitute deck in an unused
  slot. A failed attempt is preserved as evidence and stops the
  sequence; it creates no replacement launch.
- Preserve each produced `.raw`, log, deck hash, ngspice version and
  extractor/reader hash; copy/hash outputs into the Mission 021
  evidence area without modifying frozen autonomy016/017/018/019/020
  files. Do not delete raw files.
- Extractor/reader frozen (hash recorded) before any launch; no tuning
  after seeing raw data.

## Acceptance (pre-registered, all must hold)

- Each extracted D within **±5 µV** of the signed stored D above,
  extractor status OK, retained sign pattern exactly
  `(+,-,+,-,+,-,+,-)`, 8 residuals / 4 pairs consistent.
- **Hot exceedance must reproduce: both ff125 extractions |D| > 500 µV.**
  A baseline that "passes" the hot gate is a failed baseline.
- Deck/log/raw sha256 + ngspice version recorded for all 4; deck hashes
  equal the table above.

## Stop conditions (first invalidity stops everything)

Stop at the first of: deck hash mismatch; absolute PDK/raw path not
resolvable under the approved disposition; launch failure/interruption/
invalid trace (clipped, missing cycles, bad timebase, reader rejection);
extracted D outside ±5 µV; sign pattern not exactly as pre-registered;
hot |D| ≤ 500 µV on either ff125 row; any deviation from
one-attempt/no-perturbation. On stop: preserve all evidence, report, run
nothing further under this request, adjust no gate or extractor to make
it pass. The summary-replay FAIL (ff125 |mean|+3σ = 714.79 µV,
max|D| = 572.86 µV; ff−40 481.94 / 330.96 µV thin screen pass) stands
regardless of baseline outcome.

## What this does NOT do

- **Reproduction ≠ acceptance.** Passing all 4 validates the
  extractor/baseline only. It does not accept, qualify or adopt
  core1.25× (which FAILs ff125), any lever, or any design change.
- **Neither these 4 rows nor summary replay qualifies the design.**
  Four seen-seed rows cannot estimate σ or pass a corner; summary
  replay cannot detect a producer extraction defect common to all pair
  averages. Qualification needs its own pre-registered evidence (fresh
  unseen seeds, both corners, criteria unchanged) under separate
  approval.
- No new seeds/corners, no sizing/topology/timing/trim experiment, no
  blocker retirement (12 open / 0 retired), no production approval,
  reserved gates unchanged (AFE keepout — shortfall 8,217 µm² — foundry
  rating/fnoicor, sensor freeze, POR42, Phase B, screen14). The
  12-launch proposal remains pending and separate.
