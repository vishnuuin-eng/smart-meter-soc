# Mission128a — Int1 layout bottom-up (GF180MCU 5LM)
2026-12-28. No push, production HOLD, gates <=105C, none relaxed.
Adapted mission124 generator/verify/draw/Magic-PEX flow (gen128.py).

## Schematic found [M]
Int1 = ota_fc_v3 + SC sampling (mission086 scint_cs2, mission094
a1=0.5): Cs=Cd=2pF, Cf=4pF, fs 819.2kHz, bottom-plate sampling.
Sizes: mtail W80/L2, mp1/mp2 W120/L2, mnf1/2 W50/L2, mnc1/2
W40/L4, mpref/mpout W30/L2, mpc1/2 W120/L4 (all 10u unit fingers,
multipliers 8/12/5/4/3/12). TG switches w2/L0.5 (086 tg2 deck):
S1-S4 Cs, S5-S8 Cd, Srst. Bias gen excluded (pb_tail/pb_fold/
nb_cascn ports, shared bias as PGA). OTA is ota_fc_v3, NOT FC-mid
milestone OTA [U retained from 094].

## Layout
240.8x186.3um = 44,861um2/ch (117 floorplan est 210x170=35,700;
+26% vs estimate, cascode row 170um wide sets width).
Signal flow bottom->top: SW TG row | IN pair ABBAABBA 2-row
cross-quad CC shared-diffusion | FOLD pair ABBA CC | NCASC
2-finger multiplier unit blocks ABBA + TAIL | PMIR mirror ABBA +
cascode ABBA single rows. Dummy fingers both ends every row,
guard ring COMP/PPLUS/M1 vss, east M4 spine, M3 bus channels.
Unit MIM bank east of MOS field (not over input pair): unit
1pF 50x10 (2fF/um2), Cf x4, Cs x2, Cd x2, sequence
Cf Cs Cd Cf Cf Cd Cs Cf (centroids coincide), bottom plate to
driven net (out/ns/ndc), direct M5 to spine (no VIA2 under
FUSETOP). Coverage COMP14.2/POLY6.9/M4 13.2/M5 10.6%;
max100um window COMP28.6/POLY16.8/M4 38.4/M5 36.7% (density
fill is die-level, retained).

## Verification [M]
- Foundry DRC variant D (5LM mim-B): geometry 0; 14 density
  only (DCF.1a x6, DCF.1b, M1.4-M5.4, MT.3, PL.8) — same class
  as mission124's 15. drc128.log/.lyrdb.
- LVS deep 5LM vs int1_128_augmented.spice: Netlists match.
- Magic PEX: 208 caps, 3.04pF labelled total; lumped per-net
  to vss [E] into 086 tg2 decks, +200mV step -> 100mV/cyc:
  tt27 anchor +0.08%, as-laid +0.08%, PEX +0.00..-0.02%;
  ss105 anchor -0.23..-0.36%, as-laid -0.10..-0.59%,
  PEX -0.13..-0.65% (worst last step, out=2.25V near rail).
  Idd 0.156mA tt / 0.153mA ss105. sim/results128.json.

## Retained / honest limits
- Bulk as-laid differs from schematic: mnc1/2 bulk vss (schem
  nd1/nd2, would need isolated pwell), mpc2 bulk nb (schem no).
  Simmed: step change <=0.15% ss105, negligible here; offset/
  MC impact NOT simmed.
- Cd branch in layout (S5-S8+Cd) not in 086 anchor deck; PEX
  sim covers Cs path only, vdac idle. Cd packet unproven.
- Local nets nb/no unlabelled in Magic extract: their caps
  missing from lumped PEX [E]. No R extraction, no post-layout
  MC/PVT sweep, no SNDR, clockgen/bootstrap/bias excluded.
- West empties beside IN/FOLD rows (centred rows); nesting
  Int2/COMP there is a floorplan option, not done.
- Drawing: int1_128_nofill.png/.svg, copied to
  ~/workspace/int1_128_nofill.png (verified exists).
