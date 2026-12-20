# CP002 Workstream C — EDA env + routing + analog primitives
Date 2026-12-20. Checkpoint001 read. No git push. No design/spec change.
Baseline: DRT iter4 = **259 violations preserved**; 231@iter5 **UNVERIFIED**
(absent from all preserved files — not cited as verified anywhere below).
Netlist in routing evidence is pre-overlay-fetch-mux (5bd), historical:
floorplan/density evidence only, not final-netlist signoff.

## Verdict summary
- CP002-04 env: **CORE PASS / FULL BLOCKED**. 9/9 core functional checks
  pass; full gate fails only magic (libGLU.so.1 missing) + klayout-binary
  DRC (binary absent). Apt restoration attempted and **BLOCKED by apt lock**
  held by system `apt-get update` pid 1739 since 10:32 UTC (>18 min at last
  check); root is available (uid 0, `sudo -n true` exit 0) — the blocker is
  the lock, not permission. No kill/bypass/deb-extraction done.
- CP002-05 routing: **no true DRT checkpoint restoration** in installed
  OpenROAD e1af4a192d (no start-iteration/checkpoint input). Bounded
  split-phase procedure + scripts established; split-phase reruns 0th
  iteration on existing wires (small-design tests below).
- CP002-07 primitives: **Stage A PASS** (netgen golden 7 pos + 10 neg),
  **Stage B BLOCKED** (magic libGLU + klayout binary). Layout scripts +
  connected cap-array golden ready to run; cap-array audit complete.

## CP002-04 — EDA environment readiness

### Defects found in checkpoint001 scripts (all fixed in place)
Edited in place (documented here): `recovery/env_init.sh`,
`recovery/env_check.sh`, `recovery/smoke_test.sh`.
1. `env_check` netgen check was `ls .../netgen*` (presence only); magic
   check grepped any output line; PDK check listed `gf180mcuA` (wrong
   variant — design is gf180mcuD) and merely printed the pinned rev;
   fixed `/tmp/envchk.out` shared across runs; bare `python3` ambiguous.
2. `smoke_test` printed `SMOKE PASS` while excluding iverilog/magic,
   piped metrology through `tail` (failure hidden), discarded ngspice
   output, used fixed `/tmp` names, never asserted values.
3. Hidden-failure traps measured this checkpoint: `magic --version`
   **exits 0** while failing to load `tclmagic.so: libGLU.so.1`;
   `netgen -batch lvs` **exits 0** on missing setup file and on property
   errors. Exit codes alone prove nothing for these tools.
4. `tb_soc_fw.v` header compile list is stale (missing lcd/relay/aes128/
   ro_entropy/trng — elaboration fails); correct list is all `rtl/*.v`
   except chip_pads (as `tb/run_verilator.sh`).

### Fixes
- `env_init.sh`: exports `PDK=gf180mcuD`, rev, explicit
  `METER_SYS_PYTHON=/usr/bin/python3` vs `METER_VENV_PYTHON` (venv lacks
  numpy), `IVL_BASE`, PATH with `recovery/cp002/eda/bin` first.
- **iverilog functional fix without apt**: workspace copy cannot find
  `ivl/ivlpp` (expects `$prefix/x86_64-linux-gnu/ivl`, files live under
  `$prefix/lib/.../ivl`). Wrapper `cp002/eda/bin/iverilog` adds
  `-B $IVL_BASE`. Verified compile+run.
- `env_check.sh` (bash, `set -uo pipefail`): every required tool executes
  a functional test in a `mktemp -d` trap-cleaned dir with timeout,
  marker grep, and bad-pattern grep (`couldn't load|not found|...`):
  sys-python+numpy/scipy, venv-python+librelane+klayout.db, ngspice
  (divider op = 0.500000 V asserted), OpenROAD (version + Tcl +
  `detailed_route` help), yosys shim (synthesizes tiny module), netgen
  LVS (clean match, no property errors), iverilog+vvp (prints 42), gcc
  compile+run, **PDK verified**: gf180mcuD symlink target ==
  `ciel/gf180mcu/versions/354ca965.../gf180mcuD`, `SOURCES` ==
  `open_pdks 354ca965...`, gf180mcuD magic/netgen/klayout tech + stdcell
  LEF + fd_pr/ocd_io present, `pnr/config.yaml` PDK == gf180mcuD.
  Full gate adds magic primitive (paint/label/port/DRC) + klayout-binary
  DRC deck on cap_array.gds. `--core` is explicitly labelled
  `CORE ONLY PASS (magic/klayout-drc NOT checked)`, never a full pass.
  verilator/ruby/xschem reported OPT ABSENT, not hidden, not gated.
