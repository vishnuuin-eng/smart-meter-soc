# Mission118 sub-block C — BG118_NOTCHBUF (SC notch + chopped buffer)

Status: drawn, DRC geometry-clean (density only), LVS PASS (augmented
as-laid). NO push, production HOLD. Cell `BG118_NOTCHBUF`, GF180MCU.

## Headline
- BBox 447.8 x 329.0 um, area 147,326 um2 (0.147 mm2), AR 1.361.
  BBox coords [3.6, 3.6, 451.4, 332.6] um.
- DRC (foundry deck, variant=B 4LM/MIM-B): 9 violations, ALL density:
  DCF.1a x5, DCF.1b x1, M1.4 x1, M2.4 x1, PL.8 x1. No geometry violations.
- LVS (4LM, MIM-B, mim_cap=2, poly_res=3k, combine, top_lvl_pins):
  "Congratulations! Netlists match." Extracted netlist in extracted.cir.
- Routing self-check (same-layer diff-net M2/M3/M4 overlaps): 0.

## Floorplan (signal flow left -> right)
- Left cap zone: CsA/B 5pF checkerboard 3 rows x 2 cols (A/B centroids
  x-coincident, y offset 1/3 row), Chold 20pF above; Rnb serpentine
  bottom-left. Notch TG bands TG_A/TG_B centre (N+P rows side by side,
  sample/share/dummy TGs per cap, dummy fingers at row ends).
- Centre MOS bands bottom->top: FOLD (mnf1/mnf2 ABBA interleave + mbnr/
  mbnref), CASCA/CASCB (mnc + mbncs half each), SWAP_POST (branch+output
  chop swap + post TG N/P), TG_A, TG_B, PAIR2/PAIR1 (input pair ABBA
  12+12, mirrored rows, dummy ends, common centroid between rows),
  TAILMIR (mtail split around mpref/mpout/mbpr), MPC (mpc1/mpc2 split
  wells nb/no). Unit finger W=20um for buffer devices.
- Bias resistor strip east of MOS bands: Rpb/Rnb2 vertical serpentines
  4 cols x 212.5um W1, dummy cols outer+centre, ptap strip below.
  Riso vertical beside SWAP_POST in nwell (bulk vdd) + dummy seg.
- Trunk column: 29 M4 tracks pitch 1.0um (interval-coloured spans),
  M3 band buses, M2 stubs; pins labelled on M4 at trunk tops.
- Right cap zone: Chold2 20pF bottom, Cq1/Cq2 10pF (50x100) pair centre,
  Cdec 20pF top. Guard ring frame tied vss around cell.
- Cap terminals: bottom plate M3 (fusetop+0.6 enc) all vss, M3 strap to
  vss trunk; top plate M4=fusetop, VIA3 sea pitch 2.5, M4 tab -> VIA3/M3
  pad -> VIA2 -> M2 strap under neighbouring bottom plates -> channel
  track -> band bus (cs/cq) or trunk (vnotch/vbuf/vout). Markers
  fusetop(75,0), cap_mk(117,5)=bottom size, mim_l_mk(117,10) strip.
- Antenna diodes diode_nd2ps_03v3 2x2 on ckq1/ckq2 (ANT.16 M4 trunk
  ratio was 474 > 400) with local ptap + lvpwell.

## Devices / equiv notes
- Buffer buf104_chop2 exactly as tasked (inp=vnotch, inn=vbuf,
  out=vbuf_b, branch+output swap, dummies W5). Bias gen as tasked.
- Rnb ideal 1.33M -> ppolyf_u_3k L443 W1 (6 seg, 1.329M, bulk vss).
  Rpb/Rnb2 ideal 2.55M -> ppolyf_u_3k L850 W1 (2.55M, bulk vss).
  Riso ideal 3k -> ppolyf_u W2 L17.1 (2.99k, bulk vdd).
  High-Rs poly drawn pcell-style: poly ext 0.64, pplus end caps, SAB,
  res_mk(110,5), resistor marker(62,0).
- Caps cap_mim_2f0fF: Cs 50x50=5pF, Chold/Cdec/Chold2 100x100=20pF,
  Cq 50x100=10pF (w x l as drawn).
- Pins (23): vdd vss vrefA vrefB vout vnotch vbuf cks1 cks2 cks3
  cksb1 cksb2 cksb3 cksh ckshb bch bchb ckq1 ckq2 ckqb1 ckqb2 ckqh ckqhb.

## Retained / discrepancies (parent decisions)
1. MIM stack: tasked bottom M3 / top M4 = 4LM MIM-B (LVS/DRC variant B),
   NOT mission115 variant D (5LM, MIM between M4/M5). Integration must
   pick one stack for the assembled BG; if 5LM is chosen, caps move to
   M4 bottom / M5 top and trunk/bus layers need rework.
2. poly_res=3k required for ppolyf_u_3k extraction (run_lvs.py variants
   hardcode poly_res=1k, so LVS was run by invoking gf180mcu.lvs
   directly with variant-B switches + poly_res=3k). Core115 uses only
   ppolyf_u (350 ohm/sq), so no conflict there.
3. Cascode NMOS bulk: schematic Xmnc1/2 bulk=nd1/nd2, layout bulk=vss
   (substrate; no DNWELL isolation drawn). Augmented netlist is as-laid
   bulk=vss. Body effect on mnc operating point / nb_cascn bias must be
   rechecked in sim, or DNWELL isolated pwell added (model change).
4. No dummy edge caps around cap arrays (area); caps neighbour caps /
   guard ring. Cs A/B centroid y-offset remains (checkerboard).
   Cap matching / gradient not qualified.
5. Density DRC (DCF/M1.4/M2.4/PL.8) open: fill not drawn in this cell.
6. No PEX, no post-layout sim, no EM/IR, antenna only DRC-checked.
   Area 0.147mm2 is cap+resistor dominated; empty pockets remain
   (under resistor strip, cap-zone gaps) — compaction possible at
   integration, not attempted here to keep DRC/LVS closure.

## Rerun
Needs klayout venv ~/workspace/tools/klayout030-venv, PDK
~/workspace/pdk/gf180mcuD, mission115 shim for klayout binary.
1. ~/workspace/tools/klayout030-venv/bin/python gen118_notchbuf.py
2. shim/klayout -b -r $PDK/libs.tech/klayout/tech/drc/gf180mcu.drc
   -rd input=$PWD/bg118_notchbuf.gds -rd report=$PWD/drc.lyrdb
   -rd topcell=BG118_NOTCHBUF -rd variant=B
3. shim/klayout -b -r $PDK/libs.tech/klayout/tech/lvs/gf180mcu.lvs
   -rd input=$PWD/bg118_notchbuf.gds
   -rd schematic=$PWD/bg118_notchbuf_augmented.spice
   -rd topcell=BG118_NOTCHBUF -rd report=$PWD/lvs.lvsdb
   -rd target_netlist=$PWD/extracted.cir -rd metal_top=11K
   -rd metal_level=4LM -rd mim_option=B -rd mim_cap=2 -rd poly_res=3k
   -rd combine=true -rd top_lvl_pins=true -rd spice_net_names=true
4. ~/workspace/tools/klayout030-venv/bin/python draw118_notchbuf.py
5. Probe (stdlib only): python3 probe118_notchbuf.py
