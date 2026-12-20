# CP005 stream C — Digital freeze / routing readiness

Resume CP004 (fw 14,718 B, reserve 1,666 B; logic 1.029 mm² /
36,848 cells; STA tt/ss/ff +60.81/+57.09/+60.91 ns pre-PnR;
campaign A0–A4 designed; 259@iter4 historical, 231 UNVERIFIED).
Write scope honoured: only `recovery/cp005_digital/` +
`recovery/cp005_product/`. No RTL/fw/pnr file modified, no git push,
no routing campaign launched (freeze confirmation is owner gate
CP004 §H.4, not confirmed in any document read).

## 0. Verdicts

| Item | Verdict |
|---|---|
| D-22/D-23 HPF fix present + verified | PASS (measured CP005) |
| CP004 synth/STA currency | SUPERSEDED — pre-HPF-fix netlist (see §1) |
| Current-RTL synth/STA smoke | PASS (measured CP005, §3) |
| Host regressions (12 suites) | PASS (measured CP005) |
| RTL regressions tb_hpf + tb_soc_fw | PASS (measured CP005) |
| D-28 creep-Q | REPRODUCED; firmware-policy, **zero RTL impact**; patch proposed+tested on copy, not applied (write scope) |
| RTL freeze | CANDIDATE defined, hash-immutable (§4); confirmation BLOCKED on owner |
| Routing campaign A0–A4 | NOT LAUNCHED (gate); runbook ready (§5) |
| D-02/D-25 routing convergence | FAIL/NOT_STARTED (unchanged; 259@iter4 historical only) |

## 1. Key finding: CP004 synth/STA predates the HPF fix

CP004 analog/PD stream hashed RTL at 11:49 UTC; the fw stream's
HPF fix to `rtl/metrology_v4.v` landed after. CP005 manifest diff
vs CP004 manifest: **exactly one DIFF among shared entries —
metrology_v4.v 6,147 → 7,518 B**; all 20 other config RTL files,
config.yaml, both SDC, pdn_cfg.tcl, make_config.py byte-identical
(`logs/rtl_manifest_cp005.log`). Therefore CP004's 36,848 cells /
1.029 mm² / STA numbers describe the pre-HPF netlist. CP005 reran
the identical bounded synth/STA script on current RTL (§3) —
this also closes the CP004 "standalone GF180 STA of HPF fix not
run" gap at chip_top level. No other RTL-affecting metrology
defect is open: D-22 (26-bit step wrap) and D-23 (+15-code DC
deadband) are addressed by the 28-bit saturating difference +
magnitude-ceil leak now in tree, re-verified §2.

## 2. Regressions (measured CP005)

- Host: `recovery/cp004_fw/run_host_regressions.sh` rerun —
  **12 suites ALL PASS, 320 ok-checks** (dlms_host 59, assoc 29,
  crypto 28, meter_cal 15, overlay_dlms 27, overlay 10, pf 21,
  sec 32, cp003_energy 15 incl. 36M windows, meter_state 28,
  cp004_state 37, cp004_metrology 19). Log:
  `logs/host_regressions_cp005.log`.
- RTL (iverilog 12.0): `tb_hpf_cp004` PASS (±DC1000 and +DC15
  decay to exactly 0; −FS→+FS = +131071, +FS→−FS = −131072, no
  wrap — D-22/D-23 direct evidence); `tb_soc_fw` PASS (boot,
  one accepted window, P_CAL/Q_COUNT, energy formula, Vrms
  230020 mV, Irms 10000 mA, 5000 cHz, WFI sleep). Note: tb_soc_fw
  header compile list is stale (missing lcd/relay/aes128/
  ro_entropy/trng) — first attempt failed elaboration, corrected
  list PASS; both attempts preserved in
  `logs/rtl_regressions_cp005.log`. Header fix is a doc edit
  outside write scope; parent to apply.

## 3. Bounded synth/STA smoke (measured CP005, no DRT)

Identical method to CP004 (`scripts/synth_sta_cp005.sh`, yosys
mapped synth chip_top, GF180_SRAM_MACRO, tt liberty, flatten;
OpenROAD pre-PnR STA, chip_top.sdc, ideal clocks, no parasitics):

| Metric | CP004 (pre-HPF) | CP005 (current) | Δ |
|---|---|---|---|
| Cells incl. 20 SRAM | 36,848 | **37,030** | +182 mapped |
| Logic area | 1.029 mm² | **1.037 mm²** (1,037,320 µm²) | +0.008 mm² (+0.8%) |
| Sequential share | 31.8% | 31.51% | — |
| Setup slack tt/ss/ff | +60.81/+57.09/+60.91 ns | **+60.81/+57.09/+60.91 ns** | 0 (worst paths are adc_comp_clk1n output / SRAM, not metrology) |
| Hold worst tt/ss/ff | −0.51/−1.08/−0.30 ns | −0.50/−1.08/−0.30 ns | pre-CTS SRAM→SRAM, not signoff |
| Mapped netlist sha256 | 67b40641… | 3541cb1d… | new netlist |

