# M2.1 Routing baseline comparison (2026-12-20, audit only — no PnR launched)

## Verdict

**Yes — same floorplan / placement / config / tool / PDK / PDN; different
DRT iteration checkpoints. No seed is recorded anywhere (see below).**
The numbers 1,933 / 5,811 (iter0) and the long-run tail (…403 → 259,
with 231 reported at iter5) are one trajectory of one detailed-routing
attempt, not competing baselines. Comparing "5,811 at iter0" against
"231 at iter5" as if they were two designs is invalid; comparing
same-checkpoint numbers across resumes is exact and reproducible.

**Evidence gap on 231:** the preserved log of the long attempt
(`pnr/runs/RUN_2026-12-19_20-23-14/44-openroad-detailedrouting/
openroad-detailedrouting.log`, mtime 2026-12-20 03:47 UTC) ends at
**iter4 end = 259 violations**. No file in `pnr/` contains "231
violations" or a 5th-iteration line (grep over `pnr/*.log`, `pnr/*.md`,
`fw/*.md`, and the run dir). 231@iter5 was presumably observed live at
the 5bc report and lost when the VM restarted before log flush. It is
consistent with the iter3→iter4 trend (403 → 259, −36%) but is
**UNVERIFIED from preserved evidence** and must not be quoted as a
measured baseline until reproduced. The last verified number is 259.

## Identity of the baseline (all resumes)

| Item | Value | Source |
|---|---|---|
| Run | `RUN_2026-12-19_20-23-14` (5az full rerun, `pnr/run_5az_full3.log`) | log head |
| Resume state | `41-openroad-stamidpnr-3/state_out.json`; every DRT resume (`run_5bb/5bc/5bd/5be/5bf_drt.log`) re-enters `--from OpenROAD.DetailedRouting` on the same run (`pnr/resume_5b*.sh` are byte-identical) | logs + scripts |
| DRT step dirs | 42–48 in the run dir; `state_in.json` md5 `bfe8e48d…` and `config.json` md5 `d7333712…` identical for all seven attempts | md5sum this audit |
| Design | `chip_pads`, die 3300×3300 µm, core [380,380]–[2920,2920], AFE keepout [380,380]–[2030,580] (0.33 mm²), 89 pads, 20 SRAM macros | `pnr/config.yaml`, PNR_RESULTS 5az |
| Netlist | droop_comp + adc_dither included; predates overlay fetch mux (5bd) — DRT evidence applies to floorplan/density, not final netlist | BLOCK/SET results |
| Config | PL_TARGET_DENSITY_PCT 35 (auto-raised, min-feasible ~47%), MAX_FANOUT 20, CTS NDR root_only, GRT_LAYER_ADJUSTMENTS [0,0.5,0.5,0,0], GRT_ALLOW_CONGESTION true, DRT_OPT_ITERS 12, DRT_SAVE_DRC_REPORT_ITERS 1, PDN_CORE_RING true offset −10 w4.0/s2.0, RT layers Metal2–Metal5 | `config.yaml` + `resolved.json` |
| PDN | 5az proven version: ring 15,056.8 µm, 48 finger straps (24/net), SRAM tab vias ≥122 VDD/144 VSS per macro; PSM still flags abstract-internal shapes (not a pass) | PNR_RESULTS 5az |
| Tool | LibreLane 3.0.17, OpenROAD lln-openroad 26.4.post5 (binary `e1af4a192d`), in `~/workspace/tools/pnr-venv` (not on PATH) | pip list this audit |
| PDK | gf180mcuD, open_pdks `354ca965b3ea7bc881dc849e27f00d1e1d7a2376`, stdcell `gf180mcu_as_sc_mcu7t3v3`, pads `gf180mcu_ocd_io` | `~/workspace/pdk/gf180mcuD/SOURCES`, config |
| Seed | **None recorded.** No `*_SEED` key in `resolved.json`; DRT_THREADS null. Determinism is empirical (below), not seed-controlled. Record seed/threads in future runs. | resolved.json grep |

## Trajectory (verified, step-44 attempt = the long run)

Iter0 checkpoints are **cumulative within the iteration** (violations
found so far as the router sweeps), not independent counts:

| Checkpoint | Violations | Increment |
|---|---|---|
| iter0 10–20% | 0 | — |
| iter0 30–50% | 1,933 | +1,933 |
| iter0 60–70% | 3,931 | +1,998 |
| iter0 80–90% | 5,811 | +1,880 |
| iter0 100% | 7,949 | +2,138 |
| iter0 recheck (DRT-0199) | **10,355** | +2,406 |
| iter1 end | 3,353 | −68% |
| iter2 end | 2,806 | −16% |
| iter3 end | 403 | −86% |
| iter4 end | **259** | −36% |
| iter5 (reported, unverified) | 231 | −11% if true |

Every resume reproduces iter0 exactly (0 / 1,933 / 3,931 / 5,811 /
7,949 / 10,355) and identical guide count (414,867), pin-access groups
(32,628), unique instances (359) and shape-query sizes — the flow is
deterministic on this state despite no recorded seed. Resumes died at:
5az-full iter1 start; 5bb iter1 90% (5,297); 5bc iter0 40%; 5bd iter0
60%; 5be iter1 start; 5bf iter0 40%. Only step 44 (the 5bb-era attempt)
survived to iter4. **Each restart re-routes from iter0 — ~25 min to
iter1 90%, hours to iter4 — so VM restarts, not router quality, are
the convergence bottleneck.** DRT_OPT_ITERS=12; trend iter2→4 suggests
0 is plausible but **not proven**; iter4→5 flattening (−36% → −11%
claimed) warns of a hard tail.

## Violation classification (DRC reports, step 44 `drt-run-0/`)

Reports exist for iter1–4 ends only (`chip_pads.drc-1..4.rpt`, totals
3,353/2,806/403/259 matching DRT-0199). No iter0 or iter5 report.

Iter4 (259) breakdown, parsed this audit:

- **Type:** Short 189 (73%), Metal Spacing 57 (22%), SpacingRange 11,
  NS Metal 2. Shorts dominate at every iteration (iter1: 2,218/3,353).
- **Layer:** Metal2 192 (74%), Metal3 67 (26%), Metal4/5 zero (iter1
  still had M4 9, M5 1). This is a low-metal pin-access/local-routing
  problem, not a global-capacity problem (GRT congestion was zero).
- **Location (bbox centres):** south edge (y<600) 98 (38%), of which
  86 sit at y≈580–583 — exactly the AFE-keepout north edge / south
  SRAM-row south edge, where Metal2/3 routing obstructions end;
  east strip (x>2669) 97 (37%), of which NE tile
  (x 2666–2920, y 2666–2920) alone 70 (27%); interior/other 64 (25%).
  Two hotspots = 65%+ of the tail.
- **Nets:** 151 unique nets; **117/259 (45%) involve VDD or VSS** —
  PDN straps/ring vs signal shorts, concentrated in the NE tile
  (top srcs: `VDD+net1638` ×9, `net3964+VDD` ×6, `VSS+net1640` ×6).
  Next: anonymous `netNNNN` (201 mentions), AES (28), CPU regs (25),
  imem/dmem q (21), clknet (10). Obstruction-sourced: only 13.
- Iter1→4 evolution: east-strip share fell 804→97 and interior
  cleared (y-histogram rows 6–8 → 0), but south-edge y≈580 count
  barely moved (100 → 86) and VDD mentions *rose* (136 → 87 of a much
  smaller total; 45% share). **The tail is structural (keepout-edge +
  PDN-strap geometry), not random congestion** — more iterations alone
  may plateau above zero.

## Hotspot summary / levers (for M2.2, not executed here)

1. **South keepout edge (y=580, 86 violations):** Metal2/3 obstruction
   boundary abuts first SRAM row (y 583–1095) and logic strip. Levers:
   soften obstruction (allow M3 crossing, keep M2), shift macro row
   north a few µm, or add a routing halo/guard band above y=580.
2. **NE corner / east strip (97, VDD/VSS-heavy):** east strip is only
   251 µm wide (5at) with LCD pads + PDN ring + straps. Levers: strap
   jog/keepout near ring, M4/M5 promotion for the named nets
   (net1638/1640/1643/3964…), east-strip density relief.
3. **Process:** checkpoint DRT state so a VM restart resumes at the
   last iteration instead of iter0; record seed + DRT_THREADS; keep
   DRC report per iteration (already on) and preserve logs before
   reporting numbers (the 231 loss).
4. Do not change floorplan/config and compare against 259/231 — any
   lever above creates a new baseline; compare iter0-recheck and
   iter4-end checkpoints like-for-like.
