# Mission046 Task A — schematic closure from papers (2026-12-24)

Context: OTA I_merge_GH bulk=vss; Mission045 PGA LPF50k ripple 0.31–0.37 mVpp
noise est. 87.4 dB ss105 vs SC canceller+Rser 85.8 dB; PSRR candidate
in m14/L1.1, TG w6, branch w9, ccnd 2pF+2k, PSRR 60.1/61.4 dB, PM 42/36°,
D cost −1107 µV ss105, trim MC rerun mandatory; PGA offset cal mandatory
(σ_in 144–161 µV). Gates unchanged, no spec weakening. Production HOLD.
No zip/push (parent; this folder is the ZIP part).

Papers → what was taken (concept only, no circuit copied):
- Pertijs & Kindt ping-pong AZ+chop (JSSC 2010): AZ before demodulation kills
  ripple at source, but needs a second input pair + AZ caps and adds AZ noise
  folding; rejected here — our ripple is edge-injection comb (045), not pure
  Vos square wave, and area/power budget is OTA-keepout driven.
- Pham A-OCL / Nam SAR AOCL+RRL: SAR binary-search offset cal with current
  DAC + ripple-reduction loop. Taken: SAR search on existing trim DAC (§3).
  RRL (continuous AC-coupled loop) deferred: extra integrator/Gm, stability
  interaction with ccnd/PM margin 0.9° — not justified while LPF/SC options
  close ripple passively.
- Lee metering PGA+SD cal: foreground digital offset/gain cal in the SD
  metering chain. Taken: digital fine offset subtraction (§3 level 2).
- Srivastava gm/ID CCIA / Cortez gm/ID ADC buffer: sizing method only;
  candidate already sized, no re-size this mission (labelled, not used).

## 1) LPF pick — RC LPF fc50k, R400k/C7.95p, conditional on ADC input type

Tran (97.7 µs, .ic at target, last 10 chop periods), PGA×8 as 045:

| variant | corner | gain | offset out µV | ripple pp mV @+20mV | sample-phase dev pp µV out |
|---|---|---|---|---|---|
| R100k/31.8p | ss105 | −7.8861 | −4 | 0.311 | 224 |
| R100k/31.8p | ff−40 | −7.7188 | +169 | 0.365 | 320 |
| R200k/15.9p | ss105 | −7.8857 | −4 | 0.313 | 226 |
| R200k/15.9p | ff−40 | −7.7176 | +171 | 0.368 | 321 |
| **R400k/7.95p** | ss105 | −7.8854 | −4 | 0.314 | 227 |
| **R400k/7.95p** | ff−40 | −7.7171 | +171 | 0.369 | 322 |
| R400k/7.95p | tt27 | −7.7955 | +87 | 0.320 | 232 |
| R800k/3.975p | ss105 | −7.8853 | −4 | 0.314 | 227 |
| R800k/3.975p | ff−40 | −7.7168 | +171 | 0.370 | 322 |

R100k reproduces 045 (0.311/0.365 mVpp) — deck audit pass (045 .ic line had
a corrupted `v(mid) v(lpf)=` token; fixed here, results unchanged).
Gain/offset/ripple are R-invariant at fixed fc (buffer Rout ≪ R): the trade
is purely noise vs cap area vs ADC drive.

Noise estimate (045 base 0.588 µV ss105 excl. LPF-R + LPF-R alias arithmetic,
sampled Fs819.2k, in-ref) and area (cap MIM 2 fF/µm² / MOS 4 fF/µm² est.,
R 1k-sheet w1 serpentine pitch bracket):

| variant | LPF-R µV | total µV ss105 | SNDR20 dB | cap MOS/MIM µm² | R µm² | total MOS+Rmid |
|---|---|---|---|---|---|---|
| R100k/31.8p | 0.127 | 0.602 | 87.4 | 7,950/15,900 | 160–250 | 8,155 |
| R200k/15.9p | 0.180 | 0.615 | 87.2 | 3,975/7,950 | 320–500 | 4,385 |
| **R400k/7.95p** | 0.254 | 0.641 | **86.9** | 1,988/3,975 | 640–1,000 | **2,808** |
| R800k/3.975p | 0.360 | 0.689 | 86.2 | 994/1,988 | 1,280–2,000 | 2,634 |

