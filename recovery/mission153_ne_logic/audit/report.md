# Mission153 slice A — NE logic audit (audit only, no RTL change, no push)
2026-12-31. NE = bbox centre x>=2247um, y>=1785um, gross region
673x1135 = 763,855um2 (Mission152 definition). Headline logic universe =
placed instances excluding tap/fill/SRAM/IO-pad masters, area = master
WxH. Script `audit153.py` (run: `openroad -python audit153.py`), log
`audit153.log`, CSVs alongside; all NE tables sum to 15,159 cells /
445,215um2 (rounding +-0.2).

## Source correction
`packed151.odb` is pre-placement (only the 663 shelf-packed slow cells
placed, NE logic = 0). The 445,215um2 / 58.3% NE figure is RUN151
step 30 detailed placement (`30-openroad-detailedplacement/chip_pads.odb`),
reproduced exactly here. Step 28 (repair post-GPL) placement is identical
to step 30 (0 of 59,969 instances moved), so DPL legalisation changed
nothing measurable in NE.

## Hierarchy: "flat" was not CPU — NE is meter/CIC/droop
Instance names are flat synth (`_NNNN_`); hierarchy survives only on
preserved net names, and those nets are almost exclusively register Q
outputs (seed drivers: u_meter 2,191 flops + 1 latch, u_cpu 1,577 flops,
u_aes 437, u_droop 497, cic_* ~164 each, u_lcd 188, ...). Mission152's
direct-driver attribution therefore labelled only the register itself
with its module and dumped every combinational cone into "flat"
(279,289um2, 62.7% of NE here; 279,991 in Mission152, difference is
top-pad nets). This audit instead propagates each module label backward
through the combinational fanin cone feeding its registers/preserved
nets, stopping at flops and clock/reset pins; cones feeding >1 module
are `shared_multi_module`, never forced. Shared + unlabelled is only
7,837um2 (1.8% of NE; unlabelled is mostly tie cells 4,645um2), so the
partition is tight. Caveat: boundary combinational logic is assigned to
the sink (register-owning) module, so e.g. glue between CIC output and a
meter register counts as meter.

Cone attribution, NE vs total (`hierarchy_cone_attribution_ne_vs_total.csv`):

| module | total n / um2 | NE n / um2 | NE share | % of module in NE |
|---|---:|---:|---:|---:|
| u_meter | 11,494 / 347,577 | 8,912 / 261,468 | 58.7% | 75.2% |
| u_droop | 1,866 / 60,724 | 1,866 / 60,724 | 13.6% | 100% |
| cic_v | 955 / 32,230 | 937 / 31,464 | 7.1% | 97.6% |
| cic_i | 973 / 32,555 | 692 / 23,197 | 5.2% | 71.3% |
| cic_n | 1,042 / 33,466 | 587 / 19,226 | 4.3% | 57.4% |
| u_lcd | 650 / 20,295 | 481 / 14,776 | 3.3% | 72.8% |
| u_cpu | 10,498 / 296,007 | 558 / 12,515 | 2.8% | 4.2% |
| u_core_io (i/in_comp+hold) | 279 / 9,859 | 274 / 9,597 | 2.2% | 97.4% |
| unlabelled + shared | 3,218 / 49,952 | 681 / 7,837 | 1.8% | — |
| top_pad + u_adc_timing | 235 / 6,283 | 159 / 4,063 | 0.9% | — |
| u_soc_glue/u_uart/u_trng/u_spi/u_rtc | 4,211 / 145,577 | 12 / 354 | 0.1% | ~0% |
| g_boot/u_relay/u_aes/u_imem/u_ro | 5,231 / 152,229 | 0 / 0 | 0% | 0% |

Meter + droop + 3xCIC = 396,078um2 = 89.0% of NE. CPU is 296k total but
only 4.2% of it sits in NE; AES/boot/relay are 0% in NE. Any NE logic
reduction must come from the meter datapath, droop, or CIC — cutting
CPU/AES/peripherals does not move NE. Scale of the 63,400um2 target:
24% of the NE meter cone, 104% of the whole droop cone, 86% of the
three CIC cones, 5.1x all CPU logic present in NE.
Deeper: meter direct drivers split u_met 771 cells/45,698um2 NE vs
u_post 225/13,336 (flops only, direct-driver basis,
`meter_boot_subhierarchy_direct_driver.csv`); flop register banks by
Q-net stem in `flop_register_banks_ne_vs_total.csv` (NE-present banks
only) — NE meter flops are dominated by many 64-bit accumulator/sum/
latched banks (in2_acc, i2_acc, v2_acc, q/p sums, tamper/creep/p_cal
latches, each 64 flops, most fully in NE).

