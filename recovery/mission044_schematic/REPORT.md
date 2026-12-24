# Mission044 — schematic slice (2026-12-24)

Owner freezes applied: PMOS I_merge_GH bulk=vss, CM≤1.70 V, keepout
restated ≥18.7k µm² (physical, not re-checked here), dedicated chopped
PGA×8. Baseline Mission043. ngspice-42, GF180MCU, VDD tt3.3/ss3.0/
ff3.6, −40..+105 °C, fchop 409.6 kHz, Fs 819.2 kHz. Production HOLD.
No zip/push (parent).

Verdict summary: **Hot-cal trim MC bulk=vss PASS ff/ss (screens
117.5–327.4 µV vs 500, n=11). Dedicated chopped PGA×8: CT
cap-feedback FAILS as drawn (DC path: gain@10 Hz, Rdc noise, and
chopped-tran charge-pumping collapse to ~0.25 V); resistive
R1=2k/Rf=16k/Cfb47p + chopped I-core buffer + Cmid10p compensation
is the working architecture — AC gain 7.9997 all corners, chopped-tran
gain −7.86 avg, offset +44 µV out, ripple 17–64 mVpp before LPF (cold ff worst)
(ripple reduction/synchronous sampling still owed), noise ESTIMATE
0.588 µVrms in-band ss105 with LPF50k → SNDR20 est. 87.6 dB
(+2.6 dB margin, estimate not tran-noise, ADC/LPF noise excluded).
PSRR@fchop: bias-RC filtering falsified (54.5→53.6 dB ss105, and D
breaks in-deck); path is core/loop-gain, in10 gives 56.6 dB/PM34.7°
best trade, still <60 adopted gate — FAIL retained, no variant
reaches 60 dB with PM≥35°.**

## 1) Integrated chopped PGA×8 (pga2 core + chop switches)

Core: tail48/L1 in24/L2 fold16/L6 ncasc12/L3 bulk=vss pmir12/L2
pcas16/L2, diode6 ipb18 µA Itail≈142 µA, inb11.75 µA branch22.3 µA,
verbatim input-TG (w2/l0.5) + branch NMOS (w3/l0.5, 1.6 V) + clamps.
Vcm=1.45 V (out 1.45±0.16 V < 1.70 freeze; ADC level-shift owed).
Follower ss105: gain111.2 dB, UGB12.35 MHz, PM9.0° (Cl3p; PM46.9°/
UGB5.40 MHz with Cl13p), min margin131 mV (xmnf1), IDD0.217 mA,
0.651 mW. tt27 gain112.8/UGB16.3/PM21.9; ff105 110.1/15.0/26.4.
Gate+bias area ≈5,500 µm² (043) + buffer ≈2,710 µm² + R/C passives
(area not claimed, cap density unconfirmed).

### 1a) CT cap-feedback Cs16p/Cf2p — FAIL as drawn
AC ss105: Rdc100M gain@500Hz 4.31; Rdc10G gain 6.27@10Hz /
7.975@100Hz / 7.999@500Hz (corner7.96 Hz, −22% at band edge);
Rdc1T gain7.9995@10Hz but DC OP vout=1.05 V (floating node,
leakage-set) — not a design point. Rdc noise (deck onoise PSD
difference vs 1T, referred): 180/17.6/3.6 nV/√Hz @10/100/500 Hz
for 10G, integrated ≈0.56 µVrms referred alone — plus OTA
0.565 µV ⇒ ≈0.80 µV total, at/over the 0.795 µV budget before
gain-error. DC servo arithmetic: Gm-C servo corner2 Hz needs
gm≈28 pS at Cint20p (en_thermal≈27 µV/√Hz, noise-integral fatal)
or Cint≈716 nF at gm1 µS — on-chip infeasible as drawn.
Chopped tran (Rdc10G, ±20 mV DC): output collapses to ~0.25 V
mean, drifting +~10 mV/period, ripple114–134 mVpp, gain≈0 —
chop charge pumping into the floating inn/Cf node overwhelms
Rdc bleed; persists with Cl13p compensation. **CT cap-feedback
with this chop scheme is rejected on evidence** (would need
strong DC servo/reset/auto-zero redesign, not a tweak).

