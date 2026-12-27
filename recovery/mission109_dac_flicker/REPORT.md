# Mission109 DAC flicker lever: servo chop/enlarge falsified, att+stand WL3 chosen
2026-12-27 GF180 3.3V schematic only, layout gated, NO push, production
HOLD, <=105C gates, no spec relaxation. Budget frozen Mission103:
SNDR20>=85dB incl BG multiplicative noise; BG total <=38.9uVrms
(0.1-500Hz, fnoicor=1) with PGA fold 0.5076 + other 0.413uV.
Verdict: DAC flicker lever FOUND and simulated. The servo amp is NOT
the culprit (0.24uV); the attenuation-mirror output sink (51uV) +
diode (25uV) + standing source (19uV) are. WL-scaling those devices
(const DAC att+stand x3, PTAT att x3/stand x2, standing retuned)
cuts x1 static noise 104.0->84.8uV tt27 / 110.3->93.9uV ss105 [M],
eff x1 70.4->36.4uV tt / 66.3->32.4uV ss [M+E, Mission106 retention].
x4 SNDR20 worst-case 85.17->86.15dB tt, 85.31->86.23dB ss105;
x2 85.76/85.91dB and even x1 85.06/85.32dB pass schematic worst-case
(buffer hi + folding bound included). 0 fully qualified, AFE NOT
closed: xN reduction NOT adopted here (trim MC/startup/dynamic MC/
layout-PEX at chosen sizing still owed), x4 remains safe fallback.
Failures retired: 1 schematic-level (DAC flicker thin-margin lever).

## 0. Anchors reproduced first [M]
x1 static tt27 104.025uV Idd121.36uA, ss105 110.258uV Idd123.04uA:
Mission106 exact. Quiet-clone subgroup decks OP-identical (vref/Idd).

## 1. DAC subgroup decomposition [M] x1 tt27, 0.1-500Hz fnoicor=1
| subgroup | uV | note |
|---|---:|---|
| att output sink Xnout/c (W6L2) | 50.97 | direct sink into vref |
| att diode Xna_d/c (W24L2) | 25.39 | transferred via gn |
| att dump Xnb_d/c | 0.00 | no path to vref |
| standing Xpstand/c | 19.03 | direct source into vref |
| segments Xpd/c 0-7 | 5.11 | attenuated 4:1 |
| pref branch | 2.83 | servo-suppressed |
| servo input Xa1/2 | 0.24 | NOT the lever |
| servo load Xalp1/2 | 0.20 | |
| amp bias / nbc / seg switches | <=0.31 | |
| DAC total (all quiet) | 60.32 | = Mission106 DAC group |
ss105: att 53.6uV, stand 18.5uV (from totals 96.95/108.72 vs 110.26).
Mechanism: servo loop suppresses amp/pref flicker (net trim current
~zero at mid-code, ratio-metric); un-suppressed direct current noise
of the small output sink + standing source into vref impedance
dominates. Flicker-agent rule confirmed: rank contributors first,
technique by location (mirror/sink -> WL/DEM, not amp chop).

## 2. Candidates screened [M] static x1 tt27/ss105 uV
| candidate | tt27 | ss105 | vref tt | verdict |
|---|---:|---:|---:|---|
| base | 104.03 | 110.26 | 1.20743 | |
| amp WL2 / WL3 | 104.02 | 110.26 | 1.20743 | falsified, no change |
| servo-amp chop (in+drain swap, sync sch) | 104.02 | 110.26 | 1.20743 | falsified (see tran) |
| src WL2 (pref+stand+seg+att) | 89.70 | 98.93 | 1.20832 | works, seg area waste |
| src/all WL3 | 86.95 | 96.73 | 1.20846 | works |
| att+stand WL2 | 89.91 | 98.95 | 1.20879 | ~src WL2, tiny area |
| att+stand WL3 | 87.16 | 96.80 | 1.20924 | ~src WL3, tiny area |
| att+stand WL4 | 86.20 | 96.05 | 1.20947 | diminishing |
| chop+src WL2 | 89.70 | 98.93 | 1.20832 | chop adds nothing |
WL scaling = W and L both x s (W/L and currents preserved).
Segment scaling buys ~0 (5uV group); att+stand only is the lever.

