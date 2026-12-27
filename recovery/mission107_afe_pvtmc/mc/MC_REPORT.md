# Mission107B — AFE system MC synthesis [E] from [M] block inputs

2026-12-27, GF180 smart meter, schematic only, ≤105 °C, NO push, production HOLD. n=20000/scenario, seed 107001, rerun `python3 run_mc107.py` → `results107_mc.json`.

**This is not a transistor-level AFE MC.** It samples Gaussian fits to measured block distributions (096 PGA, 099 BG trim, 105/106 x4 BG noise, 098 LDO, 093 comparator) and propagates them through the Mission103/105/106 system formulas. All outputs are [E]; inputs [M] unless flagged.

## Gates
|gain|≤2% (096), asym≤0.5%, fold≤0.55 µV, SNDR20≥85 dB incl BG, BG total≤38.9 µVrms, |energy err|≤0.5% (proposed R-EN gate, provisional, uncalibrated).

## Scenario tt27

- System gain err %: 0.287 ± 0.092 (p1 0.071, p50 0.287, p99 0.504); yield 100.00%
- PGA gain % 0.284 ± 0.092 (p1 0.071, p50 0.284, p99 0.500) (MC n=8/corner [M]); asym % 0.063 ± 0.030 (p1 0.003, p50 0.062, p99 0.131) yield 100.00%; offset µV 68.0 ± 84.2 (p1 -128.5, p50 68.7, p99 263.0), P(|off|>200µV)=5.9% (no gate)
- Fold µV 0.336 ± 0.014 (p1 0.304, p50 0.336, p99 0.369); yield ≤0.55: **100.00%** (Wilson95 [99.98, 100.0]%)
- BG trim err (x4-avg) mV -0.037 ± 0.102 (p1 -0.271, p50 -0.038, p99 0.199) (x1 set ['glob_tt', '27'], n=64, gate 64/64); BG noise µV 36.02 ± 0.17 (p1 35.73, p50 36.01, p99 36.35) yield ≤38.9: 100.00%
- SNDR20 dB 86.39 ± 0.09 (p1 86.17, p50 86.39, p99 86.59); yield ≥85: 100.00%
- Energy err % (static, uncal, 2 indep PGA ch + common BG) 0.573 ± 0.131 (p1 0.265, p50 0.575, p99 0.876); yield ≤0.5%: 28.62%; noise term 0.0027% rms/1s [105 formula]
- LDO vout V 2.4928 ± 0.0016 (p1 2.4891, p50 2.4928, p99 2.4966) (MC σ [M] tt27 + corner shift [E]); latch p=0.025 (2/80 [M], solver-sensitive)
- Comparator vos mV -0.012 ± 0.588 (p1 -1.393, p50 -0.017, p99 1.370) P(|vos|>1mV)=8.8%; kick diff-peak mV 0.100 ± 0.011 (p1 0.075, p50 0.100, p99 0.126) (no gates; excluded from SNDR/energy, see assumptions)
- **Joint yield (gain+asym+fold+SNDR+BG+energy): 28.62%** (Wilson95 [28.0, 29.26]%); incl LDO latch: 27.91%; joint excl. uncal-energy (calibration assumed): 100.00%

## Scenario ss105

- System gain err %: 0.582 ± 0.102 (p1 0.343, p50 0.583, p99 0.815); yield 100.00%
- PGA gain % 0.588 ± 0.101 (p1 0.349, p50 0.589, p99 0.821) (MC n=8/corner [M]); asym % 0.187 ± 0.023 (p1 0.133, p50 0.187, p99 0.240) yield 100.00%; offset µV -33.0 ± 366.8 (p1 -891.0, p50 -31.4, p99 818.5), P(|off|>200µV)=58.3% (no gate)
- Fold µV 0.519 ± 0.022 (p1 0.469, p50 0.519, p99 0.570); yield ≤0.55: **92.42%** (Wilson95 [92.04, 92.78]%)
- BG trim err (x4-avg) mV 0.078 ± 0.122 (p1 -0.211, p50 0.079, p99 0.363) (x1 set ['mis_ss', '105'], n=32, gate 32/32); BG noise µV 34.03 ± 0.18 (p1 33.71, p50 34.02, p99 34.39) yield ≤38.9: 100.00%
- SNDR20 dB 85.25 ± 0.16 (p1 84.86, p50 85.25, p99 85.63); yield ≥85: 93.73%
- Energy err % (static, uncal, 2 indep PGA ch + common BG) 1.168 ± 0.145 (p1 0.832, p50 1.168, p99 1.508); yield ≤0.5%: 0.00%; noise term 0.0026% rms/1s [105 formula]
- LDO vout V 2.4949 ± 0.0016 (p1 2.4912, p50 2.4948, p99 2.4986) (MC σ [M] tt27 + corner shift [E]); latch p=0.025 (2/80 [M], solver-sensitive)
- Comparator vos mV -0.082 ± 0.609 (p1 -1.489, p50 -0.078, p99 1.327) P(|vos|>1mV)=10.3%; kick diff-peak mV 0.084 ± 0.009 (p1 0.063, p50 0.084, p99 0.104) (no gates; excluded from SNDR/energy, see assumptions)
- **Joint yield (gain+asym+fold+SNDR+BG+energy): 0.00%** (Wilson95 [0.0, 0.02]%); incl LDO latch: 0.00%; joint excl. uncal-energy (calibration assumed): 92.41%

