# Mission106 dynamic-residual measurement: x4 BG SNDR straddle settled
2026-12-27 GF180 3.3V schematic only, layout gated, NO push, production
HOLD, <=105C gates, no spec relaxation. Budget frozen Mission103:
SNDR20>=85dB incl BG multiplicative noise; BG total <=38.9uVrms
(0.1-500Hz, fnoicor=1) with PGA fold 0.5076uV + other 0.413uV.
Verdict: straddle SETTLED PASS at schematic level. Measured dynamic
residual gives x4 total 33.7-36.4uV, SNDR20 85.17-85.36dB tt27+ss105
(buffer lo-hi and folding bound included), vs Mission105 guessed
84.80-85.22dB. Margin is thin (+0.17..+0.36dB), 0 fully qualified,
AFE NOT closed, flicker not "closed" for production (layout/PEX,
ff-40 dynamic, buffer eff [E], foundry fnoicor all retained).
Failures retired: 1 (dynamic residual [E/U] guess -> measured).

## 0. Anchors reproduced first [M]
x1 static tt27 104.025uV Idd 121.36uA, ss105 110.258uV Idd 123.04uA:
Mission105 exact. Quiet-clone decks: OP vref/Idd identical to base
(noia-only change), so difference spectra are clean.

## 1. Method (replaces dyn_frac guess)
(1) Group flicker spectra [M]: binned-model quiet clones (noia=1,
DC-identical, generated from PDK at runtime) per device group on x1
core; S_group(f)=S_base-S_groupoff, tt27+ss105.
(2) Retention factors [M]: per-device delvto offset injection,
dynamic tran chain (DEM+servo-chop+SC-notch+chop2 buffer, 24 cycles)
vs frozen static OP transfer. Slow flicker sees the DC LPTV transfer.
(3) LPTV effective spectrum, x4=x1/2 (independent cores incl own
DAC/PTAT; Mission105 static ratio 0.4997 [M]).

## 2. Group decomposition [M] x1, 0.1-500Hz fnoicor=1
| group | tt27 uV | var% | ss105 uV | var% | dynamic |
|---|---:|---:|---:|---:|---|
| DAC (bg094 wide, unchopped) | 60.3 | 33.6 | 55.9 | 25.7 | static |
| DEM mirror Xmp1-3 | 54.7 | 27.7 | 65.0 | 34.8 | DEM-removed |
| fold sink Xsfd1/2 | 43.4 | 17.4 | 46.7 | 18.0 | chopped |
| servo input Xsin1/2 | 37.6 | 13.1 | 43.2 | 15.4 | chopped |
| PTAT | 20.7 | 4.0 | 24.8 | 5.1 | static |
| servo load Xspc | 19.8 | 3.6 | 6.6 | 0.4 | static |
| cascode Xmc / snc / mirp / nbiasn | ~0 | ~0 | ~0 | ~0 | static |
| residual (=MOS-off floor) | 8.0 | 0.6 | 9.6 | 0.8 | static |
Sum checks: groups+residual = base within rounding both corners.
New finding: DAC flicker is the largest single contributor and is
NOT modulated (no chopping in bg094_dac_wide); prior dyn_frac model
implicitly over-credited removal. Next lever if margin needed:
chop/enlarge DAC servo amp (Xa1/Xa2 W20L2) or DEM DAC units.

## 3. Retention factors [M]
DEM mirror: dest static transfers per 2mV dv tt27 +4.65/-15.83/
+11.31mV (nt1/nt2/vref), mean +45uV; dynamic tran +54uV. DEM
averaging cancels branch flicker: var factor 2e-5 tt27, 4e-4 ss105
(dv0.5mV scaled). Essentially complete removal, as designed.
Servo chop: sin ratio -0.354, sfd -0.363 tt27 (dv2mV, linearity
verified sin1 -dv mirror +7.06 vs -6.89mV). Matches sample-sign
average: notch samples at T/6,T/2,5T/6 see chop signs -,+,- =>
-1/3 retained amplitude, 1/9 var. Chop does NOT fully remove
flicker through the 3-sample notch (2-phase chop vs 3-phase notch);
measured var factors 0.125/0.132 tt27.
ss105 dv2mV ratios nonlinear (sin -0.177, sfd -0.600); dv0.5mV
ratios -0.280/-0.238 approach -1/3. Conservative factor used:
max(dv0.5 measured, 1/9) = 1/9 both. Sensitivity: dv2 factors
instead still pass (85.21dB worst).
Cascode Xmc: static flicker ~0 (degeneration) but dynamic offset
transfer nonzero (tt +57uV/2mV; ss mc1/mc2/mc3 +979/-1441/+461uV,
mc1 linear dv0.5->2mV). Equiv contribution [E] 0.38uV tt27,
8.06uV ss105 per core, included. x2 sensitivity still passes.
Static checks: snc ratio 1.05, spc ratio 1.09 tt27 (retained=1 used).

## 4. System SNDR20 [M inputs + E buffer/folding]
| corner | eff x1 uV | x4 core uV | total uV | SNDR20 dB |
|---|---:|---:|---:|---:|
| tt27 | 70.36 | 35.18 | 35.71-36.41 | 85.17-85.22 |
| ss105 | 66.27 | 33.13 | 33.69-34.46 | 85.31-85.36 |
Total range = buffer eff 6.13-8.82uV [E, Mission104] x folding
bound PSD(fdem)*sqrt500 3.22/3.44uV [E, Mission105 psd; notch zeros
at fdem make this conservative]. All four combinations PASS both
corners; worst tt27 bufhi+foldbound 36.41uV vs 38.9 gate.
Implied dyn_frac: tt27 0.543 (inside guessed 0.459-0.559, near hi
end), ss105 0.639 (above guess: mp share larger, DEM removal
complete). Energy gate PASS (~0.0028%/1s).
PPA unchanged from Mission105: x4 Idd tran 499uA tt27, ~273k um2 [E].
This measurement does not reduce x4 cost; it proves x4 is enough
(schematic, thin margin) and x2/x3 remain FAIL (Mission105).

## 5. Retained / next
Retained: margin thin (+0.17dB worst) - layout/PEX, mismatch MC of
dynamic chain, ff-40 dynamic (x4 static OP solver degeneracy from
105), buffer eff still [E] 6.1-8.8uV, cascode dynamic [E] equiv-dv,
ADC charge dump/passive vout, clock gen, trim MC at 1.2164V,
foundry fnoicor query unsent (owner gate), <0.1Hz drift.
Options for margin (owner): (a) DAC amp chop/enlarge - attacks
largest static group, may allow x2/x3; (b) accept x4 thin margin
into AFE PVT/MC; (c) foundry fnoicor answer first.
Recommend (b) AFE PVT/MC next per one-by-one, DAC lever queued.
Rerun: python3 scripts/run106.py anchor|groups|resid|offset|offset2
then python3 scripts/analyze106.py. Tran raw excluded from ZIP
(59MB, regenerable); noise raw included; quiet clones regenerated
from PDK by run106.py (not in ZIP).
