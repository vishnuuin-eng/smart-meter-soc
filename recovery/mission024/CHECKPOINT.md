# Mission 024 — GF180 chopper recovery and AFE layout closure
Verdict: CONDITIONAL_PASS (offline). NOT SYSTEM_READY. Production HOLD. 0 simulations launched. Four baselines + 12-launch campaign HOLD. Blockers 12 open / 0 retired. Capability 3 VERIFIED / 9 PARTIAL.

Baseline verified: smart-meter-soc 4c279e85d123c2f02f25b0fa8a830d9062bdafa3, ai-analog-engineer-research bb26804fc3e91f42f90d5edf3dc89f2c1982194b (list_commits, ancestry 023>022>021).

## Circuit decision (lead)
Prefer Candidate A per-die trim (post-demodulation current-steering DAC at nd1c/nd2c) as primary, Candidate B CTAT nb compensation as mechanism test / span reducer. Neither adopted; no circuit PASS claimed.
- Untrimmed core125 n=11/corner FF 3.6V: hot mean -437.44 sigma92.45 screen714.79 max572.86 FAIL; cold +192.49/96.48/481.93/330.96 thin pass. Span 629.93±7.48 uV corr0.9978. Common shift gap 196.72 uV, best worst 598.36.
- Trim LOO arithmetic (hot measurement, 25uV code clip[-50,350]): hot screen 338.95, cold 352.02, worst |D|331.82. Exploratory ideal-actuator estimate on seen seeds, not yield/qualification. Note: candidate file's 27C cal target is a proposal requiring D(27C) evidence; LOO arithmetic used hot measurement only. Reconcile before any cal decision.
- B: nb/fold tracking ranked first from paired nodes; falsifier nb-forcing sweep |dD/dnb|<3uV/mV or wrong sign rejects. Prediction span <=350 iff |dD/dnb|>=~5uV/mV. Correlation != causality.

## Layout
Before AFE 428.967k um2, Option C usable -8.217k FAIL. After A x3 + B (+2.05k est): residual deficit -10.267k um2 (x6: -11.917k). O2 sharing unproven, reserve-90% still FAIL. No fit claim. Estimates only, not drawn/DRC/LVS/PEX.

## Experiment / next decision
Smallest decisive: Gate0 zero-sim isolation proof (owner decision) -> Gate1 four frozen baselines -> Gate2 2x2 factorial, hard cap 8, no retries. Validation unseen n>=30 paired separate approval. See experiment/.
Smallest owner decision: approve zero-simulation isolation proof only, or keep HOLD. No live baseline requested here.

Files: analysis/ (reproducible script, per-seed CSV), circuit_layout/ (candidates A/B, layout ledger), experiment/ (plan, approval draft, push procedure).
Retained FAILs: chopper MC hot, flicker fnoicor=1, 20mV, AFE fit, foundry DRC TOOL_BLOCKED, POR/security. A working controller/arithmetic cannot close analog blocker.
