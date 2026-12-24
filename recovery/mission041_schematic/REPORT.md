# Mission041 — Priority A schematic closure: retained-FAIL root cause + candidates (2026-12-24)
Verdict: **CONDITIONAL_PASS — UGB-preferred closed and area/power/noise/PM/margin
improved by candidate I; 20 mV SNDR, SC-pin referral, ss 0.1% settle-to-2.05 V and
CMRR-DC full-range remain FAIL (root-caused, not relaxed).** Production HOLD.
ngspice-42, −40..+105 °C, CM=1.65 V, Cl=3 pF, VDD tt3.3/ss3.0/ff3.6, same integrated
deck/method as Mission040 (chop switches/clamps, trim DAC, gen034c, ideal OTA bias
currents + diode mirrors, Vref 1.216 ideal — fixtures unchanged/labelled).
Sim count: **259 decks** (9 candidates incl. base040 rerun × 26 OP/AC/PSRR/CMRR/noise/
slew/cmrange + 14 diagnostics + 11 nominal-D for pick I), 0 bad decks.
Base040 rerun reproduces Mission040 exactly (gain/UGB/PM/noise/CMRR/slew), validating method.

## Pick (provisional, D-MC reverify required before adoption/layout)
**I_merge_GH: tail24/L1 (diode3, Ipb9 µA, Itail≈70 µA), in8/L2, fold8/L6,
ncasc6/L3, pmir6/L2, pcas8/L2, Wunit10, Inb11.5 µA (branch 10.76 µA ss105).**
Gate+bias **2,710 µm² (−350, −11.4% vs 040)**; IDD 0.132–0.138 mA (+6.4% ss105:
0.1334 vs 0.1254 mA). Gain 104.8–118.1 dB, **UGB 8.46 ss105 / 9.40 ff105 MHz
(preferred ≥8 PASS all corners, was 6.66/7.08 FAIL)**, PM 38.9–48.9°
(preferred ≥35 PASS, was ss 36.4), saturation margin +134.2 ss105 / +67.6 ss−40 mV
(was +92.0/+37.2), chopped sampled-instant noise ss105 **3.93 µV** (was 4.30;
tt27 3.01, ff105 3.20), SNDR201 OTA-ref 91.2 dB ss105, PSRR@fchop ss 56.1 dB
(was 48.8, still <60), CMRR AC@500 Hz ss 92.5 dB, 1% settle ss105 83.5 ns.
Levers: pcas16/L3→8/L2 + ncasc3/L4→6/L3 shrink nd/output-node cap (nd pole up:
UGB/PM/noise all improve at −640+… µm² net), pmir4→6 flicker, tail16→24 margin,
Inb10.5→11.5 branch gm. Nominal D for I: see §5. **Trim MC (ff+ss, seeds101–111)
NOT rerun — mandatory before replacing 040 pick / F3 layout; F3 clusters change
(tail24, ncasc6, pcas8) so floorplan must be rechecked.**

## 1) Root causes (transistor-level, simulated)
- **ss105 0.1% settle 2.90 µs = static CM-range error, NOT dynamics.** Error plateaus
  −1.167 mV @1 µs, −1.162 mV @2 µs (never decays; 2.90 µs is window end, tol 0.8 mV).
  Cnb hypothesis (Rnb90k×Cnb10p doublet) **falsified**: Cnb 1p/2p/100p settle/PSRR/AC
  identical. Step 1.25→1.85 V (in CM range): 0.1% settle **259.9 ns PASS**, err −17 µV.
  Physics: PMOS input at ss105/3.0 V needs CM ≤ VDD−Vsd_tail−Vsg_in ≈ 3.0−0.17−1.09
  ≈1.74 V; follower target 2.05 V is fundamentally out of range (rail-rail/NMOS-input
  or gate redefinition to in-range step required — owner disposition, not relaxed here).
  All candidates plateau −0.81…−1.15 mV (B bias-up −10.07 mV, worst); none closes it.
- **CMRR DC ss 58.0 dB full-range = same CM>~1.8 V tail/input triode.** Local slope
  1.5–1.8 V = 114.7 dB (base) / 111.7 dB (I); Vos@2.1 V 2.32 mV base, 2.23 mV I,
  1.80 mV G. Tail widening helps margin@1.65/1.8 V (I tail margin@1.8 ss105 −1.2 mV
  vs base −38.5) but CM 1.95/2.1 V still triode (pcas2 min −554 mV I). Only G reaches
  60.3 dB full-range fit (adopted ≥60, marginal +0.3); I 58.3, H 59.3 FAIL retained.
  Honest spec: CM ≤~1.70 V ss/3.0 V (040 recommendation stands; I extends margin, not range to 2.1 V).
