# Mission125 — AMPIC / gm-ID / Razavi-Bench agents (no push)

## Sources checked 2026-12-29
- User link github.com/AMPIC is Vishal Saxena personal account: ALIGN-public, python-deltasigma, SAR ADC, Transistor_sizing, DACs — mostly forks/old. Useful ideas, not a maintained flow.
- Real current work: AMPICLab/AMPICBench + OPERA (arXiv:2610.39395): expert-taught gm/ID sizing (spec→gm→per-role gm/ID from LUT→equations, few knobs) + gLayout generator, SKY130 opamps to post-layout PVT. This is the model to copy. AMPICBench CC BY-NC — research only, do not redistribute/commercialise.
- medwatt/gmid (Mosplot, Apache-2.0, commit 6c4c5e1): LUT generation ngspice/HSPICE/Spectre, design charts, residual-equation multicorner sizing, ready amplifiers/mirrors/references. Best fit: adopt as sizing engine candidate, qualify vs our GF180 LUT holdout.
- dreoilin/pygmid (Apache-2.0, a956398): Murmann starter kit in Python, Lookup/lookupVGS/EKV, .mat/.pkl. Best fit: lightweight lookup/chart layer + teaching, not optimizer.
- Razavi-Bench: 50 multimodal reasoning tasks, 3 trials, no tools/web, graded 0–4 vs golden by GPT-6 Luna; leaderboard already saturated 100% (Claude Opus 5.6), 20 models ≥90%. License: benchmark materials non-commercial research/local eval only, NO training/redistribution. Therefore target 100 by training on answers is prohibited and meaningless. Legitimate target: blind local eval + look-alike variant tasks we author, reasoning completeness, then real circuit proof.

## Agents developed (both projects)
Shared core `src/agents.py` (3 checks PASS): DeviceRole gm/ID contract, ReasoningAnswer completeness proxy (explicitly not bench score), layout gates.
1. Sizing agent (smart meter + AEIC/analog-evo): spec→gm/ID per role (input high gm/ID flicker/WL, cascode moderate, mirror low mismatch, tail headroom), LUT fence/abstain, residual equations, multicorner, ngspice verifies. Compare Mosplot vs pygmid vs our LUT on identical holdout before adopting.
2. Layout agent: sizing table→unit fingers/multipliers→CC/ABBA/dummies/guards→density→signal-flow→DRC/LVS/PEX→post-layout PVT/MC. ALIGN/gLayout ideas only; GF180 generator ours.
3. Reasoning agent (Razavi target): for every question force topology, device roles, dominant mechanism, trend sign, assumptions, falsifier/small-signal check. Train on textbook-style variants we create, never golden answers. Score blind, 3 trials, rubric 0–4, report range.
4. Verifier agent: immutable manifest, negative controls, no estimate-as-PASS (existing EVO verifier).

## Benchmark-100 plan (honest)
Phase A: author 50 look-alike variants (OTA/BG/PGA/comparator/noise/stability/startup), blind.
Phase B: 3-trial reasoning eval, target mean ≥95, min task ≥3/4, fix mechanism gaps.
Phase C: same tasks as circuits: gm/ID size→ngspice PVT/MC→layout DRC/LVS/PEX. Only Phase C counts for chip.
Phase D: optional official local eval if owner supplies OpenRouter key; no training on materials.

## Next
Qualify Mosplot on GF180 LUT holdout vs pygmid; PGA layout agent uses gates above; author variant set. No push, production HOLD.
