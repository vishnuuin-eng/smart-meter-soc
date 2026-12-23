# MISSION014 chopper — cold swing sweep + re-balance

**Verdict: prescribed swing-up fix FALSIFIED at ss−40; re-balanced shrink
point passes 4/5 corners, ff−40 FAIL retained. Best point: merged-fold
NMOS branch w0.6, swing 0–1.6 V, input TG2/2 edge30/gap2 (branch gap5,
edge2): D tt −53 PASS, ff125 −265 PASS, ss125 −76 PASS, ss−40 +241 PASS,
ff−40 +793 µV FAIL (gate |D|≤500 µV). 18/18 ngspice decks, all counted
incl. failures (`ledger.json`, `results.json`). Base C13 (Mission013):
tt +319 / ff125 +350 / ff−40 +1,445 / ss−40 +3,050 µV. No push, no zip.**

## 1. Prescribed sweep (C13 input TG3/3 kept): swing {1.9,2.2} × w {1.5,3}

| corner | swing V | w µm | D µV | gate | fold min–max V | fold plateau V | casc plateau V | ripple mV | power mW |
|---|---:|---:|---:|---|---:|---:|---:|---:|---:|
| ss−40 | 1.6 (C13) | 1.5 | +3,050 | FAIL | 0.086–0.173 | — | — | 0.614 | 0.737 |
| ss−40 | 1.9 | 1.5 | +3,971 | FAIL | 0.088–0.200 | 0.175 | 0.278 | 0.540 | 0.765 |
| ss−40 | 1.9 | 3 | +5,332 | FAIL | 0.090–0.241 | 0.209 | 0.264 | 0.358 | 0.792 |
| ss−40 | 2.2 | 1.5 | +4,246 | FAIL | 0.089–0.216 | 0.188 | 0.272 | 0.467 | 0.778 |
| ss−40 | 2.2 | 3 | +5,157 | FAIL | 0.091–0.250 | 0.219 | 0.262 | 0.327 | 0.795 |
| ff−40 | 1.6 (C13) | 1.5 | +1,445 | FAIL | 0.159–0.991 | — | — | 0.003 | 0.970 |
| ff−40 | 1.9 | 1.5 | +1,320 | FAIL | 0.168–0.917 | 0.376 | 0.394 | 0.002 | 0.971 |
| ff−40 | 2.2 | 1.5 | +1,203 | FAIL | 0.173–0.990 | 0.380 | 0.394 | 0.002 | 0.971 |

Fold plateau = mid-phase sample of nd1a/nd2a (new extraction in
`scripts/run014.py`); min–max includes switching transients.

Findings:

1. **D at ss−40 worsens monotonically with swing and with w** (3,050 →
   5,332 µV worst), while ripple improves (0.61 → 0.33 mV). Cold D is
   dominated by switch charge injection/feedthrough, not Ron headroom —
   revising the Mission013 cold mechanism. Raising swing/w trades D for
   settling.
2. **Fold ≥0.30 V target is unreachable at ss−40 in this topology**: fold
   plateau max 0.219 V (s2.2/w3), and the cascode-source plateau itself
   is only 0.26–0.28 V; fold = casc − I·Ron can never exceed it. Meeting
   0.30 V requires raising nb_cascn / cascode bias, not switch sizing.
3. ff−40 has healthy fold plateau (0.376–0.380 V, switch drop ≤18 mV)
   yet D ≈ +1.2–1.4 mV, improving slightly with swing — opposite sign
   trend to ss−40. ff−40 D is not a headroom failure either.

## 2. Re-balance variants (ss−40, shrink direction)