- **UGB <8 MHz ss/ff105 = nd-node pole (pcas16/L3 gate cap + ncasc3 gm), not gm_in**
  (gm_in ss105 224 µS ⇒ gm/2πCl = 11.9 MHz ideal vs 6.66 measured). Shrinking pcas /
  widening ncasc (E/G/H/I) raises UGB to 7.53/7.82/8.14/8.46 ss105 with PM/noise
  improving — confirms pole location. Input widening (C/D/F in10–12) also raises UGB
  but collapses ss PM to 28.6–33.0° (input cap/nd pole) — rejected.
- **Noise worse than 037 / SC-pin / 20 mV = sampled-instant wideband aliasing.**
  Chopped continuous 10–500 Hz noise is only 0.70–0.73 µV ss105; sampled-instant
  3.93–4.64 µV (aperture-534ns 1.04–1.13 µV). Raising gm/UGB (C) *worsens* sampled
  noise (4.63 µV, more alias BW); flicker PSD@100 Hz improves with in WL (723→630
  nV/√Hz C) but sampled total does not. OTA tweaks move sampled noise only ±8%:
  no candidate approaches SC-pin requirement (OTA noise ≤2.00 µV for 201 mV/85 dB
  SC-pin-ref; best 3.93) or 20 mV requirement (≤0.795 µV OTA-ref; best 3.93, 4.9× gap).
  Closure is architectural: referral freeze (OTA-ref passes 201 mV), aperture/BW
  limiting before sampling, and/or PGA — not OTA sizing. kT/C still excluded, estimate
  is computed folding (fnoicor=1 PSD + A(f)), not tran-noise.
- **PGA×8 referral (computed estimate, same PSD/A(f), β=1/9):** same-OTA-in-gain-8
  input-ref sampled noise 1.62 µV ss105 (I) vs required PGA noise ≤0.60 µV
  (sqrt(0.795²−(3.93/8)²)); total would be 1.69 µV ⇒ SNDR20 ≈67.5 dB FAIL.
  PGA must be a dedicated ~2.7× lower-noise design (larger input WL, BW-limited/
  aperture-sampled) — PGA×8 with this OTA does **not** close 20 mV. Prior PGA
  estimates assuming ~0.6 µV PGA noise remain a PGA design target, not evidence.

## 2) Candidate table (ss105 unless noted; area gate+bias µm²)
| cand | change vs 040 | area | IDD ss mA | marg ss105/−40 mV | gain/UGB/PM ss105 | UGB ff105 | noise ss µV | CMRRdc ss dB | PSRR@fchop ss | verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| base040 | — | 3060 | 0.1254 | +92/+37 | 115.2/6.66/36.4 | 7.08 | 4.30 | 58.0 | 48.8 | reference |
| B biasup | Ipb12 Inb14 | 3060 | 0.1563 | +13/−19 | 104.5/7.50/38.1 | 8.36 | 3.96 | 39.0 | 40.9 | REJECT margin/CMRR/settle |
| C in12+brup | in12 Inb12 | 3220 | 0.1373 | +149/+32 | 109.7/8.12/28.6 | 9.13 | 4.63 | 58.0 | 55.0 | REJECT PM/noise/area |
| D tail28in10 | tail28 in10 | 3280 | 0.1267 | +182/+102 | 117.7/6.94/30.9 | 7.38 | 4.55 | 61.1 | 53.6 | REJECT PM/noise/area |
| E cascmir | ncasc4 pcas12/L2 pmir6 | 2740 | 0.1254 | +92/+37 | 115.9/7.53/33.2 | 8.01 | 4.13 | 61.0 | 51.8 | strong, PM pref FAIL |
| F combo | D-ish+E+Inb12.5 in10 | 2910 | 0.1413 | +167/+56 | 109.1/8.96/33.0 | 10.15 | 4.14 | 59.6 | 57.6 | PM pref FAIL |
| G cascmir2 | tail20 ncasc6/L3 pcas8/L2 pmir6 | 2660 | 0.1236 | +116/+55 | 116.4/7.82/35.1 | 8.41 | 4.08 | 60.3 | 54.3 | runner-up: smallest/lowest IDD, UGB ss pref FAIL narrow |
| H combo-in8 | tail24 Inb11.5 E | 2830 | 0.1334 | +134/+68 | 112.2/8.14/36.4 | 8.97 | 4.04 | 59.3 | 54.9 | strong |
| **I merge GH** | **tail24 Inb11.5 ncasc6/L3 pcas8/L2 pmir6** | **2710** | **0.1334** | **+134/+68** | **112.2/8.46/38.9** | **9.40** | **3.93** | **58.3** | **56.1** | **PICK provisional** |
Ranking (multiobjective: hard gates → preferred UGB/PM → noise → area → IDD → margin):
I > H > G > E > F > base040 > D > C > B. G wins area/IDD/CMRRdc, loses UGB-pref;
if CMRR-DC full-range ≥60 is weighted above UGB-pref, G is the alternative pick —
both still fail 20 mV/SC-pin/settle-to-2.05 V, so neither is full closure.

