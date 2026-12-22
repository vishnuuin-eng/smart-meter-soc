# Autonomous checkpoint 2026-12-22 — convergence / startup / agents

Successor checkpoint to smart-meter-soc `4ca0c92` and
ai-analog-engineer-research `f0981c3` (POR42 amended plan). Text evidence
only: `*.raw` excluded (convergence raws 3.6 GB stay local under
`continuous-autonomous-convergence/MANIFEST.sha256`) and
`__pycache__/*.pyc` excluded; decks (.spice), small logs, results,
scripts, tests and reports included. AEIC additionally carries
`prototypes/autonomous/`. No spec/limit relaxation; adoption,
architecture, freeze/A0, Phase B147, screen14, foundry send and POR42
execution remain HOLD / owner-reserved. F5 preferred research candidate,
candB fallback, production adoption HOLD. PPA unchanged (die 3.3x3.3 mm,
logic 1.037 mm2, SRAM 3.109 mm2, AFE 4.77 mW tt, FW 14,718 B), CPA
unknown. fnoicor=1 (~78.5-78.7 dB vs 85) and 20 mV (ceiling 72.77 dB)
FAILs retained.

## A. Convergence/settling (`continuous-autonomous-convergence/`, 24/24)
Root cause of T19/U18/UG19 `timestep too small ... pb_fold`: Newton
divergence where the Vin 1 ns step coincides with the phi1 rising edge,
jointly requiring the ultra tolerance bundle; pb_fold is a symptom node.
State-initialised restart (SCR) + stagger (Vin steps 200 ns before phi1)
or 50 ns ramp rescues at TOL2 with DUT unchanged; cycle-1 e_long agrees
with archived tight extraction within 0.13 uV, cross-tolerance spread
0.014 uV, tail -7.90 uV, D 13.08 uV. Recommended contract: ban coincident
step/edge, >=1 conditioning cycle, extract cycle >=1, TOL1 minimum with
TOL2 ultra check, default tolerance banned for extraction. This re-opens
a different extraction path; it does not re-qualify the old contract or
license Phase B147. Next routine: SCR+stagger on C05 tt/cold + candB/F5
controls, re-derive K/Q (TASK_QUEUE C34).

## B. Startup/POR + flicker/low-amp (`continuous-autonomous-startup/`, 18/18 screen, NOT POR42)
Cpg soft-start on bandgap mirror gate pg is the only screen candidate
fixing the root: 20 pF gives nb overshoot 0.0/0.7 mV typ/ss (limit
<=50 mV) and vref peak ~ final 1.216/1.219 V, settle <=4.71 us, no DC
shift. 5 pF passes nb thinly with vref +143/+170 mV; feed-RC and nb
decap pass nb only (vref unfixed, x6 scaling); degeneration, servo decap
and clamps FAIL with evidence preserved. Cpg 10 pF is the unmeasured
sweet-spot candidate; cap area/fit ABSTAIN (density unknown, AFE strip
already overflows), servo stability/PSRR/brownout/temperature unknown.
bias_valid gating + 20 us dwell remains necessary. Flicker closure needs
k<=1.320 (foundry/silicon-correlation question, not sizing); 20 mV/85 dB
needs gain-ranging/PGA-class architecture or an owner spec disposition.

## C. Agents/KPI/layout (`continuous-autonomous-agents/` + AEIC `prototypes/autonomous/`)
17-agent registry, tests 14/14 (AEIC portable subset 5/5); audit agent
returns OWNER_APPROVAL_REQUIRED for reserved gates. KPI baseline as-file
offline8: tasks 18/36 done, 12 blocked-or-hold, approvals 16/26 pending,
defects 32 (4C/22M/6m), FW reserve 1,666 B PASS, CPA unknown. AFE area
ledger: low 0.313 / nominal 0.396 (+66.25 kum2 overflow) / high
0.485 mm2 vs 0.33 mm2 keepout — no fit claimed, no layout drawn.

## State
CURRENT_STATE.json / NEXT_ACTION.md / TASK_QUEUE.json updated to
2026-12-22-autonomous-checkpoint in both repositories (C25-C36 added).
ZIP: AEIC-GF180-autonomous-2026-12-22.zip (reports/results/scripts,
raws excluded).
