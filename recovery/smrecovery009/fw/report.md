# SM-RECOVERY-009 — firmware/digital workstream

Date: 2026-12-23. Scope: HEX-padding fix, bias_valid interface proposal,
memory feasibility, security/calibration gaps + metrology error budget.
POR42, authz cap-2, Phase B, screen14/foundry: **not executed, still
reserved**. No git push. Originals preserved in `original/` (hashes in
`results/original_hashes.txt`).

## Verdicts

| # | item | verdict |
|---|---|---|
| 1 | HEX padding defect | **FIXED** in source + regenerated `tb/soc_fw.hex`; 11/11 unit tests, tb_soc_fw PASS |
| 2 | bias_valid interface | **PROPOSAL + bench PASS** (27/27, iverilog; verilator lint clean; 63 generic yosys cells). Not integrated; analog thresholds/dwell = POR42 |
| 3 | 16 KiB imem + authz 838 B | **FAIL** 10% reserve gate by 811 B (margin today +27 B) |
| 3 | 24 / 32 KiB imem on 3.3 mm die | **24K: 85.5% core — not credible; 32K: 103.9% core — impossible**. Needs die growth (+21% / +42% area at today's occupancy) or overlay relocation |
| 4 | Security/cal gaps | Plan below; CRC-only authenticity, no cal provisioning caller, legacy-public fallback, plaintext keys remain **FAIL** for production |
| 4 | Metrology R-EN vs R-SNDR | R-EN proposed budget 0.387% worst / 0.235% RSS vs 0.5% (conditional, 2 assumed rows); R-SNDR **FAIL retained** (flicker f1, 20 mV). Sensor component selection **OPEN** |

## 1. HEX-padding defect — reproduced, fixed, verified

Root cause (smrecovery008 §2, confirmed): `fw/build_soc_fw.sh` appended
whole NOP words `13 00 00 00` × ((16384−len)//4) without aligning first.
Firmware is 14,718 B (2 mod 4), so the image was 16,382 B, pad words
3680–4094 read `00130000`, final word `00000000` — a runaway PC hits
illegal instructions instead of NOP-sliding, and hex/boot-slot lengths
disagreed by 2 B. Second instance found by the reproduction:
`fw/pack_boot_image.py` padded the tail with `13 13` / `13 13 13`
(pad 2/3), so the boot image tail word was not a NOP either (length
correct, CRC covered the wrong bytes).

Failing-first: `reproduce_hex_defect.py` replaying the original
algorithms → real bin FAIL (416 non-NOP pad words), all non-aligned
synthetic lengths FAIL, pack tail FAIL (`results/reproduce_before_fix.log`,
exit 1). Note the first fix attempt (single repeating NOP byte stream)
was caught by the new unit tests: it byte-rotates pad words again.
Correct rule: align the partial final word with `13 00…`, then whole
NOP words.

Fix (routine, originals preserved in `original/`):
- **new `fw/imem_image.py`** — single source of truth:
  `pad_to_word`, `pad_to_imem` (exact length, oversized rejected),
  `hex_words` (LE), `write_hex`.
- **new `fw/make_imem_hex.py`** — CLI used by the build script.
- `fw/build_soc_fw.sh` — inline heredoc replaced by the CLI call.
- `fw/pack_boot_image.py` — tail padding via `pad_to_word`.
  **CRC consequence:** packed boot images for non-aligned firmware
  change CRC value (tail bytes `13 13`→`13 00`); length unchanged
  (14,720 B). Any pre-packed slot image in flash/test fixtures must be
  repacked — CRC mismatch otherwise looks like corruption.
- `tb/soc_fw.hex` regenerated from the **unchanged** `fw/soc_fw.bin`
  (sha256 `03362eb7…` before and after; new hex sha256 `3522bc01…`).

Verification (`results/test_imem_image.log`, `results/tb_soc_fw_after_hex_fix.log`):
- 11 unit tests PASS: all lengths mod 4 (0–64, 14716–14720,
  16380–16384), exact 16,384 B / 4,096 words, LE known vectors,
  oversized (16385+) rejected in both paths, pack header/CRC/tail.
- Identity: hex words 0–3679 byte-identical to preserved original
  (incl. tail word 3679 `00138282`); words 3680–4095 now `00000013`
  (416 NOP words). Hex code region now equals boot-slot image bytes.
- `tb_soc_fw` (iverilog, full soc_full) PASS on regenerated hex:
  Vrms 230020 mV, Irms 10000 mA, freq 5000 cHz, mailbox/energy checks ok.
- Not done: full FW rebuild (pinned clang) — bin unchanged by
  construction, but a rebuild identity check is still the clean proof
  that `build_soc_fw.sh` end-to-end reproduces this hex.

## 2. bias_valid interface proposal

`bias_valid_gate.v` (synthesizable, not integrated) + `tb_bias_valid_gate.v`.
Today no `bias_valid`/POR symbol exists in fw/rtl/tb and `main.c:383,498`
enables metering and relay unconditionally at boot.

Contract:
- Analog side supplies `bias_valid_async` (level, qualified window —
  thresholds/hysteresis are POR42/analog decisions) and
  `brownout_n_async`.
- CDC: 2-flop synchronisers; brownout **async-asserts** inhibit
  (clk may be stopped), releases synchronously. Bias loss is
  sync-detected (≤2 clk) because a comparator level can glitch;
  async bias-loss inhibit is flagged as an analog sign-off option in
  the RTL header, not silently chosen.
- `metering_enable` only after **continuous** dwell
  (`DWELL_CYCLES`, default 200 = 20 µs @10 MHz, the provisional POR42
  dwell — parameter, not a qualified value). Any dropout restarts
  dwell; no credit accumulation.
- `relay_inhibit = !metering_enable`: blocks new relay commands
  (gate `cmd_ok` in `rtl/relay.v`) and forces coils off mid-pulse.
  Safe state = latching relay **holds** state; the gate never
  auto-connects/disconnects.
- `first_window_discard` from enable until first `window_done`
  (mirrors FW first-window HPF drop; re-arms on any loss).
- `bias_fault_pend` sticky, clearable only while healthy (FW W1C).
- Proposed FW interface: STATUS bits + IRQ; FW must not set
  `M_CTRL_ENABLE`/`relay_command()` while inhibited. FW cost
  (poll/IRQ handler) is **unmeasured** and must be budgeted against
  the same reserve as authz before integration.

Bench (iverilog, DWELL=20 scaled): **27/27 PASS** — reset inhibit,
glitch rejection, qualification latency 22 clk (sync+dwell), async-phase
stimulus, bias-loss inhibit+fault, clear-refused-while-unhealthy,
full re-dwell, brownout async mid-cycle inhibit + coil forced off +
cmd rejected, async reset, dropout train. Verilator `--lint-only -Wall`
clean; yosys generic synth 63 cells (not GF180-mapped; area negligible
vs 1.03 mm² logic). Limits: no metastability MTBF, no analog
comparator model, no soc_full integration, POR42 not executed.

## 3. Memory feasibility 16/24/32 KiB

Macro (actual project data, `rtl/soc_mem.v`): OCD
`sram1024x8m8wm1`, 301.30×515.81 µm = **0.1554 mm²/KiB**, 4 byte-lanes
per 4 KiB bank. Logic ~1.03 mm², AFE nominal 0.396 mm²
(SM-RECOVERY-008 restated), die 3.3×3.3, core 2.6×2.6 (5an floorplan).
Occupancy below uses updated logic/AFE, hence 67.1% core at 16K vs
63% in `pnr/PAD_RESULTS.md` (older 0.835/0.33 inputs). Macro area
excludes halo/routing channels, so occupancy is optimistic.

| imem | macros | imem mm² | SRAM total (+4K dmem) | +logic+AFE | %core | %die |
|---|---|---|---|---|---|---|
| 16 KiB | 16 | 2.487 | 3.108 | 4.534 | 67.1% | 41.6% |
| 24 KiB | 24 | 3.730 | 4.352 | 5.778 | 85.5% | 53.1% |
| 32 KiB | 32 | 4.973 | 5.595 | 7.021 | 103.9% | 64.5% |

FW fit (10% reserve gate, image ≤90% imem; FW 14,718 B,
authz+audit 838 B host estimate, cap-2 reserved/not executed,
exclusions unquantified):

| imem | FW now reserve / gate margin | FW+authz reserve / gate margin |
|---|---|---|
| 16 KiB | 1,666 B (10.2%) / **+27 B** | 828 B (5.1%) / **−811 B FAIL** |
| 24 KiB | 9,858 B (40.1%) / +7,400 B | 9,020 B (36.7%) / +6,562 B |
| 32 KiB | 18,050 B (55.1%) / +14,773 B | 17,212 B (52.5%) / +13,935 B |

Verdict: SRAM is the die. 24K on the 3.3 mm die leaves 14.5% of core
for all routing channels/PDN/halo around 28 macros — not credible
given DRT has not converged at 67% occupancy. 32K exceeds the core
outright. Holding today's 67.1% occupancy, die side grows to
≈3.63 mm (+21% area) for 24K and ≈3.93 mm (+42%) for 32K — a
crore-volume cost decision for the owner, not a routine change.
Cheaper paths first: (a) relocate ≥811 B + exclusions + bias_valid FW
to SPI overlay (existing mechanism; state overlays have only 36–38 B
spare, so it needs a new/rebalanced slot), (b) shrink resident code,
(c) only then die growth. Any imem resize also moves dmem base
(0x4000→0x6000/0x8000), pc/bank decode, boot-loader length, linker
ASSERTs and every hex — a coordinated change, not a parameter tweak.
Power: macro power figures in PnR logs are default-activity
placeholders (CEN tied on); no credible per-KiB power scaling claimed.
Bank CEN gating is an open PPA item at any size.

## 4a. Security / calibration gaps — plan

Known FAILs (smrecovery008 §5–6, unchanged by this workstream) with
closure order. Sizes are to-be-measured; nothing here authorizes
cap-2/POR42/foundry.

| gap | risk | closure | gate |
|---|---|---|---|
| Boot/overlay/cal CRC-only, overlay runs privileged from writable NOR | flash write = code exec + cal ownership | signature verify (e.g. Ed25519) in boot path, verify overlay+cal records; measure resident vs overlay verify cost first | owner: key provisioning model |
| No production caller for `ms_provision_cal`, no cal pack tool | factory cal undefined → production BLOCKED | define pack tool + authenticated provisioning flow (overlay slot), on-target boot→load→save→reboot bench | factory process decision |
| Absent flash ⇒ legacy public client (`main.c:485-486`) | dead flash silently downgrades security | `PRODUCTION` build/strap gate, fail closed; bench absent/corrupt flash | product decision |
| Keys + DRBG seed plaintext in NOR; key-change SET unwired (`sec_provision` gc'd out) | physical extraction = full compromise; no rekey | key-change wiring + storage redesign (wrap with device secret / secure element trade) | owner + size budget |
| Authz+audit 838 B host est, exclusions unquantified, no source in tree | breaks reserve gate by ≥811 B | resident-cost truth test (link into `soc_fw.ld`, stub exclusions at measured sizes) — cap-2 reserved, not run here | **cap-2 reserved** |
| Tamper threshold not persisted; metering enabled before cal load | config loss; fragile ordering | persist tamper cfg in cal record; gate metering on cal-load + bias_valid (§2) | routine FW |
| Event log/tariff/prepaid relay policy TODO; relay never commanded in production | IS 16444 functions absent | implement behind relay_inhibit contract; size vs reserve | product scope |
| No stack canary; worst-path paint NOT_RUN (800 B analytic vs 1,012 B) | silent .bss corruption | paint decipher+overlay+IRQ nest; canary if budget allows | routine |
| Print-only metrology benches; no ADC→energy end-to-end bench | accuracy claims unregressed | asserting benches over rob4_* vectors; behavioural bitstream→DLMS vs Python reference | routine |

## 4b. Metrology error budget — sensor → energy

Sensor scaling is **defined as an assumption, not a selected
component**: `adc/OPTION_A_ENERGY_STUDY.md` maps FS=400 mVpk,
230 Vrms→201 mVpk (0.50 FS), Imax=6·Ib→320 mVpk (0.80 FS). For a
230 V 10(60) A meter (Ib=10 A): sensitivity 5.333 mVpk/Arms.

| point | Arms | I amplitude | %FS | P @PF1/0.5/0.1 |
|---|---|---|---|---|
| 0.004Ib starting | 0.04 | 0.213 mVpk | 0.05% | 9.2 / 4.6 / 0.92 W |
| 0.05Ib | 0.5 | 2.667 mVpk | 0.67% | 115 / 57.5 / 11.5 W |
| 0.1Ib | 1 | 5.333 mVpk | 1.33% | 230 / 115 / 23 W |
| 0.375Ib | 3.75 | 20 mVpk | 5% | 862 / 431 / 86 W |
| Ib | 10 | 53.3 mVpk | 13.3% | 2.3 / 1.15 / 0.23 kW |
| Imax | 60 | 320 mVpk | 80% | 13.8 / 6.9 / 1.38 kW |

Headroom: V at 1.15Un = 231 mVpk (58% FS); current sine clips at
75 Arms. Crest factor/harmonics at Imax eat the 20% current headroom
— unbudgeted. **Open:** CT vs shunt selection, ratio/phase/TC,
divider TC, neutral-channel scaling, fault-current saturation,
isolation — the two assumed budget rows below stay placeholders
until a sensor is chosen and characterised.

SNDR vs energy — keep separate:
- **R-SNDR ≥85 dB/500 Hz: FAIL retained.** At 201 mVpk it needs
  ≤7.99 µVrms in-band noise; flicker f1 gives ~78.5 dB. The 20 mVpk
  point is 3.75 Arms (0.375Ib, not a low-current point) and needs
  ≤0.795 µVrms — ceiling ~72.8 dB. Waveform-fidelity quantities
  (THD/harmonics) inherit this.
- **R-EN (proposed, not a spec):** energy is an averaged product;
  HPF removes offset/DC, noise averages as 1/√T. Behavioural chain
  (OPTION_A parts 1–2): ADC contribution ≤0.013% max over
  0.05Ib..Imax, starting current p95 0.028% over 10 s, creep ~700×
  below starting power.

R-EN budget (P, 0.05Ib..Imax, PF≥0.5, after 1-pt gain + phase cal):

| item | worst % | basis |
|---|---|---|
| ADC chain (offset MC, tones, kT/C) | 0.013 | measured behavioural |
| Bandgap TC −10..60 °C (shared ref, ×2 channels) | 0.203 | measured TC ±29 ppm/K — largest item |
| Sensor phase residual 0.02° after cal | 0.060 | **assumed**; uncalibrated 0.17° @PF0.5 busts budget alone (0.030%/0.01°, 0.174%/0.01° @PF0.1) |
| Sensor/divider gain drift | 0.100 | **assumed placeholder — sensor open** |
| Frequency 47.5–52.5 Hz | 0.006 | measured (P only; Q err ~1.8%/Hz uncorrected) |
| Harmonics (study profile) | 0.004 | measured behavioural |
| DC-in-AC | 0.001 | measured |
| **Worst sum / RSS** | **0.387 / 0.235** | vs proposed 0.5% — conditional pass |

Phase calibration is mandatory (typical CT phase ≫0.05°); Q needs the
firmware frequency correction before any reactive-energy claim off
50 Hz. Class-1 limit table (IS 16444/IEC 62053-21) confirmation and
end-to-end ADC→DLMS bench remain open; no compliance claim.

## Files changed / created

Source (routine fix): `fw/imem_image.py` (new), `fw/make_imem_hex.py`
(new), `fw/build_soc_fw.sh`, `fw/pack_boot_image.py`, `tb/soc_fw.hex`
(regenerated). `fw/soc_fw.bin` unchanged.
Recovery dir: `report.md`, `reproduce_hex_defect.py`,
`test_imem_image.py`, `bias_valid_gate.v`, `tb_bias_valid_gate.v`,
`analysis_tables.py`, `original/{build_soc_fw.sh,pack_boot_image.py,soc_fw.hex}`,
`results/` (hashes, before-fix log, unit tests, make_imem_hex,
tb_soc_fw, tb_bias_valid_gate, verilator lint, yosys, analysis tables).
No git push. Reserved gates untouched.