**Pick: R400k/C7.95p fc50k.** SNDR est. 86.9 dB ss105 (margin +1.9 dB vs
SC+Rser 85.8, +0.8), area 2.8k µm²/ch MOS-cap est. (vs SC caps 8pF total
≈2k MOS + switches, comparable), ripple 0.31–0.37 mVpp. R800k saves only
174 µm² for −0.7 dB — rejected. Sampled-alias phase deviation ±14 µV in-ref
pp/2 ss105 (±20 ff−40): with ADC sampling phase-locked to chop (Fs=2·fchop
synchronous) this is a fixed offset absorbed by §3 cal; signal-dependent
part (ripple @0 vs @20 mV) and phase drift remain — budget ±20 µV in-ref
worst, NOT zero. LPF20k rejected (045: same noise, 2.5× cap).

**ADC-drive caveat — new FAIL, decision-critical:** switched sampling cap
2pF at Fs resetting to Vcm on the LPF node collapses it: mean shift
@+20 mV +61.4 mV (R400k) / +22.3 mV (R100k), ripple 21.4/8.2 mVpp ss105.
Charge per cycle Cs·ΔV through R cannot recharge in Ts=1.22 µs (τ=3.18 µs).
So LPF pick is valid ONLY if ADC input is continuous/high-Z (CT modulator,
comparator, resistive DAC input with R≫400k… check) or sampling cap is
≪0.25pF (kick2 results §1b) or a buffer follows the LPF — but a wideband
buffer reintroduces sampled alias noise (045 buffer alias 0.50–0.72 µV
in-ref; total would fail). If ADC is SC-input ≥0.5pF, pick flips to
SC+Rser canceller (held cap charge-shares with ADC cap, gain error cal'd)
despite thinner noise margin. **ADC input type is now the gating freeze.**

## 1b) Kickback vs sampling-cap size (ss105)
Mean shift @+20 mV / ripple pp, ss105: R400k Cs0.5p +23.0 mV/8.67 mVpp,
Cs0.25p +13.0 mV/5.04 mVpp; R100k Cs0.5p +6.5 mV/2.52 mVpp, Cs0.25p
+3.5 mV/1.39 mVpp (dc0 shift ~0 — signal-dependent gain collapse,
gain −7.89→−6.78 R400k/Cs0.5p). No practical SC sampling cap is driven
by the LPF node. LPF⇔SC-ADC are mutually exclusive without a buffer.

## 2) D trim MC rerun on PSRR candidate — ss PASS, ff FAIL (screen+clip)

Candidate exactly as 045 final stack: in14/L1.1, TG w6, branch w9,
ccnd 2p+2k out→nd2c, Cnb1p, resistor combo_x4w1, Rnb diode-stack L2.
Nominal D code0: −1091 ss105 / −642 ss−40 / −1452 ff105 / −610 ff−40 /
−900 tt27 µV (045: −1107 ss105 reproduced). **LSB fell 85→51.5 ss / 50.7 ff
µV** (input gm up ⇒ trim current refers smaller). Hot-cal target
−span/2: −224 ss / −421 ff µV. MC n=11 seeds101–111, gate screen
|mean|+3σ≤500 and max≤500 µV:

| family | codes | code0 hot mean/σ | trim hot mean/σ/screen/max | trim cold mean/σ/screen/max | verdict |
|---|---|---|---|---|---|
| ss (cal ss105) | 11–28 | −1173/220 | −222/29/309/260 | −57/68/260/218 | **PASS** |
| ff (cal ff105) | 15–31 | −1536/217 | −407/45/**542**/491 | +102/84/355/191 | **FAIL screen, code31 clip seed111** |

Root cause is arithmetic, not mismatch: ff target −421 (half the 842 µV
nominal hot–cold span) puts hot mean at −407, screen fails before σ;
codes centred ~22 with σ≈4.3 codes (217/50.7) ⇒ clip at 31 within n=11.
ss headroom only 3 codes. Fixes, in order:
1. **Restore LSB ≈75 µV** (trim unit current ×1.45, ref PFET m16→m11):
   codes ff ~15±2.9, ss ~12±2.9, quantisation σ 22 µV still ≪ gate.
   Nominal verification §2b. MC rerun with scaled LSB still owed.
2. Retarget ff to ≈−328 µV balances hot/cold screens ≈448 µV on this MC
   data (arithmetic only, worsens clip — only valid with fix 1).
3. Periodic SAR re-cal (§3) removes span-centring entirely: residual per
   cal ≈ half-LSB + meas noise at any temperature.

## 2b) Trim LSB restore nominal
Ref PFET m16→m11: LSB 51.5→**74.8 ss105 / 73.7 ff105 µV**, D0 unchanged
(−1091/−1452 µV). Predicted codes ff ~15±2.9σ, ss ~12±2.9σ, headroom
≥13 codes at mean+3σ. Nominal only — MC rerun with scaled LSB owed
before adoption; retarget ff ≈−328 µV then balances screens.

## 3) SAR-assisted offset cal — concept implemented + budget

`sar_cal.py` (self-test PASS): level-1 SAR binary search on sign(D(code)−
target) over existing trim DAC, ≤6 decisions, within 1 code of direct
compute on all 22 MC seeds (decisions=6, agree_within1 all True; seed111
ff 5 decisions at clip). Sign-only ⇒ immune to ADC gain error; needs only
averaged D sign measurement through SC/ADC path at foreground cal.
Sign-only SAR picks first code ≥ target ⇒ centre with target−LSB/2
(half-LSB bias found in first analytic pass, corrected).
Analytic MC (20k, D0~N(−1100,250), LSB85 model): residual σ 24.5 µV (meas-noise 0), 26.5 @10 µV, 35.0 @25 µV, 52.3 @50 µV,
p99|resid| 42–133 µV — SAR is meas-noise tolerant to ~25 µV.
Level-2 digital fine cal (Lee): PGA σ_in 161 µV worst, range needed
±547 µV in-ref (3σ+nominal), digital LSB 5 µV in-ref, residual σ
7.1–21.1 µV in-ref for cal meas-noise 2–20 µV (drift σ6.7 µV dominates
below 5 µV meas noise); cal averaging τ=10 ms ⇒ meas noise ≈0.19 µV
in-ref (PSD approx from 045 total, labelled estimate) — meas noise is
NOT the limiter if ≥1 ms averaging is allowed at cal. Refresh policy:
foreground at power-up + zero-current/shorted-input opportunities;
temperature-triggered re-SAR if ΔT>~30 °C since cal (span 449–842 µV
over 145 °C ⇒ ~3–6 µV/°C D drift).
Not implemented: SAR RTL/FSM, D-sign measurement deck (comparator/ADC
path), RRL, ping-pong AZ. Those are next-slice, labelled.

## Retained FAIL / NOT_QUALIFIED
FAIL: ff trim MC screen 542 µV + code31 clip (candidate as-is); ADC SC
kickback into LPF node (2pF: +61 mV R400k); SC canceller alone noise
(045, retained); untrimmed PGA offset (045, cal mandatory).
NOT_QUALIFIED: LPF pick pending ADC input-type freeze; MOS-cap density/
voltage coefficient/leakage @105 °C for 7.95pF; LPF R TC/process fc spread
(±20% fc ⇒ ripple/noise shift unrun); trim MC with restored LSB; SAR
measurement path + RTL; PGA re-qual on PSRR-candidate core (045 cross-slice,
still owed — PGA decks here use 044 PGA core); noise is estimate, not
tran-noise; layout/PEX; yield (n=11 screen).

## Files
run046.py (lpf/kick2/trim/trimscale/sar), sar_cal.py, results_lpf.json,
results_kick2.json, results_trim_mc.json, results_trimscale.json,
results_sar.json, run046.log, run046b.log, pga/decks+logs (raw regenerable,
~340 MB), trim/decks+logs (raw regenerable). No zip/push (parent).
