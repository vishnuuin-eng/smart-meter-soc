# Mission019 — evidence-bound replay (worker A, offline, 0 sims)

## Defect fixed (failing-first)

`evidence_failing_first.log` + `probe_mutation019.py`: on Mission018
`replay018.py` (sha256 `534ac6c1…62eda`), a consistent +250 µV shift of
the hot rows' `pair_avg_uv`/`D_pair_mean_uv`/`gate500_pass` returned
**PASS, qualified=True, errors=[]** with provenance hashes identical to
the frozen run — provenance described files on disk, not the data
actually consumed.

## Binding

- `replay_frozen()` reads evidence itself: all **48 frozen inputs**
  (ledger, results, 23 decks, 23 logs in `autonomy016/circuit`) are read
  once, hashed against `frozen_manifest.json`, parsed from the same
  bytes, and only those objects are computed on. Missing/extra/duplicate/
  substituted identities (disk or memory) → **REJECTED**, even if
  D/pair_avg/flags agree.
- `frozen_manifest.json` is pinned by `MANIFEST_SHA256` in code
  (`47fe841d…c94cc4`); a tampered manifest cannot re-pin evidence.
- Mission017 verifier sha256 (`c27de625…9c327`) is checked **before**
  import; it is executed from the hashed bytes, never re-read.
- `replay_supplied()` never trusts caller data: it must content-match
  the frozen evidence exactly or is REJECTED (the +250 µV mutation is
  the regression test). `replay_synthetic()` is labelled SYNTHETIC.
- Verdicts: `FAIL` (trustworthy, errors=[]), `REJECTED` (invalid
  evidence/missing permission), `SUMMARY_REPLAY_SCREEN_PASS` (screen
  only). **`qualified` is always False** — SUMMARY_REPLAY never grants
  design qualification.

## Frozen result (preserved FAIL)

ff125 |mean|+3σ = **714.79 µV**, max|D| = **572.86 µV** (seeds 105
−572.86, 109 −548.0125 exceed); ff−40 **481.94/330.96 µV** (105 +38.09,
109 +86.835); cold subset 101–105 **570.40 µV FAIL**; uniform-shift
incompatibility **196.73 µV**; core1.125 nominal −372.42 µV separate,
not in MC stats; AFE Option-C shortfall 8,217 µm² context. Both gates
evaluated before rounding. `python3 replay019.py` writes `replay019.json`.

## Tests

From a neutral dir:
`PYTHONPATH=mission019/replay python3 -m unittest test_replay019 -v`
— 13/13 (frozen FAIL exact numbers; +250 mutation, omitted seed,
duplicate, changed unit, mismatched/missing deck+log, disk substitution,
manifest tamper, optimistic summary, missing permission all REJECTED;
verifier hash-before-import proven by call counting; synthetic passing
dataset labelled SYNTHETIC and not qualified).
