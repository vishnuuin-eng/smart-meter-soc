# Mission148 — Can the two BG cores be reduced? Analysis only
2026-12-30 GF180MCU, production HOLD, NO push, no candidate adopted,
no layout redrawn, no spec relaxed. [M]=measured, [E]=estimate,
[U]=unmeasured. Evidence: BG140/M136 layout, M109 DAC flicker,
M110-112 trim/dynamic, M139/140 post-layout, plus one bounded
ngspice OP/static-noise check run in this mission (slice C).

## Plain verdict
Yes, area can be reduced, but not for free. The second core was
bought for flicker-noise margin, not for trim/startup/ripple.
- Plain x1 saves the most (~192-290k um2, Idd 257->135uA) but
  SNDR20 worst-case falls to ~84.9-85.05dB vs 85dB gate: at/below
  gate, zero margin. REJECT as-is.
- Best PPA candidate to prove next: x1 + targeted enlargement
  (DAC att+stand WL3->WL4, servo-load Xspc W&Lx2, fold sink
  W&Lx1.5) [E eff. noise 37->31-33uV, SNDR ~85.3-85.45dB,
  Idd ~128-135uA, area ~424-522k um2]. Unsimulated [U]; needs
  full requal. Margin still below x2 (+0.76dB).
- Safest area lever keeping x2: x2-smaller (cap shrink etc.)
  saving 35-60k um2 [E], requal owed.
- Sharing AUX/DAC/trim between cores: max ~20-38k um2 envelope,
  breaks independent trim (128/128 MC invalid) and coupling
  independence. NOTCH+buffer already shared. Reject.
- Wide-short: zero BG area gain; envelope/DRT value only
  (+0.106mm2 logic-equivalent [E144]), redraw class.

## 1. Area breakdown, BG x2 = 713,763 um2 (881.14x810.04) [M136/140]
| block | dims um | N | total um2 | % | duplicated? |
|---|---|---:|---:|---:|---|
| CORE BG115 | 409.8x238.6 | 2 | 195,557 | 27.4 | yes |
| CONST DAC 8b | 241.13x309.3 | 2 | 149,163 | 20.9 | yes |
| NOTCH+buffer | 386.48x296.72 | 1 | 114,676 | 16.1 | SHARED already |
| AUX (chop/startup/caps) | 266.0x202.4 | 2 | 107,677 | 15.1 | yes |
| PTAT DAC 6b | 221.74x146.68 rot | 2 | 65,050 | 9.1 | yes |
| channels/gaps/guards/voids | - | - | 81,638 | 11.4 | integration |
Duplicated set/core = 258,723 um2 (72.5% of bbox is duplication
class). Caps are large: AUX plates 25,625/side (Cnt 20pFx2 =
20,000), NOTCH plates 55,002 (Chold/Chold2 20pF ea, Cs 5pFx6,
Cq 10pFx2, Cdec 20pF), total MIM plate 115,318 = 16.2% bbox.
CONST area is Rref field + segment bands, not caps. Trim
registers/clockgen are outside BG bbox, so sharing trim saves
0 drawn um2. Block sum never changed M120->140; all shrink was
repack. Height setters: CONST 309.3 + CORE 238.6 + PTAT-rot
221.74 + channels ~810. Width bottleneck: CONST|NOTCH|CONST row.

x1 area estimate range [E]: blocks 373,399 (one dup set + shared
NOTCH, NOTCH CsB removal small) -> ~424k at same 88.6% fill if
fully repacked; 521,640 (644x810) if current shelf heights kept.
Saving 192-290k um2 (-27 to -41%). Correction: M136 "~279k
saving at 644x810" was arithmetically inconsistent
(713,763-521,640=192,123); 279k needs the repacked ~435k bbox.

