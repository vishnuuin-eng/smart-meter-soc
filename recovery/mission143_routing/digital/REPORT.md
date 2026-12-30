# Mission143A — digital top-level routing (PDN fix + bounded DRT)

2026-12-29. No push, production HOLD, AFE not closed, 0 fully qualified.
Work dir: `project/meter/recovery/mission143_routing/digital/`
Mission138 run untouched (read-only inputs). Trial RTL copy = Mission138
PnR-trial RTL (12 SRAM, 8 KB imem), not production RTL.

## Plain verdict

**PDN obstruction-aware fix + AVDD/AVSS separation: done and measured.**
Core grid no longer enters the analog envelope or eFuse reserve, all
12 SRAM macros and all 8 core supply pads are in the main grid
component, and AVDD/AVSS are separate nets with stub straps into the
analog envelope. PSM entries fell from ≥20,165/20,166 capped entries
per net (Mission138) to **300 (VDD) / 226 (VSS), all pad-ring abstract
class** (IO-filler unconnected + pad LEF shape overlaps).

**Detailed routing: bounded run checkpointed, not converged.**
GRT congestion **0** (Mission138: 2) at density 0.560, wirelength
4.524M µm, 41,408 routed nets. DRT iter0 8,837 violations → iter1
3,883 → iter2 stalled ~3,680 at 60%. Not a routed-clean chip.

## Correction: the "3.53M PSM violations" number

Mission138 metric `design__power_grid_violation__count = 3,533,189`
is a LibreLane counting artifact: `get_psm_error_count()` sums
`len(srcs)` over report entries, i.e. string lengths of source names,
not violations. The actual PSM reports are capped at 10,000 entries
per violation type per net: VDD 20,165 entries (10k unconnected
shape + 10k unconnected instance + 165 shorts), VSS 20,166. True
uncapped count was ≥ that. All counts below are report entries.

## Root causes found (measured, pdn_components.py skeleton graph)

1. **Grid over obstructions**: no `PDN_OBSTRUCTIONS` was set; rails/
   straps/ring were generated through the analog envelope
   [380,380]–[2726.1,1190] and eFuse reserve [1780,2530]–[2244,2896].
2. **SRAM islands**: pdngen trims stdcell straps over macro
   interiors/halos, so macro-grid M4 edge straps never cross a
   stdcell strap with a via (`add_pdn_connect` only vias within one
   grid). Every SRAM macro was its own component; west pad straps
   landed on the SRAM island, not the main grid.
3. **Supply-pad islands**: south VDD pad sits under the analog
   envelope x-range (ring segment there obstruction-clipped); north
   ring trimmed short of NE corner isolating VSS_N fingers; east
   ring trimmed at y2738 below VDD_E/VSS_E fingers.
4. **AVDD tied to core VDD**: `u_pad_avdd/avss` and south sense pads
   had VDD/VSS pins on core nets (SetPowerConnections + generic
   global connections), plus stale VDD/VSS bterm pin shapes on the
   analog pads.
5. **Via-window shorts**: west strap via stacks landed inside the
   SRAM west edge tabs (VDD–VSS Metal3 shorts); south/east via
   windows landed on opposite-net bands once repair bands existed.

## PDN fix (pnr/pdn_cfg143.tcl + config143.yaml PDN_OBSTRUCTIONS)

- `PDN_OBSTRUCTIONS` Metal1/4/5 over analog envelope + eFuse reserve
  (no SRAM obstruction: straps/rows already trimmed over macros, and
  PSM counts SRAM VSS M1 pin shapes overlapping an obstruction as
  shorts — measured 90 entries, iter3).
- Channel strap pairs centred in every 12 µm inter-macro channel
  (M4, pitch 313.3, offset 305.41) and every 40 µm macro-row gap
  (M5, pitch 555.81, offset 828.11), clipped at obstructions.
- Manual repair geometry (dbSWire, 126 repair vias): continuous M4
  channel verticals + M5 bridges across each channel at every macro
  bottom strap and top edge straps (Via4 at crossings incl. pdngen
  channel horizontals); west pad fingers via to channel-0 verticals;
  north VSS ring east segment (gap under VDD_N fingers); east ring
  M4 bands extended north with opposite fingers notched on Metal4;
  south VDD jog M5 band y376.5–379.5 below the analog envelope to
  x2858 + M4 leg over VSS ring band into VDD ring (VSS fingers
  notched on Metal5, via windows moved off opposite bands).
