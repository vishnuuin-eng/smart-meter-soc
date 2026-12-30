# Mission140B — BG vout VSS shield + bch/bchb reroute + Cout
2026-12-29 GF180MCU variant D 5LM MIM-B, production HOLD, NO push,
staged local. Owner direction: "Shield the bg to vss strong and
avoid from clock routes". Fixes Mission139 FAIL2 (BG x2 dynamic
ripple 3.30mVpp, mean shift +1.42mV, dyn error FAIL vs 1.824mV).
Drawing (no fills, verified PNG 1762x1620): `bg140_x2_nofill.png`,
also `~/workspace/bg140_nofill.png`. [M]=measured, [E]=estimate.

## Verdict
**FAIL2 substantially retired at top level, residual retained:**
ripple 3302 -> **269.5uVpp tt27** (220-270 all 9 PVT), mean shift
+1.42mV -> **+0.069mV tt27**; on M112 dynamic worst 1.714mV the
shift gives ~1.78mV vs 1.824mV gate PASS [E arithmetic, same
method as M139]. Ripple target <~200uVpp **not met**: residual is
NOTCH-cell-internal bch->vout 1.087fF (M4 trunk adjacency inside
BG119_NOTCHBUF, untouched here) stepping the 22pF shunt ~160uV.
Next lever if <200 required: shield/reroute inside NOTCH trunk
column, bchb compensation cap ~1fF, or much larger Cout — owner
call, not done here. Area **713,763um2, delta 0 vs M136**
(881.14x810.04, fill 88.6%). Idd unchanged 257.5uA tt27 dyn.

## Correction to M139 premise
vout is **not cap-less**: Chold2 20pF (100x100um MIM) is in NOTCH
and in the schematic deck. 19.3fF x 3.3V / 20pF = 3.19mV explains
M139 exactly. Hence M139's "Cout 2pF -> step ~0.23mV" was wrong
arithmetic; 2pF on top of 20pF cuts step only ~9%. Cout below is
included as margin/defence-in-depth; shield+reroute does the work
(sch+cout control tt27: 92.5uVpp vs sch 101.9 — small, as expected).

## Layout changes (gen140_bg.py from gen136_bg.py; blocks untouched)
1. **bch/bchb rerouted west, away from vout** (was: M5 south
   columns x500.95/503.71, 1.84/4.6um from vout x499.11, ~300um
   parallel over NOTCH). Now: M5 north from pin stub, M3 jogs west
   at y312.0/312.9 in free band over NOTCH (right-angle crossings
   under M5 escapes/shields), M5 south columns **x481.0/484.2**
   (18.1/14.9um from vout, west of vnotch, in M5-plate-free
   corridor x476-488). South port positions move accordingly
   (assembly pin map must take bch/bchb at x481/484.2).
2. **Strong VSS M5 shield lines**, multiple via4 ties (2 per trunk):
   x482.6/485.8/487.4 w0.6 between west clocks and vnotch/vbuf/vout
   (bot+ch1 vss trunks); **x498.19 west + x500.03 east of vout**
   w0.44 pitch-limited (west bot+ch1, east bot only — north end
   y301.4 stops below vrefA vertical); x516.2 w0.6 east of
   remaining clock bundle (bot+ch1); Cout-stub shields x428.7/432.3
   w0.6 (ch1+ch2 trunks + north M4 strap to centre vss vertical).
3. **Cout 2.03pF MIM** vout-vss: plate 12x84.67um = 1016um2 in
   empty top-centre gap x424.5-436.5, y590-674.67 (zero bbox
   growth; plate area 0.14% of bbox). Bottom plate M4 tied x3 via
   tabs+via4 to centre vss vertical; top plate via shielded M5
   stub x430.5 south + M4 jog in ch1 y317.9 to vout pin (right-
   angle crossings under M5 escapes). Augmented netlist adds
   `Ccout140 vout vss cap_mim_2f0fF l=84.67u w=12u`; Magic
   extracts it as `X0 vout vss cap_mim_2f0_m4m5_noshield
   c_width=12u c_length=84.67u` [M].

## DRC / LVS [M] verbatim (same decks/options as M136)
- DRC: `DRC RESULT: FAILURE (48 violation(s))` — all density:
  DCF.1a x41, DCF.1b, M1.4/M2.4/M3.4/M4.4/M5.4, MT.3 (identical
  set to M136). **Geometry=0.** Routing self-check 0.
- LVS deep 5LM vs augmented incl. Cout: `INFO : Congratulations!
  Netlists match.` 94 top ports.
Rerun: `klayout030-venv/bin/python gen140_bg.py;
./run_verify140_bg.sh; .../python draw140_bg.py`

