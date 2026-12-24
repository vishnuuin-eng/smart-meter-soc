# Mission037A — FC-mid precision gates (2026-12-24)
Verdict: CONDITIONAL_PASS on D/AC precision; **FAIL OP saturation at ss (tail triode)**
and retained noise-referral FAIL. Production HOLD. No zip/push (parent packages).
ngspice-42, temp −40..+105 °C only, CM=1.65 V fixed, Cl=3 pF, VDD tt3.3/ss3.0/ff3.6.

## Integrated deck (run037.py, 71 decks/logs, raw deleted regenerable)
FC-mid core verbatim mission036 (tail6 in10 fold8/L6 ncasc3/L4 pmir4 pcas16/L3,
Wunit10; Ipb12u Ipb2 6u Inb10.5u ideal + 036 diode mirrors, labelled — no real OTA
bias generator yet) + core125 chop network (input TG w2/l0.5, branch NMOS w3/l0.5
gate 1.6 V, diode-stack clamps w10/l0.5×2) + Mission025 trim DAC (verbatim) +
gen034c trim bias (Rset scale ff1.219/ss0.8125/tt0.975 from mission034, per-die
Rset trim modelled) + trim_ref_shared. Vref=1.216 ideal (bandgap not in loop).
IDD incl. gen/trim: tt27 0.130, ss105 0.128, ff−40 0.131, ff105 0.133 mA
(036 core-only tt 0.108 mA; delta = gen/trim/bias accounting, not hidden).

## 1) OP saturation margins — FAIL ss, PASS tt/ff
Margin = |Vds|−|Vgs−Vth|, follower CM1.65, switches static, code0.
| corner | min core margin | device | tail Vds/Vov | branch µA | switch drop nd_c−nd_a |
|---|---|---|---|---|---|
| tt27 | +267 mV | tail | 0.670/0.403 V | 6.13 | 113 mV |
| **ss105** | **−174 mV FAIL** | **tail triode** | **0.302/0.476 V** | 8.66 | 191 mV |
| ff−40 | +484 mV | fold | 1.055/0.336 V | 5.93 | 50 mV |
| ff105 | +465 mV | fold | 1.157/0.432 V | 6.05 | 58 mV |
| ss−40 | −163 mV FAIL | tail triode | 0.208/0.371 V | 10.09 | 205 mV |
Root cause arithmetic, inherent to FC-mid at ss/3.0 V/CM1.65 (not integration):
nt=CM+|Vgs,in|=2.70 V leaves tail Vsd=0.30 V < Vov 0.48 V. Tail current sags
72→66 µA (ss105) / 63 µA (ss−40), branch current rises 6→8.7/10.1 µA — which is
why ss gain/D still look good despite triode tail. All other core devices ≥+239 mV
(ss105), bias devices ≥+461 mV all corners. Fix options for parent/owner (NOT done,
sizes were specified): wider tail (m6→~18 for +margin [E], +area), wider input,
lower ss CM (≤~1.4 V [E]), or accept triode tail with CM-range restriction (below).
CM freeze question from 036 is now quantified: CM=1.65 at ss/3.0 V = triode tail.

## 2) AC follower, switches static — PASS hard, preferred except ss UGB
A=H/(1−H) as 036. Chop/clamp/trim/gen in deck (036 PM was optimistic without them).
| corner | gain dB | UGB MHz | PM° | vs 036 (no switches) |
|---|---|---|---|---|
| tt27 | 119.2 | 8.59 | 40.5 | 109.7/8.66/48.9 |
| ss105 | 105.7 | 6.82 | 39.2 | 99.5/6.90/56.7 |
| ff−40 | 114.2 | 10.25 | 42.9 | 109.9/10.34/48.7 |
| ff105 | 104.7 | 7.61 | 42.1 | — |
Hard (≥60 dB/≥28°/≥5 MHz) PASS all; preferred (≥80/≥35/≥8) PASS except ss105
UGB 6.82<8 (same miss as 036). Switch network costs PM −6..−18° (ss worst, branch
switch drop 191 mV) but PM ≥39° retained; gain rises (switch Ron in cascode source).

## 3) D settling + trim MC — PASS both corners, better than core125
Method mission033/034 verbatim (SC 2p/2p/4p, Cl3p, chop 409.6 kHz, D_of).
LSB/span re-measured on FC-mid nominal before MC (not inherited): LSB 72.0 µV/code
ff105 (81.7 ss105; core125 was 37.1 — gm halved), span ff +180 µV, ss +79 µV.
Code = clip(round((target−D_hot,code0)/72.0),−31,31), target=−span/2, hot only.
Nominal code0 D: ff105 −632, ff−40 −453, ss105 −227, ss−40 −149, tt27 −408 µV.
Nominal trimmed: ff code+8 −57/−29 µV, ss code+3 +18/+20 µV — all |D|<60 µV.
MC seeds101–111, mismatch all devices incl. trim/gen (Rset scale fixed ff):
| corner | mean | sd | screen \|mean\|+3sd | max\|D\| | gate ≤500 µV |
|---|---|---|---|---|---|
| ff105 trimmed | −94.5 | 28.6 | **180.2** | 138.8 | PASS |
| ff−40 trimmed | −50.5 | 53.9 | **212.1** | 113.9 | PASS |
| ff105 code0 | −620.8 | 185.2 | 1176.2 | 923.1 | FAIL untrimmed (trim mandatory) |
Codes +3..+12 (within ±31, coverage OK); per-seed span −44..+123 µV.
Core125/Cl3/gen034c-nominal comparison: screens 316/219 µV (mission034) → FC-mid
180/212 µV at ~0.45× IDD. Code0 sd 185 µV ≪ 0.70 mV offset-sigma gate.
Excursion: nd_a max 1.87 V ff−40 MC, 2.35 V ss−40 nominal (VDD3.0), min −23 mV —
PASS ≤VDD+0.3, no clamp-rating excursion like core125's 3.44 V.

