# Mission108 — LDO PSRR ≥30 dB cold/low-V compensation fix

2026-12-27 GF180 3.3V schematic only, NO push, production HOLD, layout gated,
≤105°C. Base = Mission098 candidate (cmpb1/pullm32/Xpd, cc=3pF rz=150k).
Gate adopted this slice: PSRRmin (100Hz–10MHz, iload 5mA) ≥30 dB all PVT.
AFE NOT closed, 0 fully qualified.

## Anchor [M]
Base reproduced exact vs Mission107: ssm40/3.3 PSRRmin 28.38 dB,
ff−40/3.0 28.29 (diag nodeset), tt27/3.3 32.27, ss105/3.0 30.67.
Extra cold/low-V rows: ssm40/3.0 28.43, ttm40/3.0 27.81 (new worst base).

## Screen (17 variants, ssm40/3.3 + ff−40/3.0, il5m) [M]
- Rz is the lever: 150k→75k gives 28.38→32.28 / 28.29→32.86 dB.
  300k collapses to 22.7/22.3. Zero fz=1/(2π·Rz·Cc) 354k→707kHz.
- Helpful small: cff 10p→5p (+0.9/+1.1), rg 1k→500 (+0.9/+1.0),
  cc 3p→6p (+0.3/+0.3), ibuf 200→300µA (+0.2/+0.25, Iq cost).
- Falsified: cff20/30p (26.6/24.5), cc1.5p (27.2), rg2k (26.8),
  passm300 (25.8), bufm64, cfb3/12p, cfo0.1/1p (≈no change).
- Stability trade: rz75k alone closed-loop peaking ff105 il0 = 2.77 dB
  (base 0.0); rz50k 4.40 dB. Cc 3p→6p restores peaking.

## Chosen candidate: cc=6pF, rz=100k (compensation only)
Screen: PSRRmin ssm40 32.07, ff−40/3.0 32.03, tt27 35.82 dB;
peaking 0.0 dB at ff105/ssm40/tt27 il0+0.1m. Alternatives retained:
rz75k+cc6p+cff5p PSRR 34.55/34.76 but peaking 0.67 dB ff105 il0;
rz100k+cc4.5p+cff5p 32.48/32.61, peaking 0.26 dB.

## Final PVT [M] il5m, base → candidate PSRRmin dB
| cond | base | cand | | cond | base | cand |
|---|---:|---:|---|---|---:|---:|
| ssm40/3.3 | 28.38 | 32.07 | | ss105/3.3 | 30.98 | 34.46 |
| ff−40/3.0 | 28.29 | 32.03 | | ff−40/3.3 | 42.45 | 43.15 |
| ttm40/3.3 | 29.56 | 33.30 | | tt105/3.3 | 36.25 | 39.57 |
| tt27/3.0 | 29.14 | 32.77 | | ff105/3.3 | 45.52 | 42.03 |
| ss27/3.3 | 29.78 | 33.28 | | tt27/3.6 | 44.50 | 42.48 |
| tt27/3.3 | 32.27 | 35.82 | | ssm40/3.0 | 28.43 | 32.02 |
| ss105/3.0 | 30.67 | 34.10 | | ttm40/3.0 | 27.81 | 31.45 |

**Candidate PSRRmin ≥31.45 dB all 14 conditions (gate ≥30 PASS,
margin +1.45 dB worst ttm40/3.0).** vout unchanged 2.492028–2.492798 V,
Iq unchanged 523–540 µA (compensation-only change). PSRR@819.2kHz
34.34–48.56 dB. il0.1m PSRRmin 41.9–43.4 dB (4 conds).
Peaking 0.0 dB, 18 decks (6 conds × il0/0.1/5m).
Startup spot tt27 il0.1m 1µs ramp: peak Idd 58.9 mA base = candidate
(098 anchor exact), settle 44.4→44.3 µs — inrush trade unchanged.

## Trades / retained
- PSRR@100kHz drops ~3–7 dB (candidate ≥42.25 dB, still ≫ gate);
  ff105/tt27-3.6 PSRRmin drops ~2–3.5 dB (still ≥42 dB).
- Cc area +3pF on-chip [E ~3k µm² class, layout owed]; Rz 100k smaller.
- Not rerun: brownout/backfeed/latch MC (098 stands; comp-only change),
  load-step, noise, short-circuit, MC PSRR spread, layout/PEX/DRC/LVS,
  board Cout/ESR tolerance. Ideal Vref/bias fixtures retained.
- Failures retired: 1 schematic-level (PSRR cold/low-V <30 dB).
  Fully qualified: 0. Next per one-by-one: DAC flicker lever, fold tail,
  then layout. Mission108 staged local, push only on owner instruction.

PPA: Iq 523–540 µA unchanged, vout 2.492–2.493 V, +3pF Cc area [E].
Reproduce: `python3 scripts/run108.py probe|screen` (ngspice42 + GF180
PDK at ~/workspace/pdk; deps/ included). Final decks/results in
decks/ + results/final.json; raw/logs regenerable, excluded from ZIP.