## 3) Pick I detail
AC: tt27 118.1 dB/10.44 MHz/47.1°, ss105 112.2/8.46/38.9, ff−40 114.3/12.54/48.9,
ff105 104.8/9.40/47.8 (hard+preferred PASS all). OP margins min-core +134.2 ss105,
+67.6 ss−40 mV (tail-limited); IDD tt27 0.1346/ss105 0.1334/ss−40 0.1323/ff105
0.1379 mA. Noise chopped sampled-instant 3.93/3.01/3.20 µV ss105/tt27/ff105;
SNDR201 OTA-ref 91.2 dB ss105 PASS, SC-pin 79.1 FAIL; SNDR20 71.1/59.1 FAIL.
PSRR cl ss105 110.2 dB@500 Hz PASS, 56.1@fchop exposure retained. CMRR AC@500 Hz
ss 92.5 dB PASS; DC full-range 58.3 FAIL, local 1.5–1.8 V 111.7 dB.
Slew 1% tt/ss/ff−40 174.9/83.5/126.7 ns PASS; 0.1% tt 233.1/ff−40 166.3 PASS,
ss105 FAIL static −1.151 mV plateau (target out of CM range, §1).

## 4) Retained FAILs (not relaxed, all candidates incl. pick I)
20 mV SNDR both referrals (best 71.1/59.1 dB vs 85); SC-pin 201 mV (79.1 vs 85);
ss105 0.1% settle to 2.05 V (static CM-range, §1); CMRR DC ss full-range for I
(58.3 vs adopted 60; G 60.3 marginal pass is the exception); PSRR@fchop ss <60
(best F 57.6); noise is computed folding estimate, not tran-noise, kT/C excluded;
ideal bias/Vref/decoder fixtures; untrimmed D (040, unchanged assumption);
D trim MC for I not yet run (§5).

## 5) Nominal D (pick I, code0 + trim cal, 040 method)
LSB 76.5 µV/code ff105 / 85.4 ss105 (040: 77.5/86.0); span ff 178.6 / ss 80.9 µV
(040: 174.6/88.5); codes ff +5 / ss +3. Nominal trimmed D: ff105 −95.1, ff−40 −16.1,
ss105 −0.1, ss−40 −2.2 µV (040: −114/−60/+2/+7) — trim mechanism intact, no nominal
regression. Excursion nd max 2.37 V ss−40 (VDD3.0, PASS ≤VDD+0.3). MC not run.

## 6) Next steps
1. D trim MC ff+ss seeds101–111 for I (and G if CMRRdc-weighted) before adoption.
2. Owner freezes unchanged: noise referral, 20 mV/PGA architecture (dedicated
   low-noise BW-limited PGA target ≤0.60 µV input-ref ss105), CM range spec
   (≤~1.70 V ss/3.0 V), settle-gate step disposition (in-range step passes 260 ns),
   PSRR@fchop disposition.
3. Layout: F3 floorplan recheck for tail24/ncasc6/pcas8 clusters + nd-cap budget
   (PM ss 38.9° schematic headroom improved vs 36.4, PEX will eat margin).
Files: run041.py (imports mission040 run040.py), results.json, per-candidate
<name>/{decks,logs}/ + diag_*/ (raw deleted, regenerable: python3 run041.py;
nominal-D decks in I_merge_GH/decks/d_nom_*). Deck/log count: 259 decks, 259 logs, 0 bad.
No zip/push (parent). Production HOLD.
