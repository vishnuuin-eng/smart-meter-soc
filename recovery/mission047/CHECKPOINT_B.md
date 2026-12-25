# Mission047 part B — D-trim MC closure + SAR cal status (restart finish)

Verdict: **CONDITIONAL_PASS (screen)**. Production HOLD. Local only,
no push/zip (parent). Interrupted run finished on restart
2026-12-24/25: inspected `trim/decks|logs|raw` (103/95/88 files at
finish), `run047.py`, `sar_cal/`; ss/ff trimmed + tt code0 were cached
on disk, only the 22 tt trim decks had never run — ran them via
unchanged `run047.py` (`run047_restart.log`, DONE047, bad=[]).

## D-trim MC (detail: dtrim_mc.md, results_dtrim_mc.json)
Corrected trim m11 (LSB_hot ss 74.79 / ff 73.66 / tt 73.67 µV),
centred047 target frozen from nominal, cal at 105 °C, eval hot+cold,
seeds 101–111, gate screen |mean|+3sd ≤500 µV and max|D| ≤500 µV.

| fam | hot screen / margin µV | cold screen / margin µV | codes | clip |
|---|---|---|---|---|
| ss | 180.9 / 319.1 PASS | 275.0 / 225.0 PASS | 10…21, headroom 10 | none |
| ff | 349.3 / 150.7 PASS | 475.6 / **24.4 PASS thin** | 13…24, headroom 7 | none |
| tt | 270.5 / 229.5 PASS | 361.5 / 138.5 PASS | 11…22, headroom 9 | none |

Mission046 ff FAIL (m16/legacy: hot screen 541.8 µV, clipped at code
31, headroom 0) is closed at screen level by m11 + centred target;
legacy target at m11 still FAILs ff hot as labelled estimate
(535.5 µV), so both fixes were necessary. Untrimmed code0 screens
1833–2188 µV FAIL retained (trim mandatory). n=11 = screen, not
yield: ff-cold margin 24.4 µV is inside sd sampling uncertainty
(~55 µV on the 3sd term), so no qualification/yield claim.
CHOP-COLD / OFFSET-MC / PSRR-FCHOP: evidence upgraded from
"ff FAIL 542+clip" to "all-family screen PASS, ff-cold thin" —
keep CONDITIONAL in the register until larger-n or re-SAR
measurement-path evidence exists. No other blocker touched.

## SAR cal status update (sar_cal/, re-verified on restart)
- Python golden model: **17/17 unittests PASS** (12.9 s,
  `python3 -m unittest test_sar_cal_hw -v`). Reproduces 046 analytic
  residual σ 24.5/26.5/35.0/52.9 µV at meas-noise 0/10/25/50 µV
  (LSB 85); ff-like σ 32.7 µV, p99 81.2 µV; clip/timeout/abort/
  stuck-sign/INL/verify cases pass as in sar_cal/README.md.
- RTL: **TB PASS (all 10 scenarios)**, iverilog/vvp re-run on restart
  (needed `-B ~/workspace/tools/iverilog/lib/x86_64-linux-gnu/ivl`;
  plain `run_tests.sh` fails on this machine at that path and at
  verilator). ss/ff/tt-like codes 13/16/10 in 6 decisions, clip hi/lo
  flagged at ±31, timeout/abort restore committed code.
- Verilator lint: **NOT_RUN on restart** — no verilator binary found
  on PATH or in ~/workspace/tools. README's earlier "lint clean"
  claim is therefore not re-verified here; do not cite as fresh.
- Cross-check vs this MC: sign-only SAR model picks exactly the
  direct-compute code for 33/33 seeds (6 decisions) — arithmetic
  check only, labelled model.
- Still NOT_QUALIFIED: analog sign-measurement deck (D averaging
  through SC/ADC, comparator offset/noise, threshold generation),
  synthesis/PnR/timing, level-2 PGA fine cal. SM-P1-SAR-CAL stays
  CONDITIONAL; next slice = measurement-path deck + refresh policy
  freeze (re-SAR ΔT>~30 °C would also relieve the thin ff-cold
  margin, model-only until measured).
- Note for integration: sar_cal_hw.py PVT table still carries 046
  nominal points + r=0.75 placeholder; measured 047 r = 0.704 (ss),
  0.708 (ff), 0.704 (tt) — update table at integration (README
  already flags this; conclusions swept generically).

## Files
- `dtrim_mc.md` (this slice's full report), `results_dtrim_mc.json`
  (SHA-256 dec94838…b69f), `run047.py` (pre-registered, unchanged),
  `run047.log` (interrupted) + `run047_restart.log` (finish),
  `trim/decks|logs|raw` (raw regenerable, cache on raw),
  `sar_cal/{sar_offset_cal.v,tb_sar_offset_cal.v,sar_cal_hw.py,
  test_sar_cal_hw.py,run_tests.sh,README.md}`.
- Reserved unchanged: POR42, foundry send, adoption, freeze, spec
  change. Next: larger-n ff-cold (or re-SAR refresh evidence),
  SAR measurement deck, ADC input-type freeze (owner, part A).