### 1b) Resistive + chopped buffer + Cmid10p — working candidate
R1=2k Rf=16k Cfb47p (inverting, gain −8), buffer = I-core sizes
(tail24 in8 fold8 ncasc6 pmir6 pcas8, bulk=vss) chopped same clock,
feedback from buffer out. Without compensation the loop oscillates
(185 mVpp even with chop static — loop instability, not chop
ripple; loop PM≈19° at 11.9 MHz OTA-only). **Cmid10p at PGA-OTA
output/buffer input fixes it** (Cfb220p and Cnd2p do not).
AC gain: 7.9997–7.9998 @500 Hz all tt/ss/ff −40/+105 (+tt27)
(−0.003%), BW170–187 kHz, no peaking; IDD0.329–0.331 mA,
0.987 mW ssm40 – 1.190 mW ff105. Corner table §1d.
Chopped tran ss105 (period means, last 10 periods): offset
+44 µV out (5.5 µV in-ref); gain −7.910 (+20 mV) / −7.813
(−20 mV), avg −7.86 (−1.7% dynamic gain error vs AC, 1.2%
asymmetry — charge-injection/dynamic, calibration owed);
ripple ss105 17.1 mVpp @0, 42.4/42.7 mVpp @±20 mV (rms1.0/4.9/5.9 mV);
ss−40 offset −12 µV out, gain −7.88/−7.80 avg −7.84, ripple
16.9/46.7/46.1 mVpp; ff−40 offset +214 µV out, gain −7.78/−7.58
avg −7.68 (−4.0% dynamic, 2.6% asymmetry — worst), ripple
20.0/55.6/63.6 mVpp, nd ≤2.00 V (ss−40 nd ≤2.57 V <3.3 abs-max
screen). Before LPF — LPF50k gives ≈−18 dB at fchop ⇒ ~5–8 mVpp residual
estimate, still ~3% of 160 mVpk signal: **ripple reduction loop
or synchronous sampling at fixed chop phase (Fs=2·fchop) is
required, NOT_QUALIFIED here**. Step +20 mV: period-mean within
1% in ~2 periods, ~0.1% in ~3 periods (7.3 µs). nd excursion
≤2.42 V, ≥0.065 V.

### 1c) Noise / 20 mV SNDR — ESTIMATE (not tran-noise)
Method: fnoicor=1 .noise PSD (static chop phase, integrated
switches/clamps) + measured A(f), chop folding (odd harmonics),
β(f) incl. Cfb, 1-pole LPF, sampled-instant alias Fs819.2k,
10–500 Hz. NOT tran-noise (409.6 kHz chop + 10 Hz band ⇒
>0.1 s tran at ns steps, infeasible; labelled estimate).
Integrated-core PSD ss105: Sth21.3 nV/√Hz, PSD@fchop22.6
(core-only pga2 bracket was 12.8/14.8 — switches/clamps/bias
cost ~1.6× PSD; 043 ~90 dB bracket was optimistic).
OTA-only sampled: no-LPF 0.675 µV (Cmid-compensated A(f)),
LPF100k 0.562, 50k 0.562, 20k 0.562 µV.
Budget ss105 LPF50k: OTA0.562 + resistors0.152 (R1 2k/Rf 16k
thermal, alias-shaped) + buffer0.083 (onoise folding, /8)
= **0.588 µVrms ⇒ SNDR20 est. 87.6 dB**, 26% below 0.795 µV
requirement (referral: PGA input, 20 mVpk sine, 10–500 Hz).
No-LPF compensated total 0.998 µV/83.0 dB ss105 FAIL (uncompensated
A(f) arithmetic 1.52 µV/79.4) — BW limiting mandatory at hot
corners; cold no-LPF estimate passes marginally (ss−40 85.1,
ff−40 87.0 dB) but buffer alias dominates, do not rely on it.
All-corner budget §1d; ss105 binding. Excluded: LPF resistor/
cap noise (kT/C in-band referred ≈32 nV at C100p, arithmetic),
ADC noise/referral (SC-pin ×4 question still open), ripple
aliasing, mismatch/offset drift, layout PEX. **85 dB at 20 mV
is estimate-pass with 2.6 dB margin, NOT qualified.**

