# KPI dashboard baseline (measured from ledgers)

Sources as-file: TASK_QUEUE `2026-12-22-offline8`, CURRENT_STATE `2026-12-22-offline8-bv2-policyc`. All values [M] as-file unless labelled otherwise.

| KPI | Baseline |
|---|---|
| Tasks done / total | 18/36 (0.5) |
| Tasks blocked-or-hold | 12 |
| Approvals pending owner / total | 16/26 |
| Experiments logged | 6 |
| Claim rows | 39 |
| Defect rows (C/M/m) | 32 (4/22/6) |
| Budget utilisation (parsed spent/cap) | 0.475 |
| Firmware reserve | 1666 B (10.17%) PASS |
| AFE power tt / logic | 4.77 mW / 1.037 mm2 |
| AEIC equations / LUT points / holdout p95 | 36 / 40986 / 0.4% |
| Headline CPA | unknown [U] |
| Chief next unblocked | C8 (ready ['C8', 'T5', 'T6', 'T7', 'T9', 'T8']) |

## AFE layout feasibility (reuse of continuous-layout-ip/area_ledger.py)

| Scenario | Total mm2 | Gap vs 0.33 keepout (kum2) | Gap vs reserve (kum2) | Verdict |
|---|---|---|---|---|
| low | 0.3132 | -16.8 | +16.2 | CONDITIONAL |
| nominal | 0.3962 | +66.25 | +99.25 | FAIL |
| high | 0.4849 | +154.9 | +187.9 | FAIL |

Nominal/high overflow the keepout; low fits the keepout only if every [U]/undesigned block lands low simultaneously and still misses the reserve target. **No fit claimed; no layout drawn; frame change is owner-gated.**

## Caveats
- Ledgers lag later offline16+/POR42/CHV26 work recorded outside these files; baseline is exactly what these ledgers say, labelled [M] as-file.
- Headline CPA unknown [U]; no cost KPI claimed.
- AFE areas [E]/[U] ledger rows, no layout drawn; fit NOT claimed.
