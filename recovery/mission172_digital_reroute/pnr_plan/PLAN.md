# Mission172 child B — digital reroute PnR audit + plan

2027-01-01. Audit/plan/scripts only: **no reroute started, no BG change,
no push.** Production HOLD, 0 fully qualified. [M] measured from files/logs,
[E] estimate. All paths under
`~/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/`
unless absolute.

## Plain verdict

Exact rerun path exists and does **not** need LibreLane re-flow: start
from Mission157 final ODB, add Metal4/Metal5 routing obstructions
in-session, strip all non-special signal wires (Mission157h-proven),
fresh GRT + DRT, then diode-only antenna loops, then RCX STA 3 corners.
Placement, PDN, CTS buffers, 105 hold buffers and 395 antenna diodes are
instances/special nets in that ODB and are preserved by construction.

**Do not start with a solid full-bbox + north-channel block.** Mission143
already measured M4/M5 obstruction over analog: GRT congestion
2 → **1097**, DRT iter0 2554 violations (density 0.560 then; 0.500 now,
NE logic −11%, east strip fixed — better, not safe). Recommended order:
GRT-only probes (minutes each) for `stepped` vs `full` (vs `*_north`
only if stub-short proof demands it), DRT only the survivor.

## 1. Checkpoint chain 153–157 [M]

| Mission | Checkpoint / mechanism | Result |
|---|---|---|
| 153 | `mission153_ne_logic/candidate/config153.yaml`, RUN153 | density 0.490, GRT congestion 153, DRT iter3 274 |
| 154 | DRT continuation on 153 checkpoint | 274 → 115 plateau |
| 155 | `mission155_pdn_m2/candidate/config155.yaml` + `pack155b.tcl` east soft strip x2900–2920, RUN155B (GPL→CTS→GRT→antenna→DRT steps 01–17), `drt155/drt155.tcl` | DRT 1 |
| 156 | `drt156a…o.tcl`: M2 ECO keepout (2390.9,1602)–(2391.7,1602.9) router-only + 2× `repair_antennas -diode_only` loops (+67 diodes) | DRT 0, antenna 0/0, RCX hold FAIL ss −1.557 ns |
| 157 | `eco157c.tcl` lock-all ss hold repair +95 dlybuff_2; `drt157h.tcl` strip 38,061 signal wires + fresh GRT/DRT seed42; `drt157i/j.tcl` antenna loops +395 diodes; `drt157o/x.tcl` +1/+9 hold buffers | **final `mission157_sram_hold/drt157x/chip_pads_routed.odb`** DRT 0, antenna 0/0, RCX ss hold **+0.032 ns** |

Starting anywhere earlier (e.g. RUN155B placed/GRT ODB) loses hold
buffers, diodes and/or the ECO keepout. Starting from DEF is also wrong:
DEF re-parse rejects its own SOFT+PARTIAL blockage (Mission171).
**Start ODB: `recovery/mission157_sram_hold/drt157x/chip_pads_routed.odb`**
(97 MB, 2026-12-31 18:49, DEF 51 MB beside it) [M, verified on disk].
61,392 insts, 174 dlybuff_2, 3,945 diode_2 [M, 171 audit].

Config facts that carry over via `_env.tcl`
(`mission155_pdn_m2/candidate/runs/RUN155B/17-openroad-detailedrouting/_env.tcl`,
the same env every 155–157 stage script sources): RT Metal2–Metal5
signal+clock, `GRT_LAYER_ADJUSTMENTS "0.0 0.85 0.65 0.0 0.0"`
(M2/M3 derated to push long nets to M4/M5 — see §4 knob),
GRT overflow iters 10 + allow_congestion, clock 100 ns.
SDC: `mission155_pdn_m2/candidate/chip_pads.sdc`.
Tools [M, tested]: `~/workspace/tools/pnr-venv/bin/openroad`
**e1af4a192d**, LibreLane **3.0.17**, PDK `~/workspace/pdk/gf180mcuD`.
4 cores, 7 GB RAM (5 GB used at audit time by parallel work — run
serially; OpenROAD peak 2.3–2.5 GB in 157 logs), 139 GB disk free.

## 2. Blockage geometry — stepped vs full vs north [M]

Analog bbox die [380,380]–[2726.1,1190]. Existing blockages (70 in DEF):
hard placement + Metal2/Metal3 routing over stepped rects (union
1,736,776 µm²), soft-partial 0.7 notches (163,546 µm², **4,562 digital
cells inside**, incl. 27 clkbuff), SRAM M2/M3, eFuse M2/M3, east soft
strip, M4 north/east ring strips, M156 M2 ECO keepout. **No M4/M5 over
analog** → 810 nets, M4 356,232 + M5 408,178 µm inside hard rects,
overlap with analog metal M4 19,380 / M5 30,997 µm² (171) [M].

Variants scripted in `common172.tcl` (`M172_VARIANT`):