## PEX [M extraction, E lumping — M139 method]
Fresh Magic (rev715, gf180mcuD.tech, ext2spice lvs cthresh 0.1,
magic/run_bg140.tcl) + pex_map140.py (named-named coupling kept,
named-anon lumped to vss, anon-anon dropped): 4632 caps 42.08pF,
coupling 19.38pF, lumped 14.70pF, dropped 8.00pF, 702 lines
pex_bg140.spice. Coupling to vout [M]:
| pair | M139 | **M140** |
|---|---|---|
| bch-vout | 19.33fF (18.24 top + 1.09 notch) | **1.087fF (notch-internal only)** |
| bchb-vout | ~0 | **0.000fF** |
| vrefA-vout | 12.63fF | **0.000fF** (east shield) |
| vbuf-vout | 30.16fF | 11.91fF (internal; vbuf quiet DC) |
| ckqh/ckqhb-vout | 6.32/6.45fF | 6.32/6.45fF (internal dummy-sw, complementary) |
Sim decks add explicit Cout140 2.032pF (MIM device not in
parasitic cap file, same as Chold2 handling in M139).

## Dynamic x2 sim [M] (dyn112 decks, 12cyc, mean last-4, pp last-cyc)
Sch anchors reproduced exact: tt27 1.216409V/101.9uVpp/257.2uA,
ss105 1.216767/95.1, ff-40 1.215701/106.2 (= M112/139).
| corner | vout mean pex | ripple | Idd uA | M139 ripple/mean |
|---|---|---|---|---|
| tt-40 | 1.216241 | 270.0uVpp | 212.7 | 3304 / 1.217577 |
| tt27 | 1.216478 | 269.5 | 257.5 | 3302 / 1.217827 |
| tt105 | 1.216900 | 263.4 | 310.9 | 3295 / 1.218251 |
| ss-40 | 1.216283 | 244.2 | 178.3 | 3266 / 1.217651 |
| ss27 | 1.216493 | 259.3 | 215.7 | 3296 / 1.217860 |
| ss105 | 1.216830 | 264.2 | 260.2 | 3296 / 1.218181 |
| ff-40 | 1.215773 | 269.9 | 263.0 | 3297 / 1.217135 |
| ff27 | 1.215948 | 264.6 | 319.0 | 3296 / 1.217282 |
| ff105 | 1.216245 | 219.9 | 385.8 | 3243 / 1.217606 |
Mean shift vs sch (diag corners): tt27 +0.069mV, ss105 +0.063mV,
ff-40 +0.072mV (M139: +1.41..1.43mV). vrefA/vbuf means match M139
PEX rows (e.g. tt27 1.215804/1.216346) — only vout moved, as
intended. sch+cout tt27 control 1.216409V/92.5uVpp.

## Startup spot check [M] (Vdd ramp 10us, clocks running, 0.8ms)
| corner | nbA overshoot | vrefA overshoot | Idd pk | vout settle1mV |
|---|---|---|---|---|
| tt27 pex (sch) | 48.9 (48.2)mV | 150.3 (149.9)mV | 505uA | 555us |
| ss105 pex | 43.2mV | 83.5mV | 463uA | 555us |
| ff-40 pex | 37.3mV | 35.2mV | 565uA | >800us (retained slow-start, as M139) |
No regression vs M139 (48.3/43.2/39.0mV). POR42 owner-reserved,
not executed; ss-40 nb flag from M139 not re-run here.

## PPA
Area 713,763um2 (**+0 vs M136**; Cout plate 1016um2 absorbed in
existing gap, shields/reroute in existing corridors). Power
257.5uA tt27 dyn = 0.85mW, unchanged. bch/bchb route length
similar (M3 jog ~20um + south column ~311um vs 302um straight).

## Retained limits
Ripple 220-270uVpp residual (NOTCH-internal 1.087fF, above);
lumped-C PEX only (no series R, anon-anon dropped 8.0pF, signoff
RC owed); density fill die-level (48 items); EM/IR; assembly
routing/pad map (bch/bchb ports moved west); post-layout MC/noise
not rerun (caps DC-open for trim; noise unchanged in kind [E]);
PTAT rot90 orientation mismatch; trim register/clockgen not drawn;
east vout shield north end single-ended (south tie only).
Production HOLD, no push, AFE not closed, 0 fully qualified.

## Files / rerun
gen140_bg.py, bg140_x2.gds, bg140_x2_augmented.spice,
info140_bg.json, draw140_bg.py, bg140_x2_nofill.png/.svg,
run_verify140_bg.sh, drc140_bg.log/.lyrdb, lvs140_bg.log/.lvsdb,
extracted140_bg.cir, magic/run_bg140.tcl + bg140_magic_pex.spice,
pex_map140.py, pex_bg140.spice, pex_stats140.json, run_bg140.py,
results140.json, decks/, logs/, probe140.py.
Probe: `python3 probe140.py` -> PROBE140 PASS (raw CSVs deleted,
regenerable via run_bg140.py).
