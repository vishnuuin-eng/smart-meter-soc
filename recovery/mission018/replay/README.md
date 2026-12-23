# Mission 018 — offline replay (worker B)

`replay018.py` replays the frozen Mission 017 / autonomy016 chopper
evidence offline (**0 sims**). It imports Mission 017
`chopper/replay_verify.py` by path, unmodified, checks its sha256 against
the frozen recorded hash, and independently recomputes D from the four
stored `pair_avg_uv` values per row (own statistics code), cross-checking
the two computations.

- Level: **SUMMARY_REPLAY** — raw `.raw` waveforms are absent (0 found),
  so D comes from stored pair averages, not waveform re-extraction. Even a
  pass at this level would not be qualification; the frozen data recompute
  to **FAIL** (ff125 714.79/572.86 µV, seeds 105/109; ff−40 481.93/330.96
  thin screen pass; subset 101–105 cold 570.40 FAIL), preserved as-is.
- Fail-closed: verdict PASS requires zero 017 errors, independent/017
  agreement, any summary claim matching recomputed verdict/numbers,
  permission disposition explicitly `cleared`, and `evidence_complete`
  literal True. Otherwise FAIL (clean data, gate unmet) or REJECTED.
- Provenance (module paths + sha256, input hashes, deck/log aggregate,
  raw count) is recorded in every report; `python3 replay018.py` writes
  `replay018.json`.
- Tests: `python3 test_replay018.py` — 8/8 (positive FAIL replay +
  provenance; optimistic/fabricated summary, omitted seed, changed unit,
  mismatched/missing deck, missing permission, tampered pair average all
  REJECTED).
