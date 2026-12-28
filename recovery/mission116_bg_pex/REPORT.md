# Mission116 BG post-layout PEX sim + collapse isolation + PVT
2026-12-28 GF180MCU 3.3V, production HOLD, NO push, staged local.
Verdict: **Mission113 collapse root-caused and fixed in testbench:
drawn BG115 core heart passes post-layout PEX sim at schematic-
equivalent operating point when the not-drawn startup + vbc sink are
supplied externally. PEX vref delta -1.5..-3.2mV vs subset across
PVT (trim-absorbable), line regulation ~0, dynamic DEM+chop mean
tracks static, output ripple 100.6uVpp after SC notch+buffer.
Full BG still NOT laid out** (startup/chop/caps/DAC/buffer/notch
external schematic in these decks). 0 fully qualified.

## 1. Collapse isolation (tt27, tran 3ms, 113 ties/seeds) [M]
| variant | vref | pg | vbc | Idd |
|---|---|---|---|---|
| A full schematic bg111_r2s15 | 1.190442 | - | - | 107.8uA |
| B subset schematic (as-laid, no PEX caps) | 0.702829 | 3.287 | 2.754 | 4.0uA |
| C PEX as-is (113 replica) | 0.703296 | 3.289 | 2.561 | 4.0uA |
| D PEX + Xmvbn only | 0.703295 | 3.289 | 1.520 | 8.7uA |
| E PEX + caps only | 0.703296 | 3.289 | 2.558 | 4.0uA |
| F PEX + XRseed2 only | 0.700175 | 3.289 | 2.560 | 4.0uA |
| G PEX + mvbn+caps+seed2+clamp | 0.700174 | 3.289 | 1.520 | 8.7uA |
| J PEX + startup only | 0.704110 | 0.321 | 4.128 | 35.3uA |
| L PEX + mvbn + startup | 1.213562 | 2.371 | 1.520 | 102.6uA |
| I2 subset + all ext + startup | 1.190390 | 2.366 | 1.520 | 107.3uA |
| G3 PEX + all ext + startup, no ideal seeds | 1.188202 | 2.367 | 1.520 | 106.3uA |

Root cause, two missing not-drawn pieces, both required:
1. **Startup pg-seed**: servo tail gate = pg, so pg railed high =
   servo dead = nothing pulls pg down (chicken-and-egg). The
   not-drawn startup (XRseedpg + detector) is the only pg pull-down
   at power-up. Ideal B-seeds into nt1/nt2/vref (113 deck) cannot
   substitute. J: startup alone pulls pg to 0.32 but still collapses.
2. **Xmvbn vbc sink** (nfet 0.5u/30u, gate=vdd): not drawn, so the
   vbc cascode-bias diode stack has no DC sink; vbc floats to
   2.56V (4.13V with startup switching). D: mvbn alone fixes vbc
   to 1.520V but pg still rails. L/G3: both -> normal OP.
PEX caps are NOT the cause: B (no caps) collapses identically to C.
Caps/seed2/clamp alone change nothing. Fix for layout: draw startup
+ Xmvbn (next slice); no schematic change needed.

## 2. Post-layout PVT (G3 PEX vs I3 subset, all ext + startup) [M]
Core-only pre-trim vref (DACs not in deck; absolute vs 1.21555V
frozen trim target not applicable, delta/box are the evidence):
| corner | -40C | 27C | 105C | PEX delta range |
|---|---|---|---|---|
| tt | 1.187275 | 1.188202 | 1.188914 | -1.77/-2.19/-2.61mV |
| ss | 1.191873 | 1.194813 | 1.197895 | -1.49/-1.84/-2.19mV |
| ff | 1.184502 | 1.183966 | 1.182878 | -2.18/-2.70/-3.23mV |
- All 9/9 started and settled, nt1=nt2 within 30uV, Idd 71-164uA
  (corner scaling, tt27 106.3uA vs subset 107.3uA).
- PEX delta systematic -1.5..-3.2mV, temp slope of delta
  ~-5.8uV/K tt: const-trim absorbs offset (~4 LSB at 592uV),
  PTAT trim absorbs slope; trim MC re-run with PEX delta owed.
- Box TC pre-trim: tt 9.5, ss 34.9, ff 9.4 ppm/K (ss slope is
  what PTAT DAC trim exists for; trimmed gate 25ppm/K not
  assessed here).
- Line regulation: vref identical to <1uV at VDD 3.0/3.3/3.6V
  (tt27, ss105, ff-40) [M].
- 105C tt/ff decks: timestep-too-small at 5-10ns with uic+10u
  ramp (also subset, not PEX-specific); 50u ramp/no-uic decks
  (`*_fix`) pass. Numerical, retained.

## 3. Dynamic DEM + servo chop (external chop switches) [M]
| corner | PEX vref avg | core pp | subset avg | subset pp |
|---|---|---|---|---|
| tt27 | 1.188316 | 18.7mV | 1.190359 | 5.3mV |
| ss105 | 1.198024 | 17.3mV | 1.200033 | 4.4mV |
| ff-40 | 1.184590 | 20.5mV | 1.186662 | 6.6mV |
Mean tracks static within +0.11mV; core-node switching pp is
pre-notch. With SC notch + dummy TGs + chop2 buffer + SC averaging
(all schematic external, tt27): vnotch 1.188279V/1.158mVpp,
**vout 1.188472V avg, 100.6uVpp** - same range as Mission112
schematic x2 output ripple 78-113uVpp. Dynamic shift vs static
PEX: +0.27mV at output (cf. Mission112 +0.418mV mean x2).

## 4. Retained / next
- Draw startup + Xmvbn + chop + caps into layout empties, then
  DAC/buffer/notch + true x2; re-run PEX sim with nothing external.
- SNC bulk=vss vs schematic ssc1/2 retained (I2 vs A diff -52uV,
  small but DNWELL decision still owed).
- No R extraction (Magic C only), no MC/mismatch post-layout,
  no noise/flicker post-layout, trim MC with PEX delta owed.
- x2 not simulated (single core PEX; x2 = mirrored replication).
Rerun: README_RERUN.md. Probe: python3 probe116.py
