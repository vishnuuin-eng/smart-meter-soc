# CP006 — Freeze confirmation prep + A0 routing experiment plan

Resume: CP005 freeze candidate `CP005-FREEZE-CANDIDATE-1` (parent ref
`f590057`; note: this workspace copy has no `.git`, so the commit itself
could not be re-verified locally — identity is anchored by the manifest
hashes below, which were verified byte-for-byte).
Scope honoured: **no RTL modified, no routing begun, no push.** Write scope
is `recovery/cp006_freeze_a0/` only. Scripts are dry-run/read-only.
This is preparation for owner confirmation, **not** signoff, not a freeze
declaration, and not a production/compliance/tapeout claim.

## 1. Verdicts

| Item | Verdict |
|---|---|
| Freeze-candidate hashes unchanged since CP005 | **PASS (measured CP006)** — 33/33 entries OK |
| CP005 checkpoint manifest unchanged | **PASS (measured CP006)** — 67/67 OK |
| Aggregate freeze hash | **MATCH** `7ed375ae…b166f` (recomputed) |
| RTL inventory complete vs manifest | **PASS** — 27/27 `rtl/*.v` manifested |
| Known defects that can invalidate freeze | **3 decision items** (§4A) — owner must disposition or scope out |
| Creep-Q (D-28) | Firmware-policy, **does not block freeze** (§4B) |
| Owner freeze confirmation | **BLOCKED — awaiting owner** (`OWNER_CONFIRMATION_FORM.md`, unsigned) |
| A0 routing experiment | **PLANNED, NOT LAUNCHED** (`A0_ROUTING_EXPERIMENT_PLAN.md`) |
| A0 preflight dry-run | **PASS** (launch still blocked on owner gate) |
| D-02/D-25 routing convergence | FAIL/NOT_STARTED (unchanged; 259@iter4 historical stale netlist, 231 UNVERIFIED — neither cited as baseline) |

## 2. Hash verification (measured CP006, 2026-12-20)

Method: `scripts/verify_freeze.py` (read-only) +
`sha256sum -c` on both manifests; logs in `logs/verify_freeze_cp006.log`.

- `recovery/cp005_digital/rtl_manifest_cp005.sha256`: **33/33 OK**
  (27 RTL + 5 PnR config/constraint files + `fw/soc_fw.bin`).
- `recovery/cp005_manifest.sha256`: **67/67 OK**.
- Aggregate freeze hash (SHA-256 over `"<sha256>  <path>\n"` lines for all
  entries except the fw image, manifest order), recomputed independently:
  `7ed375ae2e6b651b436ae0aad8c34db0b257fd69b939fad5a867ad1f800b166f`
  — identical to CP005. Manifest file itself:
  `rtl_manifest_cp005.json` sha256 `9b1d4003…e09e20`.
- Freeze rule (unchanged from CP005 §5): any byte change to a
  `rtl_in_pnr_config` or config/constraint entry invalidates the candidate
  and the CP005 mapped netlist (`3541cb1d…`, 37,030 cells, 1.037 mm²,
  STA setup tt/ss/ff +60.81/+57.09/+60.91 ns pre-PnR). Firmware-only
  changes (e.g. creep-Q patch) do **not** invalidate it; the fw image is
  hashed for visibility and labelled not-in-netlist
  (14,718 B, reserve 1,666 B, sha256 `03362eb7…`).

## 3. RTL inventory

27 files in `rtl/`, all manifested: **21 `rtl_in_pnr_config`** (the
`VERILOG_FILES` of `pnr/config.yaml`, design `chip_pads`, define
`GF180_SRAM_MACRO`) + **6 legacy/not-in-config** (hashed so silent edits
are visible; they do not enter the netlist).

In-config (21): `chip_pads, chip_top, adc_timing, adc_dither, soc_full,
soc_mem (imem_rom+dmem_ram), boot_loader, cpu_rv32imc, soc_top,
metrology_v4, meter_post_serial, cic_decimator, droop_comp, rtc, uart,
spi, lcd, relay, aes128, trng, ro_entropy (+ro_inv, ro_nand)`.
Not-in-config (6): `cpu_rv32i, cpu_rv32im, meter_post,
metrology_engine, metrology_engine_mux, metrology_v3`.
Full per-file size/module/group table: `logs/verify_freeze_cp006.log`.

Frozen constraints (hash-authoritative; values read CP006): die
3.3×3.3 mm `[0,0,3300,3300]`, core `[380,380]–[2920,2920]`, south AFE
keepout `[380,380]–[2030,580]` (0.33 mm², hard FP obstruction +
Metal2/3 routing obstructions), clock period 100 ns, density target
35%, repair slew/cap 0 (off), fanout 20, CTS NDR `root_only`, GRT layer
adjustments `[0,0.5,0.5,0,0]`, GRT congestion allowed,
`DRT_OPT_ITERS=12`, DRC report every iteration, 20 SRAM macros
(`gf180mcu_ocd_ip_sram__sram1024x8m8wm1`) at fixed locations,
PDK gf180mcuD rev `354ca965…`, stdcell `gf180mcu_as_sc_mcu7t3v3`.

