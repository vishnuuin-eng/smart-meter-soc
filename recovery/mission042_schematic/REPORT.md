# Mission042-A — I_merge_GH schematic closure (2026-12-24)
Verdict: **CONDITIONAL_PASS — trim MC VERIFIED PASS at ff+ss PVT (n=11/family,
screen gate); settle-to-2.05 V, CMRR-DC full-range ss, SC-pin noise and 20 mV
remain FAIL (quantified, not relaxed).** Production HOLD, layout not qualified.
ngspice-42, −40..+105 °C, CM=1.65 V, Cl=3 pF, VDD tt3.3/ss3.0/ff3.6, same
integrated deck/fixtures as Mission040/041 (chop switches/clamps, trim DAC,
gen034c, ideal OTA bias currents + diode mirrors, Vref 1.216 ideal).
Candidate: I_merge_GH tail24/L1 diode3 Ipb9 µA Itail≈70 µA, in8/L2, fold8/L6,
ncasc6/L3, pmir6/L2, pcas8/L2, Wunit10, Inb11.5 µA, 2,710 µm² gate+bias.
**100 decks, 100 logs, 0 bad** (5 OP + 11 nominal-D + 66 MC-D + 7 CM-OP +
2 slew + 3 AC + 3 noise + 3 CMRRdc). 040/041 dirs unmodified (imported only).
Cross-check: nominal-D, OP margins/IDD, AC, noise and slew reproduce
Mission041 exactly (below), validating the rerun.

## 1) Trim MC PVT — VERIFIED PASS (screen, n=11/family)
Calibration frozen as 040/041 nominal method, re-measured here and identical
to 041: LSB 76.47 µV/code ff105 / 85.41 ss105, span ff 178.6 / ss 80.9 µV,
target −89.3 / −40.5 µV, nominal codes ff+5/ss+3, nominal trimmed D
ff105 −95.1, ff−40 −16.1, ss105 −0.1, ss−40 −2.2 µV.
**Code selection per corner family:** each seed's code is selected from its
code0 D at the family hot corner (ff105 with LSB_ff/target_ff; ss105 with
LSB_ss/target_ss), `code=clip(round((target−D_code0_hot)/LSB),−31,31)`, and
the same code applied at hot+cold of that family. This models per-die trim
calibrated at the hot corner; trim-at-room-temperature transfer is
NOT_QUALIFIED (not run). No code clipping (ff codes 0..10, ss −3..+7).

| family/corner | mean µV | σ µV | screen \|mean\|+3σ | max\|D\| | gate ≤500 |
|---|---|---|---|---|---|
| ff code0 ff105 (untrimmed) | −456.9 | 250.8 | 1209.4 | 861.6 | **FAIL retained** |
| ff trim ff105 | −93.0 | 19.0 | 150.1 | 114.7 | PASS |
| ff trim ff−40 | −6.2 | 80.0 | 246.1 | 134.7 | PASS |
| ss code0 ss105 (untrimmed) | −233.4 | 265.5 | 1030.0 | 656.7 | **FAIL retained** |
| ss trim ss105 | −30.8 | 23.1 | 100.0 | 63.1 | PASS |
| ss trim ss−40 | −12.2 | 102.5 | 319.7 | 190.2 | PASS |

Codes ff seeds101–111: 0,5,7,7,6,2,7,3,5,10,0. ss: −2,2,5,5,4,0,4,1,3,7,−3.
Untrimmed offset σ (code0 D σ) 250.8 µV ff / 265.5 µV ss — worse than 040
(193.6/212.6), mean offset better (−456.9/−233.4 vs −566.1/−239.2); trim
absorbs it, hot σ 19.0/23.1 µV (≈LSB/4 quantisation + DAC mismatch).
Cold σ (80.0/102.5) is span-variation dominated, worst screen ss−40 319.7
(64% of gate; 040: 286.8) — PASS with reduced margin, watch item.
nd excursion MC: max 1.86 V ff−40 / 2.38 V ss−40, min −0.023 V — within
VDD+0.3. n=11 screen is not a yield qualification (NOT_QUALIFIED for
production σ/yield; larger MC + trim-temp disposition still owed).
This closes the 041 mandatory pre-adoption item at schematic level; F3
floorplan recheck for tail24/ncasc6/pcas8 clusters still owed before layout.

## 2) ss settle to 2.05 V — FAIL confirmed static CM-range, not dynamics
OP follower ss105/3.0 V vs CM: tail margin +530.8 mV @1.25, +134.2 @1.65,
**−1.2 @1.80 (boundary), −77.3 @1.95, −104.8 @2.05, −113.6 @2.10**;
min-core @2.05 = xmpc2 −474.1 mV, nt=2.978 V (22 mV from VDD rail),
static Vos @2.05 = **+1.13 mV** (vout 2.0489). ss−40 @2.05 worse: Vos
+7.01 mV, tail −104.6, xmpc2 −539.3 mV.
Slew ss105 1.25→2.05 V: 1% settle 83.5 ns PASS, 0.1% (tol 0.8 mV)
**2899.9 ns FAIL = window end**; error plateau −1.543 mV @0.25 µs,
−1.163 @0.5, −1.151 @1.0, −1.144 @1.5, −1.140 @2.0, −1.135 @2.8 µs —
matches static Vos 1.13 mV, i.e. a static plateau, not a settling tail
(fitted "tau" 84.9 µs is plateau drift, meaningless as dynamics).
In-range step 1.25→1.85 V ss105: 1% 167.7 ns, **0.1% 231.9 ns PASS**,
err −17 µV @1/2 µs. Conclusion unchanged from 041, now OP-quantified:
PMOS-input CM ceiling ≈1.80 V at ss/3.0 V (tail at saturation edge);
2.05 V target is out of range. No spec weakening: closure needs owner
disposition (CM spec ≤~1.70 V / in-range settle step / rail-rail input).