PPA impact of HPF fix: +0.8% logic area, no timing change at
10 MHz (100 ns period, ~61 ns slack). Power: not measured
(no activity data; unchanged classification). Accuracy impact:
DC offset spurious P 2.3e-4 W → 0 (CP004 model, inherited);
no gain/phase change beyond CP004 exact model (gain 1.000110,
phase +0.285° @50 Hz both channels, cancels in P).
Tools: LibreLane v3.0.17 / OpenROAD e1af4a192d in pnr-venv
functional; yosys, iverilog 12.0, verilator 5.020 present
(`logs/tool_versions_cp005.log`). Magic/KLayout DRC/LVS status
not rechecked this stream (D-05 apt layer, other stream).

## 4. D-28 creep-Q: firmware policy, not RTL

Mechanism (code-read + reproduced): RTL `meter_post_serial`
zeroes `p_cal` and raises `creep_active` when |p_scaled| <
creep_thresh; Q (`q_sum` from metrology_v4) is never gated in
RTL and reaches firmware raw. Firmware `dlms_on_window`
zeroes P after phase rotation (`if (creep) p_cal_sum = 0;`)
but accumulates `q_norm` into reactive import/export
unconditionally. Reproduced CP005 (`creep_q_test.c`,
`logs/creep_q_cp005.log`): 100 creep windows at P=Q=2.3 W/var
equiv → active 0, reactive q_acc_imp = 736,733,924,553,600
(≈0.0128 ckvarh, matches CP004 test figure).

Bound: creep threshold acts on |P| only, so Q accumulation
under creep is **unbounded by the threshold** — a near-pure
reactive load (PF→0, e.g. 230 V × 10 A capacitive ≈ 2.3 kvar
[illustrative]) accumulates reactive energy at full rate while
active energy is suppressed. Impact today: reactive is
informational only (product baseline), so no billing impact;
if reactive billing is ever claimed, this is a correctness/
fraud asymmetry. Threshold value itself remains unconfirmed
(D-14, licensed text) — not invented here.

Proposed resolution (fw-only, ~0 B, no RTL/netlist/freeze
impact): symmetric gating `if (creep) { p_cal_sum = 0;
q_norm = 0; }` after rotation. Tested on a copy
(`dlms_model_creepq_patched.c`, `creep_q_proposed.patch`):
creep Q = 0, non-creep control P/Q accumulate — PASS.
Not applied (write scope); parent/owner to apply + update the
cp004_metrology_test oracle that currently asserts accumulation.
Alternative (keep accumulating, document as informational
feature) is defensible only while reactive stays unbilled;
recommendation: gate it — symmetric semantics are what a
type-test reviewer will expect, and re-enabling later is a
one-line fw change, whereas shipped asymmetry in billed Q
would not be recallable. **Either way D-28 does not block RTL
freeze.**

## 5. Immutable freeze candidate definition

Candidate `CP005-FREEZE-CANDIDATE-1` (`rtl_manifest_cp005.json`
+ `.sha256`, generator `scripts/rtl_manifest_cp005.py`):
33 entries = all 27 `rtl/*.v` (21 in pnr/config.yaml
VERILOG_FILES flagged `rtl_in_pnr_config`; 6 legacy/not-in-config
flagged, hashed anyway so silent edits are visible) +
pnr/config.yaml, chip_pads.sdc, chip_top.sdc, pdn_cfg.tcl,
make_config.py + fw/soc_fw.bin (14,718 B, sha256 03362eb7…,
labelled not-in-netlist). Aggregate freeze hash (all entries
except fw image): **7ed375ae2e6b651b436ae0aad8c34db0b257fd69b939fad5a867ad1f800b166f**.
Config/constraints frozen as-is: die 3.3×3.3 mm, core
[380,380]–[2920,2920], south AFE keepout [380,380]–[2030,580]
0.33 mm², density target 35%, repair slew/cap off, fanout 20,
CTS NDR root_only, GRT layer adj [0,0.5,0.5,0,0], congestion
allowed, DRT_OPT_ITERS=12, DRC report every iter, clocks
100/76.29/30517.58 ns async groups, PDK gf180mcuD rev
354ca965…, SRAM macro gf180mcu_ocd_ip_sram__sram1024x8m8wm1
×20 fixed locations. Freeze rule: any byte change to a
`rtl_in_pnr_config` or config entry invalidates the candidate
and the §3 netlist (3541cb1d…); fw-only changes do not.
Confirmation = owner declaration that no further RTL change
(incl. security-driven RTL such as eFuse wrapper/ROM — see
product doc; those would be a new candidate, not a tweak).