### 1d) Corner table — resbuf+Cmid10 (AC measured, noise ESTIMATE)
| corner | gain@500Hz | BW kHz | IDD mA/mW | Sth/PSD@fchop nV/√Hz | total LPF50k µV / SNDR20 est dB | no-LPF µV/dB |
|---|---|---|---|---|---|---|
| ss105 | 7.9997 | 170 | 0.330/0.989 | 21.3/22.6 | 0.588 / 87.6 | 0.998/83.0 FAIL |
| ss−40 | 7.9998 | 178 | 0.329/0.987 | 15.1/16.4 | 0.427 / 90.4 | 0.787/85.1 |
| ff105 | 7.9997 | 178 | 0.331/1.190 | 15.2/16.6 | 0.446 / 90.0 | 0.819/84.7 FAIL |
| ff−40 | 7.9998 | 187 | 0.330/1.188 | 10.2/11.7 | 0.316 / 93.0 | 0.632/87.0 |
| tt105 | 7.9997 | 178 | 0.330/1.089 | 17.0/18.4 | 0.489 / 89.2 | 0.867/84.3 FAIL |
| tt−40 | 7.9998 | 178 | 0.330/1.087 | 11.4/12.9 | 0.344 / 92.3 | 0.664/86.6 |
| tt27 | 7.9998 | 178 | 0.330/1.089 | 14.1/15.5 | 0.412 / 90.7 | 0.761/85.4 |
Follower (Cl3p) PM 8.6–29.5° all corners (ss worst) — PGA loop
relies on Cmid10; Cl13-proxy PM 46–58°. Min core margin
131 mV ss105 (xmnf1) to 308 mV ff−40. Estimate excludes ADC/LPF
noise, ripple alias, mismatch MC — NOT tran-noise, NOT qualified.

## 2) PSRR@fchop — bias filter falsified, FAIL retained
Integrated OTA bulk=vss follower CM1.65. Base ss105 PSRRcl:
105.4 dB@500Hz, 86.7@10k, 66.8@100k, **54.5@fchop**, 46.4@1M
(041 bulk=nd was 56.1). Bias-node transfers @fchop: pb_tail
0.0 dB (tracks VDD, Vsg constant), pb_fold −83, nb_cascn −48.7.
RC variants (100k/20p each): cnb100p 54.5, tailRC 53.6, foldRC
54.5, nbRC 54.5, allRC 53.6, allRC50p 54.1, allRC500k 53.6,
allRC+trim-gate-RC 53.6 dB — **no improvement, tail RC hurts**
(UGB8.36→8.51 MHz, PM40.5→41.1°). D-nominal ss105 code0:
base −266.0 µV (reproduces 043); tailRC −3,295, nbRC −9,638,
allRC −9,471, allRC_trim −24,047 µV — bias RC breaks D in-deck
(split-node .ic/tau artifact possible, but with zero PSRR gain
the variants are rejected regardless).
Path isolation ss105 @fchop: no-trim 54.5, core-only (no chop/
clamps/trim) 54.7 ⇒ core/loop-gain path (A@fchop28.7 dB), not
trim/chop/bias gates. Long cascodes 47.7 (UGB loss), supply
RC100Ω/1nF 35.4, output shunt47p 55.6 (UGB/gain500 cost,
rejected), chop-gates-to-VDD 56.4 (real-driver sensitivity,
+1.9 dB — deck idealisation noted).
Input upsize (same IDD0.133 mA): in10 **56.6 dB, gain108.6,
UGB8.79 MHz, PM34.7°, tail margin167 mV**; in12 57.9 dB/PM29.8°;
in16 59.4 dB/PM22.0° FAIL PM; in16+biasup 59.2 dB/IDD+25%/PM18.8°.
**No variant reaches adopted 60 dB with PM≥35° at ss corners.**
Corner check base→in10 PSRR@fchop/PM: ss−40 53.2/31.9°→56.3/24.8°
(in10 PM FAIL cold, base PM also <35 preferred — new retained
FAIL), ss105 54.5/40.5→56.6/34.7, tt105 60.4/48.6→61.3/45.1,
tt27 61.5/49.2→62.4/45.7, ff105 62.5/50.6→63.4/47.8,
ff−40 65.2/51.7→66.1/49.1, tt−40 62.8/49.8→63.7/46.3.
PSRR FAIL is ss-only; in10 helps +0.9–3.1 dB everywhere but costs
PM −2.6…−7.1°. in10 is the best ss105 trade (+2.1 dB, gate area
+80 µm²) but needs
full re-qualification (D MC, noise, layout fingers, keepout)
before adoption — not adopted here. PSRR@fchop <60 FAIL retained;
system disposition (supply ripple at fchop budget / ripple-
reduction loop / in10 re-qual) is owner/next-mission decision.

