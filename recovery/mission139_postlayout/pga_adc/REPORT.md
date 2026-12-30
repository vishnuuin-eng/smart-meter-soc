# Mission139 PGA + ADC (Int1/Int2/COMP) post-layout PVT/MC/noise

GF180MCU smart-meter, Mission134 layouts, NO PUSH, production HOLD,
AFE not closed, 0 fully qualified. Gates <=105C, cold -40C.
Labels: [M] measured ngspice deck, [E] lumped-cap PEX estimate,
[U] unmeasured/retained.

## Method
- Magic extraction (gf180mcuD tech, `ext2spice lvs`, cthresh 0.1, same
  flow as Mission124/128) run fresh on Mission134 GDS:
  PGA134 553 caps/8.72pF total, INT1_134 207/2.23pF, INT2_134
  176/1.99pF, COMP134 521/2.97pF (`magic_pex/`, run_*.tcl+logs).
  Caps lumped per labelled net to vss [E] into prior schematic decks:
  PGA Mission111 w1.5/iref18uA chopped tran (+20/0/-20mV, mean over
  last 2 chop periods), Int1 Mission086 tg2 as-laid bulk, Int2
  Mission128 deck builder as-laid, COMP Mission134 augmented netlist
  (device-identical to 128) + caps. No extracted resistance, no
  coupling caps between signal nets, unlabelled-net caps dropped:
  signoff RC still owed [U].
- Parser fix vs 124/128: pF-unit caps now included (124 regex missed
  e.g. PGA NT-VSS 0.72pF); 139 PEX caps are more complete, so small
  deltas vs 124/128 PEX numbers are expected and not layout changes.
- PVT = tt/ss/ff x -40/27/105C @3.3V (Mission107 convention) plus
  anchor-condition runs (ss105@3.0V PGA/Int1/Int2, ff-40@3.6V Int2)
  for direct 124/128 comparison. MC = mismatch only
  (sw_stat_mismatch=1, global=0, par= as in decks), n=16.

## Anchors reproduced first [M]
- PGA ss105@3.0 no-PEX: gain err +0.752%, asym 0.175%, ripple
  20.6/7.6/23.2mVpp, Idd 0.362-0.377mA (124 anchor +0.757%/0.182%).
- PGA noise ss105 no-PEX: fold 0.4860uV, inref 1-500Hz 15.572uV
  (111 exact). COMP OP tt27/ss105 identical to 128 as-laid+PEX
  (cm 1.64705/1.64561V, diff@5mV 147.29/128.49mV, Idd 26.82/22.54uA).
- Int2 typ residual step 0.003mV tt27 = 128 exact; Int1 tt27 steps
  100.006..99.981mV vs 128 PEX 100.005..99.980mV.

## PGA [M+E]
- ss105@3.0 PEX134: gain 8.0689 err **+0.861% PASS** (gate +-2%),
  asym **0.127% PASS** (<=0.5%), offset -7.6uV inref, ripple
  18.1/4.5/19.7mVpp, Idd 0.362-0.378mA. (124 PEX: +1.001%/0.023%,
  ripple 18.8-20.4; delta = 134 compaction + pF-cap parser fix.)
  Rf recentre still owed: gain sits +0.7..+0.9% class everywhere.
- PVT @3.3V 9/9 PASS: gain err +0.185%(ff-40)..+1.031%(ss27),
  asym max 0.121%(ss105), offset -0.23..+1.43uV inref,
  ripple <=25.1mVpp, Idd 0.367-0.406mA. (107 schematic PVT:
  gain -0.505..+0.601%, asym <=0.199%, ripple <=29.75mVpp;
  139 gain centre shifted +~0.4% by w1.5/i18 + PEX caps,
  still inside +-2% with >=0.97% margin.)
- MC ss105@3.0 n=16 mismatch: gain err mean +0.8679% sd 0.0723 range +0.716..+0.991 **16/16 PASS**;
  asym mean 0.1409% max 0.195% **16/16 PASS**;
  offset inref mean -11.36uV sd 554.325uV range -1534.43..+593.16uV
  (no offset gate; 107 schematic ss105 sd 367uV - same family,
  seed13907 -1.53mV outlier preserved, ripple/vout sane).
  Offset is DC/calibration term per 107 assumptions [U proof owed];
  gain centre +0.87% is calibration/Rf-recentre item, not yield loss.
- Noise/fold (static plateau, fnoicor=1) [M+E, tran-noise U]:
  ss105 PEX fold **0.4869uV PASS** (<=0.55), inref 15.572uV;
  tt27@3.3 fold 0.3214uV, inref 7.710uV; tt105 fold 0.3856uV.
  Fold MC ss105 n=16 seeds9601-9616 (same as 111): mean 0.4969,
  sd 0.0232, max **0.5451uV, 16/16 PASS**, gauss yield 98.9% [E]
  (111 schematic: mean 0.4961, max 0.5444, 16/16). Layout caps do
  not move fold. True PSS/PNoise fold still [U].

## Int1 [M+E] (step ideal 100mV/cyc, +200mV in)
- Anchor ss105@3.0: steps 99.916/99.873/99.811/99.418mV
  (err -0.08..-0.58%; 128 PEX -0.13..-0.65%). Last-step droop is
  output headroom at 2.25V/3.0V supply, not coefficient error.
