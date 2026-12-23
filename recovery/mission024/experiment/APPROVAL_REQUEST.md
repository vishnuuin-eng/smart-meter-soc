# Draft owner approval request — zero-simulation isolation proof (NOT sent)

Context (mission023 docs/ISOLATION_PLAN.md, planning only): frozen
autonomy016 decks write raw output to absolute paths inside the frozen
autonomy016 tree; targets do not exist. A file bind needing a placeholder
in the frozen directory is unacceptable. Live baseline request remains
WITHHELD until isolation is approved, proven, and separately authorised.

## Exact decision requested (smallest owner decision)

"Approve a zero-simulation isolation proof only, or keep HOLD."

Scope if approved — proof only, 0 GF180 launches, no deck executed:
1. Private per-attempt view of the output directory (directory-level
   mapping, not placeholder files in the frozen tree).
2. Byte-identical read-only deck inputs, sha256 verified before/after
   (4 baseline deck hashes as pinned in mission020 BASELINE_REQUEST020).
3. Fresh isolated outputs per attempt; synthetic marker written only in
   the isolated output, landing at the deck's absolute raw path as seen
   inside the private view.
4. No writable route to original evidence: original-tree hash comparison
   before/after must be identical; write attempts outside the private
   view must fail.
5. PDK resolution identical to frozen deck includes (symlink target +
   readable input hashes recorded; proprietary contents not published).
6. Cleanup of the private view; hard stop on any mismatch, with evidence
   preserved. No deck output-line change, no silent fallback — a changed
   deck would need separate registration + owner decision.

Pass criteria: marker isolated, originals byte-identical before/after,
deck hashes unchanged, cleanup complete. Any failure = isolation NOT
proven, baselines stay HOLD, report and stop.

## What approval does NOT authorise

No simulation launch (baselines, factorial, or other), no trim actuator
design adoption, no push, no foundry send, no POR42/Phase B/screen14,
no spec/gate relaxation, no production approval. After a passing proof,
the 4 baseline reproductions + 4-launch trim-vs-temperature factorial
(EXPERIMENT.md, hard cap 8) still need their own explicit approval
naming exactly those launches; unused budget never carries over.
