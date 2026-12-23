# BASELINE_REQUEST020 — staged owner request, CONDITIONAL, NOT authorized

**Status: staged only. 0 sims spent in Mission 020 child C. This request may
be put to the owner ONLY if the Mission 020 path that depends on raw-waveform
extraction passes its own gates; if that path does not pass, this request is
not to be sent/executed at all. Nothing in this document authorizes a launch,
spends budget, or carries over any earlier budget (autonomy016 23/24,
Mission 018 diagnostic max-12, Mission 019 12-launch proposal — none reused).
Execution, if ever approved, needs its own explicit owner approval naming
exactly these 4 launches.**

Purpose: validate the frozen Mission 019 raw-waveform extractor
(`mission019/extractor/extractor.py`, synthetic-tested 7/7, never run on a
real `.raw`) against real waveforms, and confirm the stored hot exceedance
reproduces from raw data. It validates extraction/baseline only.

## Requested reproductions (exactly 4 decks, one attempt each)

Re-run the named frozen autonomy016 decks **unchanged, byte-identical**
(verify sha256 before launch; any mismatch = stop, do not launch):

| # | Deck (exact path, relative to `recovery/`) | Corner | Seed | Stored D (µV, signed) | sha256 of deck |
|---|---|---|---:|---:|---|
| 1 | `autonomy016/circuit/decks/pair_core125_s105_ff125.spice` | ff, 125 °C | 105 | **−572.86** | `00d018712c1eba50bf5558950d325e31f6840fde4307d022fda99b165c743444` |
| 2 | `autonomy016/circuit/decks/pair_core125_s109_ff125.spice` | ff, 125 °C | 109 | **−548.0125** | `dcca34dd23d0be243756edaf2647539fcb4f3c649a95ec2fdec11140bb6840b3` |
| 3 | `autonomy016/circuit/decks/pair_core125_s105_ffm40.spice` | ff, −40 °C | 105 | **+38.09** | `cd21457aeef34b8366a2c400896383420dabb818b73cf2646734fc28c6746f15` |
| 4 | `autonomy016/circuit/decks/pair_core125_s109_ffm40.spice` | ff, −40 °C | 109 | **+86.835** | `470dc05f57a113701ffd263f44f16547b8bda1d86cdfea7c89b9135eb0030ae6` |

Stored D = mean of the 4 stored `pair_avg_uv` values in
`autonomy016/circuit/results.json` (recomputed offline in
`feasibility020.py`; producer-rounded `D_pair_mean_uv` for rows 2/4 is
−548.01/+86.84 — the signed values above are the acceptance targets).
These are the two hot exceedance seeds plus their paired cold rows: the
minimum set checking polarity, magnitude and the exceedance. They are
**seen, selection-biased seeds** — diagnostic value only.

## Hard constraints

- **One attempt each, 4 launches total. No retries, no perturbations**: no
  re-run of a failed/interrupted/invalid launch, no seed/corner/sizing/
  timing/clamp/trim change, no extra deck substituted into an unused slot.
  A failed attempt is preserved as evidence and stops the sequence (below);
  it does not create a replacement launch.
- **Absolute-path constraint (deck bytes depend on it):** each deck contains
  absolute paths that must resolve exactly as frozen, or the run is not a
  reproduction:
  - `.include /home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice/design.ngspice`
  - `.lib /home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice/sm141064.ngspice ff`
  - `.control` raw write to
    `/home/hatch/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery/autonomy016/circuit/decks/pair_core125_s<seed>_<corner>.raw`
  Do **not** edit the deck to repoint the PDK include/lib or the raw path
  (that changes deck bytes/hash and voids identity). If the PDK is not at
  that absolute path, or the raw target directory is not writable/preservable
  without overwriting frozen evidence, **stop before launching** and report —
  a path-fixed deck is a different deck needing its own approval. Preserve
  each produced `.raw`, log, deck hash, ngspice version and extractor hash;
  do not delete the raw files (their absence in autonomy016 is why this
  baseline is needed). Copy/hash outputs into the Mission 020 evidence area
  without modifying frozen autonomy016/mission019 files.
- Extractor frozen (hash recorded) **before** any launch; no extractor
  tuning after seeing raw data except the documented `EXPECTED_SIGNS`
  parity flip (`mission019/extractor/README.md`), which if needed must be
  disclosed and re-validated on all 4 traces within the same 4 launches'
  preserved raws — it never justifies a 5th launch.

## Acceptance (pre-registered, all must hold)

- Each extracted D within **±5 µV** of the signed stored D in the table,
  extractor status OK, pair-average pattern consistent (4 pairs, same sign
  family).
- **Hot exceedance must reproduce: both ff125 extractions |D| > 500 µV.**
  A baseline that "passes" the hot gate is a failed baseline, not a pass.
- Deck/log/raw sha256 + ngspice version recorded for all 4; deck hashes
  equal the table above.

## Stop conditions (first invalidity/deviation stops everything)

Stop at the **first** of: deck hash mismatch; absolute PDK/raw path not
resolvable as frozen; launch failure/interruption/invalid trace (clipped,
missing cycles, bad timebase); extracted D outside ±5 µV; polarity inverted
beyond the documented parity flip; hot |D| ≤ 500 µV on either ff125 row; any
deviation from one-attempt/no-perturbation. On stop: preserve all evidence,
report, run nothing further under this request, do not adjust gates or the
extractor to make it pass. The summary-replay FAIL (ff125
|mean|+3σ = 714.79 µV, max|D| = 572.86 µV; ff−40 481.94/330.96 µV thin
screen pass) stands regardless of baseline outcome.

## What this does NOT do

- **Reproduction ≠ acceptance.** Passing all 4 reproductions validates the
  extractor/baseline only. It does not accept, qualify or adopt core1.25×
  (which FAILs ff125), any lever, or any design change.
- **Neither these 4 rows nor summary replay qualifies the design.** Four
  seen-seed rows cannot estimate σ or pass a corner; summary replay
  (`pair_avg_uv` recomputation, Missions 017–020) cannot detect a producer
  extraction defect common to all pair averages. Qualification still needs
  its own pre-registered evidence (fresh unseen seeds, both corners,
  criteria unchanged) under separate approval.
- No new seeds/corners, no sizing/topology/timing/trim experiment, no
  blocker retirement, no production approval, reserved gates unchanged
  (AFE keepout, foundry rating/fnoicor, sensor freeze, POR42, Phase B,
  screen14).
