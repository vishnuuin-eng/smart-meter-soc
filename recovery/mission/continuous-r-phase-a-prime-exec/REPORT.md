# R Phase A′ — cap12 campaign report: **FAIL (F6), stopped at 8/12**

Owner approved cap12 only; **Phase B147 HOLD unchanged** (separate fresh decision; A′ FAIL ⇒ Phase B not authorised on this evidence either). No push/commit (parent handles). Raw decks/logs local in this directory, not for push.

## Verdict

- **A′ FAIL** — stopping gate **F6**: F5_hot midpoint at d=0.5 mV measured **63.065 µV** vs predicted 15.655 µV, accept 7.827–31.310 µV (ratio to prediction 4.028×; essentially unchanged from the d=1 mV archived 62.619 µV instead of scaling ×¼). Quadratic midpoint model **rejected, STOP** per pre-registered rule. No post-hoc fence/threshold change, no result retry.
- Campaign stopped after the F5_hot pair (4th pair). **F5_tt ±1 mV holdout NOT run.**
- **Spent 8/12** (planned 8, contingency 0); **expired unspent 4** (2 holdout + 2 contingency), no carry-over. Every invocation pre-incremented in `ledger.json`; no version probes.
- All other determinable gates on the 4 run rows passed (F1, F4, F5; F2/F3/E_comb on gated C05 tt/cold). candB_tt/F5_hot known pooled-fence failures remain object of study, not new FAILs (see below).
- Retained: B v2 Phase A FAIL 27/177 permanent, no budget carry-over; adoption/architecture/freeze HOLD; F5 preferred research, candB fallback; fnoicor=1, 20 mV, tt σ 0.720>0.70 mV FAILs retained; Q/D limits 500/500 µV unchanged.
- PPA unchanged (as tasked): die 3.3×3.3 mm, logic 1.037, SRAM 3.109, AFE 4.77 mW, FW 14718 B — no RTL/layout/firmware change in this campaign.

## Method / frozen definitions