## 2. Why two cores (electrical, identical gates)
Gate (M103 freeze): SNDR20 >=85dB incl. BG multiplicative noise;
BG total <=38.9uVrms 0.1-500Hz fnoicor=1 (target <=34.2).
Energy gate passes all xN, not binding.
| stack | x1 eff core tt | SNDR20 worst tt/ss | verdict |
|---|---:|---|---|
| pre-DAC-fix (106) | 70.4uV | x1 ~82.4, x2 ~84.0, x4 85.17/85.31 | only x4 |
| +DAC att+stand WL3 (109) | 36.4uV | x1 85.06/85.32, x2 85.76/85.91, x4 86.15/86.23 | x1 +0.06dB too thin |
| +sin14+curvature (111/112, current) | ~37uV [E] | x2 ~85.7, x1 ~84.9-85.05 [E] | x1 at/below gate |
| post-layout x2 (139/140) | total 27.2/24.5uV [E] | roll-up 85.13-85.57 | PASS thin, BG binding |
Averaging is ideal 1/sqrtN [M104/105]; this mission re-measured
static noise x1 88.64 / x2 62.68uV ratio 0.707, OP vref 1.21600V,
Idd x1 135.3 / x2 257.1uA tt27 [M148, frozen-phase .noise;
static != eff, DEM/chop/notch retention not in .noise].
DAC att sink 51 + diode 25.4 + standing 19uV dominated pre-fix;
servo amp 0.24uV (chop/enlarge falsified [M109]).
Trim/startup/ripple do NOT need x2: trim target 1.21555V static,
MC static+dynamic 128/128, x1 dyn worst 1.687 vs x2 1.714mV
gate 1.824, box 8.84ppm/K [M112]; startup ff-40 all started
x1/x2/x4 [M110]; post-layout ripple 220-270uVpp, shift +0.069mV
[M140]. Retained: ss-40 nb 63.7mV flag, ff-40 slow settle,
NOTCH-internal bch coupling 1.087fF, fnoicor query unsent
(fnoicor=0 would cut noise ~3.3x and x1 would pass easily [U];
design must stand at fnoicor=1).

## 3. Candidates A-F
A x1 current DAC scaling: area ~424-522k, Idd 135uA, SNDR
~84.9-85.05dB. DAC current scaling does not fix flicker (sink
i_n rises with I); WL at fixed I is the lever, already WL3.
REJECT (margin/yield ~50-65% BG-noise alone [E]).
B x1 enlarged: B-WL targeted (DAC WL4 + Xspc x2 + fold x1.5)
[E] eff 31-33uV, SNDR 85.3-85.45dB, Idd ~128-135uA, gate delta
~10k um2 (drawn matching area [U] larger). B-current (Icore x2,
R/2, Wx2) [E] approaches x2 noise at x2-class power ~195-257uA,
full redesign. Global W&Lx1.414 to match x2 hits measured
ff105-collapse/OP-degeneracy wall [M103/110]. B-WL = best PPA
candidate to prove; B-current = fallback mechanism.
C x2 sharing: NOTCH/buffer/clocks already shared; CsA/CsB must
stay per-core. Shareable only const-DAC servo gp (~15-25k block,
~20-38k envelope [E]); AUX/PTAT/trim sharing defeats
independence/independent codes, invalidates trim MC. REJECT.
D x2 smaller: Cnt 20->10pF (~40k plates), NOTCH cap shrink,
CORE spine, CONST band -> saving 35-60k, bbox ~654-679k [E];
spends x2's +0.76dB margin, ripple/settling requal. Safest
x2-preserving lever; layout-only subset 15-30k.
E DEM/chop/notch: fdem raise = noise lever only, breaks Fs/32
notch sync, clock coupling (140 residual 269uVpp) requal;
DAC att DEM saves only ~4.6k/core gate; servo chop falsified.
No area win alone; possible adjunct to B.
F wide-short 1050x680: same BG area (714k), redraw class,
existing blocks cannot shelf-repack to 680 tall [M136 search];
value is analog-strip height -> digital free area. Do only
for floorplan/DRT, combined with D if redraw happens anyway.

## 4. Recommendation + proof owed
Keep x2 baseline (713,763um2, 257uA, SNDR ~85.7dB [E]) until a
candidate is proven. Next decisive slice (owner choice):
(1) B-WL x1 proof: contributor-ranked noise tt/ss at 112 stack,
tran ripple/dynamic shift, trim MC 128 at 1.21555V, ff105
32/32, startup ff-40/ss-40, PVT; if SNDR >=85.3dB worst-case
holds, layout repack + DRC/LVS/PEX + post-layout suite.
(2) Or D x2-smaller cap-shrink tran+noise slice (30-50k [E]).
Either way 0 fully qualified, production HOLD, fnoicor query,
buffer-eff [E], dynamic-chain MC, ADC charge dump, clockgen,
signoff RC/EM/IR retained. Slices: m148_area.md, m148_elec.md,
m148_cand.md. Drawing bg148_blocks.png (block diagram, not GDS).
