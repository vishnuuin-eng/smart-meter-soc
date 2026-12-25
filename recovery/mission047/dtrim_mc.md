# Mission047-B — D-trim MC, corrected trim (m11, LSB≈74.8 µV)

Verdict: **PASS (screen, n=11/family)** — all ff/ss/tt hot+cold trimmed
screens ≤500 µV, no clipping. Production HOLD. Local only, no push.
Completed on interrupted restart 2026-12-24/25: ss/ff trimmed decks and
tt code0 were already on disk (cached); the 22 tt trim decks were the
only missing sims and were run to completion (`run047_restart.log`,
601–1009 s/deck, 8-parallel). `results_dtrim_mc.json` bad=[].
SHA-256 results: `dec9483820a6f87e4454f0fbc2d0418e5e0dc8337abbe5ff90934ecd3274b69f`.

## Setup (pre-registered in run047.py, unchanged on restart)
- Candidate = Mission046 PSRR candidate verbatim except trim reference
  PFET `Xref_p m16→m11` (LSB 51.5→74.8 µV ss105 nominal). Verified in
  decks: all 66 `d47_*_trim_*.spice` carry `m=11 par=11`.
- Cal at hot (105 °C), same code evaluated cold (−40 °C). Seeds 101–111,
  mismatch MC (sw_stat_mismatch=1, global=0, as 046). Gate unchanged:
  screen |mean|+3sd ≤500 µV AND max|D| ≤500 µV per eval corner.
- Target rule centred047, frozen from nominal only:
  T*=(−D0_cold+r·D0_hot)/(1+r), r=LSB_cold/LSB_hot. Code =
  clip(round((T*−D0_hot_seed)/LSB_hot_nominal),−31,31).
- Reuse (labelled): 046 nominal D0 ss/ff, per-seed code0-hot MC ss/ff,
  and 046 m11 nominal LSB_hot ss/ff (code0 is m11-invariant; nominal
  ss105 D0 replicated here −1091.1 µV). All trimmed decks (code≠0) are
  new m11 decks; tt code0 MC + tt nominal are new; cold LSB new all fams.
- n=11 is a screen, **not yield**. Nominal is never reported as MC.

## Nominal cal table (measured decks / labelled reuse)
| fam | D0 hot µV | D0 cold µV | span µV | LSB hot µV | LSB cold µV | r | T* centred µV | T legacy µV |
|---|---|---|---|---|---|---|---|---|
| ss | −1091.1 | −642.0 | 449.1 | 74.79 | 52.66 | 0.7041 | −74.1 | −224.5 |
| ff | −1451.8 | −609.6 | 842.2 | 73.66 | 52.12 | 0.7076 | −244.6 | −421.1 |
| tt | −1237.7 | −614.5 | 623.2 | 73.67 | 51.84 | 0.7037 | −150.5 | −311.6 |

## Trimmed MC results (measured, n=11 each)
| fam/corner | mean µV | sd µV | screen µV | margin to 500 | max\|D\| µV | gate |
|---|---|---|---|---|---|---|
| ss105 hot | −69.3 | 37.2 | 180.9 | **319.1** | 130.9 | PASS |
| ssm40 cold | +50.7 | 74.8 | 275.0 | **225.0** | 139.7 | PASS |
| ff105 hot | −227.4 | 40.6 | 349.3 | **150.7** | 300.0 | PASS |
| ffm40 cold | +229.1 | 82.2 | 475.6 | **24.4** | 309.6 | PASS (thin) |
| tt105 hot | −142.3 | 42.7 | 270.5 | **229.5** | 223.9 | PASS |
| ttm40 cold | +130.6 | 77.0 | 361.5 | **138.5** | 200.6 | PASS |

Centring works as designed: cold mean ≈ −hot mean in every family
(ss +50.7/−69.3, ff +229.1/−227.4, tt +130.6/−142.3 µV).
Code0 (untrimmed) screens remain FAIL by construction
(ss 1833.1, ff 2188.0, tt 1970.3 µV) — trim is mandatory, retained.

## Clipping / code headroom
No seed clipped in any family (clip=[] ×3).
| fam | codes used | headroom to ±31 rail | ≈µV beyond worst seed (headroom×LSB_hot) |
|---|---|---|---|
| ss | 10…21 | 10 codes | ~748 µV |
| ff | 13…24 | 7 codes | ~516 µV |
| tt | 11…22 | 9 codes | ~663 µV |