- **`stepped` (recommended first)**: M4/M5 over the 6-rect deduplicated
  hard union: (380,380)-(1810,721.1), (380,721.1)-(1810,943.6),
  (380,943.6)-(1417.1,1000), (1522,943.6)-(1810,1000),
  (380,1000)-(1417,1110), (1810,380)-(2726.1,1190).
  Leaves notch M4/M5 escape for the 4,562 notch cells and the north
  channel open. Residual risk: analog north stubs crossing the notch
  (sparse fence lines, not solid metal) may still short — merge audit
  decides; fix then is per-stub dilated keepouts, not a solid block.
- **`full`**: M4/M5 over solid [380,380]-[2726.1,1190]. Additionally
  seals notch escape (notch today: M4 102,628 + M5 77,677 µm, 1,957
  M4/M5 nets [M, checker below]); notch cells must escape on M2/M3
  north. PDN south M5 ring at y≈1162.8/1166.1 sits inside the notch
  (special net, retained; signal M5 there is blocked).
- **`stepped_north` / `full_north`**: extend to y=1225.2 (analog stub
  bbox north edge; stubs fill the 40 µm channel y1190–1230 below the
  SRAM row). **Answer to "+north channel?": not solid, not first.**
  Channel today carries M4 53,202 + M5 37,298 µm, 1,648 nets [M];
  solid-blocking it leaves a 4.8 µm slot under SRAM and forces all
  south/west traffic through the 194 µm east corridor
  (x2726.1–2920, already the M155 M2 hotspot; east LCD pads seg16–24
  and south clk/mclk/rtc/rst escapes live there). North stubs are
  sparse; if merge shows stub shorts, block per-stub rects dilated
  ~1–2 µm from analog GDS, preserving channel tracks between stubs.
  East AVSS stub to x=2828.5 and south stubs to y=364.4 are outside
  every variant — analog-side trim/connect items, not digital reroute.

**Metal3? No, not initially.** M3 is already blocked over hard rects;
crossing there is only 213 µm [M] (pin-access class). Adding M3 over
full bbox mainly kills notch escape (M3 82,661 µm in notch) for
~326 µm² analog-M3 overlap (171). Script supports
`M172_LAYERS="Metal3 Metal4 Metal5"` (exact-duplicate rects skipped)
if a later merge audit proves M3 stub shorts.

Guard band: `M172_GUARD_UM` default 0. Router keeps DRC spacing to an
obstruction; add 1–2 µm only if merged-GDS spacing to analog edge
metal fails — every µm comes out of the east corridor/notch.

Obstruction API: `odb::dbObstruction_create $block $layer x1 y1 x2 y2`
(DBU, defunits 2000/µm) — the exact mechanism LibreLane
`Odb.AddRoutingObstructions`/`ROUTING_OBSTRUCTIONS` uses
(`librelane/scripts/odbpy/defutil.py:519`), i.e. how the existing
M2/M3 rects were made. Fallback `M172_OBS_API=blockage`
(`odb::dbBlockage_create … $layer`, cf. `../probe_blockage.tcl`).
Probe stage must confirm counts + DEF BLOCKAGES export before GRT.
For a future full LibreLane re-flow, mirror the chosen rects into
`ROUTING_OBSTRUCTIONS` in the config155 successor (Metal4/Metal5
stepped rects above); FP/PDN obstructions unchanged. That re-flow is
**not** this slice — it would discard 156/157 ECO state.

## 3. Exact rerun path (scripts in this dir)

```bash
cd ~/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery/mission172_digital_reroute/pnr_plan

# 0. probe: load 157x, counts, add obstructions in memory, no route/write
M172_WRITE_DEF=1 ./run172.sh probe stepped
grep -c "LAYER Metal[45]" ../stepped_probe/probe.def   # expect new rects

# 1. GRT-only probes = decision gate (each ~5 min [E], §5)
./run172.sh grt stepped
./run172.sh grt full
# optional A/B: relax M2/M3 derating so notch/channel escape can use them
M172_GRT_ADJ="0 0.5 0.3 0 0" M172_OUT=$PWD/../stepped_grt_adj ./run172.sh grt stepped

# 2. DRT the survivor, reusing its GRT checkpoint (guides+obstructions in ODB)
M172_FROM_GRT=1 M172_IN_ODB=$PWD/../stepped_grt/chip_pads_grt.odb \
  ./run172.sh route stepped
# if violations >0 at iter9: continuation (156a pattern, new seed)
M172_IN_ODB=$PWD/../stepped_route/chip_pads_routed.odb ./run172.sh continue stepped

# 3. antenna loops (expect 2; repeat feeding routed ODB back)
M172_IN_ODB=$PWD/../stepped_route/chip_pads_routed.odb ./run172.sh antenna stepped
M172_IN_ODB=$PWD/../stepped_antenna/chip_pads_routed.odb \
  M172_OUT=$PWD/../stepped_antenna2 ./run172.sh antenna stepped
# stop when antenna_after.rpt empty and log shows 0 net / 0 pin

# 4. crossing check + RCX STA tt/ss/ff
python3 check_crossing172.py ../stepped_antenna2/chip_pads_routed.def
M172_IN_ODB=$PWD/../stepped_antenna2/chip_pads_routed.odb ./run172.sh sta stepped
```

