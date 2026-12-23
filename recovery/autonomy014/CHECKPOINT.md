# AEIC-ANALOG-AUTONOMY-014 CHECKPOINT — CONDITIONAL_PASS (scope), product FAILs retained

Production NOT approved. Roadmap 18 sprints / SMIC180 MVP unchanged, Sprint12 active, Sprint13 not started. Reserved gates preserved. Baseline smart c1fc030 / AEIC 00ab0cd.

## A. Smart-meter chip
- Chopper paired-seed ablation ff-40 (23/24 ngspice, negative control bit-identical 204.22uV): core2x (core WLx2, input excluded) mean+266->-21uV, sigma139.6->97.6 (0.70), |mean|+3sigma 685->314uV, excursion 1.756-1.784V, P+0.5%, +4218um2/OTA. Pre-registered criterion FAIL (sigma ratio>0.6, shift287>100); corner transfer unmeasured, uniform shift predicts tt/ff125 nominal FAIL. Not adoptable yet.
- Timing sigma lever FALSIFIED (off25/100 D unchanged); off25 free excursion win -70mV; off100 rejected stress2.91V.
- D-trim estimate only: tempco leaves +239/-350uV after 27C trim, needs recal.
- PGA early packet: drift -2090/+3574 uV/us FAIL unchanged; zero-swing controls identical -> placement+packet falsified, intrinsic demod ripple; packet authority 150-230x too small. CHOPPED_NOISE_BLOCKED.
- ADC20mV estimate only FAIL; OTA MC sigma FAIL retained.
- Physical fresh: ws_cascode_2row 3559.8um2 Magic DRC0 hier+flat, netgen LVS match unique, GDS in ZIP only. Foundry DRC TOOL_BLOCKED (KLayout0.28 vs deck>=0.30, install owner-gated). Magic!=foundry.
- AFE headline 428.967k um2, OptionC usable -8.217k FAIL, no fit claim.
- Blockers 12 parents open, 0 retired.

## B. AEIC reusable capability
- Orchestrator DAG state machine 10 agents typed hash artifacts, interrupt/resume/replay, bounds; ngspice adapter real (known-answer RC cross-check), failure-recovery (identical retry refused), knowledge verified/provisional/hypothesis/rejected, multi-fidelity T0-T4 claim ceiling.
- Gates: mission A-J mapped - A integration PASS demo 10/10, B real sim cycle PASS (analog ablation + adapter), C measured improvement PASS ff-40 core2x (not qualified), D negative control PASS, E recovery PASS resume identical, F knowledge reuse PASS tests, G physical PASS cell DRC/LVS (foundry BLOCKED), H regression 39/39+56/56+5/5, I independent qualification PARTIAL (clean rerun tests, not clean checkout), J Sprint12 alignment PASS report.
- Honest: agents Level1 + Level2 adapter/orchestrator demonstrated, not Level2 all agents / not Level3. CPA UNKNOWN.

## Next
core2x nominal tt/ff125/ss-40 corner transfer (3 sims), fractional scale/counter-shift, MC n>=30; PGA fc102.4k + demod drift root cause; owner AFE keepout, foundry rating/fnoicor, sensor freeze, POR42, KLayout.