Vs Mission046 (m16, legacy target, measured): ff codes 15…31,
headroom 0, clipped, hot screen 541.8 µV **FAIL** → now 13…24,
headroom 7, no clip, hot 349.3 / cold 475.6 PASS. ss 046 hot 308.7 /
cold 259.7, codes 11…28 headroom 3 → now hot 180.9 / cold 275.0,
codes 10…21 headroom 10 (cold screen marginally worse than 046,
margin still 225 µV). Both 046 fixes (m11 LSB restore + centred
target) were needed for ff: legacy-target outcome at m11, as labelled
**estimate** (per-seed centred D + code-delta×nominal LSB, not decks),
still FAILs ff hot (screen est. 535.5 µV; ss 330.5 / tt 428.1 est. PASS).

## Per-seed (seed: code, code0_hot, trim_hot, trim_cold µV)
- ss: 101:16,−1240.6,−2.4,88.9 · 102:14,−1112.2,−87.1,45.8 ·
  103:16,−1291.8,−121.6,−26.1 · 104:11,−887.7,−74.6,139.7 ·
  105:14,−1143.9,−64.8,90.9 · 106:14,−1117.9,−37.1,68.8 ·
  107:14,−1126.2,−74.5,61.5 · 108:16,−1258.9,−38.8,49.4 ·
  109:16,−1260.6,−50.7,41.8 · 110:10,−813.3,−80.3,126.7 ·
  111:21,−1652.1,−130.9,−130.2
- ff: 101:18,−1596.3,−215.8,233.4 · 102:17,−1472.8,−242.1,233.6 ·
  103:19,−1663.8,−288.7,142.3 · 104:14,−1258.5,−233.9,309.5 ·
  105:17,−1512.3,−213.3,258.2 · 106:17,−1470.3,−170.7,293.7 ·
  107:17,−1478.3,−213.1,244.1 · 108:19,−1617.1,−181.7,235.9 ·
  109:19,−1617.0,−195.6,234.9 · 110:13,−1189.7,−246.7,309.6 ·
  111:24,−2016.2,−300.0,24.9
- tt: 101:17,−1383.1,−83.5,166.9 · 102:15,−1257.2,−173.6,120.0 ·
  103:18,−1441.1,−141.1,89.0 · 104:12,−1042.1,−166.5,198.6 ·
  105:16,−1295.8,−77.4,200.6 · 106:15,−1258.4,−114.5,165.6 ·
  107:15,−1269.6,−156.5,130.7 · 108:17,−1403.6,−122.6,121.4 ·
  109:17,−1403.0,−133.6,118.9 · 110:11,−967.9,−172.5,196.4 ·
  111:22,−1795.1,−223.9,−71.3

IDD hot (trimmed): ss 0.1447–0.1459 mA, ff 0.1561–0.1573 mA,
tt 0.1495–0.1507 mA. Fold-node excursion hot: nd_max ss ≤2.226 V,
ff ≤1.664 V, tt ≤1.946 V; nd_min ≥0.023 V (rating disposition still
open, unchanged by this slice).

## SAR model cross-check (labelled model, not a deck)
`run047.py` sign-only SAR on code0 data vs linear model, threshold
T*−LSB/2: sar_code = direct_code exactly for 33/33 seeds, 6 decisions
each. This checks code-selection arithmetic only; the analog sign
measurement path is NOT_QUALIFIED (see CHECKPOINT_B.md SAR section).

## Honest limits / retained FAILs
- **ff cold margin is thin**: screen 475.6 vs 500 (24.4 µV = 0.30 sd).
  With n=11, sd sampling error alone (~sd/√20 ≈ 18 µV, ×3 ≈ 55 µV on
  the screen) exceeds the margin — PASS is a screen result, not a
  yield/robustness claim. Larger n (or re-SAR refresh, below) needed
  before any qualification language.
- Cal is hot-only, single code held to cold. Re-SAR at temperature
  (refresh ΔT>~30 °C) would re-centre and remove span centring, but
  that path is model/TB only here, not transistor-measured.
- Global process is corner families only (global=0 in MC); no
  global+local combined MC, no layout/PEX, no post-layout D.
- Legacy-target numbers are estimates, not measured decks.
- Nothing here retires flicker f1, 20 mV, AFE area, ADC kickback,
  POR, or any other blocker; CHOP-COLD/OFFSET-MC/PSRR-FCHOP move from
  "ff FAIL 542+clip" to "screen PASS n=11, ff-cold thin" — CONDITIONAL
  remains the honest status until larger-n / measurement-path evidence.
