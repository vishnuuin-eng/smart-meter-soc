# Candidate C FF Settling — Bounded Iteration Report

**Verdict: PASS (bounded, experimental) — C-fixed F5 passes every CP008
acceptance row plus declared stress rows; OWNER_APPROVAL_REQUIRED for
adoption. NOT adopted, NOT freeze/signoff, nothing pushed.**
B (candB) remains fallback. 85 dB SNDR preserved; fnoicor=1 FAIL and
20 mV FAIL retained for all candidates including F5 (see table).
Search budget: **165 / 200 solver evaluations, ~35 min wall** (limit
200 evals or 2 h). Independent ngspice verification matrix (not solver
evaluations) decides; optimizer/model did not certify its own output.

## C-fixed candidate F5 (vs C, vs B)
Win/Lin 130/1.8, fold 110/7.9 (unchanged from C); **mirror reverted to
A/B sizing Wmsrc 20→30/2, Wmcasc 190→120/4; bias replica resistor
Rnb 111k→140k** (nb_cascn tt 1.968→1.624 V). Tail 80/2, ncasc 40/4,
bias fold ref 22/7.9 unchanged. Decks:
`ota_fc_v3_aeic_cfix_f5_exp.spice`, `bias_gen_aeic_cfix_f5_exp.spice`.
Minimal-change alternate **F2** = mirror revert only (Rnb 111k):
passes the original CP008 matrix, fails declared stress rows
(ff+125 °C, V3.6) exactly as B does. F5 is recommended if the owner
accepts a shared bias_gen resistor change; F2 if not.

Headline (tt unless noted, measured ngspice / estimated SNDR):
SC dx err ff **596→11 µV** (limit 500; B 432), tt/ss/T125 11/11/13,
ff+125 °C 138 (B 912, C 926), V3.6 typ 26 (B 1907, C 1867);
SNDR 201 mV fnoicor0 tt/ss/ff 88.11/87.61/88.55 dB (32/32 each);
PM tt/ss/ff 31.0/30.5/29.1° (≥28; B 29.1/30.7/29.4);
flicker ND 4.717 µV (B 4.761, C 4.775), ew 13.22 nV/√Hz;
power 0.5123 mW/OTA (B 0.5140); gate area OTA+bias **4474 µm²**
(B 6240, −28%; C 4994, −10%; resistor area excluded, Rnb +26% value);
offset σ 0.565/0.623/0.585 mV tt/ss/ff; follower 100 ppm 178/166/174 ns tt/ss/ff.

## Mechanism (investigated before resizing)
The "FF settling failure" is **not a dynamic settling tail**:
1. Waveform: output rings (overshoot ≈+32/−58 mV at 80 ns) and is
   within ~50 µV of its final value by ~320 ns of the 530 ns phi2
   window (C ff). Slew/GBW/PM are not limiting (C GBW 24.6 MHz ff,
   PM 32.5°, both better than B). Follower 100 ppm 159 ns ff.
2. Extending phi2 2×/4× does not reduce the error (596→596→608 µV);
   halving it reduces it (338 µV, ringing tail partially cancelling).
   The error is quasi-static charge-transfer error at the sampled
   operating point, asymmetric: up-step −225 µV, down-step −596 µV.
3. Output common level in the cycling harness sits low (C ff
   1.520/1.321 V). At the low level nd2≈1.265 V, so NMOS cascode
   mnc2 has Vds≈56 mV ≪ Vdsat≈121 mV — triode, Rout/gain collapse:
   measured gain vs Vout (ff, C) 69.7 dB @1.65 V → 57.0 @1.32 →
   54.9 @1.25 (A 52.5, B 55.9 @1.32; tt gain stays ≈69–74 dB @1.32,
   hence tt/ss pass). nb_cascn≈1.97 V is set by nb=VDD−I·Rnb
   (I≈12 µA forced by replica mirror), so it tracks VDD: at V3.6
   nb≈2.27 V and SC error explodes for **all** candidates
   (A 2453, B 1907, C 1867 µV — pre-existing bias-topology flaw,
   outside CP008 matrix which had no SC V3.6 row).
4. Bias-node movement contributes: stiffening nb_cascn alone
   596→456 µV; stiffening all bias nodes shifts output CM up
   ≈190 mV and error →5 µV. Cl 1→5 pF: 596→132 µV (CM shift);
   Cs/Cd/Cf ×2: →78 µV; ×0.5: →2836 µV (summing-node parasitic
   Cp≈input Cgg 733 fF vs Cf). Compensation/load per se is not
   the root cause; operating-point headroom is.
