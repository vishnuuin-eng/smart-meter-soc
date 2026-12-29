# Mission121 — NOTCHBUF 5LM MIM-B redraw (BG119_NOTCHBUF)

Status: redrawn, foundry DRC (variant D) geometry-clean, density
only; LVS 5LM PASS. NO push, production HOLD. Owner option (a):
5LM + MIM caps on M4/M5. Cell name, placement, devices, plate
sizes/values, pins (M4 trunk labels) all unchanged from Mission119;
no geometry shifts were needed.

## Headline (119 4LM -> 121 5LM)
| | Mission119 | Mission121 | delta |
|---|---|---|---|
| BBox | 386.5 x 296.7 um | **386.5 x 296.7 um** | none (114,676 um2, AR 1.303) |
| DRC | variant B: 8 density, 0 geometry | **variant D: 9 density, 0 geometry** | +M3.4 (see below) |
| LVS | 4LM/MIM-B PASS | **5LM/MIM-B/mim_cap=2/poly_res=3k PASS** "Netlists match" | |
| Routing self-check overlaps | 0 | 0 (now incl. M5) | |
| Coverage COMP/POLY/M1/M2 | 13.0/10.1/4.4/2.9 % | 13.0/10.1/4.4/2.9 % | none |
| Coverage M3/M4/M5 | 54.4/50.2/— % | **4.7/52.2/48.2 %** | plates moved up one level |

Extracted caps identical to 119: Cs 6x 5 pF (A=2500P), Cq1/Cq2
10 pF (A=5000P), Chold/Chold2 20 pF (A=10000P), Cdec combined
20.004 pF (A=10002P, P=1400.04U). Augmented spice identical to 119
except header comments (verified by diff).

## What changed (generator: gen121_notchbuf.py, copy of 119)
All 16 caps (Cs x6, Chold, Chold2, Cq1, Cq2, Cdec x6 over MOS rows):
- Bottom plate M3 -> **M4** (same extent, plate+0.6); CAPMK = bottom
  extent, FUSETOP exact plate, MIMLMK strip — all as 119.
- Top plate M4 -> **M5** (81/0); VIA3 sea -> **VIA4** (41/0) sea,
  same pitch 2.5 / inset 1.0 (enclosure >=0.4 in FUSETOP and in the
  M4 bottom plate, MIMTM.2/.4).
- Top terminal, same terminal point (via_x, cy) as 119 so every M2
  strap/bus/trunk route is untouched: M5 tab (w2) -> VIA4 -> M4 pad
  (2.2x0.8) -> VIA3 -> M3 pad (2.2x0.8) -> VIA2.
- Bottom (vss) plate connects **only via VIA4** (MIMTM.10; no VIA3
  touches any bottom plate — the only VIA3s left are at trunk/pad
  points outside every FUSETOP): M4 tab off the plate edge at the
  existing 119 vss-strap y -> VIA4a -> M5 stub (0.8 wide, 0.6 clear
  of the M5 top plate for MT.2b wide-metal spacing) -> VIA4b ->
  isolated M4 pad (0.7x1.2) -> VIA3 onto the existing M3 vss strap
  -> vss trunk. Jog side = top-tab side (east for left/Cdec caps,
  west for right caps). VIA4a is 0.82 um clear of FUSETOP (MIMTM.5)
  and enclosed >=0.42 um by the tab where it overlaps the virtual
  bottom sliver (MIMTM.2).
- MIMTM.1 (other M4 >=1.2 um from virtual bottom = FUSETOP+1.06
  intersected with M4): bottom-jog pad near edge is 1.34 um from its
  own virtual bottom; tightest neighbour case is the east-Cs jog
  pad to the Cdec bottom plate at 1.3 um (csB1/csB3 strap ys sit in
  Cdec plate rows) — this set the pad size/offset. Top-terminal M4
  pads are >=1.8 um from every virtual bottom; M4 trunk is >=8.6 um
  from the right-cap plates and >=19 um from Cdec plates. First
  iteration had the jog pad 0.84 um from the virtual bottom
  (measured to plate edge, not virtual edge): MIMTM.1 x16, fixed by
  the pad offset above, no other change.
- Bottom plates are no longer merged by the M3 straps (straps now
  pass under M4 plates with no VIA3), so MIMTM.11 shared-plate area
  is per-cap only (max FUSETOP 10000 um2, at the 8b limit as in 119).
- Cdec-over-MOS check: no pre-existing VIA3/M4 routing under or near
  the Cdec plates (MOS bands carry M1/M2/M3 only; nearest M4 is the
  trunk, 19+ um east) — no MIMTM.1/.10 conflicts there.

## DRC by rule (variant D = 5LM, MIM-B, 11K top)
9 violations, **all density, 0 geometry**:
DCF.1a x4, DCF.1b x1, PL.8 x1, M1.4 x1, M2.4 x1, **M3.4 x1 (new)**.
M3.4 appears because M3 coverage fell 54.4% -> 4.7% when the bottom
plates left M3; M4 (52.2%) and M5 (48.2%) density pass. Fill still
not drawn in-cell (retained from 119; fill at integration). No
MIMTM, MT (M5 top-metal), V4, M4 or antenna violations — the ckq
antenna diodes from 119 remain and suffice at 5LM.

## LVS
5LM, mim_option=B, mim_cap=2, metal_top=11K, poly_res=3k, combine,
top_lvl_pins, check_ports, deep: **"Congratulations! Netlists
match."** against bg121_notchbuf_augmented.spice (104 devices).

## Retained / notes
1. Cdec shielding: bottom plate is now M4, one level higher above
   the MOS rows than in 119 (M3). The vss shield between MOS and the
   vbuf top plate (now M5) is preserved in topology, but coupling
   numbers from the 119 Magic PEX (vbuf 213 fF etc.) do not carry
   over — PEX/sim must be rerun at integration; not run here.
2. Density fill (incl. new M3.4) at integration, as in 119.
3. All other 119 retained items unchanged (cascode bulk as-laid,
   Cs centroid x-offset, no dummy edge caps, clock-load trade,
   ext2spice segfault). Integration stack conflict from 119
   retained item 1 is resolved for this block by this redraw.
4. GDS rerun regenerates identical geometry/bbox (file hash differs
   run to run — GDS header timestamp).

## Files / rerun
In mission121_bg_5lm/notchbuf/: gen121_notchbuf.py,
bg121_notchbuf.gds, bg121_notchbuf_augmented.spice,
info121_notchbuf.json, run_verify121_notchbuf.sh, drc121.lyrdb/.log,
lvs121.lvsdb/.log, extracted121.cir. Mission119 originals untouched.
1. ~/workspace/tools/klayout030-venv/bin/python gen121_notchbuf.py
2. ./run_verify121_notchbuf.sh  (DRC variant=D; LVS 5LM as above,
   via mission115 shim + ~/workspace/pdk/gf180mcuD decks)
