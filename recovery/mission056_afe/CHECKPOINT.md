# Mission056 AFE chain integration — CONDITIONAL_PASS (local only, production HOLD)

2026-12-25 overnight local-only. No push, no ZIP. Read Mission047–055
checkpoints in recovery/ (053 at workspace/mission053_layout). Chain
integrated transistor-level in one deck family: PGA×8 (045/046 core,
chop 409.6 kHz, VcmP 1.45) → LPF R400k/C7.95p fc50k (046) → driver
ota_drv2_chop_x2 (054, fchop 102.4 kHz = fs/8) + bucket Cb20p (047) →
SC ADC Int1 tg049 / Int2 tg_q (049/051), Vcm from ref hybrid divider+
follower k0.25 (051/054), bias049 shared; bandgap casc22+Cpg50p+
Cvref47p (052/054) and comparator t2x2 BG-fed (050) in separate decks.
Quantizer + DAC levels behavioural [labelled, as 051]; PGA/driver bias
fixtures labelled. GF180MCU ngspice-42, fs 819.2 kHz, 28 decks
(13 chain PVT subset / 6 BG startup / 9 comp) + behavioural SNDR.
CPU shared (load to ~14); matrix bounded as planned.

## Headline: chain is functional at tt, but integration exposes 3 FAILs
## no block-level checkpoint could see. None relaxed.

1. **CM mismatch PGA 1.45 vs ADC Vcm 1.65 — FAIL as-is.** dc+20 mV tt:
   drv sampled 1.296 V, u_eff −354 mV, y_mean −0.90 (near DAC FS ±0.4,
   saturation-class). Two probes: ideal +0.20 V series shift [NOT a
   circuit] → u −155 mV, y −0.35 vs −0.388 expected, functional;
   PGA re-biased at VcmP=1.65 (within CM≤1.70 freeze) → u −153 mV tt,
   y −0.40, also functional — candidate fix, but PGA gain/ripple/offset
   at CM 1.65 is NOT qualified (045/046 all at 1.45; sampled err here
   +6.4 mV tt). Level-shift circuit or PGA-CM requal required.
2. **Vcm = VDD/2 divider is not a reference — FAIL across VDD.**
   Ref-hybrid tap tracks supply: Vcm mean 1.650 tt / **1.499 ss105
   (VDD 3.0) / 1.800 ff−40 (VDD 3.6)**. Same dc+20 mV input gives
   u_eff −155 / **−8** / −301 mV; 201 mV bypass ss105 u +348 mV
   (y +0.80 vs +0.50 tt). Block decks (051/054) held VDD nominal per
   corner analysis of err381 only. Vcm/DAC refs must be bandgap-derived
   fixed 1.65 V (or DAC FS made ratiometric by design freeze) — owner/
   architecture decision, not a sizing tweak.
3. **Vcm ripple in-modulator 132–157 mVpp — FAIL.** Hybrid k0.25/Cdec10p
   mean is right at tt (1.650 V) but every-cycle SC dumps (Int1/Int2
   caps + DAC switches) swing it ±70 mV class; 054 single-slam peak
   70 mV understated periodic in-loop load. Probe k0.5/Cdec60p:
   41.7 mVpp — still FAIL vs any mV-class budget. Needs separate
   DAC+/DAC−/Vcm nodes with real decap area + stronger buffer, or
   charge-balanced switching; ADC-KICKBACK blocker upgraded, not closed.

## Chain transistor subset (dc, last-40-cycle y, sampled drv at phi1-end)
| deck | u_eff mV | y / y_exp | lpf rip mVpp | drv sampled pp/err mV | Vcm mean/rip | IDD mA |
|---|---|---|---|---|---|---|
| dc20 as-is tt | −354 | −0.90/−0.885 | 30.3 | 3.96/+5.76 | 1.650/144 | 0.700 |
| dc20 shift tt | −155 | −0.35/−0.388 | 15.0 | 2.30/+4.90 | 1.650/145 | 0.699 |
| dc−20 shift tt | +152 | +0.35/+0.379 | 9.0 | 1.82/−8.59 | 1.650/157 | 0.713 |
| dc0 shift tt | −2.1 | 0.00/−0.005 | 5.7 | 2.03/−0.02 | 1.652/150 | 0.708 |
| dc20 shift ss105 | −8.1 | 0.00/−0.020 | 5.9 | 3.50/+1.08 | 1.499/132 | 0.683 |
| dc20 shift ff−40 | −301 | −0.75/−0.752 | 31.9 | 7.59/+9.34 | 1.800/151 | 0.719 |
| dc20 PGA-CM1.65 tt | −153 | −0.40/−0.383 | 14.9 | 2.21/+6.39 | 1.649/147 | 0.701 |
| dc201 bypass tt | +201 | +0.50/+0.502 | 11.6 | 1.53/+0.09 | 1.650/154 | 0.380 |
| dc−201 bypass tt | −201 | −0.55/−0.503 | 17.2 | 2.41/−0.22 | 1.650/144 | 0.379 |
| dc201 bypass ss105 | +348 | +0.80/+0.869 | 17.3 | 3.87/−2.15 | 1.501/135 | 0.363 |
| dc20 shift drv-nochop tt | −156 | −0.40/−0.389 | 4.3 | 1.79/+5.58 | 1.651/146 | 0.657 |
| dc20 shift ref k0.5/C60 tt | −154 | −0.40/−0.386 | 15.1 | 1.78/+4.97 | 1.649/41.7 | 0.732 |

- y tracks u_eff in every deck (no overload/clipping; out1 1.08–2.09 V,
  out2 1.33–1.85 V sampled ranges) — modulator core + bucket interface
  functional once CM is aligned. DC subset only; sine transistor SNDR
  NOT run (behavioural below).