5. Device OP (ff, C): branch 12.37 µA, input 47.9, fold 60.2 µA
   (bias distribution correct); gm_in 436, gm_fold 445,
   gm_ncasc 151, gm_mcasc 158, gm_msrc 84 µS; Cgg mcasc 2.26 pF
   (B 1.48), fold 2.69 (B 4.79), input 0.76 (B 0.78) pF.
   nd-node pole ≈42 MHz est.; mirror na-node is a pole-zero
   doublet (Cgg≈4.5 pF total) — PM nevertheless passes.
   Cascode Rout estimate ≫ servo-loaded measured gain (L-servo
   100 H loads Rout at 10 kHz; 69 dB is a harness floor, CP008
   Rout-scale 0.01 already declared).
6. Causal ablations (SC ff, counted): mcasc 190→120 alone
   596→358 µV (msrc 20→30 alone: 593, no effect); mirrorA 359;
   input 130→110: 250; mbncs 40→80: 500; ncasc 40→80: 786
   (worse — nb-node coupling cap); fold→B: 622; input→A: 640;
   Rnb 111→150k alone: 118/−11 µV; ideal nb_cascn −100 mV: 49,
   +100 mV: 1126 µV. Two independent levers: mirror-cascode
   gate-cap charge coupling (CM drift) and nb_cascn headroom.

## Search (165/200 evaluations, counted)
12 ablation decks + 60 AEIC router evaluations + 5 AEIC model points
+ 40 shortlist decks + 24 stress decks (F2/F3/F3b) + 24 Rnb-sweep
decks = **165**. Diagnostic decks on existing A/B/C and the final
verification matrix are not solver evaluations (ledger in
`metrics.json`).
- AEIC router: CP008 equation-registry + GF180 LUT model and
  rd005_solver_router, specs preserved, one declared added proxy
  margin Wmcasc≤150 µm (ablation evidence), budget 60, start C →
  **ABSTAINED_UNVERIFIED (budget exhausted)**. Model limitation
  found: model PM (fp2=gm_mcasc/2π·1.15 pF fixed-cap) and
  na−nd1 margins penalize mcasc shrink (model PM 30.2→25.3° at
  mcasc120) while ngspice PM stays ≥28.3° — model must not be
  used to certify this direction; ngspice shortlist decided.
- Shortlist: F1 mcasc120 (SC ff 358, PM ff 28.3 thin, na−nd1 ss
  46 mV thin), F2 mirrorA (359, PM 31.7/29.4/33.4, na−nd1 ss 64),
  F3 F2+R130k (SC ≤116 all incl ff+125, V3.6 typ 429),
  F4 msrc30/mcasc150 (404). Rnb sweep: R140k (F5) all stress
  ≤210 µV; R150k (F6) similar but nd1 ss 0.63 V (fold margin
  thinner) — F5 selected, search stopped with 35 evals spare.

## Independent verification (identical conditions A/B/C/F2/F5)
Fresh decks, CP008 compare_abc methods/matrix (noise tt/ss/ff×
fnoicor0/1+T−40/85/125+V3.0/3.6; AC tt/ss/ff+T/V; SC tt/ss/ff+
T125/T−40/V3.0; follower tt/ss/ff; mismatch MC N=200/100/100
par=m; ND budget + CP004 behavioural SNDR M=32 seed 20261224,
201/20 mV) plus declared stress SC rows (ff+125 °C, V3.6 typ/ff).
A/B/C reproduce CP008 numbers exactly (e.g. flicker ND
13.092/4.761/4.775 µV, SC ff 370/432/596 µV, PM as CP008).
Mismatch MC is unseeded agauss (fresh draws; σ SE ≈5% @N=200).

