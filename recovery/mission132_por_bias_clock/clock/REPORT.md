# Mission132c CLOCKGEN bottom-up layout (GF180MCU 5LM)
No push, production HOLD, AFE not closed, 0 fully qualified.
Schematic exact: `mission093_clock_ldo/src/clockgen093.spice` expanded
(122 MOS + 15 MIM caps). Cell CLK132 ports: m en vdd vss v16 cmdA
cmdA_b cmdB cmdB_b divA divA_b divB divB_b chbr chbr_b pb nb.
pb/nb = bias diode nodes (iref fixtures external, DLL owed);
v16 = 1.6 V rail fixture external (source owed); schematic 0 = vss.
Placement note (owner correction Mission117): clockgen sits at the
shielded digital edge, guard ring around cell, never between quiet
analog blocks. This cell is drawn as a tall edge strip for that slot.

## Layout [M]
- **96.0 x 410.1 um = 39,370 um2**, AR 4.27 (tall edge strip).
  Coverage COMP 11.3 / POLY 2.0 / M1 9.3 / M2 8.2 / M3 7.0 /
  M4 10.0 / M5 4.7 % (100 um window metric n/a, width < 100).
- Signal flow bottom->top: IN (enb inv + cmdA buf/comp + bias
  diodes W2.2/W0.92 exact) -> U1U2 -> U3U4 -> TAP3 divA -> U5U6 ->
  U7U8 -> TAP7 cmdB -> U9U10 -> TAP9 chbr -> TAP10a divB ->
  TAP10b chbr_b. Tap buffers adjacent to taps 3/7/9/10.
- **True fingering**: W2 unit fingers (pfet8=4, pfet4=2, nfet4=2,
  nfet2=1; nfet1 exact W1, diodes exact), shared-diffusion islands,
  dummy fingers both ends + between units/devices, gate strap per
  device, gate heads both ends, well tap strip per bulk group.
  10 delay units identical, same orientation L->R in 5 strips of 2.
  vp-bulk pfets in isolated well segments (well gap >= 5.4 um).
- Caps: 10x180f (9x10) + 4x150f (7.5x10) + 1x50f (5x5) MIM
  cap_mim_2f0fF east column near owner strip, bottom plate vss
  (quiet), top plate x/output, M5 bars to east spine.
- East M4 spine 19 tracks; **pb/nb shielded**: trunk order
  vdd | pb | vss | nb, then signal trunks. Guard ring vss.
  Output routes to spine/top labels are NOT equal length
  (tap strips at different heights) — noted, lumped in PEX-est.

## Verification [M]
- Foundry DRC variant D deep 5LM: **geometry 0**; 14 density/fill
  only (DCF.1a x6, DCF.1b, M1.4-M5.4, MT.3, PL.8). Fill not drawn.
  Fixed en route: 50f cap M5 tab short (LVS VSS-VSS), W0.92 diode
  M1 strap/dummy-tie spacing.
- LVS deep 5LM (mim B/2, poly_res 3k): **"Congratulations!
  Netlists match."** Augmented netlist incl. dummies, device
  table asserted equal to schematic expansion in gen132.py.

## Sim [M anchor / E PEX-est]
ngspice, m period 2.441406 us, en=1, v16=1.6, output load 50f [E],
iref fixtures external. Anchor = clockgen093 schematic;
pexest = CLK132 augmented as-laid (dummies incl, ideal MIM values)
+ lumped routing caps [E] (outputs 60-90f, n_i 50f, x_i 25f,
xp/xn 20f, pb/nb 120f, enb 150f). Delays rel cmdA, ns, rise/fall.
Design intent: unit 8.5, divA 25.5, cmdB guard 59.5, chbr lag
~79.5, divB 85 (lag span 14.2 > 6 ns budget retained, pass by
centring — Mission093).

iref = 12.5 uA (Mission093 integrated PGA PASS point):
| corner | variant | divA | cmdB | chbr | divB | Idd avg uA |
|---|---|---|---|---|---|---|
| tt27 | anchor | 20.2/20.0 | 46.9/48.5 | 60.3/60.4 | 66.7/68.8 | 23.9 |
| tt27 | pexest | 23.7/23.0 | 54.0/55.6 | 70.1/69.0 | 76.6/78.4 | 23.8 |
| ss105 | anchor | 21.5/20.9 | 49.7/51.0 | 64.2/62.9 | 70.7/72.1 | 21.6 |
| ss105 | pexest | 25.9/24.8 | 58.5/60.1 | 76.3/74.0 | 82.8/84.5 | 21.6 |
| ff-40 | anchor | 18.9/19.3 | 43.9/46.7 | 56.4/58.6 | 62.6/66.5 | 27.4 |
| ff-40 | pexest | 21.8/21.8 | 49.8/52.3 | 64.4/65.4 | 70.9/74.1 | 27.6 |

- PEX-est slows taps ~+15% vs anchor (routing caps on n/x nodes).
  At iref12.5 tt pexest unit ~7.7 ns — faster than 8.5 intent;
  ss105 pexest lands near intent. iref is the calibration/DLL
  knob: tt27 iref10 anchor divA 24.8/24.5, cmdB 57.8/59.3,
  chbr 74.3/74.3, divB 82.3/84.4 (near intent, chbr lag low);
  iref10 pexest overshoots (divB 93.5/94.7). Centring iref
  between 10-12.5 uA at tt is a DLL/calibration decision, owed.
  iref18 spot tt pexest: divA 17.6/17.2, cmdB 39.6/41.7,
  chbr 51.5/51.0, divB 56.0/58.4, Idd 29.4 uA (Mission096/111
  15/18 uA clockgen context — much faster than intent here).
- Complement skew tt pexest: cmdA_b -0.5/+2.1, divA_b +0.2/+2.4
  rel divA, cmdB_b -0.1/-2.4 rel cmdB, divB_b 0.0/-2.4 rel divB,
  chbr_b +5.9/+8.4 rel chbr (ns rise/fall) — retained.
- en=0 (tt pexest): **all 10 outputs 0.000 V**, Idd 12.7 uA
  (diode/iref branch). Startup safe state holds as-laid.

## Retained limits (honest)
Density fill not drawn (14 DRC); lumped-cap PEX-est only [E] —
no signoff RC, no post-layout MC/mismatch/noise, no DLL loop
(iref ideal fixtures), v16 source owed, output load 50f assumed,
unequal output route lengths, tall AR 4.27 edge-strip form
factor (owner accept/reject), chbr lag span retained, iref
centring owed. Production HOLD, AFE not closed, 0 fully qualified.

## Files
gen132.py, clk132.gds, clk132_augmented.spice, drc132.log/.lyrdb,
lvs132.log/.lvsdb, extracted132.cir, info132.json, draw132.py,
clk132_nofill.png/.svg (PNG also ~/workspace/clk132_nofill.png),
sim132.py, sim/ (decks/logs/csv/results132.json/clk132_sim.spice),
run_verify132.sh, probe132.py, MANIFEST.sha256.
Rerun: klayout030-venv python gen132.py; ./run_verify132.sh;
klayout030-venv python draw132.py; python3 sim132.py; probe132.py.
