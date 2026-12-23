# AUTONOMY-015 child B — core2x corner transfer + fractional/counter-shift + PGA fc discriminating

**Verdict: core2x corner transfer FAILS at ff125 (−697.61 µV, gate 500;
shift −385 µV, worse than the uniform-shift estimate −600). tt27 passes
thinly (−474.45). Shift is strongly process-dependent: ff −287…−385,
tt −228, ss +6…+24 µV. core1.5× FAILS ff125 narrowly (−512.76);
core2x+input-m7 counter-shift FAILS ff125 (−547.62); core1.5×+input-m7
looks centred at ff/tt (−338/+114/−159) but FAILS catastrophically at ss
(ss125 −2298.36, ss−40 −961.05, fold plateau collapse) — input-shrink
counter-shift FALSIFIED all-corner. core1.25× is nominal all-corner PASS
(tt −301.24, ff125 −424.40, ss125 −172.78, ss−40 −73.71, ff−40 +207.78;
max|D| 424 µV) at +1,055 µm²/OTA scaled gate area [ESTIMATE]. No MC run:
core1.25× pass was established at 22/24 sims, n=5 paired MC needs 5,
only 2 remain under cap — MC deferred, candidate NOT qualified/adopted;
qual arithmetic at ff125 (|mean|≈424 ⇒ σ≤25 µV needed) predicts MC FAIL
unless σ collapses hot [ESTIMATE]. PGA drift: ss−40 drift ∝ fchop exactly
(per-cycle +17.4 mV/cycle at both 204.8/102.4 kHz) = per-cycle demod
rectification; ss125 saturates (−2105→−606→−503 µV/µs at
204.8/102.4/51.2 kHz), extra time-domain component hot. 22/24 ngspice,
all rc=0, 0 invalid. No push/ZIP, production NOT approved,
CHOPPED_NOISE_BLOCKED / MC FAIL retained.**

Labels: TRANSISTOR_SIM = ngspice this task · PRIOR = Mission015/016 +
autonomy013/014 frozen evidence, not rerun · ESTIMATE = analytic.
Pre-registration: scripts/run015.py docstring (before any 015 sim);
phase2b/2c addenda in run015b.py/run015c.py docstrings (each written
before its sims, after prior-phase results). Deck generation copied from
autonomy014 run014.py; generated core2x ff−40 nominal deck verified
byte-identical to autonomy014 deck modulo name/raw-path before running
(`run015.py --check`), and its D −10.98 µV reproduces 014 nominal −11.0.

Base candidate [PRIOR]: clamp2w10 + branch offset +50 ns, Rnb45k,
nominal D tt27 −246.5 / ff125 −313 / ss125 −186 / ss−40 −91.1 /
ff−40 +275.5 µV, gate |D|≤500. Variants scale mnf/mpc/mnc/mpref/mpout
w,l ×√(area factor), W/L kept, input excluded unless stated:
core2x area×2, core15 ×1.5, core125 ×1.25; in7 = input mp1/mp2 m13→7.

## 1. core2x nominal corner transfer [TRANSISTOR_SIM, 5 decks]

| corner | D µV | shift vs base | gate | excursion V | fold plateau V | ripple mVpk | P mW | max \|Vg−term\|/\|Va−Vb\| V |
|---|---:|---:|---|---:|---:|---:|---:|---|
| tt27 | −474.45 | −227.95 | PASS thin | 1.861 | 0.585 | 0.1002 | 0.896 | 1.861/2.544 |
| ff125 | **−697.61** | **−384.61** | **FAIL** | 1.417 | 0.685 | 0.0457 | 0.979 | 1.448/2.291 |
| ss125 | −179.68 | +6.32 | PASS | 0.669 | 0.352 | 0.0031 | 0.802 | 1.519/2.566 |
| ss−40 | −66.78 | +24.32 | PASS | 0.611 | 0.317 | 0.0032 | 0.809 | 1.583/2.740 |
| ff−40 | −10.98 | −286.48 | PASS | 1.766 | 0.622 | 0.0375 | 0.981 | 1.765/2.545 |

- Uniform-shift hypothesis FALSIFIED in both directions: tt shift −228
  (not −287, tt passes), ff125 shift −385 (worse than uniform), ss
  shifts ≈0/+24. Core-area dynamic-cancellation shift is a fast-process
  effect; at ss the larger core caps are offset by slower settling.
  Systematic spread grows: base 589 µV → core2x 687 µV.
- ff−40 MC benefit [PRIOR 014: mean −21, σ97.6, |mean|+3σ=314] therefore
  does NOT transfer: core2x rejected as all-corner candidate. Excursion
  ≤1.87 V all corners, no plateau collapse (≥0.317 V); rating abs-max
  still UNKNOWN [PRIOR], no rating pass claimed.

## 2. Fractional / counter-shift variants [TRANSISTOR_SIM, 14 decks]

| variant | tt27 | ff125 | ss125 | ss−40 | ff−40 | verdict |
|---|---:|---:|---:|---:|---:|---|
| core15 | — | **−512.76 FAIL** | — | — | +139.22 | FAIL (shift ff125 −200, ff−40 −136) |
| core2x_in7 | — | **−547.62 FAIL** | — | — | +25.52 | FAIL (counter +150.0 ff125, +36.5 ff−40) |
| core15_in7 | −158.66 | −338.48 | **−2298.36 FAIL** | **−961.05 FAIL** | +114.10 | FAIL ss |
| core125 | −301.24 | −424.40 | −172.78 | −73.71 | +207.78 | **nominal PASS all** |