## 3) Hot-cal trim MC bulk=vss ff/ss — PASS (screen n=11)
Cal at ff105/ss105 code0 MC, LSB/target from 043 bulk_vss nominal
(ff75.64 µV/code, target−85.4; ss85.10, target−41.3), same code
hot+cold, seeds101–111, gate |mean|+3σ≤500 and max≤500 µV.
66 D decks, 0 bad. No code clipping (ff −1..10, ss −3..7).

| family (hot-cal) | code0 mean/σ µV | trim hot mean/σ/screen/max | trim cold mean/σ/screen/max |
|---|---|---|---|
| ff (cal ff105) | −445.3/247.0 FAIL | ff105 −92.2/22.2/**158.8**/125.2 PASS | ff−40 −8.2/72.7/**226.2**/133.7 PASS |
| ss (cal ss105) | −244.6/265.8 FAIL | ss105 −35.2/27.4/**117.5**/80.9 PASS | ss−40 −16.7/103.6/**327.4**/204.2 PASS |

nd excursion max1.864 ff / 2.380 ss V, min−0.022 V, within
VDD+0.3. Hot-cal vs 043 room-cal (bulk=vss): hot screen better
(ff158.8 vs269.5, ss117.5 vs310.4), cold screen ff similar
(226.2 vs208.3), ss worse (327.4 vs166.2). Worst screen
ss−40 327.4 µV = 65% of gate. **Both hot-cal and room-cal trim
transfer are now qualified at screen level under bulk=vss**
(n=11, not yield; ideal bias/Vref fixtures; layout/PEX owed).
Untrimmed FAIL retained.

## Retained FAIL / NOT_QUALIFIED
FAIL: CT cap-feedback PGA (DC/noise/tran collapse), PGA no-LPF
alias hot corners, PGA ripple before LPF (17–64 mVpp),
PGA dynamic gain error ff−40 −4.0%, PSRR@fchop ss
53.2–54.5 dB base / 56.3–56.6 in10 (<60), ss−40 PM31.9 base/
24.8 in10 (<35 preferred), bias-RC PSRR variants + D break,
untrimmed D ff/ss, 20 mV/SC-pin as-is OTA (043, unchanged),
CMRR-DC ss (043, not rerun).
NOT_QUALIFIED: PGA ripple reduction/sync sampling, dynamic gain
error calibration, ADC referral freeze, LPF implementation/noise,
tran-noise, PGA mismatch MC/offset drift, in10 PSRR re-qual,
real bias/Vref, post-layout anything, yield.

## Files
run044.py (phases pga/psrr/psrr_diag/psrr_check/hotcal/corners,
resumable cache; cmid10/in10 ad-hoc decks preserved as .spice,
corners phase reproduces cmid10/in10 at all corners),
results.json (merged incl. corners) + results_*.json, REPORT.md,
run044_*.log; pga/ psrr/ hotcal/ psrrcheck_*/ decks+logs
(226 decks). raw/ deleted, regenerable: `python3 run044.py`
(2-parallel; D/tran decks CPU-heavy). No zip/push (parent).
