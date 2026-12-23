# AEIC-ANALOG-AUTONOMY-015 CHECKPOINT — CONDITIONAL_PASS, NOT SYSTEM_READY

Production NOT approved. Roadmap/MVP unchanged, Sprint12 active, Sprint13 not started. Baseline smart 5acd17f / AEIC 9b44be7. Blockers 12 open / 0 retired.

## A. Smart-meter chip
- core2x corner transfer FAIL: ff125 D -698uV (gate500), tt -474 thin; shift is fast-process effect, ss ~0. core1.5x ff125 -513 FAIL; counter-shift falsified at ss. core1.25x nominal all-corner PASS max|D|424uV ff125, excursion<=1.867V, P0.80-0.98mW, +1055um2/OTA est. MC NOT run (budget 22/24); ff125 mean -424 needs sigma<=25uV, MC FAIL expected. Not qualified/adopted. Next paired MC ff125+ff-40.
- PGA demod drift: ss-40 per-cycle rectification 17.4mV/cycle, ss125 hot floor -500uV/us; fchop lowering cannot fix. CHOPPED_NOISE_BLOCKED.
- Physical: cascode Magic DRC0 hier+flat, netgen LVS unique; KLayout 0.30.14 pip geometry only, foundry DRC TOOL_BLOCKED. AFE 428.967k, OptionC -8.217k FAIL; core2x scenario worsens to -49.3k scaled.
- ADC20mV/flicker/POR/security/routing259 FAIL retained.

## B. AEIC reusable capability
- Capability audit 12 caps mapped to 10 agents: before 3 verified/6 partial/2 insufficient/1 missing, after 3/9 partial. Not SYSTEM_READY.
- Agents12: +topology screen +layout feasibility, recovery planner, qualification layering, orchestration planner. Tests 35/35, regressions 013 56/56, 014 39/39.
- Blocker-closure engine P01-P12: cannot close without tier/independence/owner/dependency evidence; all negative controls REFUSED; hash-chained audit.
- Learning ranking held-out synthetic top1 1.000 vs blind 0.333, OOD abstain; mechanism only, CPA UNKNOWN.
- Independent qualification: honest ACCEPT, seeded false SYSTEM_READY/closed/fit/foundry/routing/production all REJECT. Physical tests 6/6+5/5.

## Next
core1.25x paired MC ff125/ff-40; recentre hot mean; PGA demod architecture; owner AFE keepout, foundry rating/fnoicor, sensor freeze, POR42.