- `smoke_test.sh` (`set -euo pipefail`): env gate → metrology exact
  values asserted (2300.00/1840.00/1150.00 W) → overlay host test →
  fw size ≤16384 (16,182 B, 202 spare) → **tb_soc_fw** (timeout 300 s,
  `SOC_FW TEST PASS` asserted, no FAIL lines). Full smoke currently
  exits 1 at the env gate with no PASS line (proven, log below);
  `--core` smoke passes and says CORE ONLY.

### Results (logs in cp002/eda/logs/)
- `env_check_core.log`: **9/9 PASS**, exit 0.
- `env_check_full.log`: 9 PASS, FAIL magic (libGLU), FAIL klayout-drc
  (binary absent), exit 1.
- `fresh_init_demo.log`: `env -i HOME=... PATH=/usr/bin:/bin` source
  env_init + env_check --core → PASS. Fresh-init recovery bounded demo OK
  for core; full needs apt layer.
- `smoke_core.log`: PASS incl. tb_soc_fw (220,660 cycles to mailbox,
  P_CAL=23,044,624,621,949, Q_COUNT=12800, Vrms 230020 mV, Irms
  10000 mA, freq 5000 cHz, WFI sleep) — **D-10 closed**: tb_soc_fw rerun
  on current 16,182 B firmware hex passes (~24 s vvp).
- `smoke_full.log`: exit 1, zero `SMOKE FULL PASS` lines.
- Versions: Python 3.12.3, numpy 1.26.4/scipy 1.11.4, LibreLane 3.0.17,
  lln-openroad 26.4.post5 / OpenROAD e1af4a192d, lln-netgen 1.5.336,
  klayout python 0.30.14, ciel 2.6.1, pyosys 0.72, ngspice-42,
  iverilog 12.0, gcc 13.3.0, clang 23.1.8 (`evidence/tool_versions.txt`).

### Apt/root restoration — BLOCKED (precise)
Script: `cp002/eda/scripts/restore_apt_layer.sh` — approval-gated
(`--i-approve-apt` required, exit 3 without), root/passwordless-sudo
verified non-interactively, apt-lock probe via fcntl (fuser misses this
POSIX lock — measured), azure-mirror-only temp sources (stock cogentco
mirror hangs), timeouts on every apt call, `pipefail`, ends with full
env_check. Tiers: `--minimal` = libglu1-mesa only; `--full` adds
ruby/verilator/iverilog/yosys/build deps + KLayout 0.30.9 .deb
(apt 0.28 crashes on GF180 deck per install_tools.sh).
Attempt record (`logs/apt_restore_attempt.log`,
`logs/restore_apt_blocked.log`): uid 0, `sudo -n true` exit 0;
`apt-get update` exit 100 `Could not get lock /var/lib/apt/lists/lock.
It is held by process 1739 (apt-get)`; restore script exit 4 BLOCKED.
System replay `apt-get update` pid 1739 running since 10:32 UTC,
lists dir still empty at last check. **Next action**: when lock clears,
run `bash recovery/cp002/eda/scripts/restore_apt_layer.sh
--i-approve-apt --full`, then env_check full + smoke full must pass
before any PnR/LVS campaign (D-05 gate). Cached .debs exist in
/var/cache/apt/archives but extracting them would bypass apt — not done.

## CP002-05 — Routing checkpointing + hotspot evidence

