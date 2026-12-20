# GF180-SMART-METER-RECOVERY-001 — M0.1 Baseline Manifest
Date: 2026-12-20. Baseline preserved, nothing discarded/restarted.
Firmware corrected baseline: 16,182 B / 202 B spare (5bf, 279acfb), not 16,351 B.

## Inventory (measured 2026-12-20)
- project/meter: 10,601 files, 25.9 GB (PnR runs dominate: pnr 9,790 files)
- rtl 27, tb 174, adc 418, fw 92, synth 95, pnr 9,790
- Extensions: json 3572, rpt 2112, log 943, v 528 (incl. synth netlists), tcl 452,
  odb 273, def 273, sdc 203, spice 187, raw 124, sdf 81, md 56, lib 46, py 35,
  c 34, hex 21, vh 20, h 18, elf/bin 6 each
- GDS: exactly 1 — adc/layout/cap_array.gds (+ .mag/.ext/extracted spice)
- LEF: 0 in project (PDK LEF in ~/workspace/pdk); DEF 273 (PnR checkpoints);
  Liberty 46 (run tmp); no OASIS, no full-chip GDS
- Hashes: recovery/baseline_hashes.sha256 — 491 source/text files
  (.v/.c/.h/.py/.spice/.md/.ld/.sdc/.yaml/.tcl/.sh/.hex/.vh/.json, excl. pnr/runs)
- Repo sync copy: ~/workspace/goals/.../repo/smart-meter-soc (GitHub
  vishnuuin-eng/smart-meter-soc, latest step 5bf 279acfb)

## Design baseline (locked decisions)
Die 3.3x3.3 mm, core inset [380,380]-[2920,2920] um, 16 KB imem + SPI overlay,
south AFE keepout 0.33 mm2, logic ~1.03 mm2, SRAM 3.109 mm2,
AFE 3ch 4.77 mW tt, ADC 2 pF sampling caps + dither, RV32IMC, DLMS/COSEM.
PPA priority, correctness first per RECOVERY-001.

## Tools / PDK (measured, workspace-persistent)
- PDK: GF180MCU ciel rev 354ca965b3ea7bc881dc849e27f00d1e1d7a2376, all
  libraries, ~/workspace/pdk (4.3 GB, gf180mcuA-D)
- ~/workspace/tools (768 MB): pnr-venv (LibreLane 3.0.17, lln-openroad
  26.4.post5 / OpenROAD e1af4a192d, lln-netgen 1.5.336, pyosys 0.72,
  klayout python 0.30.14, ciel 2.6.1), ngspice-42, magic (source build),
  iverilog 12.0
- System: Python 3.12.3, numpy 1.26.4, scipy 1.11.4, clang 23.1.8, gcc
  (NOTE: pnr-venv python3 shadows system and lacks numpy — use /usr/bin/python3
  for numerical work)
- BROKEN after VM restart (apt deps wiped): magic (libGLU.so.1 missing),
  iverilog (ivl/ivlpp paths missing), klayout binary/verilator/ruby absent.
  Restore: pnr/install_tools.sh (proven 2026-12-18; apt + venv + magic build
  + ciel PDK pin). Not re-run in this checkpoint (needs apt/root approval).
- Xschem: not installed (schematics are SPICE text). RISC-V gcc: absent
  (clang used for firmware; gcc image overflows imem by 736 B — open decision).

## Checkpoints / provenance
- PnR runs pnr/runs/RUN_2026-12-18_* .. RUN_2026-12-19_20-23-14 (latest),
  logs pnr/run_5*.log, resume scripts pnr/resume_5*.sh
- No DRT process alive at audit (run_5bf_drt.log stops iter0 40%, 1,933 viol)
- MC seeds: transistor MC ngspice seed does not reproduce across parse
  (adc/TRANSISTOR_MC_RESULTS.md) — seed provenance gap, defect D-08
- Approvals: Option A conditional 2026-12-20; Option A+ RECOVERY-001
  2026-12-20; no tapeout/submission/payment authorized

## M0.2/M0.3 evidence (this checkpoint)
- recovery/env_init.sh, env_check.sh, smoke_test.sh
- env_check: PASS except magic+iverilog BROKEN (apt deps) -> exit 1, honest
- smoke_test PASS: metrology model exact (2300/1840/1150 W, 0.0000%),
  ngspice RC op, OpenROAD/Yosys-shim/KLayout-python, overlay host test
  10/10 PASS, fw/soc_fw.bin = 16,182 B
- Fresh-init recovery: env scripts + workspace tools/PDK/checkpoints are
  outside disposable VM storage; only apt layer needs reinstall script.