- AVDD/AVSS: analog pad iterms moved VDD/VNW→AVDD, VSS/VPW→AVSS
  (avdd, avss, v/i/in sense pads); stale core bpin boxes on analog
  pads removed; AVDD/AVSS bterms created over stub fingers; finger
  stub straps M2–M5 from avdd/avss pads to y=450 (70 µm inside
  analog envelope south edge) for analog assembly to take over.
  No core sbox centres inside analog envelope or eFuse (measured).
- `ERROR_ON_PDN_VIOLATIONS: false` with justification in config:
  remaining PSM entries are pad-ring abstract class (below); the
  LibreLane count metric is the string-length artifact above.

### PDN results (harness iter6 = in-flow step21, identical counts)

| Net | M138 entries (capped) | M143 entries | Remaining class |
|---|---|---|---|
| VDD | 20,165 | **300** | 99 IO-filler unconnected, 168 pad-abstract shorts, 37 pad shape, all pad_ring |
| VSS | 20,166 | **226** | 99 IO-filler + 1 break-cell unconnected, 108 pad-abstract shorts, 19 shape |
| AVDD | (tied to VDD) | 112 | sense pads awaiting analog assembly + pad abstract |
| AVSS | (tied to VSS) | 80 | same |

Skeleton components (sboxes+vias+bterms+pads+SRAM): VDD main
component contains all rails, straps, ring, bterm, all 4 VDD pads,
all 12 SRAM macros. VSS main contains ring/straps/bterm, VSS_E/N/W
pads, SRAM (VSS_S fingers overlap south ring band; some SRAM VSS
abstract shape groups remain separate in the graph but PSM reports
no SRAM instance/shape unconnected). Zero core sbox centres in
analog/eFuse. PDN-0110 no-via warnings: 37 (macro edge corners).

Harness: `pdn_harness.py` reruns GeneratePDN core on Mission138
step19 odb + obstructions (iters in `pdn_trial/iter1..iter6`).
`pdn_components.py` = skeleton connectivity graph.

## Routing

Exact flow command (in `digital/pnr/`):

```
PATH=~/workspace/tools/pnr-venv/bin:$PATH PDK_ROOT=~/workspace/pdk \
~/workspace/tools/pnr-venv/bin/librelane config143.yaml --flow chip \
  --pdk gf180mcuD --manual-pdk --pdk-root ~/workspace/pdk \
  -S Verilator.Lint -T Checker.DisconnectedPins \
  --run-tag RUN143_DRT6 -j 2
```

- Placement density 0.560 (same as M138), GRT congestion **0**
  (M2 35.1% / M3 40.9% / M4 10.4% / M5 10.1% usage), GRT
  wirelength 4,523,962 µm, routed nets 41,408. Antenna repair:
  198 → 0 violations, 29 jumpers.
- Variant tried and rejected: M4/M5 signal obstructions over
  analog/eFuse (`config143_m45obs_variant.yaml`, RUN143_DRT8):
  GRT congestion 1097, DRT iter0 2,554 violations at 30% — killed.
  M4/M5 signal-over-analog is therefore a **retained assembly
  blocker**: analog must reserve/accept those routes or digital
  must re-route at assembly. M2/M3 obstructions over analog/
  macros/eFuse remain as Mission138.
- DRT bounded `DRT_OPT_ITERS: 6` (RUN143_DRT6, killed in iter2 as
  convergence stalled): iter0 **8,837** violations → iter1 **3,883**
  → iter2 3,680 at 60% (reduction stalled). Violations concentrate
  in tile bands (20–30%, 50–60%, 70–80%, 90–100% of iter0 with 0
  elsewhere), consistent with SRAM channel/macro-row and east-strip
  regions. A standalone DRT rerun from the post-GRT state with
  `DRT_OPT_ITERS=1` (RUN143_DRT1) was launched to obtain the routed
  DEF + DRC report by type/region; results below when available.
  DRT is **not converging to zero** on this floorplan/PDN within
  bounded iterations — no DRC-clean claim.