- Decks: bv2.py `sc_body`/bias/`VAR`/`CORNERS` verbatim via harness2, only Vinj values (±0.5 mV) and deck name/write path changed; 0-ngspice self-check diffed every new body vs its archived counterpart (only title/comment/Vinj/Xota/write lines differ). Archived bv2 + triple-exec manifests hash-verified (87+87 files, 0 mismatches) before spend; base e_long (Vinj=0) from bv2 `phaseA_reused`, identical vs triple-exec `phase1_sc *_a10` for all rows incl. F5_tt.
- e_j=(|dx_j|−0.2·amp) µV, amp=1, steps dx[3:] (8), parity s_j=+1 even/−1 odd, e_long at phi2+2500 ns. K_j=s_j·(e(+d)−e(−d))/(2d) µV/mV (d=0.5 ⇒ /1 mV); m_j=(e(+d)+e(−d))/2−e_base_j, m_max=max|m_j|.
- F1 within-parity range ≤5% each parity: (max−min)/parity-mean of K_j[0::2], K_j[1::2] (offline9 `rng_pct` verbatim).
- F2 |K_ev−K_od|/2·Vos_gate ≤50 µV and F3 m_max·(Vos_gate/d)² ≤50 µV, gated C05 tt (Vos_gate 1.494 mV; exact 1.493502) / cold (2.257 mV; exact 2.256561), d=0.5 mV.
- F5 shifted-Q ≤50 µV: q_shift_j(v)=e_j(v)−s_j·K_arch_row·(Vos_fol+v), Q_shift(v)=max|q_shift|, Q_base=max|e_base_j−s_j·K_arch_row·Vos_fol| (=archived Q_direct_Kmeas), metric=max_v|Q_shift(v)−Q_base|, K_arch_row = archived ±1 mV K_row. Parity-K and archived corner-median-K dual-reported in results.json.
- E_comb(Vos_gate)=max_j|K_j−K_used|·Vos_gate + m_max·(Vos_gate/d)² + tail_max ≤50 µV gated C05, K_used=new row K (parity/corner-median variants in results.json); EXTRAPOLATED beyond probed |Vinj|=0.5 mV, ABSTAIN if extrapolated curvature >25 µV.
- Pair order C05_tt → C05_cold → candB_tt → F5_hot → F5_tt holdout, gates evaluated after each pair, stop remaining on stopping-gate failure. (One analysis-code keyword bug crashed after the first pair's 2 decks were spent and saved; fixed, resumed with no re-spend and no result retry.)

## Results per row (d=0.5 mV)

| row | K_row µV/mV (arch ±1mV) | K_ev / K_od | F1 ev/od % | pooled % | m_max µV (arch) | F2 µV | F3 µV | F5 µV | E_comb µV | D +/− µV | tail µV |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| C05_tt | 999.352 (999.352) | 999.408 / 999.295 | 0.051 / 0.052 | 0.062 | 0.202 (0.201) | 0.084 | 1.799 | 0.083 | 7.282 PASS | 9.84 / 9.84 | 5.01 |
| C05_cold | 997.906 (997.833) | 997.964 / 997.849 | 0.051 / 0.053 | 0.063 | 0.011 (0.162) | 0.129 | 0.230 | 0.112 | 5.975 PASS | 9.55 / 9.61 | 5.02 |
| candB_tt | 993.469 (993.482) | 1016.867 / 970.072 | 1.218 / 1.831 | 6.226 | 0.673 (4.407) | 34.945 | 6.004 | 16.197 | 59.181 FAIL | 8.30 / 8.03 | 4.99 |
| F5_hot | 924.552 (955.656) | 911.917 / 937.188 | 2.829 / 3.811 | 6.064 | 63.065 (62.619) | 18.871 | 562.675 | 12.866 | 613.206 ABSTAIN | 17.63 / 20.64 | 4.96 |

K_j (µV/mV) and midpoint m_j (µV) per step j=0..7:

- C05_tt K_j: 999.66, 999.55, 999.49, 999.38, 999.32, 999.21, 999.16, 999.04
- C05_tt m_j: -0.202, 0.064, -0.202, 0.064, -0.202, 0.064, -0.202, 0.064
- C05_cold K_j: 998.22, 998.11, 998.05, 997.94, 997.88, 997.76, 997.71, 997.59
- C05_cold m_j: -0.002, 0.011, -0.002, 0.011, -0.003, 0.011, -0.004, 0.011
- candB_tt K_j: 1010.66, 978.96, 1014.81, 973.02, 1018.94, 967.10, 1023.05, 961.20
- candB_tt m_j: -0.136, 0.256, -0.271, 0.015, -0.450, -0.284, -0.673, -0.642
- F5_hot K_j: 899.00, 955.07, 907.63, 943.12, 916.23, 931.21, 924.80, 919.35
- F5_hot m_j: 62.320, 0.341, 62.578, 0.682, 62.826, 1.008, 63.065, 1.319

## Gate verdicts

- **F1 PASS** all 4 rows (max within-parity range 3.811% F5_hot odd, ≤5%). Pooled ranges (diagnostic, known fence failures): C05_tt 0.062%, C05_cold 0.063%, candB_tt 6.226%, F5_hot 6.064%.
- **F2 PASS C05_tt** 0.084 µV ≤50; **F3 PASS C05_tt** 1.799 µV ≤50 (m_max 0.202 µV, d=0.5, Vos_gate 1.493502 mV); **E_comb PASS C05_tt** 7.282 µV ≤50 (K-dev term 0.470 + curvature 1.799 + tail 5.013; EXTRAPOLATED beyond 0.5 mV probe, curvature ≤25 µV so no abstain; parity-K 7.198 µV, corner-median-K 11.657 µV).
- **F2 PASS C05_cold** 0.129 µV ≤50; **F3 PASS C05_cold** 0.230 µV ≤50 (m_max 0.011 µV, d=0.5, Vos_gate 2.256561 mV); **E_comb PASS C05_cold** 5.975 µV ≤50 (K-dev term 0.722 + curvature 0.230 + tail 5.023; EXTRAPOLATED beyond 0.5 mV probe, curvature ≤25 µV so no abstain; parity-K 5.846 µV, corner-median-K 6.122 µV).
- F2/F3/E_comb on controls (diagnostic only, not gated): candB_tt F2 34.945 µV, F3 6.004 µV, E_comb 59.181 µV FAIL; F5_hot F2 18.871 µV, F3 562.675 µV, E_comb 613.206 µV ABSTAIN (curvature >25 µV extrapolated ⇒ ABSTAIN).
- **F4 PASS**: archived replay (0 ngspice) cold MUST-PASS F5_cold Q 33.3 µV, candB_cold Q 36.1 µV, C05_cold Q 33.9 µV (≤500); hot MUST-FAIL F5_hot Q 676.0 µV margin 176.0 µV > worst-sum extraction error at det. Vos 5.10 µV, candB_hot Q 2100.3 µV margin 1600.3 µV > worst-sum extraction error at det. Vos 14.53 µV; null-vs-direct archived candB_cold |Δ| 0.076 µV PASS/PASS, C05_cold |Δ| 0.106 µV PASS/PASS, candB_hot |Δ| 1.243 µV FAIL/FAIL (≤50, same verdict); new decks D ≤ 20.64 µV ≤500, tail ≤ 5.02 µV ≤50.
- **F5 PASS** all 4 rows: C05_tt 0.083 µV (Q_base 28.40, Q+ 28.43, Q− 28.48; parity-K 0.065 µV, corner-median-K 1.505 µV), C05_cold 0.112 µV (Q_base 33.88, Q+ 33.79, Q− 34.00; parity-K 0.047 µV, corner-median-K 0.112 µV), candB_tt 16.197 µV (Q_base 118.96, Q+ 111.44, Q− 135.15; parity-K 4.512 µV, corner-median-K 17.664 µV), F5_hot 12.866 µV (Q_base 675.96, Q+ 675.32, Q− 688.82; parity-K 8.876 µV, corner-median-K 19.658 µV) — all ≤50 µV, no verdict disagreement between K selections.
- **F6 FAIL (STOP)**: F5_hot m_max at d=0.5 mV = **63.065 µV**, predicted 15.655 µV, accept 7.827–31.310 µV. Even-step m_j ≈ 62.32, 62.58, 62.83, 63.06 µV (odd ≈ 0.34, 0.68, 1.01, 1.32 µV), vs archived d=1 mV even ≈62.2–62.6 µV: the even-step midpoint does **not** scale as d² on this row. Model rejected; no Phase B, no fence change.
- **Holdout F5_tt ±1 mV: NOT RUN** (stopped on F6 before it; its 2 planned + 2 contingency evaluations expire unspent). Its archived base e_long/Vos exist (phaseA_reused, hash-checked) but no injection evidence was taken.

## Q/D legacy dual reporting (base, Vinj=0)

| row | Q new-K µV | Q parity-K µV | Q nominal-K (legacy) µV | Q archived direct µV | D archived µV | legacy dxmax sample µV |
|---|---:|---:|---:|---:|---:|---:|
| C05_tt | 28.40 | 28.40 | 28.40 | 28.40 | 9.82 | 24.14 |
| C05_cold | 33.92 | 33.89 | 34.86 | 33.88 | 9.58 | 416.86 |
| candB_tt | 118.96 | 118.91 | 118.97 | 118.96 | 8.12 | 108.68 |
| F5_hot | 676.02 | 675.99 | 675.87 | 675.96 | 18.66 | 696.42 |

Q/D limits 500/500 µV unchanged. F5_hot Q≈676 µV >500 is the archived hot gain-collapse MUST-FAIL control, reproduced, not a new subject failure. C05 tt/cold Q≈28/34 µV, D≈10 µV.

## Accounting & files

- Ledger: spent 8/12 (planned 8/10, contingency 0/2), expired 4. Entries: 1:ap_inj_C05_tt_ip05 rc0 19.337s, 2:ap_inj_C05_tt_im05 rc0 20.534s, 3:ap_inj_C05_cold_ip05 rc0 19.568s, 4:ap_inj_C05_cold_im05 rc0 19.687s, 5:ap_inj_candB_tt_ip05 rc0 17.711s, 6:ap_inj_candB_tt_im05 rc0 17.615s, 7:ap_inj_F5_hot_ip05 rc0 16.966s, 8:ap_inj_F5_hot_im05 rc0 17.4s.
- Independent verification (`scripts/verify.py`, own raw parser, 0 ngspice): **PASS 30/30** checks — raw e_long/D/tail, K/F1/F2/F3/F5/F6/E_comb recomputed, ledger/manifest/Vinj-line checks (`verification.json`).
- Files: `scripts/run_aprime.py` (reproducible, ledger-counted; resume-safe, stopped-state persisted), `scripts/verify.py`, `decks/` (.spice+.raw, local only), `logs/`, `ledger.json`, `results.json`, `verification.json`, this `REPORT.md`.
- **Phase B147 HOLD unchanged.** A′ FAIL means the redesigned error-budget fences are not qualified by this campaign (F6 scaling model rejected on F5_hot); any further spend needs a fresh owner decision with a new pre-registered scope. Gated-subject (C05 tt/cold) F1/F2/F3/F5/E_comb evidence above stands as measured, but does not by itself authorise Phase B or adoption.
