# Mission 151 audit — what logic entered the voids (RUN151, read-only)

Source ODB: `runs/RUN151/34-openroad-detailedplacement/chip_pads.odb`
(present; 60,435 insts, DEF units 2000). Method: OpenROAD Tcl, placed
insts whose bbox centre lies in the void (same centre test as pack151
obstacle scan). Categories mutually exclusive, priority tap > slow >
other. Tap = master name contains "tap". Slow/interface = pack145.tcl
selection: driver (SIGNAL, OUTPUT iterm) of a net under
`u_core.u_soc.u_rtc./u_uart./u_spi./u_relay.` (isFixed filter dropped
for the audit; 664 selected at step 34 vs 663 in pack151.log).
Cell area = master W×H. Occupancy = cell area / void area.

## Void occupancy at step 34 (detailed placement)

| Void (µm) | Void area µm² | Total n / µm² / occ | Tap n / µm² | Slow n / µm² | Other n / µm² |
|---|---:|---:|---:|---:|---:|
| top1 {380 1110 1417 1190} | 82,960.0 | 1810 / 42,823.96 / 51.6% | 568 / 2,493.75 | 217 / 12,861.68 | 1025 / 27,468.54 |
| top2 {1417 1000 1810 1190} | 74,670.0 | 1754 / 35,825.66 / 48.0% | 569 / 2,498.14 | 213 / 12,624.60 | 972 / 20,702.93 |
| pga1 {654.5 380 716.3 721.1} | 21,080.0 | 635 / 11,768.47 / 55.8% | 304 / 1,334.68 | 0 / 0 | 331 / 10,433.79 |
| pga2 {991.2 380 1053 721.1} | 21,080.0 | 615 / 11,166.98 / 53.0% | 304 / 1,334.68 | 0 / 0 | 311 / 9,832.30 |
| pga3 {1327.9 380 1401.1 721.1} | 24,968.5 | 704 / 14,080.01 / 56.4% | 304 / 1,334.68 | 49 / 2,904.25 | 351 / 9,841.08 |
| bias {1417.1 943.6 1522 1000} | 5,916.4 | 153 / 3,079.87 / 52.1% | 65 / 285.38 | 20 / 1,185.41 | 68 / 1,609.08 |
| **All voids** | **230,674.9** | **5671 / 118,744.95 / 51.5%** | **2114 / 9,281.31** | **499 / 29,575.93** | **3058 / 79,887.72** |

Findings:
- Tap count 2114 exactly matches pack151.log "obstacles in voids:
  2114" — centre test validated. All taps LOCKED; all slow/other
  PLACED (no FIRM survives to step 34).
- Only 499 of 664 slow/interface drivers are in the voids (165
  outside), although pack151 shelf-packed 663/663 into the voids
  (41,359.76 µm²). GPL/DPL moved them out / other logic in.
- "Other" logic dominates: 3058 cells, 79,887.72 µm² (67% of void
  cell area). PGA strips pga1/pga2 got zero slow cells — pure other
  logic at ~47–50% occupancy.
- Slow by hierarchy: top1 = spi 155 + uart 62; top2 = rtc 111 +
  uart 102; pga3 = uart 36 + rtc 13; bias = uart 20. No relay
  drivers in voids.
- Other logic identity: output-net hierarchy is mostly flattened
  synth names (`_NNNN_`, `netNNNN`); only identifiable bucket is
  `u_core.u_soc.g_boot` 271 cells (+ `u_meter` 2). Top other masters:
  mux2_2 514, dfxtp_2 300, ao22_2 280, and2_2 258, nor2_2 153,
  oa211_2 141, buff_2 130, nand2_2 120, inv_2 116, or2_2 98.
- Step-34 ODB has 10 placement blockages, all hard analog keepouts
  (the complement of the voids + one at {1780 2530 2244.5 2895.8});
  no soft density-capped blockage over the voids — consistent with
  pack151 MAXDENS ≥ 1.0 for this run, so GPL filled voids freely.