### Identity / provenance (evidence/routing_evidence.json)
Run RUN_2026-12-19_20-23-14 step 44, input ODB
`40-openroad-repairantennas/1-openroad-diodeinsertion/chip_pads.odb`
sha256 c1823ccb..., guide `37-.../after_grt.guide` fbe2b3c9...,
config.yaml sha256 760346ba..., resolved.json 175d8f78...,
state_in.json 0bd33a4c..., DRT log 3f94f20d....
**Seed correction to M2**: seed IS recorded — LibreLane `drt.tcl`
hardcodes `-or_seed 42`. Threads: DRT_THREADS=4 (step _env.tcl),
DRT_OPT_ITERS=12, DRT_SAVE_DRC_REPORT_ITERS=1, DRT_SAVE_SNAPSHOTS=0.
Config: die 3300×3300, core [380,380]–[2920,2920], density 35,
MAX_FANOUT 20, GRT_LAYER_ADJUSTMENTS [0,0.5,0.5,0,0],
GRT_ALLOW_CONGESTION true, RT Metal2–Metal5, gf180mcuD rev 354ca965...,
stdcell gf180mcu_as_sc_mcu7t3v3. Netlist pre-overlay (historical).

### Verified trajectory + hotspot analysis (preserved reports iter1–4)
DRT-0199: iter0-recheck 10,355 → iter1 3,353 → iter2 2,806 →
iter3 403 → **iter4 259**. No iter5 report/log line exists.
Iter4 (259): Short 189 (73%), Metal Spacing 57 (22%), SpacingRange 11,
NS Metal 2. Layers: Metal2 192 (74%), Metal3 67 (26%), M4/M5 zero —
low-metal pin-access/local problem, not global capacity.
Zones (bbox centres, overlapping definitions in parser): south y<600:
98 (38%), keepout-edge band y575–590: 89 (34%), east x>2669: 97 (37%),
NE tile: 73 (28%), interior/other: 64 (25%).
Nets: 151 unique; **117/259 (45%) involve VDD/VSS** (VDD 87, VSS 30
mentions) — PDN strap/ring vs signal shorts, NE-concentrated; next
net1203/net1208 ×10, net1640/net1638 ×9. Obstruction-sourced: 13.
Evolution iter1→4: east 804→97, interior 2218→64, but keepout-edge
116→89 and VDD/VSS share 183/3353 (5%) → 117/259 (45%): **structural
tail (keepout-edge + PDN geometry), may plateau >0**; more iterations
alone not proven to reach zero. Levers (new baseline if applied, compare
like-for-like): soften south obstruction (allow M3 crossing), macro-row
shift/halo above y=580, NE strap jog/keepout, M4/M5 promotion for named
nets, east-strip density relief. None executed here.

### Checkpoint restoration: NOT supported (bounded tests)
`detailed_route` help (e1af4a192d): `-droute_end_iter`, `-or_seed`,
`-drc_report_iter_step`, `-single_step_dr`, snapshot debug
(`detailed_route_debug -snapshot_dir`, LibreLane DRT_SAVE_SNAPSHOTS) —
**no `-droute_start_iter`, no checkpoint/state input**. `write_db`/
`read_db` persist routed wires only.
- Tiny test (`routing/run_drt_checkpoint_test.sh`, 40-inv chain):
  phase1 end_iter0 → write_db; fresh phase2 read_db → end_iter2
  **restarts at "0th optimization iteration"**, 0 violations, done.
- Congested test (`routing/run_drt_congested_test.sh`, 160 permuted
  inverters, Metal2/3 only): single uninterrupted end_iter3 vs split
  (end_iter0 → write_db → fresh read_db → end_iter3) trajectories in
  `logs/drt_congested_test.log` — see final numbers appended below.
Conclusion: split-phase bounded procedure is the available mechanism;
it preserves wires/DB/guides/reports per phase but re-enters iteration
0 internally, so full-chip trajectory equivalence vs 259@iter4 is
**not proven** and must be measured at first phase boundary.

### Bounded phase procedure (scripts + doc)
`routing/run_drt_bounded_phase.sh INPUT_ODB END_ITER OUT_DIR [TIMEOUT]`:
separate bounded process per phase, persists phase_out.odb/.def,
per-iteration DRC reports, log, manifest.json (input/output/config
hashes, seed 42, threads 4, tool/PDK identity, DRT-0199 trajectory).
VM restart loses at most current phase. Chip phases (campaign approval
required, hours each — not launched here): iter0 from step-40 ODB,
then iter1/2/3/4... each from previous phase_out.odb, comparing
boundary counts to 10,355/3,353/2,806/403/259 like-for-like; divergence
= new baseline, report it, do not claim 259 continuation.
Also enable DRT_SAVE_SNAPSHOTS=1 in future LibreLane runs for
per-iteration ODB snapshots (drt_iter*.odb) as extra insurance.

