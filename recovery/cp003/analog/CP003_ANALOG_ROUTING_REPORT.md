# CP003-07 — Analog primitives / cap array / EDA / routing feasibility
Date 2026-12-20. Stream C. No rtl/fw edited. Full AFE layout still gated.
No ADC/PD/compliance/tapeout closure claimed. 85 dB SNDR disposition
unchanged (owner gate, see CP003_PRODUCT_DEFINITION.md).

## Verdict
- EDA environment: **FULL PASS today** (VM had NOT lost the apt layer).
- Primitive port promotion: **SOLVED** for nfet/pfet/cap/res (flatten +
  offset label + `port make`) and pnp (hierarchical + via-stack straps).
  All 5 primitives: Magic DRC 0, netgen LVS clean unique match vs CP002
  golden, PEX extracted, KLayout deck density-only violations.
- Connected cap array: **IMPLEMENTED** (Cs/Cd 31.6 µm, Cf 44.79 µm,
  6 labelled ports, M4/M5 straps). Magic DRC 0, LVS clean vs golden,
  KLayout density-only. Extracted ratio **2.0002 model-only /
  1.9991 model+PEX-fringe** vs 2.000 target (old 44.7 µm: 1.9922).
- Routing: **NOT launched, and a campaign on the preserved netlist would
  route a stale design.** Preserved PnR netlist is pre-overlay-fetch-mux;
  current RTL postdates it (see §4). Bounded read-only ODB inspection
  done (<10 s). Historical baseline remains **259 @ iter4**; 231@iter5
  remains UNVERIFIED and is not cited as verified.

## 1. EDA recovery status (measured today)
`bash recovery/env_check.sh` → **ENV CHECK FULL PASS 11/11**
(`logs/env_check_cp003.log`): sys/venv python, ngspice, OpenROAD, yosys,
netgen LVS, iverilog, cc, PDK gf180mcuD rev 354ca965… verified,
magic functional, klayout-drc functional. `magic --version` 8.3.105
(/usr/bin/magic), `klayout -v` KLayout 0.30.9, verilator+ruby present,
xschem absent (optional, not gated). So CP002's apt restoration survived;
no restore needed this checkpoint. If a future VM restart wipes it, the
precise restore path remains approval-gated
`recovery/cp002/eda/scripts/restore_apt_layer.sh --i-approve-apt --full`
(never kill an apt lock holder; ends with env_check full). D-05 stays
closed conditional on env_check full passing before any PnR/LVS campaign.

## 2. Primitive port promotion — root cause + correction
CP002 root cause confirmed: PCell placed hierarchically → subcell port
labels do not promote to top extracted ports; cap_mim PCell has no ports
at all; flatten+label attempts failed because (a) `port <idx>` is not the
syntax, and (b) `port make` requires **exactly one label under the box**
— adding a new label on top of the flattened `dev.*` label makes two.
Correction (`scripts/make_primitives_ported.tcl`, reproducible via
`scripts/run_all.sh`, ~2.9 min total incl. KLayout):
1. Generate PCell, `flatten <cell>`, load flattened cell.
2. Add new terminal labels **offset along the same conductor** from the
   `dev.*` labels (internal units, 200/µm; coords in script), correct
   label layer per terminal (ndiffc/pdiffc/polycontact/psubdiffcont/
   nsubdiffcont/metal5/metal4).
3. `port make <idx>` per terminal (port order = CP002 golden order).
4. PEX before LVS in-session with `ext2spice format ngspice / cthresh 0 /
   scale off / hierarchy on` (first-cell PEX otherwise emits SPICE3
   `.option scale` with no subckt wrapper — measured trap, fixed).
PNP exception: it is a fixed PDK cell, not a PCell. Flattening it loses
marker layers and introduces **KLayout PP.5dii ×4** (Pplus extension,
measured; CP002 hierarchical GDS has none). PNP therefore stays
hierarchical with via-stack straps south: C on metal1, B via1→metal2,
E via1/metal2/via2→metal3 (crosses B/C rings on upper metal, no shorts —
the CP002 metal1-strap short failure mode avoided by layer choice).