## Log extracts (runs/RUN151)

### GPL uniform density (28-openroad-globalplacement)
- Requested density 0.35 too low → "Automatically adjusting to
  uniform density 0.5100" (GPL-0302); minimum feasible density
  0.5100 (cell_area/free_area). Same 0.5100 in skip-IO steps 25/26.
- Routability iterations raised target to 0.5462, reverted to
  min-congestion iteration: target density 0.5408 (GPL-0057).
  GPL routability congestion 1.5893, area inflation final +7.18%.

### PDN PSM (22-openroad-generatepdn)
Grid check FAILED on both nets (PSM-0069 ×2). Full counts from
`VDD-grid-errors.rpt` / `VSS-grid-errors.rpt` (log PSM-0038/0039
messages are capped at 1000 printed each):

| Net | Total | Unconnected shape | Unconnected instance | Shorts |
|---|---:|---:|---:|---:|
| VDD | 3081 | 1887 | 1011 | 183 |
| VSS | 3032 | 1913 | 1012 | 107 |

Log warning counts: PSM-0038 1001, PSM-0039 1001 (both
message-limited), PSM-0043 (shorts) 290 = 183+107, PDN-0110 37,
PDN-0195 20. Note unconnected shapes start at x≈654.6 µm (pga1
strip edge) — PDN straps over the PGA void strips are unconnected.

### GRT congestion + wirelength (39-openroad-globalrouting)
50 extra congestion iterations exhausted; finished WITH congestion
(GRT-0115). Total wirelength 4,968,633 µm, routed nets 41,421,
vias 464,203.

| Layer | Resource | Demand | Usage | Max H / Max V / Total congestion |
|---|---:|---:|---:|---:|
| Metal1 | 0 | 0 | 0.00% | 0 / 0 / 0 |
| Metal2 | 86,549 | 37,756 | 43.62% | 0 / 3 / 136 |
| Metal3 | 247,175 | 115,540 | 46.74% | 3 / 1 / 16 |
| Metal4 | 1,007,055 | 190,442 | 18.91% | 0 / 2 / 45 |
| Metal5 | 643,124 | 112,918 | 17.56% | 0 / 1 / 1 |
| Total | 1,983,903 | 456,656 | 23.02% | 3 / 7 / 198 |

### STA post-GRT, tt corner (43-openroad-stamidpnr-3, nom_tt_025C_3v30)
- Setup: WNS 0.0, TNS 0.0, worst slack +53.652 ns, 0 violators
  (reg-to-reg worst slack +60.946 ns).
- Hold: WNS 0, TNS 0.0, worst slack +0.203 ns, 0 violators.
- Clean at tt post-GRT (placement/GRT parasitics, not routed RCX).

### Antenna (40-checkantennas → 42-repairantennas)
- Step 40: 275 violating nets, 390 violating pins.
- Step 42: 707 diodes inserted (686+20+1, 16 jumpers/11 nets;
  one GRT-0243 unable-to-repair warning), recheck 0 nets / 0 pins.

No run dirs modified; audit Tcl was run from /tmp, read-only.

## Audit2 — current RUN151 step 30 DPL (2026-12-30, read-only)

Note: step numbering above is the previous RUN151; this section is the
current run (30-detailedplacement, 34-stamidpnr-2, 35-GRT,
36-checkantennas, 38-repairantennas, 39-stamidpnr-3). Source ODB:
`runs/RUN151/30-openroad-detailedplacement/chip_pads.odb` (59,969
insts, DEF units 2000). Same method as above: placed insts, bbox centre
in void, tap > slow > other, slow = pack145/151 output-net hierarchy
`u_core.u_soc.u_rtc./u_uart./u_spi./u_relay.` (664 selected: rtc 132,
uart 240, spi 198, relay 94; isFixed filter dropped). Area = master
W×H, occupancy = cell area / void area (centre test, so cells spill
past small-void edges).