## 3) SC-pin noise — FAIL; physical vs artifact decomposition
Noise/AC decks rerun ss105/tt27/ff105 (041 raw was deleted); results
identical to 041 (sampled-instant OTA-ref 3.9319/3.0084/3.1979 µV,
SNDR201 OTA-ref 91.16/93.49/92.96 dB, SC-pin 79.12/81.45/80.92 FAIL,
SNDR20 OTA-ref 71.12/73.44/72.91, SC-pin 59.08/61.40/60.87 FAIL).
**Computed folding estimate (fnoicor=1 PSD + measured A(f)), NOT
tran-noise; kT/C excluded (would add); ideal fixtures.**
Decomposition ss105 (OTA-ref, chopped, 10–500 Hz):
- Physical PSD: 32.60 nV/√Hz @fchop (thermal floor Sth 29.60, flicker
  corner 65.1 kHz, PSD@100 Hz 756.0 nV/√Hz). Continuous in-band noise
  only **0.719 µV**.
- Sampled-instant total **3.932 µV**: alias excess 3.866 µV = **96.7% of
  variance** (tt 97.2%, ff 97.2%) — wideband noise folding at Fs=819.2 kHz
  is the dominant physical mechanism, not in-band flicker.
- Thermal-only (flat Sth) sampled = 3.210 µV (66.7% of variance);
  flicker residual = 2.271 µV. Even a flicker-free OTA fails SC-pin/20 mV
  under instant sampling.
- Model artifact sensitivity: 534 ns aperture sampling gives 1.079 µV
  (3.6× lower) — the instant-sampling assumption, not the OTA, sets most
  of the headline number. Aperture/CIC-accurate sampled-noise model is
  NOT_QUALIFIED here; do not claim the aperture number as a pass.
- Referral artifact: SC-pin = OTA-ref ×4 (+12.04 dB) by definition.
  Requirements @85 dB: OTA noise ≤7.992 µV (201 mV OTA-ref, PASS 3.93),
  ≤1.998 µV (201 mV SC-pin, FAIL 3.93, 1.97×), ≤0.795 µV (20 mV OTA-ref,
  FAIL 4.9×), ≤0.199 µV (20 mV SC-pin, FAIL 19.8×).
Closure remains architectural (referral freeze, aperture/BW limiting,
dedicated low-noise PGA per 041) — not OTA sizing. Retained FAIL.

## 4) CMRR-DC vs CM — ss full-range FAIL, local PASS; tt/ff PASS
Follower DC sweep 1.2–2.1 V step 0.05, endpoint-inclusive local fits
(041 local 1.5–1.8 ss 111.7 dB excluded the 1.80 endpoint by float
compare; inclusive fit 105.6 dB — fit-window artifact, both ≫60;
full-range 58.3 dB reproduces 041 exactly).

| corner | full 1.2–2.1 | local 1.2–1.5 | local 1.5–1.8 | local 1.8–2.1 |
|---|---|---|---|---|
| ss105 | **58.3 FAIL** (1221.9 µV/V) | 119.7 | 105.6 | **43.5** (6690 µV/V) |
| tt27 | 118.9 PASS | 120.7 | 119.8 | 115.5 |
| ff105 | 104.7 PASS | 103.5 | 104.8 | 105.5 |

Vos ss105: 0.001 mV @1.65, 0.002 @1.80, 0.241 @1.95, 1.122 @2.05,
2.232 @2.10 — entire full-range failure is the CM>1.8 V triode region
(same mechanism as §2); tt/ff Vos ≤6 µV over full range. Adopted
CMRR-DC ≥60 dB: PASS tt/ff and ss local ≤1.8 V, FAIL ss full-range.
PSRR@fchop (56.1 dB ss, 041) not rerun — retained FAIL, unchanged.

## Retained FAIL / NOT_QUALIFIED
FAIL: 20 mV SNDR both referrals; SC-pin 201 mV; ss 0.1% settle to 2.05 V;
CMRR-DC ss full-range 58.3<60; PSRR@fchop ss<60 (041, not rerun);
untrimmed D both families. NOT_QUALIFIED: production/yield (n=11),
trim-at-room-temp transfer, tran-noise/aperture-accurate noise, kT/C,
real bias generator/Vref (ideal fixtures), layout/PEX/post-layout,
F3 floorplan recheck for I clusters.
Files: run042a.py (imports mission041 run041.py → mission040 run040.py;
resumable cache), results.json, decks/ + logs/ (100 each), run042a.log;
raw/ deleted, regenerable: `python3 run042a.py`. No zip/push (parent).
