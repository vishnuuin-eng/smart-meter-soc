# SM-RECOVERY-011 analog — chopper nb tracking + PGA feedback repair

**Verdict: chopper PASS all 5 corners measured (inI2 + diode-tracking nb);
PGA analog servo sign hypothesis disproved, digital-servo fix defined with
gain/noise estimated, startup/leakage FAIL as drawn. Sims 24/24 shared cap,
all incl. invalid/failed counted (`ledger.json`). ngspice-42. No push, no
reserved gates. Write scope: this directory only.**

Prior (010): inI1.5 tt +256 µV 0.686 mW, inI2 tt/ss125/ff−40 PASS,
ff125 +394 only with nb-src w10, ss−40 cold FAIL (inI2 −1157 µV),
gate |D| ≤500 µV pair-avg, same deck/extractor. PGA Cs8p/Cf1p gain8,
pseudo-Rf 100G noise 1.23 µV blocker, servo sign wrong GAIN FAIL,
reset offset +788 µV, chopped noise BLOCKED (no PSS/PNoise),
PGA nd max 0.684 µVrms / pref 0.50.

## 1. Chopper nb tracking — PASS all corners

Diagnosis: bias_x nb stack ≈2·Vth swings 0.80 V (ff125, fold triode) to
1.60 V (ss−40, cancellation broken). Constant nb fixes both ends
(stiff 1.216 V: ff125 +385, ss−40 −318, asym −205→−2.0 mV) but the
constant-nb window is too narrow: nb=1.216 fails ff−40 (+712), nb≤1.15
fails ss−40 (−559 @1.15, −604 @1.10, branch current starves, power
0.65–0.69 mW). Intersection ≈1.163–1.168 V — no margin. OTA-follower
vref buffer FAILs ff125 (+887 µV, nb pk-pk 1.22 V ringing/slew under
chop charge injection, OP correct). Passive vref–1k–nb+10 pF works
electrically (nb ripple ~30 mV) but inherits the narrow window.

**Realizable fix: partial-Vth-tracking diode stack** replacing the nb
stack: pfet mirror w10 gate=pb_tail (12 µA) → Rnb 21 kΩ → diode nfet
w11/l7.9 m2 to gnd, Cnb 10 pF on nb. nb = Vgs_diode(12 µA)+0.252 V.
Adder 12 µA; Cnb area ~5k µm² MIM est.

| corner | D µV | gate | power mW | nb mean V | nb pk-pk mV | asym mV |
|---|---:|---|---:|---:|---:|---:|
| tt27/3.3 V | +187 | PASS | 0.889 | 1.153 | 48.9 | −0.16 |
| ss125/3.0 V | +298 | PASS | 0.784 | 1.235 | 28.8 | −1.96 |
| ff125/3.6 V | +408 | PASS | 0.971 | 0.995 | 57.7 | +0.71 |
| ff−40/3.6 V | +434 | PASS | 0.970 | 1.063 | 46.6 | +0.45 |
| ss−40/3.0 V | +251 | PASS | 0.802 | 1.292 | 28.7 | −5.98 |

Worst margin ff−40 (66 µV), ff125 (92 µV). Power incl. diode branch +
bias_x + inI2 refs (shared-bias allocation not separated, disclosed).
Honest limits: ideal resistor (poly tempco/process unmodeled — R drop
is 0.252 V of nb, ±20% R ⇒ ±50 mV nb, inside measured pass zones at
most corners but unqualified), ideal chop switches, no mismatch MC,
bias-ref current assumed 12 µA mirror, inI1.5+diode-nb not measured
(min-power tt candidate unqualified at corners), nb startup/POR
interaction not measured (diode stack is self-starting DC, Cnb 10 pF
charge time ~µs at 12 µA, analytic only).

Exploration record (all counted): stiff1216 ff125/ss−40 PASS;
buf2p ff125 FAIL; ref1k10p (nb1.216) tt/ss125/ff125/ss−40 PASS,
ff−40 FAIL; ref110 tt/ff125/ff−40/ss125 PASS, ss−40 FAIL;
ref115 ff−40 PASS, ss−40 FAIL; diode21k all 5 PASS.

