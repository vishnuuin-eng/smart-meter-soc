# Smart meter analog gate register (5ax, 2026-12-19/20)
| gate | status | evidence |
|---|---|---|
| OTA systematic offset | PASS | 5m, ~0 mV tt/ss/ff |
| OTA random offset sigma | PASS (measured 1.23mV) | 5aw transistor MC N=400 |
| Comparator offset | PASS (0.72mV) | 5aw probit |
| Integrator coeff/offset | PASS | 5aw sigma 0.23% |
| Modulator DC density tt/ss/ff | PASS | 5o/5v/5aw |
| 3ch AFE DC + power 4.77mW tt | PASS | 5ap |
| SNDR>=85dB/500Hz as-built | FAIL | 5av/5aw/5ax: spec 4.9% trials |
| SNDR measurement method | PASS | 5ax audit, coherent FFT validated |
| Static offset fixes (AZ/trim/pair) for SNDR | FAIL (rejected) | 5ax M=512 |
| Chopping for SNDR | UNKNOWN | behavioural PASS to baseline (~55% spec); transistor ripple/injection unverified |
| Energy accuracy with HPF | PASS | P err sd 0.0003% 5av/5aw |
| DC accuracy (offset 1:1, HPF removes) | PASS | 5ax audit D |
| Silicon mismatch qualification | UNKNOWN | PDK Pelgrom unvalidated by us |
| Analog layout first block DRC/extraction | PASS | 5ax cap array, DRC 0 |
| Analog LVS/PEX/post-layout sim | BLOCKED | no ports/routing yet |
| Full-chip analog layout | BLOCKED | awaiting ADC electrical baseline approval |
| SRAM macro PDN (edge-tab vias) | PASS | 5ay: 146 VDD + 144 VSS vias/macro, iterms on net |
| Core grid to DVDD/DVSS pad tie | FAIL | 5ay: grid island; ring trimmed to 94.6um stub, power_pads next |
| DRT convergence | UNKNOWN | old netlist obsolete (no droop/PDN tie); rerun after pad tie |
Decision needed from Vishnuu: (A) re-spec SNDR to energy-accuracy
criteria (HPF mandatory) -- recommended; or (B) approve chopping +
loop redesign to chase guaranteed SNDR>=85dB/500Hz. SMIC180/AEIC
Sprint 13 untouched; no AEIC qualification claimed from GF180 results.
PPA: die 3.3x3.3mm, logic ~1.03mm2, SRAM 3.109mm2, AFE keepout
0.33mm2, AFE 4.77mW tt -- unchanged this step.
