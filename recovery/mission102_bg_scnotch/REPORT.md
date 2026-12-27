# Mission102 BG on-chip SC notch + DEM, NO external cap
2026-12-27 GF180 3.3V schematic only, layout gated, NO push, production
HOLD, <=105C. Owner: competitors minimise external caps (on-chip SC
notch/DEM/WL/digital), "Yes you can do that now". Verdict: external
470pF cap ELIMINATED at schematic level - SC notch+buffer ripple
27uVpp tt27 beats Mission101 external-cap best 76uVpp. Flicker NOT
closed (notch does not fix flicker). 0 fully qualified.

## Design
BG core = Mission101 candidate (DEM 3x3 w2, mirror+nfet WLx2,
Cnt20p x2 on nt1/nt2, internal Cvref 7p MIM only, NO external cap).
SC notch: 3 caps Cs sample vref at DEM phase middles (T/6,T/2,5T/6,
fdem=25.6kHz=Fs/32, 6us windows), then share with hold cap Ch once
per DEM period. Sum of 3 samples spaced T/3 cancels all ripple
harmonics except multiples of 3 (zeros at fdem,2fdem,4fdem...).
Real TG switches + half-size dummy TGs (injection cancellation).
Passive notch output CANNOT drive load (measured: 100Mohm load
droops 21mV/cycle, Req~6.5Mohm, mean -79mV - FALSIFIED), so buffer
mandatory: buf_ota102 = existing ref_buf buf_ota with WLx4 (noise
55->26uVrms) + fold mnf2 m8->9 (offset +6.79mV->+0.59mV tt27),
Riso3k, on-chip Cdec20p, feedback at load node. Ideal clock PULSE
sources (4-phase clock gen from Fs/32 owed).

## Ripple [M] deterministic tran, tt27, last 14 cycles
anchor ext470p (101 best): 76uVpp, 14.1uVrms
no ext cap, raw vref: 3984uVpp, 685uVrms
no ext + Cv20p on-chip: 1193uVpp | RC 5k/20p passive: 1127uVpp
buffer only (no notch): 5136uVpp (ripple passes)
SC+buf Cs2/Ch20: 294uVpp, 46uVrms (share-injection spike dominated)
SC+buf Cs5/Ch20: 272uVpp | Cs1/Ch10: 609 | Cs2/Ch10: 558
+dummy TGs Cs2/Ch20: 57uVpp, 11.7uVrms
+dummy+small switches: 36uVpp, 6.9uVrms
CHOSEN Cs5/Ch20+dummy: 27uVpp, 4.8uVrms, hold-window 15uVpp
Sensitivities: Cs mismatch 1% ~no change (58 vs 57uVpp); sample
skew 500ns/2us ~no change; narrow 1us sample 285uVpp; big switches
798uVpp REJECTED; slow clock edge 408uVpp REJECTED; Ch47 worse
settling. Notch depth limited by switch injection, not cap match.
Corners chosen (80-cycle settle): ss105 28uVpp/4.9uVrms,
ff-40 30uVpp/4.4uVrms. Mean shift total (notch+buffer vs BG OP):
tt +0.85mV, ss105 +1.45mV, ff-40 +0.46mV - trim absorbs tt,
~1mV corner drift retained (buffer offset drift main term).

## Noise
Buffer102 static noise [M] fnoicor=1 0.1-500Hz: 26.1uVrms tt27,
30.4 ss105, 22.2 ff-40 (offset +0.59/+1.22/+0.18mV, Idd 17.8uA).
BG flicker passes notch with gain~1: Mission101 estimate ~133uVrms
unchanged; total est sqrt(133^2+26^2)=136uVrms [E]. Sampled kT/C
[Cs5/Ch20] ~8.7uVrms wideband, ~1.7uV in 500Hz [E, negligible].
Aliased BG wideband noise + tran-noise/PNoise owed [U].
Flicker budget freeze + foundry fnoicor query still owner gates
(Mission101 options A-D unchanged; notch does not change them).

## Load / startup limits [M]
DC load 1uA: vout drop -5.3mV; 5uA: -29mV (class-A sink limit).
ADC charge-dump model (1.5p switched to 0.77V @819.2kHz,
~0.65pC/cycle): 36mVpp spike on Cdec20p - buffer/decap NOT sized
for direct ADC DAC charge; downstream ref_buf buffers/decaps or
stronger class-AB buffer required at integration (retained).
Startup: vnotch IIR alpha=15/35=0.43 (Cs5), dummy variant OP
vnotch can start far off (ff-40 deck needed 80 cycles=3.1ms to
settle; 28-cycle deck not settled) - precharge switch vref->vnotch
during bias_valid dwell required (retained, not yet designed).

## PPA [E]
Idd total 139.2uA tt27 (BG 121.3 + buffer/bias 17.9).
Caps MIM 2fF/um2: Cs3x5p 7.5k + Ch20p 10k + Cdec20p 10k =
27.5k um2; buffer gate area 7.3k um2; Cnt2x20p 20k (Mission101).
No external cap, no extra pin/BOM. Clock gen area/power owed.

Retained: flicker FAIL vs provisional/SNDR budgets, buffer offset
drift/MC, ADC charge load, startup precharge, clock gen, cap
mismatch MC (only deterministic 1% tested), tran-noise, layout/
PEX, full trim MC at 1.2164V. ff decks show OP singular-matrix
warning on xdac.gpd (pre-existing DAC node, tran completes).
Next: owner flicker budget freeze, then AFE PVT/MC with notch+
buffer in chain; precharge + clock-gen design at integration.
Rerun: python3 scripts/run102.py (+ final / corners modes)
