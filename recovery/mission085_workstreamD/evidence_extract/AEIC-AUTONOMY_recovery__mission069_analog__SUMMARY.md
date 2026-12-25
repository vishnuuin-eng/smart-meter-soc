# Mission069-B — Parallel AFE analog fixes (GF180, ≤105 °C gates, production HOLD)
2026-12-25. Owner direction: parallel AFE + 8 KB overlay, 1.5 mm² AFE keepout trial.
New measured work: 82 ngspice-42 decks (28 OTA .noise, 54 PGA chopped tran),
`scripts/run069.py`+`run069b.py`, `results/results069.json`+`results069b.json`,
decks/logs/raw local (raw 250 MB, regenerable/prune candidate). No production
change, no push/zip. Labels: [M] measured here, [E] estimate/arithmetic, [U] unqualified.

## 1. Parallel compact area ledger vs 1.5 mm² — fits only with compaction [E on 063/064 evidence]
| Variant | µm² | margin vs 1.5M | +15% guard/route [E] margin |
|---|---:|---:|---:|
| Drawn sparse 3-ch (063, only drawn evidence) | 1,564,349 | **−64,349 FAIL** | −299,001 |
| Baseline drawn MOS + compact passives (063) | 1,273,599 | +226,401 (15.1%) | +35,361 |
| Baseline + compact MOS redesign (064-0b) | 687,426 | +812,574 | +709,460 |
| CCIA parallel (064) | 513,426 | +986,574 | +909,560 |
| CT ΣΔ parallel (064) | 439,926 | +1,060,074 | +994,085 |
| Cap-share parallel (064) | 406,926 | +1,093,074 | +1,032,035 |
Honesty: every fit above drawn-sparse assumes compact passive pitch
(769.5 µm²/pF) and/or compact-MOS allowances (aux 86k→25k/ch, driver
65k→20k) that are **not drawn**; missing passives (LPF/bucket/Vcm/BG/LDO caps)
make 063 a lower bound. Shared bias/BG/LDO already counted once (~119k [E]).
Headroom spend [E]: input-W×4 allowance (3× core growth) 107,490 µm²/3ch,
Cs 2→8 pF 13,851, LPF 31.8 pF/ch 73,410 — all fit inside even the
drawn-MOS+compact-passive margin, none fits drawn-sparse. **Area is no longer
the binding constraint if passive compaction is drawn; drawn fit remains
unproven (no parallel floorplan/DRC/LVS/PEX in this slice).**

## 2. Noise / flicker / 20 mV
### OTA follower .noise, input-pair scaling [M] (pga_core, CM1.65, Cl3p, 1–500 Hz µVrms)
| Variant | ss105 f0 | ss105 f1 | tt27 f1 | 10 kHz nV/√Hz ss105 f1 |
|---|---:|---:|---:|---:|
| base m24 W10/L2 | 3.325 | 11.076 | 9.816 | 48.6 |
| **inW2 m48** | **2.397 (−28%)** | **7.915 (−29%)** | 6.956 | 39.0 |
| **inW4 m96** | **1.859 (−44%)** | **6.048 (−45%)** | 5.267 | 33.8 |
| inL2 L4 | 3.967 worse | 13.051 worse | 11.612 | 60.3 |
| inWL4 m48/L4 | 2.801 | 9.174 | 8.175 | 45.9 |
| ks1.10 bias | 3.374 worse | 11.228 worse | 9.971 | 48.9 |
| inWL4+foldL2 | 10.722 FAIL | 36.629 FAIL | 33.610 | 109.8 (Idd 217→170 µA, bias collapse) |
**Widening input W at fixed L/bias is the lever (gm↑), lengthening L alone
hurts (gm↓ dominates flicker WL), ks1.10 confirms 066 (+noise).** inW4 costs
gate cap ×4: UGB/settling/input-loading/offset-MC re-verify owed [U]; area
allowance §1 covers it. This is follower OTA noise, not ADC SNDR.
### SNDR20 including ADC own noise [E] — PGA-only 87.4 dB does NOT close system
062 anchors ss125: ADC total f1 18.80 µV (77.57 dB @201 mV), f0 6.42 µV
(86.91 dB) incl. 3.25 µV non-flicker floor. With PGA×8 LPF estimate
0.602 µV in-ref (045 ss105): total 20 mV noise = sqrt(0.602²+(ADC/8)²).
Chop residual r=1/0.4/0.3/0.2/0 → SNDR20 **75.3/80.5/81.4/82.2/83.0 dB, all
FAIL vs 85** (budget 0.795 µV; ADC allowance only 4.15 µV at ADC input).
Even perfect flicker chop (r=0) fails via ADC f0 noise/8. Closure needs
combined: inW2/W4 OTA (−29/−45% OTA noise [M] above, ADC-level benefit [E]
unproven in loop), larger Cs (kT/C), integrator chop tran-noise proof, and/or
higher PGA gain — none qualified here. **Flicker f1 and 20 mV FAILs retained;
parallel headroom makes the fix affordable, not done.** Tran-noise/PSS of
chopped integrator still NOT_RUN (exact blocker: no reusable chopped-integrator
tran-noise deck in tree; building+validating one exceeded this bounded slice).

