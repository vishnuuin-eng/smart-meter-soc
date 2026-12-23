# SM-RECOVERY-010 analog — chopper minimum-power + PGA feedback

**Verdict: chopper CONDITIONAL (tt min-power found, corner-robust FAIL);
PGA feedback BLOCKED/ESTIMATED. Sims 24/24 fresh shared cap under autonomous
mandate (all incl. invalid counted, `ledger.json`; 009 cap not reused).
No push, no reserved gates touched. Write scope: this directory only.**

Prior (009): tt base +664.5 µV FAIL, bias2× +157.3, bias4× −58.9,
ff125 bias4× +449.9, gate |err| ≤500 µV (pair-avg, same deck/extractor).
PGA Cs8p/Cf1p gain8 Cl22p, Rf100G noise 1.23 µV blocker.
Power below is measured deck idd×Vdd (incl. bias_x + any extra ref diode in
deck; shared-bias allocation across channels not separated — disclosed).

## 1. Chopper branch separation (tt27 unless stated)

Nominal branches: tail 96 µA, input 48 µA/side, fold 66 µA/side,
cascode/mirror 18 µA/side. Base idd 146.5 µA, 0.483 mW.

| variant | err µV | idd µA | mW | reading |
|---|---:|---:|---:|---|
| neg. control global 0.5× | +655.4 FAIL | 73.3 | 0.242 | ≈base: E0 not monotonic in bias/gm |
| W-scale in2 (tail/in/fold m↑) | +1192.7 FAIL | 233.5 | 0.771 | worse: cap↑ with I, I/C unchanged |
| W-scale out2 (fold/casc/mir m↑) | +707.4 FAIL | 179.1 | 0.591 | worse |
| W-scale mirror-only m×2 | +668.8 FAIL | 146.5 | 0.484 | null |
| W-scale n-cascode-only m×2 | +576.2 FAIL | 146.6 | 0.484 | slight help only |
| W-scale fold m11→16 | +1038.1 FAIL | 200.5 | 0.662 | worse |
| **current-only inI2** (tail ref 24 µA, fold ref 20.73 µA, sizes fixed) | **+83.3 PASS** | 257.4 | 0.850 | **input-tail current density is the lever**; beats global2× (+157, 293 µA, 0.97 mW) |
| current-only inI1.5 (refs 18/16.36 µA) | **+256.4 PASS** | 207.9 | **0.686** | **minimum-power tt pass found** |
| current-only outI2 (fold ref 15.27 µA) | +913.5 FAIL | 178.9 | 0.590 | output branch boost hurts |
| current-only fold96 | +1034.5 FAIL | 200.3 | 0.661 | hurts |
| nb stiff 1.39 V (base currents) | +954.1 FAIL | 146.7 | 0.484 | nb voltage alone hurts at tt |
| inI2+outI2 (=global2× branch I, nb base) | +199.9 PASS | 289.6 | 0.956 | out-boost offsets in-boost gain |

Mechanism update: E0 responds to input-pair current density / I/C recovery at
chopped nodes, not gm or W. Scaling W with I (constant Vov) fails; raising I
at fixed W passes. Mirror/cascode gm alone is null-to-small.

## 2. Corners — no selective candidate passes all

| corner | candidate | err µV | mW | prior base |
|---|---|---:|---:|---:|
| ss125/3.0 V | inI2 | +294.6 PASS | 0.751 | +583.4 FAIL |
| ff−40/3.6 V | inI2 | +428.3 PASS | 0.927 | +702.4 FAIL |
| ff125/3.6 V | inI2 | +1129.8 FAIL | 0.907 | +724.6 FAIL |
| ff125 | inI2+nb-src w5 µ (srcnb2) | +581.8 FAIL | 0.935 | nb OP 0.80→0.90 V |
| ff125 | **inI2+nb-src w10 µ (srcnb4)** | **+394.2 PASS** | 0.961 | nb OP 1.003 V; vs global4× +449.9 @ ~2.11 mW est |
| ss−40 cold/3.0 V | inI1.5 | −592.4 FAIL | 0.623 | −24.9 PASS (D-bias nb=1.596 V tuned cold) |
| ss−40 cold | inI2 | −1156.8 FAIL | 0.771 | asym −205 mV: boost breaks cold cancellation |

