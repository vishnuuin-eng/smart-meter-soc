# MISSION007 workstream D — reconcile/auth + smart-meter continuation

**Verdict: CONDITIONAL_PASS. Heads verified exact; main-path typed auth is
remote in both repos (blob-identical), but smart-meter-soc still carries
legacy authorization/loop copies outside the staged set — residual defect,
not closed. Chop-cold: new 5-deck sweep shows the ≤500 µV pass window is
real but non-monotonic (cancellation + regime step); cold FAIL at natural
nb=1.791 V retained. No push, no reserved gate touched
(POR42/C35/PhaseB/screen14/foundry/adoption/freeze not run).**

## 1. Heads (GitHub connector, read-only `list_commits`)
- smart-meter-soc `4f525a40efdab742fccf5c8d278f6e4600eb78be` — matches expected `4f525a4`
- ai-analog-engineer-research `5492a57d10f5ff012b9b5861cb1b25c1c38ffc7b` — matches expected `5492a57`
Both "Mission006 conditional pass 6", 2026-12-22. Mission006's
auth CONDITIONAL debt is therefore testable remotely — done below.

## 2. Auth reconcile
Stage (`mission006_stage/recovery/mission/`) holds **8** typed-auth files.
All 8: sha256 = live `recovery/mission/` copy = mission005 `live_sha256`
record, and **git-blob identical in both remote repos** at the heads above
(verified via `get_file_contents` directory listings):
agents.py `0d21c97c`, execution_control.py ×3 `820dea41`, kpi.py `90fbfe27`,
authorization.py `0f60e989`, aeic_loop/agents.py `88635096`, loop.py `6f8bea8f`.
So B1–B4 are closed on the main live paths in both repos.

**Residual defect (new, quantified):** live auth set is 14 files; 6 were
absent from the stage and remain unsynced:
`continuous-autonomous-agents/authorization.py`,
`continuous-autonomous002-auth/aeic_portable/{authorization,execution_control}.py`,
`continuous-autonomous002-aeic-loop/aeic_portable/aeic_loop/{agents,execution_control,loop}.py`.
Remote smart-meter-soc still has the **legacy** versions there:
authorization.py 19,328 B blob `59cda040` (= sha256 `3f6441ad…`, pre-promotion)
in both agents/ and aeic_portable/, portable loop.py 12,634 B blob `d15ff85b`
(legacy dispatch-PASS), portable agents.py 18,264 B, and **no
execution_control.py in either portable dir**. Anyone importing those copies
gets the old bypasses. AEIC repo has no portable dirs and no
agents/authorization.py at all (absence, not legacy) — its staged set is
complete. Coordinator fix: sync the 6 live files to smart (and decide
AEIC portable), then flip mission006
`test_repo_copies_still_legacy_DEFECT_PRESENT` — note it currently still
passes because it checks the stale local `repo/smart-meter-soc` copy
(agents.py `923bffb3…` legacy), not remote; it is no longer a valid
remote-debt signal.

Tests rerun this slice: mission006 auth **15/15**, mission005 promotion
**12/12**, aeic_loop **12/12** — all pass. Trust boundary unchanged
(tamper-evident, not authenticated; renamed-module fingerprint limitation
stands).

## 3. Smart-meter: chop-cold error decomposition (5 new decks, cap 5)
BBM20, ss/3.0 V/−40 °C, ideal nb sweep {1.45,1.58,1.61,1.65,1.70} V,
text-transformed from mission005 deck; extractor identical to mission005.
Predeclared predictions in `scripts/run_mission007d.py`. Signed pair-avg
(mean of 4) / pre-swap nd asym, with recorded points [M]:

| nb V | pair µV | asym mV | gate ≤500 |
|---:|---:|---:|---|
| 1.450 | +489.5 | −1.9 | PASS (margin 10 µV) |
| 1.520 [M] | +279.9 | −8.5 | PASS |
| 1.580 | +35.9 | −35.8 | PASS (replicate exact, P4 ✓) |
| 1.610 | −125.5 | −55.6 | PASS |
| 1.650 | +143.1 | −85.8 | PASS |
| 1.700 | −223.2 | −127.5 | PASS |
| 1.791 [M] | −852.1 | −209.5 | **FAIL retained** |

Findings:
- **P1 monotonicity FAILS**: sign flips three times (zero crossings interp.
  ≈1.587, 1.61–1.65, 1.65–1.70 V). This is cancellation, not a robust
  plateau — confirming mission005's suspicion with data.
- Decomposition `E ≈ E0 + k·asym`, k≈8.0 µV/mV: E0 clusters 319–348 µV
  for nb 1.52–1.61 and 797–829 µV for 1.65–1.791 — an **intrinsic-term
  step of ≈+480 µV between nb 1.61 and 1.65 V** (regime change; OP
  current moves only 149.42→149.45 µA, so not a bias-current jump).
  At 1.45 V E0≈505 µV (third regime / low-nb penalty).
- Pass window: measured PASS 1.45–1.70 V; −500 µV crossing interp.
  **1.740 V** (P3 predicted ≤1.74 — borderline miss). Natural cold
  nb 1.791 V needs ≥51 mV reduction to the interp. threshold, ≥91 mV to
  a measured-pass point, but the non-monotonicity means a design target
  should sit in 1.58–1.61 V (|E|≤126 µV measured), not merely "below
  threshold". Lower window edge <1.45 V unmeasured.
- Ripple ≤0.033 mV throughout (BBM benefit retained).
- Limits: ideal (stiff) nb, nominal only, no mismatch/MC, real bias
  network not modelled. Adoption HOLD; flicker fnoicor=1 ~78.7 dB vs 85,
  20 mV ceiling 72.77 dB, AFE 0.396 vs 0.33 mm², POR/startup FAILs all
  retained unchanged. Chop payoff if robust remains projected f1 ≈87 dB.

Next routine: nb 1.63 V deck to bracket the E0 step + real (non-stiff)
nb bias redesign screen targeting 1.58–1.61 V cold; MC only after that.
Owner: nb-level architecture decision, all reserved gates as before.

## 4. Files
`scripts/run_mission007d.py` (cap-5 sweep + auth hash check),
`scripts/analyze.py`, `decks/*.spice` (5, raw regenerable/deleted),
`logs/*.log`, `chop_auth_raw.json`, `analysis.json`, `results.json`,
`CURRENT_STATE_SKELETON.json`. Replay: `python3 scripts/run_mission007d.py
&& python3 scripts/analyze.py` (ngspice wall was contention-inflated,
121–245 s/deck at load ~6; ~6 s/deck uncontended in mission005).