## Master cell types in NE (`master_class_ne_vs_total.csv`, detail CSV)
| class | total n / um2 | NE n / um2 | NE share |
|---|---:|---:|---:|
| flop (dfxtp_2 2,177/129,032 + dfsrtp_2 448/36,388 NE) | 6,782 / 416,574 | 2,625 / 165,419 | 37.2% |
| xor/maj (xor3_2 949/43,748, maj3_2 937/24,683, xnor2/xor2) | 4,265 / 145,974 | 2,630 / 91,296 | 20.5% |
| complex AO/OA (ao22_2 1,805/43,586 NE) | 11,321 / 267,531 | 3,431 / 80,994 | 18.2% |
| simple gates | 8,543 / 141,950 | 3,097 / 51,221 | 11.5% |
| mux (mux2_2 955/25,157, mux4_2 50/3,622 NE) | 3,725 / 128,742 | 1,005 / 28,779 | 6.5% |
| buffer (buff_2 993/13,079 NE, mostly repair fanout) | 3,826 / 66,475 | 1,044 / 15,283 | 3.4% |
| inverter (inv_2) | 1,397 / 12,273 | 782 / 6,867 | 1.5% |
| tie (tieh_4/tiel_4) | 1,116 / 9,799 | 529 / 4,645 | 1.0% |
| clock buffer (repair-inserted clkbuff masters, pre-CTS) | 114 / 5,442 | 15 / 670 | 0.2% |
| latch | 1 / 42 | 1 / 42 | 0% |

No delay/hold cells, no antenna diodes, no core fill/decap at DPL.
Excluded from headline but physically in NE rows: tap/endcap
5,342 cells / 23,454um2 (TAP_ 4,918/21,592 + PHY_EDGE endcap 424/1,862;
no distinct endcap master — both are tap_2). Including tap, true NE row
occupancy at DPL is 61.4%, not 58.3%. SRAM macros: 0 in NE. IO pads/fill
with centre in the NE rectangle are pad-ring cells outside the core
denominator (`excluded_from_headline_ne_vs_total.csv`).
Drive-strength premium vs the _2 version of each family is small:
1,557um2 in NE (buff_8/16/12 repair buffers), 16,214um2 total
(`drive_strength_premium_vs_x2.csv`) — upsizing is not the NE problem.

## Instance-name origin in NE (`instance_prefix_ne_vs_total.csv`)
synth_flat `_NNNN_` 13,571 / 424,618um2 (95.4% of NE); repair_fanout
1,003/13,277; repair_load_slew 32/1,414; repair_wire 22/1,183;
repair_max_cap 2/79; tie clones (renamed `_A__B` 447/3,925 +
pad_tie_clone 82/720). There are no hierarchical logic instance names
except the 12 SRAM macros and 12 hier tie clones (0 NE).

## Repair overhead by stage (`repair_overhead_by_stage.csv`)
| stage | logic total um2 | NE n / um2 / occ | NE repair buf | NE CTS | other NE |
|---|---:|---:|---:|---:|---|
| packed151 pre-place | 1,121,607 (37,150 cells) | 0 | — | — | tap NE 23,454 |
| 24 GPL (illegal placement) | 1,121,607 | 14,088 / 428,446 / 56.1% | 0 | 0 | tie 4,768 |
| 28 repair post-GPL = 30 DPL | 1,194,803 (41,090) | 15,159 / 445,215 / 58.3% | 1,059 / 15,953 | 0 | tie 4,645 |
| 31 CTS | 1,235,952 (42,031) | 15,529 / 461,635 / 60.4% | 15,953 | 370 / 16,420 | — |
| 33 resize/hold post-CTS | 1,237,039 (42,076) | 15,529 / 461,635 / 60.4% | 15,953 | 16,420 | hold 45 total, 0 NE |
| 38 antenna diode | 1,253,793 (45,892) | 15,609 / 461,986 / 60.5% | 15,953 | 16,420 | diode 80 / 351 NE of 3,816 total |

- repair_design post-GPL: +73,197um2 total (+6.5% over synth logic):
  fanout/wire/load_slew/max_cap buffers 3,940 cells / 71,917um2 total,
  15,953um2 of it in NE; common-name resizing +1,280um2; synth tie cells
  (1,116 / 9,799um2) were removed and re-inserted as clones at identical
  area (net zero). NE grew GPL->DPL by +16,769um2, i.e. repair buffers
  in NE, partly offset by synth/tie movement out.
- CTS: +941 cells / 41,149um2 total (clkbuf/clkbuf_leaf 518, clkload
  401, delaybuf 22), 370 cells / 16,420um2 in NE. Post-CTS resize
  changed no common-name master (0um2); hold insertion 45 dlybuff_2 /
  1,087um2, none in NE.
- Antenna: 3,816 diode_2 / 16,754um2 total but only 80 / 351um2 in NE.

## What this means for the 63,400um2 target
- At DPL, removing 63,400um2 gives NE 381,815um2 = 50.0% occupancy.
  But CTS+antenna then add back 16,771um2 in NE: post-antenna NE is
  461,986um2 (60.5%), so 50% at that stage needs
  461,986-381,928 = 80,058um2 removed from the DPL NE population;
  a 63,400um2 DPL cut lands at ~52.2% post-antenna. (If the cut is
  synth logic before repair/CTS, buffer and CTS overhead should shrink
  somewhat with it — NE repair buffers are 3.8% of NE synth area — but
  that scaling is an estimate, not measured here.)
- Repair/CTS/tie/diode overhead in NE at DPL is 15,953+4,645 = 20,598um2
  total; even eliminating all of it (not possible) covers only a third
  of the target. The remaining ~43k+ must be synth logic, and per the
  cone partition that means meter/droop/CIC datapath (89% of NE),
  dominated by flops (37%) and xor/maj adder logic (21%).
- No RTL change made or proposed in this slice; no push. Production
  HOLD, 0 fully qualified unchanged.