## 4. Known defects affecting the freeze decision

Source: `recovery/DEFECT_REGISTER.md` (CP005 update) +
`RECOVERY_CHECKPOINT_005.md`. Classified by freeze impact, not severity.

### 4A. Must disposition before confirming (each can force new RTL ⇒ new candidate)

1. **Security root-of-trust scope (D-09/D-20/D-29).** Production security
   is FAIL today (CRC32-only boot/overlay, keys in external NOR). ROM
   root-of-trust (recommended) and/or eFuse wrapper (5 V, unqualified,
   0.081 mm²) both change RTL/macro set; Ed25519 verify (3–6 KB est.)
   does not fit the 1,666 B fw reserve. **Owner choice:** (i) decide
   ROM/eFuse first, then freeze a new candidate; or (ii) explicitly scope
   first silicon "integrity-only" and freeze this candidate as-is.
2. **ADC flicker disposition (D-30, D-01 residual, D-31).** Predicted
   SNDR incl. flicker 80.15 dB median, 0/32 @201 mV vs 85 dB spec
   (PDK-model estimate, not silicon-qualified); 20 mV FAIL retained;
   supply-noise unquantified. Analog-only mitigation (e.g. OTA resize,
   K×~12 power) does not touch digital RTL but may change AFE area/power
   inside the 0.33 mm² keepout. Chopping/auto-zero **would** change RTL
   (clocking/demod) and invalidate this candidate. **Owner choice:**
   re-spec / analog-only mitigation / model validation / RTL-changing
   mitigation (⇒ defer freeze).
3. **Analog integration completeness (D-27).** Sampling switches + level
   shifters NOT_STARTED (sims used ideal ron=20 Ω). If their design
   changes ADC timing/clocking interfaces, RTL changes. **Owner choice:**
   confirm interface freeze (phi1/phi2/comp clocks as-is) or defer.

### 4B. Does not block freeze (firmware / documentation / later gates)

- **D-28 creep-Q** (reproduced CP005): reactive energy accumulates under
  creep while active is gated; unbounded by the |P| threshold for
  near-pure reactive load. Firmware-policy only, **zero RTL impact**;
  symmetric-gate patch proposed + tested on a copy, not applied.
  Reactive is informational in the product baseline ⇒ no billing impact
  today; if reactive billing is ever claimed it becomes a correctness
  issue. Owner decision (apply patch + update test oracle, or document
  as feature) is independent of freeze. Recommendation stands: gate it.
- **D-14** creep threshold value unconfirmed (fw register; licensed text).
- **D-06/D-07/D-16** standards limits / sensor+bandgap R-EN budget
  (0.454% vs proposed unconfirmed 0.5%) — spec disposition, not RTL.
- **D-24** power-fail save trigger, **D-19** overlay slot margins — fw/board.
- **D-02/D-25** routing convergence — the *reason* to freeze; blocks
  digital signoff, not the freeze. **D-05** KLayout DRC blocked (Magic
  qualified) and **D-11** PSM abstract shapes — signoff-stage gates.
- Minor: `tb_soc_fw` header compile list stale (doc edit, parent to apply).
- Closed and verified in this candidate: D-22/D-23 HPF (tb PASS, synth
  post-fix), D-13/D-15/D-18/D-21, D-26 white-noise equivalence.

## 5. What owner confirmation means (and does not)

Confirming declares: no further RTL/config change to this candidate
(incl. security- or ADC-driven RTL) before the A0–A4 campaign; any later
RTL change creates a **new candidate** with a new aggregate hash and
re-baselined routing. It does **not** declare design signoff, ADC
qualification, standards compliance, or production readiness — D-30,
D-02, D-05(KLayout), D-11 and security-production FAIL remain open
regardless. Form: `OWNER_CONFIRMATION_FORM.md`.

## 6. A0 plan summary

Full plan: `A0_ROUTING_EXPERIMENT_PLAN.md`. In one line: after owner
confirmation + `qualify_env.sh` PASS, one bounded baseline probe —
frozen config byte-copy with the single recorded diff
`DRT_OPT_ITERS 12→2`, **240 min hard wall-clock cap** with stage caps,
early-stop on GRT congestion ≠0 / iter1 ≥ iter0 / cap / crash, full
`evidence.json` capture; A1–A4 only as directed by A0 violation
geography, one variable per run. Dry-run validation done CP006:
`scripts/a0_preflight_dryrun.py` PASS, launch BLOCKED on owner gate
(`logs/a0_preflight_dryrun.log`). No routing was started.

## 7. Files

`CP006_FREEZE_A0_PREP.md` (this), `OWNER_CONFIRMATION_FORM.md`,
`A0_ROUTING_EXPERIMENT_PLAN.md`, `evidence_template.json`,
`scripts/verify_freeze.py`, `scripts/a0_preflight_dryrun.py`,
`logs/verify_freeze_cp006.log`, `logs/a0_preflight_dryrun.log`,
`cp006_manifest.sha256`.
