# RAW_BASELINE_REQUEST — staged, NOT authorized by this document

Purpose: validate `extractor.py` against real waveforms before any
raw-level claim. This stages the request only; execution needs its own
approval/budget. **0 sims spent in Mission019.**

## Requested reproductions (exactly 4, no more)

Re-run the frozen autonomy016 decks unchanged (same deck bytes; the
deck's `.control` already writes the ASCII `.raw`), preserving deck,
log and `.raw` with sha256 for each:

| Deck | Corner | Seed | Stored D (µV) | Replay D from pair_avg (µV) |
|---|---|---|---|---|
| `pair_core125_s105_ff125` | ff, 125 °C | 105 | −572.86 | −572.86 |
| `pair_core125_s109_ff125` | ff, 125 °C | 109 | −548.01 | −548.0125 |
| `pair_core125_s105_ffm40` | ff, −40 °C | 105 | +38.09 | +38.09 |
| `pair_core125_s109_ffm40` | ff, −40 °C | 109 | +86.84 | +86.835 |

These are the two hot exceedance seeds plus their paired cold rows —
the minimum set that checks polarity, magnitude and the exceedance.

## Acceptance (pre-registered)

- Extractor is frozen (hash recorded) **before** the runs; no extractor
  tuning after seeing raw data except the documented `EXPECTED_SIGNS`
  parity flip, which if needed must be disclosed and re-validated on all
  4 traces.
- Each extracted D within **±5 µV** of the stored D above, status OK,
  pair_avg pattern consistent (4 pairs, same sign family).
- **Hot exceedance must reproduce:** both ff125 extractions |D| > 500 µV.
  A baseline that "passes" the hot gate is a failed baseline, not a pass.
- Deck/log/raw sha256 + ngspice version recorded; raw files retained
  (not deleted as in autonomy016) so extraction is repeatable offline.

## Stop conditions

Stop and report — do not run further sims, do not adjust gates — if any
of: a reproduction misses ±5 µV, polarity is inverted beyond the parity
flip, a trace is clipped/missing cycles, deck bytes differ from the
frozen manifest (`mission019/replay/frozen_manifest.json`), or the hot
exceedance does not reproduce. Baseline failure invalidates raw-level
extraction claims until root-caused; the SUMMARY_REPLAY FAIL
(ff125 714.79/572.86 µV) stands regardless.

## Out of scope

No new seeds/corners, no sizing/topology change, no qualification or
adoption claim from 4 baseline traces. Passing this baseline validates
the extractor only; design qualification still needs its own evidence.