### Results (`logs/run_all_cp003.log`, `logs/verify_drc.log`,
`logs/layout_lvs_klayout.log`; cells in `layout_test/`)
| Cell | Ports extracted | Magic DRC | Netgen LVS vs golden | KLayout deck |
|---|---|---|---|---|
| nfet_prim (10/2 µm) | D G S B | 0 | PASS clean unique | 7 density-only (DCF/M1.4–M5.4/MT.3) |
| pfet_prim (10/2 µm) | D G S B | 0 | PASS clean unique | 7 density-only |
| cap_prim (31.6 µm) | TOP BOT | 0 | PASS clean unique | 6 density-only (DCF/PL.8/M1.4–M3.4) |
| res_prim (ppolyf_u 4×114 µm) | A B SUB | 0 | PASS clean unique | 7 density-only |
| pnp_prim (10×10) | C B E | 0 | PASS clean unique | 6 density-only (PL.8/M2.4–M5.4/MT.3) |
Density-only = die/block coverage rules (M*.4, MT.3, DCF, PL.8) on
isolated primitives, not geometry/spacing failures; they must be closed
at block/die level with fill, not per primitive. PEX (`*_pex.spice`)
includes plate/junction parasitics, e.g. cap TOP–VSUBS 10.23 fF,
BOT–VSUBS 5.73 fF, BOT–TOP fringe 3.68 fF; FET G–B 1.10 fF (nfet).
Not done / still open: ppolyf_u_1k primitive (golden exists; production
lengths 2864–8000 µm need serpentine/folded layout decision — bounded
follow-up, not a port-promotion blocker now that the method is proven);
post-layout sim delta vs schematic; unit-cap common-centroid array.

## 3. Connected cap array (`scripts/make_cap_array_connected.tcl`)
Placement Cs (0,10) Cd (40,10) Cf (80,10) µm, flattened, straps:
TOP plate (metal5) south strap; BOT plate (metal4) east-strip tap →
east strap → south strap. Six south-edge ports
cs_top/cs_bot/cd_top/cd_bot/cf_top/cf_bot, no hidden commons.
Bbox 127.19×55.99 µm = 0.00712 mm² (well inside 0.33 mm² keepout;
3 channels of integrator caps still ≪ keepout — area is not the AFE
risk, matching/offset is).
- Magic DRC **0** (fresh-load verify), netgen LVS **PASS** vs
  `cap_array_connected.spice` golden (Cf 44.79), KLayout 6 density-only.
- Extracted values (`scripts/cap_ratio.py`, `logs/cap_ratio.log`;
  model C = 1.99·w² + 0.9532·w fF from CP002 carea/cperi):
  Cs = Cd = 2017.26 fF model, +3.82 fF PEX plate fringe = 2021.08 fF;
  Cf (44.79) = 4034.92 fF model, +5.44 fF fringe = 4040.36 fF.
  **Ratio Cf/Cs = 2.00020 model-only (+0.010%), 1.99911 with fringe
  (−0.044%)** — inside the ±0.1% rework target either way. Old Cf 44.7
  gives 1.99222, confirming CP002's correction and that 5ax's suggested
  Cs trim was the wrong direction. Note netgen property tolerance
  clean-matches 44.79→44.7 (CP002), so ratio evidence is the extracted
  C values above, never LVS alone.
- PEX parasitics that matter for the integrator: top-plate–substrate
  11.0 fF (Cs) / 19.1 fF (Cf), bottom-plate–substrate 6.0 / 8.0 fF,
  inter-cap coupling 0.56–0.82 fF (≈0.03–0.04% of Cs). Bottom-plate
  (lower substrate parasitic) should face the virtual-ground/sensitive
  node in integrator wiring — wiring decision for AFE layout, recorded
  here, not yet implemented (full AFE layout gated).
- Not common-centroid / no dummy ring yet: this is the connected,
  LVS-clean macro CP002 asked for; matching upgrade (unit array) must
  update golden first and is a separate bounded step.

