# AUTONOMY-013 Task D checkpoint draft — physical/layout, system, metrics

**CONDITIONAL_PASS for Task D scope (offline reconciliation); product
FAILs retained, production NOT approved, blockers 12 parents open /
0 retired, CPA UNKNOWN.** 0 sims, no push, no KLayout install, no routing
launch. Files: `AFE_AREA_LEDGER.md`, `LAYOUT_PILOT_FEASIBILITY.md`,
`SYSTEM_INTEGRATION_BUDGETS.md`, `METRICS.json`, `NEXT_TASK_MANIFEST.md`,
`validate.py` + `tests/test_physical_system.py` → `results.json`.

| Item | Finding | Verdict |
|---|---|---|
| AFE area | nominal 396.886k vs A keepout 330k; Option C+PGA1 usable +7.864k → **−6.452k** after Mission016 chopper delta ×3 (+14.316k), reserve −18.827k; clamp+PGA-WL unledgered +0.71…1.77k more; C+ 290 µm first round height with usable+reserve nominal ×3 (arithmetic only) | FAIL, no fit claim; keepout = owner B1 |
| Layout IP | mirror/cascode/servo/trim/clamp cells Magic DRC0, LVS PASS unique, cap+R PEX; OTA/bandgap/comparator/drivers undrawn; KLayout foundry BLOCKED; ALIGN/Glayout no repo evidence, not a closure path | cell PASS, assembly NOT_RUN |
| Routing | 259 violations iter4 (231 retired unverified), freeze unsigned, A0 not launched | FAIL/unproven |
| FW/security | overlay isolated 14,708 B (+37 B gate, 10.23% reserve); integrated authz 16,016 B FAIL; CRC-only authenticity | isolated PASS, production FAIL |
| POR/clock/cal | raw overshoot 332–407 mV vs 50 FAIL, POR42 reserved; fchop 204.8 kHz + 50 ns offset need system confirmation; MC σ178 µV FAIL, trim/phase cal mandatory | FAIL retained |
| Metrics/agents | verified candidates cell/screen level only; agents L0–L1, none L2 prospective, learning NOT_QUALIFIED (OOD); Mission016 sims 46 used rc0 (execution ≠ PASS); human interventions UNKNOWN (not instrumented) | CPA UNKNOWN |

Next: autonomous queue A1–A11 and owner decisions B1–B10 in
`NEXT_TASK_MANIFEST.md`, owner items separated and not executed.