## 2. PGA feedback repair

**Analog servo sign: 010 hypothesis disproved.** Swapping servo OTA
inputs (inp=ns, inn=vcm) gives identical AC (gain 0.85 @50 Hz,
peaking 12.3 @500 Hz): ideal integrator transfer is unchanged
(ns forced to vcm either way); swap only makes servo-OTA feedback
positive (unstable). Overall loop sign is positive because cap
injection into n1 inverts (out↑→sv↓→n1↓→out↑). Also the Ldc=1e6 H
DC-path trick itself caused the peaking (Z_L dominates feedback
impedance at low f) — 010 servo GAIN FAIL was partly measurement
artifact, loop-sign conclusion stands.

**Fix: digital charge-packet servo** (sv AC-ground between updates,
sign set in digital) + **cap correction**: Csv to AC-ground sv is a
shunt at n1, not feedback — gain = Cs/Cf, so 010 Cf0.75+Csv0.25
accounting was wrong. Measured gain 10.666 flat 1 Hz–5 kHz
(=8/0.75, Rf=10 TΩ DC-path model, fc≈0.016 Hz) confirms.
Corrected sizing Cs8p/Cf1p/Csv0.25p ⇒ gain 8, injection
dout = −0.25·dsv (analytic, not re-measured, cap spent).

- **NOISE_EST:** inoise@102.4 kHz 15.66 nV/√Hz measured (tt, gain
  10.666 deck, idd 146.5 µA, 0.483 mW — servo OTA deleted).
  Rescaled to gain 8: chopped est 0.467 µV, alias est 0.381 µV,
  PGA nd est **0.603 µV** (< 0.684 max PASS marginal, > 0.50 pref
  FAIL); total with ADC term est 0.727 µV, SNDR20 est 85.8 dB.
  Estimate only: **CHOPPED_NOISE_BLOCKED** retained (no PSS/PNoise),
  flicker/MOS-switch noise excluded, **SNDR_NOT_QUALIFIED**.
- **STARTUP/LEAKAGE FAIL as drawn:** ff125 chopped tran, sv fixed,
  +1 pA injected at n1, no DC path/reset: out railed 0.31 V
  (pre mean 0.311 V, ripple 6.9 mVpp pre / 8.5 mVpp post, post
  cycle means recovering +8.8 mV/cycle). Leakage droop not
  separable from rail recovery. Reset switch across Cf + sv preset
  at startup is mandatory; tt chopped tran not measured this round
  (010 reset offset +788 µV retained as chop-offset reference).
- **Digital servo requirements (analytic):** sv span 2 V ⇒ 0.5 V out
  correction (62 mV in-ref, ≫788 µV offset); sv LSB ≤128 µV for
  ≤4 µV in-ref offset granularity; leakage 1 pA ⇒ dsv/dt 4 V/s,
  update ≤100 µs for <100 µV out disturbance (≤10 µs at 10 pA).
  DAC/charge-packet implementation, sv buffer impedance/noise, and
  update disturbance spectrum unmeasured.

## 3. Ledger / next

24/24: chop 20 (2 stiff, 1 buffer FAIL, 5 ref1216, 5 ref110,
2 ref115, 5 diode), PGA 4 (servo-swap AC, digservo Ldc AC invalid,
digservo Rf AC, ff125 tran leak FAIL). Decks/logs/scripts/results in this
directory (`results.json` machine-readable).

Next (new bounded budget): (1) chopper MC/mismatch + MOS chop switches
+ poly-R corner models for diode nb; inI1.5+diode min-power corners;
(2) PGA corrected Cf1p AC/noise + reset-startup tran tt/ff125 +
leakage droop with reset initialized + digital-servo step disturbance;
(3) integration: PGA OTA with inI2+diode-nb bias (offset/power
tradeoff), AFE area incl. Cnb 10 pF + PGA caps.