| metric (tt unless noted) | A base | B candB | C AEIC | F2 mirrorA | **F5 C-fixed** |
|---|---|---|---|---|---|
| SNDR 201mV f0 tt/ss/ff dB (pass/32) | 80.53 (0/32) / 79.93 (0/32) / 81.03 (0/32) | 87.80 (32/32) / 87.31 (30/32) / 88.28 (32/32) | 88.00 (32/32) / 87.52 (31/32) / 88.39 (32/32) | 88.14 (32/32) / 87.65 (32/32) / 88.44 (32/32) | 88.11 (32/32) / 87.61 (32/32) / 88.55 (32/32) |
| SNDR 201mV f1 tt dB | 70.28 (0/32) FAIL | 78.86 (0/32) FAIL | 78.83 (0/32) FAIL | 78.89 (0/32) FAIL | 78.94 (0/32) FAIL |
| SNDR 20mV tt f0 dB | 60.47 (0/32) FAIL | 67.71 (0/32) FAIL | 67.95 (0/32) FAIL | 67.91 (0/32) FAIL | 67.90 (0/32) FAIL |
| SNDR T125/T-40/V3.0 dB | 80.03 (0/32) / 80.83 (0/32) / 80.43 (0/32) | 87.06 (29/32) / 88.37 (32/32) / 87.80 (32/32) | 87.19 (30/32) / 88.69 (32/32) / 87.87 (32/32) | 87.26 (30/32) / 88.61 (32/32) / 87.95 (32/32) | 87.34 (31/32) / 88.58 (32/32) / 87.96 (32/32) |
| Flicker ND uV f0/f1 tt | 13.092 / 43.29 | 4.761 / 16.03 | 4.775 / 16.09 | 4.719 / 15.92 | 4.717 / 15.92 |
| ew nV/rtHz tt | 15.67 | 15.17 | 13.40 | 13.25 | 13.22 |
| ND total uV (analytic SNDR201) | 13.569 (80.40) | 5.910 (87.62) | 5.790 (87.80) | 5.734 (87.88) | 5.730 (87.89) |
| Gain dB tt/ss/ff | 69.15/68.94/69.36 | 69.13/68.93/69.32 | 69.55/69.39/69.71 | 69.49/69.31/69.66 | 69.47/69.32/69.63 |
| GBW MHz tt/ss/ff | 23.92/23.84/24.81 | 23.32/23.25/24.17 | 23.74/23.52/24.63 | 25.04/24.86/25.93 | 24.97/24.07/25.95 |
| PM deg tt/ss/ff | 33.4/34.6/33.3 | 29.1/30.7/29.4 | 32.4/33.6/32.5 | 31.7/33.4/29.4 | 31.0/30.5/29.1 |
| Offset sigma mV tt/ss/ff (MC) | 1.282/1.286/1.309 | 0.569/0.548/0.556 | 0.556/0.565/0.522 | 0.608/0.535/0.581 | 0.565/0.623/0.585 |
| SC dx err uV tt/ss/ff | 90/175/370 | 100/103/432 | 118/111/596 | 63/86/359 | 11/11/11 |
| SC dx err uV T125/T-40/V3.0 | 476/69/6 | 433/19/9 | 457/21/8 | 360/80/8 | 13/11/9 |
| SC stress uV ff+T125/V3.6/ff+V3.6 | 1090/2453/2623 | 912/1907/2134 | 926/1867/2075 | 844/1796/2028 | 138/26/210 |
| Follower 100ppm ns tt/ss/ff | 165/146/163 | 190/148/188 | 162/151/159 | 161/142/173 | 178/166/174 |
| Power mW/OTA tt | 0.5154 | 0.5140 | 0.5134 | 0.5134 | 0.5123 |
| Gate area OTA+bias um2 | 2640 | 6240 | 4994 | 4474 | 4474 |
| na-nd1 ss mV | 63 | 64 | 58 | 64 | 366 |
| nb_cascn tt V | 1.966 | 1.967 | 1.968 | 1.968 | 1.624 |

## PASS / FAIL / BLOCKED
- **PASS (F5):** SC dx err ≤500 µV every matrix+stress row
  (max stress 210 µV ff+V3.6; ff+125 °C 138 µV — corrected Day2); SNDR 201 mV fnoicor0 ≥85 dB tt/ss/ff/T/V;
  PM ≥28° tt/ss/ff; gain/GBW; flicker/ew better than B; power
  ≤B; area −28% vs B; follower settling; offset σ ≤ B-class;
  na−nd1 ss headroom 366 mV (thin-headroom defect retired for F5).
- **FAIL retained:** fnoicor=1 SNDR all candidates (≈79 dB);
  20 mV SNDR all (≈68 dB); A SNDR fnoicor0; F2/B/C stress rows
  ff+125 °C and V3.6 SC; AEIC router abstention at budget 60;
  model PM/headroom margins in mcasc-shrink direction.
- **BLOCKED / owner decisions:** adoption of F5 (shared bias_gen
  Rnb 111→140k affects all six AFE OTAs using bias_gen; bandgap
  servo bias_gen_lp untouched — Int2/comparator OTA operating
  points not re-verified here); resistor absolute tolerance/TC
  (nb=VDD−I·Rnb: ±20% R ⇒ ∓336 mV nb shift at R140k — nominal-R
  stress pass is not a tolerance pass; a regulated nb_cascn bias
  is the production fix, out of bounded scope); OTA layout/PEX
  (gate-area only, resistor area uncounted); silicon correlation,
  fnoicor percentile, AEIC G0/qualification, RD-012 HOLD — all
  unchanged. No signoff/freeze/tapeout claim. Nothing pushed.

## Files
`REPORT.md`, `metrics.json` (ledger + headline), `verify_results.json`,
`diag1/diag2/ablation/router/shortlist/stress/rnb_sweep_results.json`,
`op_devices.json`, F5/F2 spice decks, `scripts/` (harness, diag1,
diag2, ablation, router_run, shortlist, stress, rnb_sweep, verify),
`decks/`, `logs/`.

Note: decks/*.raw waveforms deleted after metric extraction (289 MB, regenerable from decks/ + scripts/); all metrics in JSON.