## 4. Routing feasibility on current netlist — do not launch yet
**Netlist identity (the blocker):** preserved PnR run
RUN_2026-12-19_20-23-14 (synthesis 2026-12-19 20:32) is
**pre-overlay-fetch-mux**. Current `rtl/soc_full.v` (2026-12-20 06:13)
contains the 5bd overlay fetch mux (pc 0x4000–0x4FFF → dmem SRAM,
dmem arbitration); `rtl/cic_decimator.v` was modified again
2026-12-20 11:16 by parallel CP003 work. CP002 firmware overlay
relocation is firmware-side and does not change this. Therefore:
- Routing the preserved step-40 ODB (sha256 c1823ccb…, verified today)
  proves nothing about the current design; it is floorplan/density
  evidence only. A real campaign must re-run synthesis → floorplan →
  placement → CTS → GRT → DRT on a frozen RTL snapshot. That is hours,
  not a <10 min bounded run, and RTL is still moving today — **freeze
  first, then campaign** (owner/parent decision).
- Bounded run done instead: read-only OpenROAD ODB inspection
  (`scripts/inspect_odb.tcl`, `logs/inspect_odb.log`, ~4 s): 65,182
  insts, 41,464 nets, 73 bterms, 20 SRAM macros, 42 obstructions,
  design area 4,433,759 µm² / 69% utilization (die-level incl. pads/
  macros), VDD/VSS ≈107k iterms each. **4,643 insts with yMin <600 µm
  and 347 insts in the y 575–590 µm keepout-edge band** — the structural
  tail CP002 measured (keepout-edge 34% + VDD/VSS 45% of iter4's 259)
  has a concrete placement correlate: SRAM row + logic row sit exactly
  on the keepout edge (macros at y=580, keepout [380,380]–[2030,580],
  M2/M3 routing obstruction over keepout and macro interiors).
- Congestion/PDN from preserved evidence: GRT final usage M2 34.6%,
  M3 36.0%, M4 13.9%, M5 14.7%, total congestion 1 (GRT-0115 warning,
  allow_congestion on) — global capacity is not the problem; DRT tail
  is low-metal pin-access + PDN-strap shorts (M2 74%, Short 73% at
  iter4). PDN grid-error reports are large (VDD 16,950 lines, VSS
  22,149 lines, mostly unconnected-shape at macro/abstract level) —
  PSM/abstract-internal flagging known from 5az; EM/IR still unproven.
- Snapshot semantics unchanged: OpenROAD has no true DRT checkpoint
  restore; split-phase preserves wires but degrades trajectory
  (CP002 measured 61→55→55→55 vs 61→56→35). Snapshots are restart
  insurance, not exact state restore. Enable DRT_SAVE_SNAPSHOTS=1 and
  prefer one long run + preserved per-iteration DRC reports; if split,
  re-baseline at the phase boundary and do not claim 259 continuation.
- Levers to apply **before** the next campaign (each = new baseline,
  compare like-for-like; none executed here): soften south M2/M3
  keepout obstruction (allow M3 crossing), macro-row shift/halo above
  y=580, NE PDN strap jog/keepout, M4/M5 promotion for named tail nets
  (net1203/net1208/net1640/net1638), east-strip density relief.
  Applying them on the stale netlist first would waste the campaign.

## 5. Blocked / open (precise)
1. Full AFE layout: GATED on ADC electrical baseline / owner M1 decision
   (unchanged). Primitives + cap array are now unblocked inputs to it.
2. Routing campaign: BLOCKED on RTL freeze + re-synthesis/PnR front-end
   (overlay mux + today's CIC change not in preserved netlist).
   Convergence to 0 violations remains UNPROVEN (259@iter4 historical).
3. ppolyf_u_1k folded primitive, common-centroid unit cap array,
   post-layout sim deltas, density/fill closure: bounded follow-ups.
4. EM/IR, post-route STA/DRC/LVS: after a converged route exists.
Evidence: `recovery/cp003/analog/{scripts,layout_test,logs}/`,
reproduce with `bash recovery/cp003/analog/scripts/run_all.sh`.
