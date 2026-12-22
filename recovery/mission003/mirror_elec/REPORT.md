# MISSION003 Slice B — GF180 NMOS Current Mirror (prelayout, research only)

Simple (non-cascode) NMOS mirror, `nfet_03v3`, GF180MCU PDK already on machine
(`~/workspace/pdk/gf180mcuD/libs.tech/ngspice/{design,sm141064}.ngspice`, same as
recovery/mission + cp008 decks), ngspice-42 (`~/workspace/tools/ngspice/bin/ngspice`).
No download/install, no push, no edits outside this directory.

**Targets (not relaxed):** VDD 3.3 V, Iref 100 µA, Iout 100 µA @ Vout 1.65 V,
|err| ≤ 2 % main / ≤ 2.5 % holdouts, Rout ≥ 500 kΩ, Vov = Vgs−Vth ≤ 300 mV.
Err = Iout/(ratio·Iref) − 1 (systematic λ error, Vds,out=1.65 ≠ Vds,ref=Vgs).

**Budget:** 115 / 120 ngspice invocations (incl. 3 pre-probes), 495 OP points.
Per-deck log in `data/results.json` + `data/results_phase2.json`; all decks in `decks/`,
raw logs in `data/*.log`. Failures preserved below, not deleted.

## Characterization (W=10 µm, Vds=1.65 V, Vgs 0.55–1.25 V; `data/characterization.csv`)

LUT sizing point at Vov=250 mV (`data/sizing_pareto.csv`, also Vov 200/300 mV rows):

| L µm | Id/W µA/µm | gm/Id 1/V | λ=gds/Id 1/V | Wreq(100µA) µm | Rout pred kΩ | err pred % | pair area µm² |
|---|---|---|---|---|---|---|---|
| 0.5 | 11.48 | 6.31 | 0.0410 | 8.7 | 244 | 2.82 | 9 |
| 1.0 | 5.39 | 6.70 | 0.0189 | 18.6 | 529 | 1.34 | 37 |
| 1.5 | 3.44 | 6.81 | 0.0150 | 29.1 | 668 | 1.08 | 87 |
| 2.0 | 2.48 | 6.87 | 0.0127 | 40.3 | 788 | 0.93 | 161 |
| 3.0 | 1.58 | 6.94 | 0.0102 | 63.2 | 983 | 0.75 | 379 |
| 4.0 | 1.16 | 6.97 | 0.0088 | 86.2 | 1135 | 0.65 | 690 |
| 6.0 | 0.75 | 7.01 | 0.0074 | 132.7 | 1355 | 0.55 | 1592 |
| 8.0 | 0.56 | 7.03 | 0.0066 | 179.2 | 1506 | 0.50 | 2868 |

Vth ≈ 0.71 V (L0.5) → 0.65 V (L8); Vdsat ≈ 180–260 mV over this table.
W-scaling (L2, Vgs 0.95): Id/W = 2.963 (W5) vs 3.016 µA/µm (W20=W40, fingers ≤10 µm)
— narrow-finger penalty ≈1.7 %, fingered scaling exact.
**Equation vs LUT:** square-law with single kn′ (from L2/Vov250, kn′≈155 µA/V²)
mis-sizes W by +10.6 % (L0.5) … −9.1 % (L8) vs LUT — equation alone insufficient;
LUT sizing used for candidates (predicted err/Rout within ~0.15 %/2 % of measured).

## Candidates (tt, Vov_t=250 mV, DC sweep Vout 0.1–3.3 V) — Pareto

| Cand | Wtot (NF×Wf) | Iout µA | err % | Vov mV | Rout gds / deriv±10,25,50,100mV kΩ | compliance* V | verdict tt |
|---|---|---|---|---|---|---|---|
| C_L0.5 | 8.5 (1×8.5) | 103.13 | +3.13 | 259 | 240 / 238–240 | 1.19 | **FAIL err, Rout** |
| C_L1 | 18.5 (2×9.25) | 101.48 | +1.48 | 254 | 523 / 513–526 | 0.74 | pass tt only |
| C_L1.5 | 29 (3×9.67) | 101.18 | +1.18 | 253 | 662 / 658–667 | 0.56 | pass tt |
| C_L2 | 40.5 (5×8.1) | 101.02 | +1.02 | 253 | 778 / 769–781 | 0.44 | pass tt |
| C_L3 | 63 (7×9) | 100.82 | +0.82 | 253 | 977 / 952–980 | 0.32 | pass tt |
| C_L4 | 86 (9×9.56) | 100.71 | +0.71 | 252 | 1130 / 1111–1136 | 0.29 | pass tt |

\*lowest Vout with Iout ≥98 % of Iout@1.65 V (interp). Derivative Rout agrees with
1/gds within ~2 % at all perturbation sizes — extraction cross-validated.