**Chopper verdict: FAIL corner-robust / CONDITIONAL tt.** Minimum-power tt
pass is inI1.5 @ 0.686 mW (+42% vs base 0.483 mW; global2× is 0.97 mW).
ff125 needs nb-generation boost on top of inI2; cold needs the opposite nb
direction. The real fix is nb bias tracking redesign across corners
(temperature/process-compensated nb target), then re-qualify inI1.5–2.
Global4× ff125 PASS retained as fallback. Unmeasured: MC/mismatch, real MOS
chop switches (ideal in decks), inI1.5 at ss125/ff−40, srcnb4 at tt/cold.

## 3. PGA feedback — analytic comparison

Budget (009): PGA nd ≤0.684 µV max / 0.50 preferred; 009 estimate 0.517 µV
tt excl. Rf noise. Key fundamental: any DC element injecting current noise
i_n at n1 gives Vout=i_n·Zf, Zf(50 Hz)=3.18 GΩ (Cf=1p) ⇒ need
i_n ≲0.1 fA/√Hz in-band. Cap scaling Cs32p/Cf4p divides Rf/injection noise
and droop by 4 at 4× cap area — a real lever against AFE area overflow.

| option | noise (40–500 Hz, in-ref) | other | verdict |
|---|---|---|---|
| Larger Rf 1T / 2.4T / 10T | 0.388 / 0.251 / 0.123 µV | 1 pA leakage ⇒ 1 / 2.4 / 10 V offset; pseudo-R leakage @125 °C unmeasured; fc 0.16/0.066/0.016 Hz | unresolved tradeoff |
| Periodic reset (switch ∥Cf) | kT/Cf = 8.04 µV per reset; SC-rate (819.2k) sampled ≈0.28 µV in 500 Hz analytic | digital offset tracking mandatory; steady droop unmeasured (see §4); MOS injection unmeasured | viable pending droop/leakage |
| DC servo, resistive injection Rinj100M/1G | 38.8 / 12.3 µV FAIL | injection resistor noise = Rf problem | FAIL as drawn |
| DC servo, cap injection Csv0.25p/Cf0.75p | noiseless element; servo flicker unseparated | cannot supply steady DC (sv ramps I_pump/Csv = 0.25 V/s per 63 fA ⇒ periodic re-centering); Rin100M/Cint100p area impractical ⇒ SC/digital servo | conditional, sign fix needed |
| SC feedback resistor ∥Cf | — | Req 2.4 TΩ needs Csc 0.004 fF @102.4k / 0.26 fF @1.6k | FAIL parasitics |

## 4. PGA transistor screen (5 sims; 3 invalid counted)

- Sims 20–22 INVALID: no-Rf and servo AC decks, floating n1 ⇒ singular OP
  (out 1.03–1.18 V, gain ≈0). Counted, no conclusion.
- Sim 23 servo tt AC (Ldc=1e6 H DC-only path = reset-charge condition,
  disclosed; servo OTA = ota_chop @1/8 bias, Rin100M, Cint100p,
  Csv0.25p/Cf0.75p): OP valid, idd 164.8 µA (servo adder ≈+18 µA,
  0.544 mW total). **GAIN FAIL as drawn: 0.85 @50 Hz, peaking 12.3 @500 Hz**
  — cap-injection sign wrong (correct: servo OTA inp=ns, inn=vcm) and/or
  loop phase; analytic loop corner was 5.3 Hz. inoise@102.4k
  15.69 nV/√Hz ≈ 009's 15.66 (chopped est 0.351 µV); alias estimate invalid
  under peaking ENBW. No slot remained to rerun sign-fixed.