Stage internals (`stage172.tcl`, settings copied from 157):
add obstructions → strip non-special wires (PDN retained; incremental
DRT on routed ODB dies DRT-1010 non-orthogonal, 157) → source LibreLane
`grt.tcl` (routing layers + adjustments + congestion iters) →
`detailed_route -droute_end_iter 9 -or_seed 42 -verbose 1
-drc_report_iter_step 1` → write ODB then DEF → `check_antennas`.
Antenna: `repair_antennas gf180mcu_as_sc_mcu7t3v3__diode_2
-iterations 5 -ratio_margin 10 -diode_only` + DRT (156n/o, 157i/j
exact; jumper/full repair measured worse in 156). STA: `sta172.tcl` =
157 `sta157.tcl` verbatim, env renamed; propagated clock, OpenRCX
nom/max/min, ss = ss_125C margin evidence above 105 °C target.

Gate criteria between stages: GRT total congestion and per-layer
(M2 congestion is the historical DRT killer); DRT violation trajectory
per iter (157h fresh: 5545→1343→1225→217→97→29→27→25→25→0 [M]);
antenna 0/0; crossing M4/M5 = 0 in hard rects (stepped) / bbox (full);
STA setup+hold PASS all corners, ss hold vs +32 ps baseline.

## 4. Risks [M-grounded]

1. **Congestion/DRT non-convergence is the main risk.** 810 nets /
   764k µm of M4/M5 highway must detour via east corridor + notch +
   north channel + M2/M3. M143 precedent: congestion 1097. Mitigations
   in order: stepped before full; GRT adj A/B (baseline derates
   M2 0.85/M3 0.65 — relaxing helps escape, hurts M2 DRT shorts);
   DRT continuation seed change; only then placement relief
   (notch-cell move / density) as a new slice — not silently.
2. **ss hold +32 ps thin.** Hold buffers preserved, wire RC is not.
   SRAM→SRAM paths are the binding class (248 endpoints in 156).
   Fallback scripted: `eco_hold172.tcl` (eco157c lock-all pattern,
   margin 0.15/0.05) → route stage → antenna → STA. Setup margin
   ~+50 ns is not at risk.
3. **Antenna returns after fresh route** (157h: 0 → 156 nets/185 pins
   despite 3,945 diodes). Budget 2 diode-only loops; watch
   DRT-1231 pin-access (156 history) and diodes landing in
   notch/east strip (placement blockages should prevent; verify
   counts/DEF diff).
4. **Clock tree wires reroute** (CTS buffers preserved, skew/RC not);
   mclk/rtc_clk currently cross the bbox and must detour. Propagated
   RCX STA is the check; no CTS re-run in this slice.
5. **AVDD/AVSS stubs** (y368–450, inside hard rects) are special nets:
   retained, but the new M4/M5 obstruction will block future AVDD
   strap routing in this ODB lineage — remove/adjust obstructions
   before the PDN-strap slice. Obstructions are router-only, no GDS
   shape (same class as M156 ECO keepout).
6. **Scope honesty:** reroute alone connects no analog interface
   (171: none exists in digital), fixes no north/east/south stub,
   eFuse M4/M5 crossing (14.3k µm) remains. If the RTL interface
   slice lands first, this plan rebases onto its checkpoint —
   do not reroute twice.
7. Serial execution only; each stage writes ~150 MB (ODB+DEF).

## 5. Expected runtime [M logs → E]

| Stage | Evidence | Budget |
|---|---|---|
| probe | ODB load only | 1–3 min |
| GRT probe | 157h GRT runtime 00:01:19, congestion M2 132/M3 16/M4 98 [M] + load/strip/write | ~5 min each |
| fresh DRT | 157h detailed_route elapsed 00:21:55 to 0 [M]; blocked variant worse | 30–60 min, +10–20/continuation |
| antenna loop ×2 | 157i/j wall ≈20/15 min [M] | 35–50 min total |
| STA ×3 | 157x logs minutes apart [M] | ≤15 min |
| **happy path total** | | **≈1.5–2.5 h serial** (+45–75 min if hold ECO needed) |

## 6. Verification done in this audit

- Tools: openroad e1af4a192d, LibreLane 3.0.17 [M].
- Checkpoint + `_env.tcl` + SDC exist, sizes above [M]. ODB not loaded
  (instruction: no long reroute; RAM contended) — probe stage is the
  load test, counts must read insts=61392 dlybuff_2=174 diode_2=3945.
- Scripts: `bash -n`, `py_compile`, Tcl `info complete` all pass [M].
- `check_crossing172.py` validated on 157 DEF, reproduces 171 exactly:
  hard M3=213 M4=356232 M5=408178 µm, 810 nets; notch M4=102628
  M5=77677; north channel M4=53202 M5=37298, 1648 nets [M].

Files: `PLAN.md` (this), `run172.sh`, `run172.tcl`, `stage172.tcl`,
`common172.tcl`, `sta172.tcl`, `eco_hold172.tcl`,
`check_crossing172.py`.