- PVT @3.3V 8 conditions + tt27 anchor: median step err -0.022..+0.010%,
  worst single step -0.067% (ss-40); Idd 0.153-0.157mA. No owner-frozen step gate; vs
  provisional |err|<=1% PASS all. Coefficient error is dominated
  by finite gain/settling, PEX caps are second-order.

## Int2 [M+E] (Cs2/Cd2 0.25p, Cf2 4p)
- Anchors: typ residual 0.003mV tt27 / -0.003 ss105@3.0 / 0.015
  ff-40@3.6 (=128); sum800 step err +0.112% tt27, -0.034% ss105,
  +0.248% ff-40; summ800 +0.076/+0.020/+0.138%.
- PVT @3.3V sum800: err +0.051..+0.170% all 9 conditions,
  decision resid <=0.001mV class, Idd ~153-157uA. Provisional
  |err|<=1% PASS; no owner-frozen gate.

## COMP [M+E]
- Kick CM peak: tt27 0.1348mV@5mV / 0.1428@1mV / 0.1427@-1mV;
  ss105 0.1309@5mV/0.1368@1mV;
  ff-40 0.1398@5mV/0.1496@1mV (worst corner, still <0.176mV). Diff peak <=0.091mV@5mV,
  <=0.020mV@1mV. Correct decision at +-1mV and 5mV all corners.
  Delay to |outp-outb|>1V: 13.6ns tt27@5mV, 22.8ns tt27@1mV,
  ~56ns ss105@1mV. Idd static 26.8uA tt27 / 22.5 ss105 / 33.3 ff-40.
  (128 as-laid PEX kick CM 0.132-0.136mV class; 093 schematic MC
  max 0.176mV.)
- MC ss105 n=16: offset inref mean +0.167mV sd **0.601mV**,
  range -0.716..+0.913mV (093 sigma 0.584-0.610mV: layout caps do
  not change offset, mismatch is device-only in this deck);
  kick CM @5mV mean 0.1306 max **0.1326mV PASS** vs 0.176mV
  schematic MC max; @1mV mean 0.1366 max 0.1377mV;
  decision correct **16/16 @5mV and 16/16 @1mV** (max |offset|
  0.91mV < 1mV in this sample; sigma implies ~9.6% [E] of parts
  flip a 1mV decision - offset, not kick, is the limiter).

## System noise roll-up [E]
Mission103/109 method, 20mVpk: total^2 = fold^2 + other^2 +
(BG/1.216V x 14.142mVrms)^2, fold=0.4869uV (139 ss105 PEX),
other=0.413uV (103, retained [U] post-layout: ADC quantisation/
charge-dump/clockgen not re-measured here).
BG total 33uV -> SNDR20 **85.57dB**; 36uV -> 85.35dB;
38.9uV (103 ceiling) -> 85.14dB; 39uV -> **85.13dB**.
**PASS >=85dB across the 33-39uV BG range, margin only
+0.13..+0.57dB** - BG noise remains binding; any BG post-layout
degradation or other-term growth eats it. Energy gate not
recomputed here [U].

## PPA (Mission134 drawn, per channel)
PGA 101,294um2 Idd 0.36-0.40mA; Int1 34,140um2 0.155mA;
Int2 26,244um2 ~0.155mA; COMP 32,879um2 0.023-0.033mA.
PGA+ADC 194,557um2/ch, x3 = 583,671um2 before routing/
clockgen/bootstrap/Cmid/Cl/bias sources (excluded as 124/128).

## Failures retired / retained
Retired (evidence): 134 compaction PEX unknown -> measured above,
all gates pass at lumped-cap level; fold MC tail post-layout
16/16; COMP kick/offset MC post-layout bounded.
Retained [U]: density fill everywhere; EM/IR on 0.38um spine
trunks; signoff RC (extracted R + coupling, unlabelled nets);
clockgen/bootstrap drivers/Cmid/Cl/bias sources excluded;
Rf recentre owed (+0.8% gain class); oxide bound (107: 3.718V
@ss105/3.6V) not re-measured; DNWELL bulk decisions (Int1/Int2
NCASC, COMP latch); tran-noise/PSS fold; ADC charge dump +
dynamic-chain MC; inter-block routing (tile place-near only);
global (process) MC - mismatch only here; R/C mismatch in PGA
MC (mis_r=0 in deck). Production HOLD, AFE not closed,
0 fully qualified, no push.

## Files / rerun
`sim139.py` (stages pga_anchor|pga_pvt|pga_mc|pga_noise|int1|
int2|comp|comp_mc), `analyze139.py`, `probe139.py`,
`results.json`, `magic_pex/` (tcl+logs+extracted spice),
`decks/` curated decks, `sim/` logs+raw (raw regenerable).
Rerun: magic per magic_pex/run_*.tcl (LD_LIBRARY_PATH=
~/workspace/tools/klayout-libs ~/workspace/tools/magic/bin/magic
-dnull -noconsole), then `python3 sim139.py <stages>`,
`python3 analyze139.py`, `python3 probe139.py`.