## 6. Routing campaign runbook (ready, not launched)

Gate: owner freeze confirmation (§5) + env_check core PASS
immediately before launch (D-05: apt layer non-persistent;
routing needs core env only, DRC/LVS steps need Magic/KLayout).
Identical constraints every run: candidate hashes verified by
re-running manifest generator and matching aggregate hash;
same config/SDC/PDN except the single named variable; same
tool versions; snapshots on; per-run directory
`recovery/cp00X_routing/<run_id>/` (future stream writes there).

| Run | Single variable vs A0 |
|---|---|
| A0 | Baseline current config (first experiment, §7) |
| A1 | SRAM halo 20 µm + row shift north off keepout edge |
| A2 | Soften south keepout obstruction: allow Metal3 crossing, Metal2 blocked |
| A3 | East-strip density relief / placement density cap via region |
| A4 | Metal4/5 promotion for named tail nets |

Sequencing: A0 first; A1–A4 only as directed by A0 violation
geography (one variable per run, never stacked without
re-baseline). Snapshot ≠ router state: OpenROAD has no true
DRT checkpoint restore; split-phase degrades trajectory
(CP002 measured) — snapshots are restart insurance only,
re-baseline at phase boundaries, never claim continuation of
the historical 259@iter4 (stale netlist) and never cite 231
(UNVERIFIED).

Early-stop criteria (any one stops the run, evidence persisted):
GRT congestion ≠ 0 after allowed-congestion pass; DRT iter1
violations ≥ iter0 (no convergence trend — do not grind 12
iters on a plateau); iter2 reduction <10% vs iter1 with
violations still >500 [proposed threshold, owner-adjustable];
wall-clock bound per run exceeded (set at launch, suggested
4 h [estimate]); VM restart / tool crash (persist logs, do not
auto-resume as continuation). Success exit per run: DRT
violations reach 0 with connectivity clean, or bounded
iter0/iter1 evidence captured for the next variable decision.

Per-run evidence template (all fields mandatory, `evidence.json`):
run_id, date_utc, freeze aggregate hash + manifest file hash,
config diff vs A0 (unified diff), tool versions, env_check
result, GRT congestion, placement density achieved, repair
buffer count, post-CTS STA setup/hold tt, DRT violations per
iteration (total + by type/layer/region), DRC report files +
sha256, ODB snapshot + sha256, final netlist/DEF sha256 if
routed, wall time, stop reason (early-stop criterion or
completion), classification PASS/FAIL/BLOCKED per acceptance
item. Acceptance (ultimately, none met yet): 0 DRT violations,
0 unrouted, connectivity clean, multicorner post-route STA
setup/hold ≥0, Magic+KLayout DRC clean incl. density/fill,
netgen LVS clean, antenna clean, EM/IR within limits (D-11
PSM abstract shapes resolved or waived with evidence).

## 7. Bounded first experiment (definition only)

A0-baseline-probe: frozen candidate, unmodified config,
LibreLane flow through GRT + DRT iterations 0–1 only
(DRT_OPT_ITERS capped at 2 for the probe), DRC report each
iteration, snapshot after GRT and after iter1. Purpose:
first current-netlist violation count + geography (is the
keepout-edge/SRAM-row tail still ~34% as on stale netlist?),
convergence trend iter0→iter1, density actually achieved.
Estimated wall time: hours-class [estimate — historical runs
were multi-hour and restart-killed; do not promise]. Decision
output: which of A1–A4 (if any) is justified, or whether A0
continues to full 12 iters. Not launched: freeze unconfirmed.

## 8. Defect disposition proposed (parent to apply)

- D-22/D-23: CLOSED (fix in tree, tb PASS, chip_top synth/STA
  measured CP005). CP004 synth/STA figures superseded by §3.
- D-28: fw-policy; patch proposed+tested, apply + oracle update
  pending owner/parent; does not block freeze.
- D-25: freeze candidate re-hashed on current RTL; closes on
  owner freeze declaration. D-02 remains open until campaign
  evidence on current netlist.
- New minor: tb_soc_fw header compile list stale.

## 9. Files
This report; `rtl_manifest_cp005.{json,sha256}`;
`scripts/{rtl_manifest_cp005.py,synth_sta_cp005.sh}`;
`creep_q_test.c`, `dlms_model_creepq_patched.c`,
`creep_q_proposed.patch`; `logs/` (host/RTL regressions,
synth+STA ×3 corners, mapped netlist 3541cb1d…, creep-Q,
manifest, tool versions).