## CP002-07 — Analog primitives + cap array

### Qualification plan (gates)
Primitives actually used: nfet_03v3, pfet_03v3 (w=10u base, l=0.5–4u,
m/par), cap_mim_2p0fF, ppolyf_u, ppolyf_u_1k, pnp_10p00x10p00, via/metal
stacks, well/substrate taps. Per primitive: golden schematic (named
ports) → Magic PCell layout with labels/ports/routing → Magic DRC 0
**and** KLayout deck DRC 0 → netgen LVS clean match (unique + no
property errors) → PEX (ext2spice without `lvs` stripping) + post-layout
sim delta. Negatives must reject; symmetry permutations (FET D/S, MIM
plate swap noshield) are not required to fail. No block is "layout done"
without all of DRC/LVS/PEX evidence. Sequence: primitives → connected
cap array → OTA → comparator/clk → bandgap/bias → 1ch → 3ch in 0.33 mm²
keepout → top LVS vs chip_pads. Full AFE layout still gated on ADC
electrical baseline approval.

### Attempt results
- Golden netlists: `primitives/golden/` (nfet/pfet/cap/res/res1k/pnp +
  connected cap-array macro with 6 named ports).
- Harness `primitives/run_primitive_qualification.sh`
  (`logs/primitive_qualification.log`): **Stage A PASS** — 7 positives
  clean-match; 10 negatives correctly rejected (wrong W/L, gate-drain
  swap, bulk-to-drain, cap wrong size, cap shorted, res wrong length,
  res substrate wrong, pnp emitter/base swap, cap-array Cf wrong).
  Finding: Cf 44.79→44.7 µm trim delta **clean-matches** (netgen
  property tolerance >0.2%) — cap ratio must be verified from extracted
  C values, never from LVS alone.
- **Stage B BLOCKED** exit 2: magic `couldn't load .../tclmagic.so:
  libGLU.so.1: cannot open shared object file`; klayout binary absent
  (python klayout.db 0.30.14 present; GF180 deck is Ruby, needs binary).
  Exact missing deps: apt `libglu1-mesa` (+ klayout ≥0.30 binary, ruby
  for deck). Ready-to-run: `primitives/magic/make_primitives.tcl`
  (PCell params from PDK defaults: fet doports=1, cap 31.6, res 4×114,
  pnp; DRC/GDS/extract/LVS+PEX netlists per primitive) and
  `primitives/magic/cap_array_connected.tcl` skeleton. First-run checks
  flagged in scripts: PCell port-label promotion to top extracted
  nodes; cap_mim has no ports (manual M4/M5 straps+labels after terminal
  geometry inspection); magic unit scale confirmation.

### Cap-array audit (existing adc/layout/cap_array.gds)
KLayout-python audit (`logs/cap_array_klayout_audit.log`): top cell
`cap_array` bbox 127.10×45.90 µm, 3 instances, **zero top-level shapes,
zero texts/labels** — confirms M4 root cause: unconnected PCells, no
routing/ports/common-centroid/dummies. Extracted spice top level has
zero-node instances; LVS/PEX against it proves nothing. DRC-clean
(5ax) ≠ connected ≠ LVS-clean.
Values (carea 1.99 fF/µm², cperi 0.2383 fF/µm): Cs/Cd 31.6 µm =
2.017 pF, Cf 44.7 µm = 4.019 pF, ratio **1.992** (−0.39%).
**Trim correction**: 5ax suggested Cs 31.6→31.7 µm — that moves ratio
the wrong way (→1.980). Correct: Cf 44.7→**44.79 µm** (ratio 2.000 at
Cs 31.6) or Cs →31.54 µm. Golden connected macro uses Cf 44.79.
Rework plan: unit-cap common-centroid array + dummy ring (update golden
first if unit array adopted), M4 bottom/M5 top straps to 6 labelled
ports + SUB guard tie, DRC Magic+KLayout 0, LVS clean, PEX plate-sub
+ coupling, extracted ratio 2.000±0.1% from C values. Area: current
bbox 0.0058 mm²/ch-class, well inside 0.33 mm² keepout. Implementation
blocked only by magic/klayout apt layer (above).

