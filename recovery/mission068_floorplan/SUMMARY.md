# Mission068R slice2 — trial floorplan: parallel AFE + imem 16KB→8KB

2026-12-25. Local only, production HOLD, no push/ZIP. Mux-CGA paused by
owner; this slice only tests whether a parallel V/I/N AFE keepout of
1.2–1.5 mm², funded by halving imem, floorplans on the same die.
Labels: **geometry-only** (script-checked rectangles) vs **placed/GRT**
(actual LibreLane trial, hardest variant) vs **estimate**.

## Verified inputs (not assumed)
- Macro `gf180mcu_ocd_ip_sram__sram1024x8m8wm1` = 301.30×515.81 µm
  = 155,414 µm² (`pnr/config.yaml` locations/obstructions,
  `rtl/soc_mem.v` header, `pnr/PNR_RESULTS.md`). 20 macros = 3.108 mm²
  ✓ claimed 3.109. imem 16 macros (4 banks×4 lanes), dmem 4.
  Halving imem removes 8 macros = **frees 1.243 mm²**; SRAM 12 macros
  = 1.865 mm².
- Logic cell area **1.191 mm² measured** (PNR_RESULTS 5ao; brief's
  ~1.037 is pre-buffer nominal — densities below use 1.191, so they
  are conservative). Current free area geometric 3.013 mm² vs reported
  2.847 (halos/row cuts, factor 0.945) → GPL density estimates apply
  the same haircut. Current GPL min-feasible density 47%, DRT tail
  259 violations @iter4 verified (231@iter5 unverified, M2 audit).
- AFE estimates handed in: baseline parallel 1.270M, cap-share
  406,926, CCIA 513,426 µm²; mux single-chain 272,926 (Mission066).

## Floorplan recipe (all variants, geometry-only)
Die/core unchanged ([380,380]–[2920,2920] µm). AFE = full-width south
strip (V/I/N zones west under the sense pads, shared BG/LDO/ref east —
zone placeholders, no block placement). 12 SRAM macros spread north of
it, 4 cols×3 rows, pitch_x 600 µm (298.7 µm logic channels — the 5at
lesson: narrow macro channels / one saturated logic strip caused DRT
iter0 11,910; logic must sit in wide channels next to macro pins),
east logic strip 438.7 µm, north strip 160 µm, AFE→macro gap 40 µm.
imem lanes = columns (banks rows 0–1), dmem = top row.

| variant | AFE strip | chan_y | logic region | density geom | GPL est (calibrated) | vs baseline 1.270M |
|---|---|---|---|---|---|---|
| 1.20 mm² | 2540×473 | 159.8 µm | 3.385 mm² | 35.2% | **41.7%** | **−68.6k FAIL** |
| 1.35 mm² | 2540×532 | 130.3 µm | 3.235 mm² | 36.8% | **43.6%** | +81.3k (6.4%) |
| 1.50 mm² | 2540×591 | 100.8 µm | 3.085 mm² | 38.6% | **45.8% (measured 46.0%)** | +231.1k (18.2%) |

GPL est calibrated on the actual trial below (placed cell area grew
to 1.266 mm², free-area haircut 0.897 not 0.945 — geometry-only
density was optimistic, corrected here).

Machine-checked (`scripts/floorplan068r.py`, `floorplan068r.json`):
**overlaps = 0, out-of-core = 0** in all variants (AFE + 12 macros).
Density windows (8×8 core grid, 317.5 µm, uniform-logic assumption):
mean occupancy of logic-bearing windows 0.61–0.64; max 0.97 is a
window mostly inside a macro with logic in the sliver (assumption
artefact, not a placement result).

Key arithmetic: freeing 1.243 mm² while AFE grows +0.87/+1.02/+1.17
mm² over the 0.33 keepout means **logic density improves vs today in
every variant** (GPL est 42–46% vs current 47% — modest, not the
geometry-only 37–41%). The 1.5 mm² variant is roughly
density-neutral; 1.2 mm² is comfortable for
routing but **does not hold the baseline parallel AFE** (1.270M >
1.201M before channels/guard rings). Cap-share (407k) and CCIA (513k)
fit any variant with >0.68 mm² spare — for those topologies the
1.2–1.5 mm² keepout is oversized and imem need not halve for area
alone (a ~0.6 mm² keepout would need only ~0.27 mm² found elsewhere).

## Actual placement / global-route trial (1.50 mm², hardest) — RAN
LibreLane chip flow, synthesis→placement→CTS→**global routing
completed** in 11.5 min (`trial/pnr/runs/RUN_2026-12-25_07-51-28`,
logs/metrics kept, .odb/.def/netlists pruned, regenerable):
- **GPL minimum feasible density 0.460** (placed cell 1.266 mm² /
  free 2.768 mm²) vs current floorplan 0.47 — essentially neutral
  at 1.5 mm², as calibrated above. Utilization 45.7%.
- **GRT total congestion 3** (Metal2: 2, Metal3: 1, M4/M5: 0;
  usage M2 33.8%, M3 37.0%, M4 10.9%, M5 11.0%) vs current zero —
  near-clean, not zero. Wirelength **4.887M µm vs current 5.529M
  (−11.6%)**, 41,536 routed nets.