## 3. PGA dynamic gain — smaller chop switches [M] (045 decks, period-mean, ±20 mV)
| Variant (input/branch switch W µm) | ss105 err%/asym% | ff−40 err%/asym% | ripple pp mV ss/ff |
|---|---|---|---|
| base 2.0/3.0 (reproduces 045) | −1.73/1.21 | −3.96/2.63 | 42.4/55.6 |
| swi1 1.0/3.0 | −1.05/0.48 | −3.10/1.79 | 35.8/50.9 |
| swi05_swm15 0.5/1.5 | −0.65/0.17 | −2.13/0.98 | 31.2/48.8 |
| **swi03_swm10 0.3/1.0** | **−0.67/0.09** | **−1.62/0.61** | 27.1/46.6 |
| swm15 only 2.0/1.5 | −1.67/1.21 | −3.80/2.54 | — |
| chbr 1.6→1.2 V | −2.00/1.13 worse | −3.94/2.61 | — |
Input-switch charge injection is the dominant term (branch-only and
branch-swing variants falsified as fixes). **swi03_swm10 cuts gain err
~2.5× and asymmetry ~4–13× at same Idd (0.326–0.329 mA/ch)**; THD [E] from
045 asym→THD scaling ~0.45%→~0.15% ff−40, not measured. Still FAIL vs exact
gain (per-die cal still mandatory, residual spread ss↔ff 0.95% [M] vs base
2.23%); Ron↑ effects on offset-MC/noise/PSRR/settling/SC-LPF interaction and
min-W DRC/matching [U]. Next: sine THD + MC + noise on swi03_swm10, then
SC-held/LPF re-qual.

## 4. BG trim — 068 partial completed analytically [M data, E sweep]
068 transistor const-DAC + ratio curvature, MC n=30/corner, gate
≤1.824 mV & ≤25 ppm/K: untrim 3/1/1 of 30 (tt/ss/ff); **const trim
28/21/12 of 30** (ff 3 no-OP seeds count FAIL; V27 σ 9.4→0.44–0.53 mV,
LSB 0.281 mV, codes 45–217 in range); two-point const+PTAT **30/30/26 of
30** (ff 4 no-OP FAIL; PTAT actuator in 068 is behavioral α·|ibp|,
k range −31…+33 µV/K — transistor PTAT DAC still owed).
Slope-recenter sweep on const-trim seeds [E]: global shift −6…+6 µV/K moves
total 55–63/87 vs 61/87 at 0 — **no design-centering fixes const trim**
(ss and ff slopes oppose; +5 µV/K: tt29/ss14/ff20). Verdict: const-only
trim FAIL retained (~70% pooled), two-point architecture is the path;
blockers are transistor PTAT actuator + ff no-OP root cause (seeds
114–120, OP convergence [U]) + chopped-core MC (068c not run to verdict).

## Retained FAIL / next
Drawn-sparse area; flicker f1; SNDR20 system (incl. ADC); PGA exact gain/THD
(unmeasured THD); BG const-trim yield + ff no-OP; post-layout settling;
tran-noise qualifications; drawn parallel layout/DRC/LVS/PEX. No block
closed, production HOLD. Priority: (1) inW4+swi03 PGA/OTA re-qual
(UGB/MC/noise/THD), (2) chopped-integrator tran-noise + Cs sizing vs
4.15 µV ADC allowance, (3) BG transistor PTAT DAC + ff OP debug,
(4) compact passive + parallel floorplan draw to convert §1 [E]→[M].