## PGA corner envelope (Gaussian fit, n=8/corner [M])

| corner | gain % mean±sd | gain yield | asym p99 % | asym yield | offset sd µV | fold nom µV |
|---|---|---|---|---|---|---|
| tt27 | 0.284±0.092 | 100.00% | 0.135 | 100.00% | 84 | 0.3359 |
| ss105 | 0.591±0.101 | 100.00% | 0.240 | 100.00% | 364 | 0.5076 |
| ssm40 | 0.785±0.065 | 100.00% | 0.272 | 100.00% | 94 | 0.3138 |
| ffm40 | -0.552±0.141 | 100.00% | 0.145 | 100.00% | 77 | 0.2521 |

## Sensitivities / what the synthesis cannot prove

- Fold bootstrap (resample 8 measured ss105 values, max 0.5484 µV) gives fold yield 100.0% — it hides the tail. Gaussian fit (mean 0.519, sd 0.021 µV) is the headline; with n=8 the sd itself is ±~27% (1σ), so fold yield is the dominant uncertainty, not a proven number.
- BG noise has **no measured MC distribution**: 106 core value is a single-corner point; only buffer [6.13,8.82] µV and fold-bound [0,3.22/3.44] µV ranges are sampled (uniform). BG-noise yield 100% therefore means '106 range passes', not silicon yield; ss105 SNDR yield <100% is driven by the sampled PGA fold tail, not BG spread. If core noise had lognormal CV 3/5/10% [U scenario], ss105 SNDR yield = 91.9%/89.2%/81.1% (p1 84.78 dB at 5%). Margin to 38.9 µV gate is only ~2.5 µV (6%) at tt27 worst range end.
- BG x1 (no averaging) ss105 sys-gain sd 0.103% vs x4 0.102%: trim err is negligible either way vs PGA centre/sd. +0.4 mV trim target shifts sys gain by -0.032 pp.
- BG trim gate empirical (max|err|≤1.824 mV, −40..105 °C): {'glob_tt': '64/64', 'mis_ss': '32/32', 'mis_ff': '31/32'} — ff 31/32 retained FAIL (seed721 −40 °C curvature); not folded into tt27/ss105 joint yield.
- Energy yield is uncalibrated and centre-dominated (PGA gain centre +0.28% tt27 / +0.59% ss105 per channel); 1-point calibration would remove most of it — calibration residual/drift is NOT modelled here and is owed. Asym/offset DC terms excluded from energy (AC product averages out over integer cycles; residual unproven).

## Assumptions / correlations ignored

1. Gaussian fits to small-n measured mean/sd (PGA n=8/corner; fold n=8 ss105 only, other corners nominal×ss105 CV [E]); tails beyond measured range are extrapolation.
2. Independence: PGA gain/asym/offset/fold mutually and vs BG/LDO/comparator; V/I PGA channels independent, BG common. Shared process/global corner correlation across blocks ignored (scenarios are corner-conditioned, not a population mix).
3. x4 BG: per-core independent trim averaging (sd/2) assumed — per-core trim interaction owed (105); BG noise cores independent (106 x4=x1/2).
4. Comparator offset/kick and PGA offset excluded from SNDR/energy (DC/transient, loop-shaped or calibratable in principle) — AFE-level proof owed; if unshaped, comp vos/8 ≈ 73 µVrms input-ref would dominate. LDO vout has no system gate modelled (supply sensitivity of PGA/BG unmeasured); only latch probability enters joint+LDO yield.
5. No layout/PEX, no ADC quantisation beyond other-noise 0.413 µV, no clock/charge-dump, fnoicor=1 as in 096/106, resistor Pelgrom scenario [U] inherited from 096.

## Verdict
AFE NOT closed, 0 fully qualified. Synthesis says gain/asym have large margin, tt27 SNDR passes (per-corner fold 0.336 µV; 106 budget froze ss105 fold 0.5076 µV for both corners = 85.17-85.22 dB tt27), ss105 SNDR yield is fold-tail limited (93.7%), energy is calibration-centre limited (joint excl. uncal-energy = calibration-assumed figure), and the binding yield risks are (a) PGA fold tail at ss105, (b) unmeasured BG-noise MC spread vs 6% gate margin, (c) LDO latch 2.5% harness rate, (d) ff BG trim 31/32. Next: fold MC n↑ at ss105, BG noise vs mismatch MC, calibration-residual model, then transistor-level AFE PVT/MC.

