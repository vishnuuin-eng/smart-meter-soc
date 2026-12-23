# Mission022 workstream B — readiness + seed-109 supersession

**Status: NOT READY / BLOCKED for any live run. Zero simulations;
ngspice not executed, no version probe. Baselines HOLD, corrected
owner request WITHHELD, production HOLD.** Frozen Mission016–021
files untouched; this document grants no live authority and
carries over no budget.

## Supersession: seed-109 acceptance basis (single rule)

Mission021 contains a contradiction on the seed-109 rows, where
the stored producer-rounded target and the recomputed pair mean
differ (ff125: −548.01 vs −548.0125 µV; ffm40: +86.84 vs
+86.835 µV):

- **Pair-mean basis stated in:** `mission021/measurement/README.md`
  ("the reproduction basis is the pair mean", sha256
  `f5717eea955a315074084182398711616eac4caecfc2975213f929820c75bd02`)
  and `mission021/docs/CORRECTED_OWNER_REQUEST_DRAFT.md`
  ("producer-rounded values −548.01 / +86.84 for rows 2/4 are not
  the acceptance targets", sha256
  `33548e767098051bc7cbf5f5456a587f587fc88f36becf4683e0d9b5c352bd60`).
- **Stored-target basis implemented/stated in:**
  `mission021/measurement/decision021.py` (reproduction verdict
  from `stored_target_uv`, sha256
  `c2f5d582c3a9c62258cd4bd3e0db07cc985fb779c991dd8d6b3f85795b941811`),
  `mission021/CHECKPOINT.md` ("stored-target inclusive ±5 basis")
  and `mission021/docs/VERDICTS.md` ("stored-target basis").

**Mission022 supersedes the pair-mean statements.** The single
rule, implemented in `../measurement/decision022.py` and tested
in `test_measurement022.py`, is:

> Reproduction PASS iff extracted D is within inclusive ±5 µV of
> the **stored target** (−572.86 / −548.01 / +38.09 / +86.84 µV),
> polarity pattern exact, and (hot decks) |D| > 500 µV.
> `pair_mean_uv` is informational only, is not a target, and
> carries no verdict.

Discriminating proof (seed-109 ffm40): D=81.838 µV is FAIL
(5.002 from stored 86.84; 4.997 from pair mean 86.835) and
D=91.838 µV is PASS (4.998 from stored; 5.003 from pair mean).
Any future owner request must state this single rule verbatim;
the Mission021 draft must not be sent in its current form (it is
withheld in any case, below). Historical Mission021 files are
not edited or retracted — they remain evidence; only the
pair-mean-as-basis statements no longer speak as the contract.
This supersession changes no circuit verdict: hot FAIL
(714.79/572.86 µV), cold thin screen pass (481.94/330.96 µV),
subset FAIL (570.40 µV), best common shift FAIL (598.36 µV)
stand as replay arithmetic.

## Readiness blockers (exact, open)

1. **No owner authorization** for the 4 launches (one attempt
   each, no retries/perturbations, no carryover from any earlier
   budget; 12-launch proposal pending, separate, unauthorized).
2. **Raw-write isolation unapproved and unproven.** Plan +
   read-only provenance in `ISOLATION_PLAN.md` (PDK symlink →
   ciel `354ca965…2376`, PDK/binary sha256 captured without
   executing ngspice). Option (c) bind redirection is
   recommended to *prove* via the no-sim gates there; it has not
   been run. Options (a)/(b) remain owner-decision alternatives
   with weaker identity claims.
3. **ngspice version string unknown** (binary hash pinned:
   `82065831…fc45`, 8,300,800 B; version probe = execution,
   forbidden in this mission, needs explicit owner go-ahead as
   part of any launch approval). Transitive PDK chain is now
   read-closed (design.ngspice switches-only; sm141064 `ff`
   section → relative `'sm141064.spice'`, byte-identical twin),
   but cwd/library resolution must be pinned in the launch
   definition.
4. **Owner request must be re-issued** with the single-rule
   stored-target acceptance above (Mission021 draft superseded
   on this point and withheld on readiness); deck/PDK/binary
   hashes re-verified immediately before asking; any mismatch =
   do not send.

Measurement path itself is ready *as an offline contract*:
full-23 format gate + frozen extractor/reader (hashes
`4b7e2f8d…d828` / `9c4ab5f5…2d31`, re-verified) + 12/8/4/D
intermediates + single-rule decision, 15/15 synthetic tests
(`../measurement/`). Synthetic/non-GF180 fixture passes qualify
no circuit and clear none of blockers 1–4.

## What closes readiness

Owner decision naming: (i) exactly the 4 launches, (ii) isolation
option and its no-sim proof gates, (iii) single-rule stored-target
acceptance + hot exceedance must reproduce, (iv) version-probe /
receipt capture, (v) reproduction ≠ acceptance/qualification.
Until then: baselines HOLD, request withheld, blockers 12 open /
0 retired, capability 3 VERIFIED / 9 PARTIAL, NOT SYSTEM_READY.