| variant (vs C13) | D µV | gate | fold plateau V | ripple mV | power mW |
|---|---:|---|---:|---:|---:|
| branch w1.0, swing1.9 | +2,710 | FAIL | 0.155 | 0.653 | 0.738 |
| branch w1.0, swing1.6 | +1,765 | FAIL | 0.137 | 0.670 | 0.705 |
| branch edge10/gap10 (slow br clock) | +21,666 | FAIL | 0.155 | 0.544 | 0.733 |
| input TG4/4 | +3,880 | FAIL | 0.155 | 0.708 | 0.737 |
| branch w0.75, swing1.6 | +1,004 | FAIL | 0.127 | 0.760 | 0.684 |
| w1.0 + input TG2/2 | +1,145 | FAIL | 0.137 | 0.523 | 0.705 |
| w0.75 + input TG2/2 | +619 | FAIL | 0.127 | 0.561 | 0.684 |
| **w0.6 + input TG2/2, swing1.6** | **+241** | **PASS** | 0.121 | 0.682 | 0.669 |

Slow branch clock is catastrophic (conductance overlap shorts
nd1c–nd2c through the fold) — retained FAIL, do not pursue. Larger
input TG also worsens ss−40 D. Both shrink levers (branch w, input TG)
reduce D roughly additively.

## 3. Best point PVT: branch w0.6 swing0–1.6, input TG2/2 edge30/gap2

| corner | D µV | gate | fold min–max V | fold plateau V | casc plateau V | ripple mV | power mW |
|---|---:|---|---:|---:|---:|---:|---:|
| tt27 | −53 | PASS | 0.149–0.863 | 0.303 | 0.424 | 0.164 | 0.883 |
| ff125 | −265 | PASS | 0.195–0.784 | 0.364 | 0.472 | 0.115 | 0.965 |
| ss125 | −76 | PASS | 0.107–0.202 | 0.191 | 0.437 | 0.879 | 0.667 |
| ss−40 | +241 | PASS | 0.062–0.130 | 0.121 | 0.339 | 0.682 | 0.669 |
| ff−40 | +793 | **FAIL 1.6×** | 0.124–1.120 | 0.328 | 0.395 | 0.004 | 0.969 |

D sign flips cold-positive / warm-negative: this is a cancellation
crossing family, not a robust zero. ff−40 is now the worst corner.

## 4. Honest limits — D pass ≠ qualified candidate

- The ss passes are bought by starving the fold: fold plateau 0.121 V
  (ss−40) / 0.191 V (ss125), switch drop casc−fold ≈219/246 mV, mnf
  deep in triode, ss power 0.669 mW vs C13 0.737 mW is bias starvation,
  not efficiency. OTA gain, settling, SNDR and noise at this point were
  NOT measured; ss ripple 0.68–0.88 mV (vs 0.004 mV ff−40) warns
  settling is poor at ss. Do not adopt without gain/settling/SNDR
  re-verification.
- w0.6 branch / TG2/2 input are near-minimum geometry; mismatch
  sensitivity unmeasured, no Monte Carlo, no layout parasitics.
- 1.6 V branch rail and 30 ns input clock are ideal PWL sources; driver
  power/area, rail generation and its PVT not counted. SC integrator
  switches remain ideal ron20 (as 012/013). asym metric remains
  contaminated by the slow input edge — not cited.
- Single D extraction (pair-mean, same as 012/013); pair drift at
  ss−40 ≈ −4 µV/pair at best point, small vs D.

## 5. Next experiment (bounded, in order)

1. ff−40 fix without breaking ss−40: swing-up helped ff−40 but hurt
   ss−40, so a process/temperature-tracking branch rail, or intermediate
   w0.75/TG2/2 ff−40 check, is the discriminating test (≤4 decks).
2. Raise nb_cascn to restore fold headroom (fold plateau ≥0.30 V at
   ss−40), then re-tune switch charge at the restored bias — the only
   path that fixes headroom and injection together.
3. Only if all 5 corners PASS with fold plateau ≥0.30 V: gain/settling/
   SNDR re-verify, mismatch MC n≥12 at worst corner, clock-driver /
   level-shifter design + power, MOS SC-switch integration.
   Production not approved; FAILs preserved.
