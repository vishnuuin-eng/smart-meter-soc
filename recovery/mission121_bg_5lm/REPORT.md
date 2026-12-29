# Mission121 BG 5LM redraw MIM caps — DRC/LVS/PEX
2026-12-28 GF180MCU, production HOLD, NO push, staged local.
Owner approved option (a) from Mission120: 5LM + redraw MIM M4/M5.
AFE NOT closed, 0 fully qualified.

## Result
**Metal-stack conflict resolved. Integrated BG x2 (BG121_X2):
foundry DRC variant D geometry 0 (61 density/fill only),
LVS 5LM "Netlists match".** Same bbox/area as Mission120:
1025.9x813.0um = 834,046um2 (0.834mm2), AR1.262, fill 75.8%,
94 top ports. Drawing bg121_x2_nofill.png/.svg (no fills),
also ~/workspace/bg121_integrate_nofill.png.

## Block redraws (details aux/dac/notchbuf REPORT_*121.md)
All caps 4LM M3/M4 -> 5LM MIM-B bottom M4 / FUSETOP+M5 / VIA4 sea,
bottom plate connected only through VIA4 (MIMTM.10), transition
pads >=1.2um from virtual bottom (MIMTM.1). Plate sizes/values,
devices, placement, pins, bboxes unchanged in every block:
- AUX 266.0x202.4: DRC geom 0 (9 density, +M3.4 new), LVS match.
  Caps extracted exact 20/20/7/3/1/0.25pF. Also fixed pre-existing
  119 V3.4a guard via sliver.
- DAC const 241.13x309.31 / PTAT 221.74x146.68 (PTAT cap-free):
  DRC geom 0 (10/9 density), LVS match both. XCgp 8pF, XCmil 50fF.
- NOTCHBUF 386.5x296.7, 16 caps: DRC geom 0 (9 density, +M3.4),
  LVS match. Cs 5pF x6, Cq 10pF x2, Chold 20pF x2, Cdec 20pF.
M3 coverage in aux/notch fell ~54% -> ~4.8% (plates left M3);
M4/M5 ~50/48% there. M3 fill now owed at die level.

## Integration changes (gen121.py vs gen120.py)
Blocks as redrawn; placement/routing otherwise Mission120.
Two routing fixes forced by M5 top plates (first run: LVS shorts
sch/st + ibp/ph/vbuf/vdd/vss, MT.2a x4 — integration M5 escapes
crossing cap plates):
1. AUX-row escapes (ibp/ibn/icp1/icn2/ph1-3/st/stb/sch/schb, both
   sides) drop to M3 over the cap zone (M3 free there now),
   M5 below/above, M4-pad jogs at transitions (per-cluster
   transition heights above AUX M3 buses, below M5 cap stubs).
2. Centre power verticals no longer cross NOTCH cap row: centre
   pair runs ch1->top only, west-gap pair (const|notch gap)
   connects bot<->ch1 trunks.
Self-check routing violations 0.

## DRC/LVS [M]
DRC variant D (5LM mim-B 11K): **61 violations, all density**:
DCF.1a x53, DCF.1b, PL.8, MT.3, M1.4/M2.4/M3.4/M4.4/M5.4.
Geometry incl. all MIMTM.* = 0. (Mission120: 10,907 =
10,846 MIMTM + 61 density; density count unchanged, M3.4 in,
one density item out.)
LVS deep 5LM/mim-B/mim_cap=2/11K/poly_res=3k/combine/
top_lvl_pins/check_ports vs bg121_x2_augmented.spice:
**"Congratulations! Netlists match"** — top + all five block
cells. (Mission120: aux/const/notch failed MIM extraction.)
Rerun: klayout venv python gen121.py; draw121.py; ./run_verify121.sh

## PEX sim — anchor + delta estimate, re-extraction owed
Cap values/plate areas unchanged, so Mission120 PEX-cap decks
remain the circuit evidence: dyn tt27 PEX deck rerun here
(sim/dyn121_tt27_pex_anchor.log) reproduces Mission120 exactly:
vout mean 1.216399V, ripple 98.2uVpp, Idd 257.4uA. ss105/ff-40
120 results stand (92.5/87.0uVpp). 121 parasitic delta [E]:
bottom plate M4 vs M3 (less substrate coupling), top M5,
M3 escape verticals under AUX bottom plates ~2fF/net coupling
to vss plate — negligible vs pF node caps, no vout/ripple
change expected at uV level. NOT measured: block PEX caps from
119 are stale for plate/terminal parasitics; re-extract before
accuracy/PPA claim. No RC, MC, noise rerun.

## Retained
Density fill (incl. M3.4) die-level; bulk=vss as-laid vs
schematic DNWELL decision; EM/IR; trim register/clockgen not
drawn; PEX re-extraction + trim MC with 116 delta; ff-40 nb
overshoot POR42 flag (120); vrefA/B length delta 92um.
Next: PGA bottom-up layout (5LM native), then Int1/Int2/COMP,
LDO, POR/bias/clockgen, floorplan from real sizes.
