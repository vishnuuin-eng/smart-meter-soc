# Workstream C — autonomous agents / KPI dashboard / AFE layout feasibility

Verdict: **CONDITIONAL_PASS offline prep.** No push, no live ngspice/MC/build
spend, no reserved gate touched (adoption, freeze/A0, spec, foundry send,
expenditure, RD-012/G0, installs all remain owner-gated; the audit agent
returns OWNER_APPROVAL_REQUIRED for them, tested).

## Agents (`agents.py`, registry of 17, tests 14/14)
chief (next unblocked task, never picks blocked/hold), architecture
(weighted trade, reserved options excluded), research (file:line search),
analog (SNDR from ND, abstains on [U]), device (gm/ID LUT interp, no
extrapolation), opt (Pareto + missing-metric abstention), sim (bounded
budget, unspent expires — no carryover), verify (claim-class counts),
failure (defect severity/closure parse), layout (reuses
`continuous-layout-ip/area_ledger.py`), physver (unsigned freeze / nonzero
DRT blocks signoff), digital (firmware reserve), system (phase-error power
error, reproduces 0.2°@PF0.5 = 0.604%), infra (SHA-256 manifest),
knowledge (index sections), audit (reserved-gate check), learning (KPI
delta, abstains without baseline). These are tested capability modules over
existing artefacts, not free-running processes and not AEIC qualification.

AEIC mirror: `prototypes/autonomous/` in ai-analog-engineer-research carries
the portable contract subset (audit/budget/Pareto/LUT-abstain/learning),
tests 5/5. Mission copy is canonical; AEIC copy is for reuse on future chips.

## KPI baseline (`kpi.py` → `kpi_dashboard.json` + `KPI_DASHBOARD.md`)
Measured as-file from TASK_QUEUE / APPROVAL_LEDGER / EXPERIMENT_LEDGER /
CLAIM_REGISTER / DEFECT_REGISTER / CURRENT_STATE (all stamped
2026-12-22-offline8; later offline16+/POR42/CHV26 work is outside these
files, so the baseline is labelled as-file, not current-truth):
tasks 18/36 done (0.50), 12 blocked-or-hold; approvals 16/26 pending owner;
6 experiments logged; 39 claim rows; 32 defect rows (4 Critical/22 Major/
6 Minor); parsed budget utilisation 0.475; firmware reserve 1,666 B
(10.17%) PASS; AFE 4.77 mW tt, logic 1.037 mm²; AEIC 36 equations,
40,986 LUT points, holdout p95 0.40%; headline CPA unknown [U] — no cost
KPI claimed. Chief next unblocked: C8, then T5/T6/T7/T9/T8.

## AFE layout feasibility update (no fit claim)
Recomputed through the existing area ledger: low 0.313 mm² (−16.8 kµm² vs
0.33 keepout, but +16.2 vs reserve target), nominal 0.396 mm²
(**+66.25 kµm² overflow**), high 0.485 mm² (+154.9). Nominal/high do not
fit; low fits only if every [U]/undesigned block lands low simultaneously.
Consistent with prior shelf overflow (+173–175.5 µm east, before routing).
Frame/keepout change, POR/LDO/RTC placement and any fit claim remain
owner-gated; no layout drawn.

## Limits / next
Ledger staleness is the main KPI limit — refreshing CURRENT_STATE/
TASK_QUEUE/APPROVAL_LEDGER to include post-offline8 campaigns would move
several baselines and is a records task for the parent, not done here to
avoid rewriting shared ledgers from a workstream. Agents do not execute
simulations or spend budgets; sim agent only checks arithmetic.