- Mid-PnR STA (tt, post-CTS/resize): setup/hold **WNS = TNS = 0**.
- Flow exit was the known deferred PSM error: 652,846 power-grid
  violations (macro abstract-internal shapes; same retained class
  as current design, PSM 608,792 at 5z — macro PDN still unproven,
  not caused by this floorplan, not a pass either).
- **DRT not run** — convergence remains unproven for every variant;
  at 46% density the DRT tail risk is similar to today's 47%/259.

Trial method: `trial/rtl/soc_mem.v` = production RTL with imem banks
u_b2/u_b3 removed and addr[13] aliased (PnR-trial only; behavioural
sim model untouched, so sim≠PnR by design — **not** a production RTL
change). `trial/pnr/config_trial.yaml` generated from `pnr/config.yaml`
(AFE obstruction [380,380]–[2920,971], 12 macro locations, M2/M3
obstructions regenerated; pads/PDN/SDC unchanged). LibreLane chip flow
to `OpenROAD.GlobalRouting`, Verilator lint skipped (apt verilator
wiped by VM restart; lint only). Prior full run reached GRT in ~38 min
of step time; DRT not attempted (never converged: 259 @iter4).

## Congestion / timing (estimate unless trial says otherwise)
- Congestion: current design GRT congestion was **zero** at 47%
  density after the core inset (5aq); the failure mode is DRT tail,
  driven by density + pin access. The 1.5 mm² trial measured GRT
  congestion 3 at 46% density with wider macro channels
  (299×101 vs current 196×72 µm); 1.2/1.35 variants (42–44% est)
  should route easier, **not proven** until placed/DRT-run.
  New risks: AFE strip blocks M2/M3 across the full south width
  (east–west digital crossing only on M4/M5 over the AFE, as today
  over the 0.33 keepout but 1.54× wider); macro row0 pins face the
  40 µm AFE gap; PDN ring/straps cross the AFE strip south edge
  (same as today, wider analog area under digital PDN — coupling/
  guard-ring review owed).
- Timing: 100 ns clock; trial mid-PnR STA tt WNS/TNS = 0
  (current: post-CTS setup slack +53.69 ns, 5ao). Not
  timing-critical at 10 MHz. Post-route STA not run.

## Power (estimate, labelled)
| | AFE power | source |
|---|---|---|
| Parallel 3ch + BG | **4.77 mW tt** (5ap; 5ao corrected range 4.0–4.3) | measured sim, superseded design |
| Mux single-chain | 1.2–2.0 mW | Mission066 estimate, not measured |
| Δ parallel − mux | **≈ +2.8 to +3.6 mW** | estimate |
SRAM: removing 8 macros saves macro leakage/dynamic — unquantified
(placeholder activity power in PnR logs is explicitly not PPA).
Logic power unchanged to first order. Net chip power rises by roughly
the AFE delta; no total-chip power claim.

## Comparison vs current mux floorplan (Mission068_layout)
| | mux (current) | parallel + 8KB imem |
|---|---|---|
| AFE keepout | 1650×200 = 0.330 mm², L-partition, S2 geometry PASS (258,796 µm² ledger), west chain drawn DRC/LVS | 2540×473–591 south strip, geometry-only, nothing drawn |
| SRAM | 20 macros, 3.108 mm², imem 16KB | 12 macros, 1.865 mm², imem 8KB |
| Logic density | 47% GPL min-feasible, DRT 259 viol, GRT congestion 0, WL 5.529M µm | 42–46% GPL est (46.0% measured @1.5), GRT congestion 3, WL 4.887M µm, DRT not run |
| AFE power | 1.2–2.0 mW est | 4.77 mW tt measured (old design) |
| Simultaneity | sequential mux + phase comp, CGA settling FAIL retained | simultaneous V/I/N, no mux/CGA slot problem; baseline/cap-share/CCIA circuit FAILs are other slices |
| Firmware | 14,718 B resident (CP004) in 16KB | **does not fit 8KB** — see below |

## The real cost: firmware, not area
Resident firmware is 14,718 B (10.2% reserve in 16KB). An 8KB imem
requires moving ≥~6.5KB to SPI-flash overlay through the existing
1KB dmem overlay window / 1KB-payload slots (M3 audit: slots already
full, CRC32-only integrity, metering/GET must stay overlay-independent).
That is a firmware architecture change with boot/overlay-swap latency
and security consequences — **owner decision**, not a floorplan detail.
Area-wise the trade works; it is not free.

## Verdict
Floorplan-feasible at all three keepout sizes; density no worse
than the current mux floorplan (measured at 1.5 mm²: GPL 46% vs
47%, GRT congestion 3 vs 0, wirelength −11.6%, STA clean; DRT
unproven everywhere). 1.35 mm² is the smallest that holds the
baseline parallel estimate (thin 6.4% margin, before guard rings/
channels — treat as tight); 1.50 mm² holds it with 18% margin at
density-neutral. If cap-share/CCIA is the chosen
topology, none of this keepout size is needed. Decision hinges on
firmware overlay cost + AFE power, not silicon area.

## Files
floorplan_afe_{1.20,1.35,1.50}mm2.svg (no fill), floorplan068r.json,
scripts/floorplan068r.py, trial/{rtl,pnr} (trial config/RTL + run logs).
Production HOLD; nothing pushed/zipped; production RTL/config untouched.