## 4) Sampled chopped noise — ESTIMATE (mission034 folding, measured PSD+A)
fnoicor=1 .noise PSD + measured A(f), chop demod + Fs=819.2 kHz folding, 10–500 Hz.
| corner | unchop cont | chop cont | chop sampled instant | chop sampled aperture |
|---|---|---|---|---|
| ss105 | 12.98 µV | 0.69 | **3.43 µV** | 1.04 µV |
| tt27 | 11.20 | 0.46 | 3.03 | 0.71 |
| ff105 | 11.06 | 0.50 | 3.16 | 0.78 |
(OTA-referred; SC-pin-referred ×4.) PSD ss105: 654 nV/√Hz @100 Hz, 31.0 @fchop,
thermal fit 28.7 nV/√Hz, flicker corner 52 kHz. Slightly worse than core125
ss105 3.09 µV (lower gm). SNDR chopped-sampled-instant: 201 mVpk 92.3–93.4 dB
OTA-ref PASS ≥85 / 80.3–81.4 dB SC-pin-ref **FAIL**; 20 mVpk 72.3–73.4 / 60.3–61.4 dB
**FAIL both**. Referral freeze + PGA×8 path unchanged from 034/036; no topology
fix claimed. Label: COMPUTED estimate, not tran-noise measurement; kT/C not included.

## 5) PSRR / CMRR (adopted gate ≥60 dB, owner spec silent — labelled)
PSRR closed-loop follower: tt27 121.0/117.7 dB @10/500 Hz, ss105 105.4/**95.6**,
ff−40 115.4/114.9 — PASS ≤500 Hz all. At fchop 409.6 kHz: 62.2/37.7/66.7 dB
(ss105 weak — supply ripple at chop frequency is the exposure, disposition open).
CMRR AC (servo deck): @500 Hz tt 95.6, ss 85.0, ff−40 97.4 dB — PASS.
CMRR DC sweep 1.2–2.1 V: tt 119.0, ff−40 114.4 dB PASS; **ss105 full-range fit
58.1 dB FAIL adopted** — but local slope 1.5–1.8 V is 5.9 µV/V (~104 dB); collapse
is CM>1.8 V only (Vos 0.14 mV @1.85 V → 2.16 mV @2.1 V), same triode-tail root
cause. Usable CM range at ss/3.0 V is ≲1.8 V as drawn.

## 6) Slew (adopted: SR≥1 V/µs, 1% settle ≤534 ns, 0.8 V follower step)
SR 10–90%: tt 12.2/10.1, ss105 8.6/7.9, ff−40 12.5/10.6 V/µs (up/dn) — PASS.
1% settle: 231/250/177 ns up, 153/254/137 ns dn — PASS. Overshoot up 128 mV tt /
91 mV ff−40 (large-signal, PM 40° class), ss105 none. **0.1% settle ss105 2.90 µs
FAIL adopted** (slow tail, triode-tail corner; tt/ff 0.34/0.27 µs PASS).

## 7) Startup ramp (adopted: settle, no latch)
VDD ramp 10 µs, vref ramp 20–30 µs, trim enable 51 µs, ideal OTA bias currents
scaled by VDD ramp (labelled model). Out settles 1.65 V ±10 mV by 6.9–9.3 µs,
max ≤1.675 V, no latch all corners. nb_trim_i 1% settle 7.2 (ss105)–12.0 µs
(ff105) after enable, overshoot max 1.42–1.48 V (POR blanking still required,
as 034), vx final 1.216 V. IDD transient max 163–213 µA, final 128–133 µA.

## Honest limits / next
- ss tail triode is the blocking precision item: decide CM freeze vs tail/input
  resize before floorplan; re-run OP/CMRR/slew-tail after any change. D/AC pass
  *despite* it, do not read that as saturation closure.
- OTA bias still ideal currents; real bias gen + bandgap + POR/bias_valid not in
  loop. Decoder ideal sources. Rset trim modelled as process scale, no Rset MC.
- Noise is folding estimate; referral (OTA vs SC-pin) still unfrozen, 20 mV FAIL
  retained, PGA×8 path retained. PSRR@fchop ss105 37.7 dB needs disposition.
- No PEX/layout yet: PM 39–43° schematic, nd2c cap budget from 034 (~≤100 fF)
  must be re-checked at FC-mid sizes in D-signalflow floorplan.
- MC n=11 ff only (034 convention); ss MC not run (nominal ss D +18/+20 µV).
Files: run037.py, results.json (incl. gates), decks/ (71), logs/ (71). Raw deleted
(165 MB, regenerable: python3 run037.py). Production HOLD unchanged.