- core15 shift ratio vs core2x: 0.52 (ff125), 0.48 (ff−40) — roughly
  log-area [ESTIMATE was 0.585]; still 13 µV over gate at ff125.
  Excursion 1.422/1.804 V, P 0.977/0.979 mW.
- in7 counter-shift is corner-asymmetric (+150 hot-ff, +37 cold-ff) and
  much weaker than inverse of 013 inWLx2 (−206 ff−40 [PRIOR]) would
  suggest; ripple ff125 rises to 0.357 mVpk (core2x 0.046).
- core15_in7: additivity held at ff (predicted −363/+176, measured
  −338/+114) and tt centred (−159), but ss breaks: fold pre-input
  plateau 0.291 V ss125 / 0.265 V ss−40 (core125: 0.354/0.319),
  ripple 1.407/0.314 mVpk, asym ss−40 −72.1 mV, P drops ss125
  0.776 mW. Input m-shrink at ss/low-Vdd (3.0 V) starves gm/settling —
  counter-shift by input shrink FALSIFIED; do not retry at ss without a
  settling fix. (core2x_in7 ss corners unrun; same mechanism presumed
  [ESTIMATE], not claimed measured.)
- core125 detail: excursion tt 1.867 / ff125 1.422 / ss125 0.671 /
  ss−40 0.619 / ff−40 1.820 V; plateau 0.587/0.686/0.354/0.319/0.626 V;
  ripple ≤0.026 mVpk; P 0.893/0.977/0.800/0.806/0.978 mW;
  max |Vg−term| ≤1.867 V, |Va−Vb| ≤2.754 V. Shifts vs base:
  tt −54.7, ff125 −111.4, ss125 +13.2, ss−40 +17.4, ff−40 −67.7 µV.
  Scaled-device gate area 4,218→5,273 µm²/OTA (+1,055; ×3 ch
  +3.2k µm² before layout [ESTIMATE from PRIOR 014 area]) vs core2x
  +4,218/OTA — 4× cheaper, AFE keepout still overflowed [PRIOR].
- **MC not run (budget, pre-registered rule):** nominal pass established
  at sim 22/24; paired MC n=5 needs 5 > 2 remaining. Honest qual
  outlook [ESTIMATE]: systematic spread core125 = 632 µV, worst mean
  ≈−424 µV at ff125 ⇒ |mean|+3σ≤500 needs σ≤25 µV there (014 ff−40
  σ: base 139.6, core2x 97.6 [PRIOR]); ff−40 mean +208 needs σ≤97 µV.
  Nominal PASS ≠ qualification; MC FAIL expected at ff125 unless hot σ
  is far below cold σ. Next bounded task: paired MC seeds101–105 at
  ff125 + ff−40 on core125 (10 sims) to measure σ transfer, before any
  further centring work.

## 3. PGA demod drift vs fchop [TRANSISTOR_SIM, 3 decks + PRIOR]

Zero-swing early packet (charge[0.1,0.6] dump[0.8,1.3] µs, W=0.5 µs,
014 deck), drift = linear fit out 20–60 µs:

| corner | fchop kHz | drift µV/µs | mV/cycle | ripple mVpp | P mW |
|---|---:|---:|---:|---:|---:|
| ss125 | 204.8 [PRIOR 014] | −2105.5 | −10.28 | 93.5 | 0.435 |
| ss125 | 102.4 | −606.0 | −5.92 | 37.5 | 0.437 |
| ss125 | 51.2 | −502.9 | −9.82 | 31.7 | 0.438 |
| ss−40 | 204.8 [PRIOR 014] | +3559.2 | +17.38 | 150.6 | 0.436 |
| ss−40 | 102.4 | +1782.7 | +17.41 | 77.0 | 0.437 |

- ss−40: drift halves exactly with fchop (ratio 0.501), per-cycle
  increment constant +17.4 mV/cycle ⇒ fixed rectified charge/offset
  per chop cycle (demod settling/ripple rectification), not a
  time-domain leakage. Packet authority per µs also halves at
  102.4 kHz (once/cycle [PRIOR 014: +15.3 µV/µs per −3.4 mV at
  204.8 kHz]) ⇒ servo-vs-drift ratio unchanged cold [ESTIMATE].
- ss125: drift falls 3.5× for first fchop halving then saturates
  (−606→−503); per-cycle non-constant ⇒ second, time-domain component
  hot (leakage/settling tail) with floor ≈−500 µV/µs [ESTIMATE];
  lowering fchop cannot fix ss125 drift, and packet authority/µs
  falls ⇒ servo ratio worsens hot. ctop settle err ≤0.08 mV all decks
  (packet switch still exonerated). Windowed-mean cross-check agrees
  with fit (ss125 fc102: −18.64 mV/30 µs; fc51: −15.79 mV/30 µs).
- Pass criterion |drift|≤20 µV/µs FAIL by 25–89× at reduced fchop.
  CHOPPED_NOISE_BLOCKED retained; no SNDR claim.

## 4. Ledger

22/24 ngspice: 5 core2x nominal + 4 phase2 (core15/core2x_in7 ×
ff125/ff−40) + 3 PGA + 4 phase2b (core125/core15_in7 × ff125/ff−40) +
3 core15_in7 completion + 3 core125 completion. All rc=0, 0 invalid,
0 reruns, 2 reserve unspent (insufficient for n=5 MC). Decks/logs/
scripts/results.json/summary.json/ledger.json in this folder.
No push, no ZIP.
