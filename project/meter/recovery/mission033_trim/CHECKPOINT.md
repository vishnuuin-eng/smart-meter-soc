# Mission033 iteration A — per-die trim MC, FF -40/+105C (OTA-only)
ngspice 33 decks rc=0 (11 code0 hot measurement + 22 trimmed hot/cold), seeds 101-111.
Deck = mission032 trim_code0 (core125 + Candidate A trim DAC) + `.param sw_stat_mismatch=1`,
`sw_stat_global=0`, `.options seed=N` (mission030 MC convention). D via run032 D_of().
Code encoding asserted identical to mission032 code0/code+14 control lines before running:
code>0: clampL=0, selL[0:code]=3.6V, selD[0:code]=0; code<0 mirrored selR/clampR;
code0: clampL=clampR=3.6, selL=selR=0, selD all 3.6.
Selection (hot only, pre-registered): code=clip(round((-568/2 - D_hot_code0)/37.1),-31,31).
Gate per corner: |mean|+3sd<=500uV AND max|D|<=500uV.

## Result: PASS both corners (n=11, FF only)
| corner | mean | sd | screen | max|D| | gate |
|---|---|---|---|---|---|
| ff105 trimmed | -283.5 | 9.5 | 312.1 | 296.0 | PASS |
| ff-40 trimmed | +263.0 | 26.9 | 343.7 | 295.9 | PASS |
| ff105 code0 (untrimmed) | -368.2 | 96.5 | 657.8 | 520.1 | FAIL |

Per-seed (code0_hot -> code -> trim_hot / trim_cold, uV):
101: -431.6 -> +4 -> -280.4 / +256.1 | 102: -214.7 -> -2 -> -285.7 / +292.8
103: -358.9 -> +2 -> -283.8 / +262.2 | 104: -252.5 -> -1 -> -289.8 / +295.9
105: -520.1 -> +6 -> -296.0 / +201.4 | 106: -435.8 -> +4 -> -291.7 / +245.0
107: -329.6 -> +1 -> -292.1 / +270.3 | 108: -343.1 -> +2 -> -268.6 / +282.4
109: -492.5 -> +6 -> -266.5 / +253.2 | 110: -384.8 -> +3 -> -277.5 / +250.0
111: -286.7 -> 0 -> -286.7 / +283.4 (code0, identical deck = determinism check)

Codes used -2..+6 (negative/R-side and zero exercised, symmetric). No clipping.
Hot residual sd 9.5uV = trim quantization (LSB 37.1) + LSB variation; measured hot
shift 35.5-37.8 uV/code. Cold sd 26.9uV = per-die span variation (trimmed span
546.5+-26.6uV). Screen dominated by the intentional +-~270uV span-centering offset,
not mismatch: margin 188uV hot / 156uV cold. IDD 0.287-0.290mA all trimmed decks.
Code0 hot vs mission030 core125 MC (no trim HW): delta -30.9..+39.3uV — DAC
loading/mismatch at code0 is a small per-die offset, absorbed by per-die trim.

## Fixed code+5 control: NOT simulated (time, ~18min/22 decks under parallel load)
Analytic estimate only (code0 hot + 5x37.1; mission030 cold + 5x28.1): hot screen
~472uV, cold screen ~622uV FAIL — fixed code cannot close cold because mismatch sd
(~96uV) is uncorrected. run033.py supports it via FIXED=1 (raw-cache resume).

## Honest limits
- n=11 seeds, FF corner only; no SS/TT, no post-layout/PEX, D metric only
  (no gain/PM/noise/SNDR re-check with trim codes applied).
- Trim measurement assumed exact D at +105C, noiseless, same model/seed;
  real trim (room-temp test, measurement error, code storage/decoder) not modeled.
  Decoder is ideal voltage sources in deck.
- Deck retains mission026 ideal nb_trim_i fixture (4.096uA ideal source,
  deck-marked INELIGIBLE FOR QUALIFICATION) — real shared bias generator absent.
- Production HOLD unchanged. This closes the D-gate question for per-die trim
  at FF in simulation; it is not adoption/qualification evidence.

Files: run033.py, results033.json (per-seed + stats), decks/ (33), logs/ (33).
Raw files deleted (758MB, regenerable by rerunning run033.py).