| Void (µm) | Void area µm² | Total n / µm² / occ | Tap n / µm² | Slow n / µm² | Other n / µm² |
|---|---:|---:|---:|---:|---:|
| top1 {380 1110 1417 1190} | 82,960.00 | 1031 / 26,353.38 / 31.8% | 568 / 2,493.75 | 353 / 20,922.45 | 110 / 2,937.18 |
| top2 {1417 1000 1810 1190} | 74,670.00 | 2044 / 36,848.63 / 49.3% | 569 / 2,498.14 | 277 / 17,756.97 | 1198 / 16,593.52 |
| bias {1417.1 943.6 1522 1000} | 5,916.36 | 287 / 5,525.32 / 93.4% | 65 / 285.38 | 33 / 2,680.34 | 189 / 2,559.60 |
| pga1 {654.5 380 716.3 721.1} | 21,079.98 | 0 / 0 / 0% | 0 / 0 | 0 / 0 | 0 / 0 |
| pga2 {991.2 380 1053 721.1} | 21,079.98 | 0 / 0 / 0% | 0 / 0 | 0 / 0 | 0 / 0 |
| pga3 {1327.9 380 1401.1 721.1} | 24,968.52 | 0 / 0 / 0% | 0 / 0 | 0 / 0 | 0 / 0 |
| **All voids** | **230,674.84** | **3362 / 68,727.33 / 29.8%** | **1202 / 5,277.27** | **663 / 41,359.76** | **1497 / 22,090.30** |

Findings:
- PGA strips completely empty — 0 cells of any class, not even taps
  (previous run: 635/615/704 cells, ~53–56% occ). Hard blockages held
  through GPL/DPL. Step-30 ODB has 19 blockages: analog keepouts,
  PGA-strip hard blockages (duplicated, two identical sets), and soft
  max-density 0.70 blockages over top1/top2/bias.
- Slow/interface retention is now exact: 663 of 664 selected in the
  voids, all FIRM, 41,359.76 µm² (1 uart driver outside). By void:
  top1 = uart 143 + spi 136 + rtc 74; top2 = uart 96 + spi 62 +
  relay 61 + rtc 58; bias = relay 33. In-void totals: rtc 132/132,
  uart 239/240, spi 198/198, relay 94/94.
- "Other" logic still enters the soft-capped voids: 1497 cells /
  22,090.30 µm², concentrated in top2 (1198 / 16,593.52 µm², void occ
  49.3%) and bias (189 / 2,559.60 µm²; 93.4% centre-test occupancy of
  the small bias void), least in top1 (110 / 2,937.18 µm², occ 31.8%).
  Soft 0.70 cap did not keep other logic out. All taps LOCKED, all
  other PLACED.
- Top+bias voids only: 163,546.36 µm², occupancy 42.0%.

### STA tt, step 39 (39-openroad-stamidpnr-3, nom_tt_025C_3v30)
Post-GRT + antenna repair (step 40 DRT had just started at read time).
- Setup: worst slack +53.809 ns, WNS 0, TNS 0, 0 violators
  (reg-to-reg worst +60.898 ns).
- Hold: worst slack +0.278 ns, WNS 0, TNS 0, 0 violators.
- Clean at tt (GRT parasitics, not routed RCX). Electrical violations
  remain: max slew 1279, max fanout 27, max cap 3.
  (Step 34 stamidpnr-2 for reference: setup +53.846 ns, hold
  +0.269 ns, both WNS/TNS 0.)

### Antenna (36-checkantennas → 38-repairantennas)
- Step 36: 924 violating nets, 1618 violating pins.
- Step 38: 3816 diodes inserted (3561+231+24 over 3 iterations),
  30 jumpers / 21 nets, GRT-0243 unable-to-repair ×3; recheck
  (38/2-openroad-checkantennas): **6 violating nets / 6 pins remain**
  — not zero.

No run dirs modified; audit Tcl run from /tmp, read-only.