- Sim 24 reset tt tran (chop 102.4k, reset ∥Cf 0–2 µs, +20 mV step @20 µs):
  idd 146.2 µA, 0.482 mW. Offset +788 µV in-ref, ripple 6.39 mVpp pre /
  5.27 mVpp post — same chop-glitch as 009 Rf version; reset does not fix
  chop offset. Step-gain window 6.96 (ripple/ramp-biased, not gain of
  record; 009 AC gain 7.996 retained). Post-step cycle means ramp
  +5.1 mV/cycle — step-recovery transient, **not** steady droop (steady
  520 pA would need 52 V across 009's Rf; pre-step mean/ripple match 009).
  Steady droop/leakage between resets remains unmeasured.

**Separate verdicts:** GAIN — servo-as-drawn FAIL, Rf-version 7.996 retained;
NOISE_EST — estimated only, servo/Rf/reset additions analytic above;
TRANSIENT — reset measured above, servo startup NOT measured;
**CHOPPED_NOISE_BLOCKED** (no PSS/PNoise, stationary+alias model only);
**SNDR_NOT_QUALIFIED** (20 mV/85 dB closure not claimed).

## 5. Sensor-to-ADC amplitude mapping (230 V, 10(60) A)

Shunt (Vpk = √2·I·R):

| Rsh | @0.5 A | @10 A (Ib) | @60 A (Imax) | P@60 A | I for 20 mVpk | PGA×8 out @60 A |
|---:|---:|---:|---:|---:|---:|---:|
| 100 µΩ | 0.071 mV | 1.41 mV | 8.49 mV | 0.36 W | 141 A | 68 mVpk |
| 250 µΩ | 0.177 | 3.54 | 21.2 | 0.90 W | 56.6 A | 170 mVpk |
| 500 µΩ | 0.354 | 7.07 | 42.4 | 1.80 W | 28.3 A | 339 mVpk |
| 1 mΩ | 0.707 | 14.1 | 84.9 | 3.60 W | 14.1 A | 679 mVpk |

CT (Vpk = √2·I/N·Rb): 1000:1+0.33 Ω ⇒ 4.67 mVpk@10 A, 28.0@60 A,
burden 1.19 mW; 1000:1+1 Ω ⇒ 14.1/84.9 mVpk; 2000:1+1 Ω ⇒ 7.07/42.4;
2500:1+2 Ω ⇒ 11.3/67.9 mVpk. Isolation + no primary I²R, vs phase error,
saturation, DC immunity, size/cost. Voltage channel: 230 Vrms = 325 Vpk;
divider 1618:1 ⇒ 201 mVpk, 16263:1 ⇒ 20 mVpk. Dynamic range 60 A→0.04 A
= 63.5 dB.

**Is 20 mV mandatory? No evidence it is physics- or sensor-mandated** — it
is a chosen operating point. With 250 µΩ it occurs near Imax (signal at Ib
is 3.54 mVpk); with 500 µΩ/CT burden it occurs at ~28 A with headroom to
42 mVpk at Imax through PGA×8. Scaling signal up trades shunt watts /
CT phase-saturation / headroom. Whether 85 dB in 500 Hz at exactly
20 mVpk is a hard spec is an owner/spec decision (reserved gate); billing
accuracy integrates far below 500 Hz, so SNDR at Ib is not directly class
accuracy. Do not relax spec on this analysis alone.

## 6. Ledger / next

24/24: chop 19 (6 W-scale/neg-control, 5 current-only/nb, 3 inI15+inI2
corners, 3 srcnb/ff−40/cold, 2 cold-inI15/ff125-srcnb4), PGA 5
(3 invalid AC, 1 servo AC, 1 reset tran). Decks/logs/scripts/results in
this directory (`results.json` machine-readable incl. analytic tables).

Next (new bounded budget): (1) nb tracking redesign + inI1.5 corner
re-qualification incl. cold; (2) sign-fixed cap-injection or digital
charge-packet servo AC/tran + startup, steady droop/leakage @125 °C for
reset/Rf; (3) MOS chop switches + mismatch MC; (4) owner: 20 mV spec
status, PGA channel count, AFE keepout vs cap-scaling area.
