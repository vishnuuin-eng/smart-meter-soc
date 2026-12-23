# Mission022 workstream B — verdicts (measurement / isolation / docs)

**Zero simulations. ngspice not executed, no version probe.
Production HOLD, owner gates preserved, frozen Mission016–021
untouched. No push / ZIP from this workstream** (coordinator
owns checkpoint, manifest and any packaging; other workstreams'
results are not claimed here).

- **Measurement contract: PASS synthetic (15/15).** Full
  23-column deck format gate (time + 22 write variables, exact
  names/order/types, `No. Points × 24` tokens, sentinel-column
  exactness; 22/24-col, subset, swapped, renamed, wrong-type,
  token and non-finite defects rejected); single-rule
  stored-target decision with no pair-mean verdict field;
  discriminating edges 81.838 µV FAIL / 91.838 µV PASS on
  seed-109 ffm40 (hot pair −553.011 FAIL / −543.011 PASS);
  12 samples / 8 residuals / 4 pair averages / D hand-computed
  and stage-checked (same-D permuted intermediates fail).
  Fixtures are synthetic and non-GF180, reused patterns —
  arithmetic coverage only, `qualified=False`, no circuit or
  blocker claim. Physical phase/polarity on a real raw remains
  **unverified** (no live raw exists).
- **Seed-109 contradiction: SUPERSEDED.** Mission021 README +
  corrected draft (pair-mean basis) superseded by the single
  stored-target rule in `READINESS.md`; decision021/checkpoint/
  verdicts basis confirmed as the contract. Historical files
  intact, not edited. Mission021 draft must not be sent as-is.
- **Isolation: PLAN ONLY, unapproved/unproven.** Read-only
  provenance captured (PDK symlink → ciel version
  `354ca965…2376`; design.ngspice `7e222f05…e561`,
  sm141064.ngspice/.spice `69a7ab87…bc8`, transitive `ff` →
  relative `'sm141064.spice'`; ngspice binary 8,300,800 B
  sha256 `82065831…fc45`, version UNKNOWN — no probe run).
  Bind-namespace option (c) recommended to prove via no-sim
  gates in `ISOLATION_PLAN.md`; options (a)/(b) documented with
  identity costs. Nothing executed.
- **Live readiness: BLOCKED / request WITHHELD.** No owner
  authorization, isolation unproven, version uncaptured, owner
  request needs single-rule re-issue. Four baselines **HOLD**;
  12-launch proposal pending, separate, unauthorized, no
  carryover.
- **Circuit: FAIL retained (replay arithmetic, unchanged).**
  ff125 |mean|+3σ 714.79 µV, max|D| 572.86 µV FAIL both gates;
  ff−40 481.94/330.96 µV thin screen pass, subset 570.40 µV
  FAIL; best common shift 598.36 µV FAIL. Reproduction PASS on
  hot rows would confirm the failure, not accept the circuit.
- **Physical/system: FAIL/BLOCKED retained.** AFE Option-C
  shortfall 8,217 µm²; foundry DRC TOOL_BLOCKED separate from
  Magic/LVS/cap-PEX; capability 3 VERIFIED / 9 PARTIAL;
  blockers **12 open / 0 retired**; Sprint12 / SMIC180 MVP /
  18-sprint unchanged; NOT SYSTEM_READY. Reserved gates
  unchanged: AFE keepout, sensor freeze, foundry rating/
  fnoicor, POR42, Phase B, screen14, adoption/freeze/tapeout.

**Next step (owner, exactly one):** decide raw-write isolation
(option + no-sim proof gates in `ISOLATION_PLAN.md`) and whether
to authorize the 4 baseline launches under the single-rule
stored-target acceptance — or keep baselines on HOLD. Until
then the request stays withheld; do not re-ask as new progress.