## 3. Chosen candidate + standing retune [M]
Const DAC: att+stand WL3, standw 10.5->10.22u re-centres vref
1.20924->1.20748 tt27 (mirror lambda ratio shift absorbed).
PTAT DAC: att WL3 + stand WL2 (stand L20x3=60u exceeds model bin,
preserved fail), standk 3.7->7.46 re-centres combined vref to
1.20745 tt27 (sk sweep 3.7/4.5/5.4/6.5/7.46/8.0 measured).
Chosen static: tt27 84.84uV vref1.20745 Idd121.36uA;
ss105 93.89uV vref1.21282 Idd123.00uA. Idd unchanged.
Trim sweep tt27 codes 0/64/128/192/255: 1.2878/1.2463/1.2075/
1.1708/1.1368V, range 151.0mV, LSB 592uV (base 151.4mV/594uV) PASS.
Temp tt lib -40/27/85/105: chosen 1.20526/1.20745/1.20641/1.20558V
box 12.4ppm/K vs base 1.20349/1.20743/1.20713/1.20645 box 22.4ppm/K;
27+85 two-temp trim residual -40C -3.40mV (base -4.29), 105C
-0.47mV (base -0.57): curvature not worsened, improved.
Note: dac3-only tt-40 static OP solver-degenerate (0.627V, gmin
stepping failed); chosen combined OP tt-40 normal 1.20526V. Solver
sensitivity retained, startup tran at ff-40 still owed.
Gate-area delta [E]: const att+stand 210->1880um2, PTAT att+stand
~321->~2743um2, total +4.1k um2/core (x4 +16k vs ~273k, +6%;
x2 would halve core area/power vs x4 regardless).

## 4. Tran chain [M] x1 DEM+servo-chop+SC-notch+chop2 buffer, 24cyc
Chosen tt27: vout mean1.20785 pp106.9uV hold pp12.5uV Idd135.1uA
(base Mission106: pp106.8 hold12.4 Idd135.1) - ripple unchanged.
Chosen ss105: vout pp140.8uV hold60.2uV Idd136.5uA
(base: pp152.3 hold71.9) - improved. No external cap, no new clock.
Servo-amp chop tran: gp ripple 1.80->7.41mVpp tt27 / 8.34mVpp ss105
(chop injection into gp cap), vout pp106.7uV hold12.3uV unchanged
(synchronous notch cancels), zero flicker benefit: chop rejected.
allwl2/3 tran vout pp111-112uV hold16.7-17.9uV tt (slightly worse
than chosen att+stand-only 106.9/12.5: segment gate-cap loading).

## 5. System SNDR20 [M inputs + E buffer/folding, Mission106 method]
eff_cand from static spectrum difference (DAC/PTAT retention=1);
buffer 6.13-8.82uV [E], folding bound scaled by PSD(25.6k) ratio.
Worst-case (buf hi + fold bound) SNDR20 dB:
| cores | tt27 | ss105 | vs 85 gate |
|---|---:|---:|---|
| x4 (current) | 86.15 | 86.23 | +1.15/+1.23 PASS |
| x3 | 86.02 | 86.12 | PASS |
| x2 | 85.76 | 85.91 | +0.76/+0.91 PASS |
| x1 | 85.06 | 85.32 | +0.06/+0.32 thin PASS |
Mission106 x4 was 85.17/85.31 worst-case. Energy gate PASS
(~0.002%/1s class, improved with BG total). x1 margin too thin to
freeze; x2 is the PPA candidate (Idd ~250uA vs x4 499uA [E],
area ~half) pending trim MC + startup + dynamic MC at chosen
sizing; x4 fallback margin now comfortable schematic-level.

## 6. Retained / next
Retained: layout/PEX (att/stand matching, common-centroid), trim MC
at 1.2164V target with chosen sizing + standk7.46 (PTAT code range
recheck: standing retune shifts PTAT mid-code, slope range owed),
ff-40 dynamic/startup, buffer eff [E], dynamic-chain MC, ADC charge
dump, clock gen, foundry fnoicor query unsent (owner gate), <0.1Hz
drift, DEM-of-att-mirror alternative not needed if WL3 adopted.
Next one-by-one: (a) trim MC + startup ff-40 at chosen sizing,
decide x2 vs x4; (b) fold tail ss105 (Mission107); then layout.
Rerun: python3 scripts/run109.py anchor|groups|screen|screen2|trim|
retune|chosen 10.22 7.46|tran then python3 scripts/analyze109.py.
Tran raw excluded from ZIP (regenerable); noise raw included;
quiet wrappers regenerated from PDK by run109.py (not in ZIP).