- **Ripple chain**: PGA out 79–104 mVpp (045 base 42–64; extra is
  LPF/driver loading + chop coupling, labelled observation); LPF node
  5.7–31.9 mVpp vs 046 block 0.31 mVpp — driver chop-switch kickback
  into the 400k node dominates (nochop driver probe: 4.3 mVpp, residual
  is SC bucket kickback through driver). 047/050 driver TBs used ideal
  Vin and could not see this. Sampled drv sequence pp 1.8–7.6 mV and
  sampled err +1.1…+9.3 mV (gain-class, cal-able only if PVT-stable —
  ff−40 worst, NOT qualified). Fix paths: lower LPF R (noise/area
  trade, 046 table), driver input isolation/prechop buffer, or move
  chop to a low-Z node — next iteration, not tried here.
- Settling: sampled-at-phi1-end err above is the settling+injection
  residual; no separate resid extraction in chain decks [labelled].

## Behavioural full SNDR (CIFB, N=262144, fin 50 Hz, 0–500 Hz)
201 mV direct: ideal 119.7 / +kT/C 99.3 / +driver-alias nd0.27 µV[E]+
bucket gain-err 99.2 / +Vos1+comp-off 97.9 dB.
20 mV PGA×8→160 mV: ideal-PGA+kT/C 97.3 / +nd 0.695 µV in-ref RSS
(046 PGA+LPF-R 0.641 + 047 driver alias 0.27) **86.2 dB** / +ripple
sampled offset 20 µV in-ref + gain-err −1.4% 86.0 / +Vos/comp 86.1 dB.
20 mV direct control 79.3 dB. **Ceilings, not closure**: flicker
fnoicor=1 retained FAIL (037: 83.7–84.6 dB) NOT in model; BG noise
(052: 67 µV unchopped / 5.5 µV chopped est.) acts via DAC gain, not
modelled; Vcm ripple FAIL above not in model — real SNDR will be worse
until refs are fixed.

## Bandgap casc22 + Cvref47p startup / POR blanking
20 µs ramp: Vref final 1.2123–1.2167 V, peak = final (no overshoot),
settle1% tt 96 / ss105 75 / ff−40 107 / **ss−40 193 µs**; 200 µs ramp
tt 202 / ss−40 294 µs, still no overshoot. IDD 76–129 µA.
**POR/bias_valid blanking ≥300 µs** covers worst measured settle
(ss−40 slow ramp) [E from these decks]; POR42 remains owner-reserved,
no conversion/relay before blanking expires. LPF τ=3.18 µs and PGA
chop settle are ≪ BG settle — BG dominates startup.

## Comparator t2x2, bandgap-fed (casc22 in deck, Cvref47p)
Vid ±5/±1 mV, tt/ss105/ss−40: **9/9 correct**, delay 102–142 ns
(worst ss−40 @1 mV 142 ns vs 400 ns budget), Vref 1.212–1.216 V in
deck, pb_t1 1.69–2.11 / pb_t2 0.87–0.98 V. Kickback into real Int2
node NOT in deck (floating-cap result 050 stands, CM ~19 mV risk).

## Power / area ledger [E = estimate from block checkpoints]
Power/ch tt: PGA+buf 1.09 + driver×2 0.31 + Int1/Int2/bias 0.72 +
ref hybrid 0.22 + BG 0.39 (shared) + comp dyn 0.04 ≈ **2.76 mW/ch**;
chain deck IDD measured 0.70 mA tt excl. BG/comp (2.31 mW, consistent).
3-ch with shared BG/comp ≈ 7.7 mW [E] vs earlier 4.77 mW 3-ch figure —
PGA×8+driver×2+LPF architecture is the delta; PPA re-baseline needed.
Area/ch [E]: PGA ~6.0k + LPF 2.8k + driver×2 gate-WL 16.6k + bucket
20p MOS 5.0k + Int caps 9.5k + Int cores 4.6k + ref hybrid 3.5k +
comp drawn 10.3k (055) + bias049 drawn 4.0k (055) + BG MOS drawn
69.2k (055) + BG R/PNP/Cpg/Cvref bound 58.3k (055) ≈ **0.19 mm²/ch**,
BG-dominated and not floorplanned; vs 0.33 mm² south keepout for the
AFE — fit NOT proven, BG seed-R/Cpg/Cvref redesign (055 P0) stands.

## Retained FAIL / NOT_QUALIFIED
FAIL (new, integration): CM 1.45↔1.65 mismatch; Vcm=VDD/2 across VDD;
Vcm in-loop ripple 132–157 mVpp (41.7 best probe); LPF-node ripple
5.7–31.9 mVpp from driver chop kickback.
FAIL (carried): flicker fnoicor=1 SNDR20; BG unchopped noise 67 µV /
chopped ripple+mean-shift; driver flicker vs 0.2 µV spec (referral
freeze); trim TC at |code|>8; LDO (not in chain, 054 retained);
comp CM kickback ~19 mV.
NOT_QUALIFIED: sine/tran-noise chain SNDR; PGA at CM1.65; level-shift
circuit; bandgap-derived Vcm/DAC refs; MC mismatch chain; cap
mismatch; layout/DRC/LVS/PEX of integrated AFE (055 blocks only);
POR42/foundry/adoption reserved.
Next: (1) freeze CM architecture (PGA CM1.65 requal vs level shift);
(2) bandgap-derived fixed Vcm/DAC refs + decap sizing vs in-loop
ripple; (3) LPF-R vs driver-kickback trade; (4) then sine chain +
tran-noise. Production HOLD unchanged. No push, no ZIP (parent).
Files: run056.py, blocks056.spice, results.json, decks/ logs/ raw/
(99 MB raw local, regenerable, CACHE=1), MANIFEST.sha256.