**Preserved env failures (run 1):** C_L1 Rout@−40 °C = 449 kΩ **FAIL**, Vov@125 °C =
319 mV **FAIL**; C_L1.5 Vov@125 °C = 320 mV **FAIL** (Vth falls faster than Vgs).
Corners tt/ss/ff err ≤1.82 % and Rout ≥507 kΩ for both. → Vov must be targeted
≈220 mV at 27 °C to hold ≤300 mV at 125 °C; L≥1.5 for Rout@−40 °C.

## Chosen (robust): R_L2 — Wtot=50 µm (NF=5 × Wf=10 µm), L=2 µm, both devices

Pair gate area 200 µm². tt: Iout 101.13 µA, **err +1.13 %**, Vgs 0.892 V, Vth 0.669 V,
**Vov 223 mV**, Vdsat 212 mV, gm/Id 7.58 /V, **Rout 723 kΩ** (deriv 719–741 kΩ for
±10–100 mV), compliance(98 %) 0.47 V. Sweep: 98.43 µA@0.3 V, 100.01@0.9 V (≈Vgs,
ratio exact), 101.62@2.0 V, 107.71@3.3 V (finite Rout, +7.7 % at rail).
Runner R_L1.5 (W36.5, NF4×9.125, L1.5, pair 110 µm²): err +1.33 %, Vov 222 mV,
Rout 609 kΩ tt — smaller but less Rout/mismatch margin; env not run (budget).

Env for chosen (all pass err≤2 %, Rout≥500 kΩ, Vov≤300 mV):

| cond | err % | Vov mV | Rout kΩ |
|---|---|---|---|
| ss / ff | +0.92 / +1.37 | 233 / 213 | 742 / 706 |
| −40 / 85 / 125 °C | +1.27 / +1.07 / +1.03 | 182 / 258 / 282 | 610 / 812 / 868 |
| Vdd 3.0/3.6, ideal Iref | +1.13 / +1.13 | — | — (mirror isolated) |
| Vdd 3.0/3.6, Rref=24.08 kΩ | ratio err +1.21 / +1.07 (Iref 88.2/111.8 µA) | — | — |

Supply sensitivity is in the reference generator, not the mirror ratio.

**Mismatch** (model supports it: `sw_stat_mismatch=1`, global off; unseeded agauss,
samples in results JSON): chosen n=12, mean 100.89 µA, **σ=0.74 %**, min/max
99.79/102.22 µA. C_L1 (n=30): σ=1.55 %. Caveat: systematic +1.13 % λ err consumes
over half the 2 % budget, so mean+~1.2σ already crosses 2 % — per-die err ≤2 % is
**not** guaranteed by this simple mirror. Fixes (not in scope/budget): longer L
(L3/L4 tt err 0.82/0.71 %, larger WL → smaller σ), cascode, or trim. Small-n σ.

## Learning holdouts (err ≤2.5 %, Vov ≤300 mV, Rout ≥500 kΩ at actual Iout)

Knowledge v1 = scale chosen unit; v2 = pick L from λ(L) table for Rout at Iout.
Conventional = executed blind trial loop (start L1/W20-unit, adjust W by (Vov/250)²,
step L up if Rout fails; cap 8 trials) — my defined baseline, not a human expert.

| Holdout | Knowledge (decks, err, Rout) | Conventional (decks, final err, Rout) |
|---|---|---|
| H1 50µA 1:1 | v1: 1 deck, +1.48 %, 1046 kΩ PASS; v2 L2 W25/25: +1.14 %, 1446 kΩ PASS | 1 deck, +1.54 %, 1019 kΩ PASS |
| H2 100µA 1:2 (200µA) | v1: 1 deck, +1.48 %, 262 kΩ **FAIL Rout**; v2 L6 W165/330 (NF17/33): +0.71 %, Vov222, 621 kΩ PASS (2 decks total) | 7 decks, +0.63 %, 609 kΩ PASS |
| H3 100µA 1:4 (400µA) | v1: +1.48 %, 131 kΩ **FAIL**; v2 L8 W228/912 (NF23/92): +0.60 %, Vov219, 342 kΩ **FAIL Rout** (2 decks) | 8 decks (cap), +0.40 %, Vov359, 426 kΩ **FAIL** |

**H3 Rout≥500 kΩ @400 µA is infeasible for a simple mirror** in characterized range:
λmin≈0.0066/V (L8) ⇒ Rout,max≈1/(λ·400µA)≈379 kΩ. Needs cascode — target not relaxed,
failure preserved. Err/Vov pass in all holdouts.
**Honest learning accounting:** marginal decks after characterization favour knowledge
(1–2 vs 1/7/8), but characterization cost 11 decks/165 OP shared across main+holdouts;
charged fully to 3 holdouts there is no net saving in this small sample. H1 shows no
advantage at all. No general learning claim.

## Files
`run_all.py`, `run_phase2.py`, `REPORT.md`, `decks/*.spice` (112),
`data/characterization.csv`, `data/sizing_pareto.csv`, `data/results.json`,
`data/results_phase2.json`, `data/*.log`. Prelayout only — no layout/PEX/DRC/LVS claim.