## STA (available)

- Pre-PnR (all corners, same as M138): setup WNS/TNS 0 all corners;
  hold WNS tt −0.458 / ff −0.263 / ss −1.008 ns (pre-CTS).
- Post-CTS and post-GRT mid-PnR (tt): setup/hold WNS/TNS **0**,
  0 hold violations (resizer hold repair inserted).
- ss/ff post-route STA with extracted parasitics: **owed**
  (RCX + STAPostPNR not in bounded run).

## Remaining blockers

1. DRT violations not yet zero (see checkpoint); no DRC-clean claim.
2. M4/M5 signal routes over analog envelope + eFuse reserve
   (assembly re-route or analog keepout reservation owed).
3. Analog is still an obstruction rectangle: no analog pins,
   assembly routing, pin map, guard/thermal/VREF coupling, EM/IR.
   AVDD/AVSS stubs end at y=450 inside envelope; sense-pad supply
   connection completes only at analog assembly.
4. LDO Vin/Vout/external-cap pads still missing from pad plan.
5. Post-route STA ss/ff, DRC/LVS/PEX, density fill, hold repair
   verification at ss/ff owed. eFuse 5 V qualification, LDO rail
   freeze owed (unchanged).
6. IO-filler VDD/VSS abstract unconnected (99) and pad LEF abstract
   shorts remain in PSM; real pad-ring bus connection is in pad
   GDS, LVS must confirm.

## Artifacts (verify on disk)

- Config/scripts: `digital/pnr/config143.yaml`,
  `digital/pnr/pdn_cfg143.tcl`, `digital/pnr/chip_pads.sdc`,
  `digital/rtl/` (trial copy), `digital/pdn_harness.py`,
  `digital/pdn_components.py`, `digital/pdn_trial/iter6_final_pdn/`
- Flow run: `digital/pnr/runs/RUN143_DRT6/` (log `pnr/run143_drt6.log`,
  killed in DRT iter2), variant `digital/pnr/runs/RUN143_DRT8/`
  (M4/M5-obs, killed at DRT iter0), reruns `RUN143_DRT1`/`RUN143_DRT0`
  (killed by service restarts, logs `pnr/run143_drt1.log`,
  `pnr/run143_drt0.log`)
- Latest DEF (post-GRT, pre-DRT, verified 14.4 MB):
  `digital/pnr/runs/RUN143_DRT6/37-openroad-globalrouting/chip_pads.def`
  (+ `.odb`, `after_grt.guide`); PDN DEF:
  `digital/pnr/runs/RUN143_DRT6/21-openroad-generatepdn/chip_pads.def`
- GDS: **none** (flow never reached streamout).

## Mission143B variant (2026-12-29, this checkpoint)
GRT layer adjustments [0,0.85,0.65,0,0] (from [0,0.5,0.5,0,0]),
run from RUN143_DRT6 step36 state, config143b.yaml, RUN143B.
East/north M4 routing obstructions added to config but NOT applied
(obstructions are inserted at step23, before the restart point) --
do not credit them.
- GRT congestion 0, usage M2 45.9/M3 46.6/M4 16.7/M5 14.6%,
  wirelength 4.551M um, 41,408 nets.
- DRT iter0 4,292 headline (table 6,669) vs 8,837 (11,513) baseline: -51%.
- DRT iter1 2,042 vs 3,883: -47%. DRC report drc-1.rpt in RUN143B.
- DRT iter2 stalled: 2,032 at 50% (was 2,042). More iterations
  will not reach zero. DRT NOT closed, no DRC-clean claim.
Root cause (drt_analysis.md): diffuse M2 pin-access conflicts at
density 0.560; SRAM channels 0 violations, analog edge 47.
Next lever is area/density (owner-level): +0.27mm2 free -> 0.50,
+0.55mm2 -> 0.45; or logic reduction; plus repair-buffer cut
(MAX_FANOUT 20->40, 3,517 buffers) and east-edge obstruction
applied in a full-flow rerun. STA: see sta143.md (tt post-GRT
setup/hold clean, ff/ss post-route owed, RCX owed).