## Evidence index
- Scripts: recovery/env_init.sh, env_check.sh, smoke_test.sh (edited in
  place); cp002/eda/bin/iverilog, scripts/restore_apt_layer.sh,
  routing/{parse_routing_evidence.py, run_drt_checkpoint_test.sh,
  run_drt_congested_test.sh, run_drt_bounded_phase.sh},
  primitives/{run_primitive_qualification.sh, golden/*.spice,
  magic/*.tcl}
- Logs: cp002/eda/logs/{env_check_core, env_check_full,
  fresh_init_demo, smoke_core, smoke_full, tb_soc_fw_compile,
  tb_soc_fw_run, apt_restore_attempt, restore_apt_blocked,
  drt_checkpoint_test, drt_congested_test, primitive_qualification,
  cap_array_klayout_audit}.log
- Evidence: cp002/eda/evidence/{routing_evidence.json, tool_versions.txt}
- Defects touched: D-05 (gate hardened, apt BLOCKED lock), D-10 (closed,
  tb_soc_fw PASS), D-02 (259 baseline + bounded phases, convergence
  still unproven), D-04 (Stage A pass, layout BLOCKED libGLU/klayout).

## FINAL UPDATE (supersedes BLOCKED verdicts above where stated)
Apt lock cleared during this workstream: system replay restored
libglu1-mesa-dev/ruby/verilator/iverilog/yosys and klayout 0.28.16;
then `restore_apt_layer.sh --i-approve-apt --full` (root, lock free)
upgraded KLayout to **0.30.9** (`logs/restore_apt_full.log`).
- **env_check FULL PASS** (11/11 functional, `logs/restore_apt_full.log`
  tail). Important catch: first full PASS was a false positive —
  KLayout 0.28 deck crashes (DeepShapeStore heap lost, exit 1) yet
  writes a stub .lyrdb; env_check klayout-drc now requires exit 0 +
  no ERROR/Heap in log (`logs/env_check_full_klayout028.log` FAIL,
  then PASS on 0.30.9).
- **smoke FULL PASS** (`logs/smoke_full_final.log`). Firmware size
  changed during checkpoint by parallel work: 16,182 B at core smoke →
  **14,462 B (1,922 spare)** at final smoke; tb_soc_fw PASS both times.
- Congested DRT split test final (80 permuted inv, Metal2-4):
  single 61→56→35 (iter0/1/2), split 61 then fresh rerun
  **55→55→55**; both reach 0 at iter3 "guides tiles" when extended to
  end_iter 6. Split-phase preserves wires but **degrades trajectory**
  (loses optimization history); bounded phases are restart insurance,
  not equivalence. Prefer single long run + snapshots + preserved logs;
  if split, budget extra iterations and re-baseline at boundary.
- Primitives Stage B partial (`logs/primitive_qualification_final.log`,
  `logs/make_primitives.log`, `primitives/layout_test/`): all 5 PCells
  generate, **Magic DRC 0**, extracted device/params correct
  (nfet/pfet w=10u l=2u, cap c_width/c_length=31.6u, res r_width=4u
  r_length=114u, pnp). KLayout 0.30.9 deck: **6–7 density-only
  violations** per isolated primitive (M1.4–M5.4/MT.3/DCF/PL.8 =
  die-coverage density), no geometry/spacing violations; cap_array.gds
  likewise 6 density-only. **Top-level port promotion NOT achieved**
  (zero/floating extracted ports; flatten+label+port attempts documented
  in `primitives/layout_test/PORT_PROMOTION_NOTE.md`) — layout LVS/PEX
  therefore still **BLOCKED on port/strap construction**, no longer on
  tools. Next: upper-metal via-stack straps + correct label/port layer
  semantics per primitive, then netgen vs golden + PEX.
- D-05 apt layer: restored + gate proven; D-04: tools unblocked,
  port construction remains; D-02: 259 baseline, no true checkpoint,
  split-phase degradation measured; D-10 closed.
