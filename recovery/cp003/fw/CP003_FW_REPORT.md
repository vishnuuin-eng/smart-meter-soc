# CP003 stream B — firmware/metrology (CP003-03,04,05,06)

Date 2026-12-20. From CP002 (fw 14,462 B, reserve 1,922 B).
**Result: PASS with flagged residual risks — accumulator overflow
and CIC negative-full-scale sign flip fixed and regression-proven;
calibration/energy persistence implemented via two new overlay
slots; resident image 14,736 B (reserve 1,648 B ≥ 1,639 B,
+274 B of the +283 B allowance).** No spec/regulatory threshold
invented; standards limits remain BLOCKED (paywalled, CP002).
No git push (parent consolidates).

Evidence in this directory; pre-fix sources preserved as
`dlms_model.c.prefix`, `dlms_model.h.prefix`,
`cic_decimator.v.prefix`.

## Size ledger (pinned clang 23.1.8, fw/build_soc_fw.sh)

| Step | Image | Δ vs baseline |
|---|---|---|
| CP002 baseline (rebuilt byte-identical, sha256 c794f45b…) | 14,462 B | — |
| CP003-03 first cut (remainder+clamp+saturate+q-remainder) | 14,856 B | +394 (ASSERT tripped) |
| + noinline outlining (energy/div/isqrt) | 14,708 B | +246 |
| + combined energy_add/register-saturate | 14,668 B | +206 |
| + phase_correct/clamp inline (measured variants) | 14,570 B | +108 |
| CP003-05 Q gain scaling | 14,652 B | +190 |
| + state_dirty flag | 14,664 B | +202 |
| + main boot-load/save-cadence hooks | 14,798 B | +336 (over) |
| + Q remainder via 32-bit HW div, cadence check slim | 14,742 B | +280 |
| STATE split load/save slots, ctx creep set once | 14,742 B | +280 |
| snapshot global removed (payload masked copy) | 14,728 B | +266 |
| service_dlms outlined (stack) + blk_hook packed-nibble map | **14,736 B** | **+274** |

Final: reserve **1,648 B (10.1%)**, linker ASSERT ≤14,745 B
passes (`evidence_final_build.log`). .bss 2,180 → 2,212 B
(+32: creep thresh, save seq, overlay ctx fields; snapshot
global was added then removed). Overlay payloads: STATE_LOAD
628 B @0x0C8800, STATE_SAVE 978 B @0x0C9000 (combined was
1,238 B > 1 KB window, hence split — CP002 phase pattern).
Factory provisioning now writes **11** overlay images.
Flash map: meter-state data sectors 0x0CA000–0x0CC000,
0x0C9800 reserved event-log overlay, event/billing >0x0CC000.

## CP003-03 — energy accumulator overflow: FIXED

Pre-fix exact evidence (`evidence_energy_prefix.log`, failing
first, gcc `-fsanitize=signed-integer-overflow,undefined
-fno-sanitize-recover=all`, sum 23,040,000,000,000/2 s = 1840 W):

```
fw/dlms_model.c:33:10: runtime error: signed integer overflow:
7365870000000000 + 9222069240000000000 cannot be represented
```
i.e. delta/window 7,365,870,000,000,000 acc units, accumulator
held 1,252 windows and overflowed on **window 1253** (~1.28 kWh),
because `energy_add` never shed whole units.

Fix (`fw/dlms_model.c/.h`): fractional accumulator retains only
the remainder (`0 ≤ acc < 2^56` invariant, documented in header);
whole centi-kWh increments transfer to the register every
window; legacy/restored acc with whole units in it is normalised.
No fractional loss (exact integer remainder). Registers saturate
at INT64_MAX, never signed-wrap. DLMS/profile uint32 presentation
still wraps at 2^32 centi-kWh = 42.95 GWh (2,663 yr @1840 W,
49 yr @100 kW — unchanged, documented).
Hardening found by the sanitizer regression, all fixed:
fault/adversarial sums clamped to ±2^48 (physical bound
12800·131072²=2.20e14) before negation/rotation/scaling, so no
intermediate overflows; `-INT64_MIN` Q magnitude via unsigned;
Q normalisation keeps the division remainder (old form truncated
≤12,799 code²/window and zeroed small Q); `<<12` on negative in
phase rotation (UB) → `*4096`; corrupt phase coefficient clamped.
Q count clamped to physical ≤12800.

Regression `fw/cp003_energy_test.c` (host, __int128 reference):
2000×1840 W exact whole+remainder; 36M windows (~2.3 yr) mixed
import/export P/Q sign transitions exact vs reference; tiny-sum
fractional carry; restored near-unit remainder crosses exactly;
legacy acc normalised; fault sums (INT64_MIN/MAX, q_count
0/0xFFFFFFFF) invariant holds under sanitizer; register
saturation; creep zeroing. **ALL PASS** (in
`evidence_host_regressions.log`). Clang sanitizer runtime is
absent on this VM (`libclang_rt.ubsan_standalone.a` missing,
`evidence_energy_postfix.log`) — gcc sanitizer is the oracle;
pinned clang builds the target image.
`fw/meter_cal_test.c` oracle updated for remainder-only acc
(whole register + remainder); all 15 checks still pass.

## CP003-04 — CIC saturation: FIXED

Pre-fix (`evidence_cic_prefix.log`, actual Verilog tb
`tb_cic_cp003.v`): sustained −1 settled at **+131071** (sign
flip), sustained +1 correctly +131071. Cause: both ±131072
truncate to `18'h20000`; the clamp mapped both to +131071.

Fix (`rtl/cic_decimator.v`, minimal): sign-aware clamp using
`comb_out[22]` (+2^21: bit22=0 → clamp +131071; −2^21: bit22=1
→ pass −131072). One extra comb-adder bit vs the PPA-rejected
wide forms (+763/+874 cells in the original comment).
Post-fix: directed tb PASS (sustained ±FS, recovery both ways,
alternating, near-FS ±129024, reset, en strobe);
`cic_ref_check.py` sample-exact vs Python integer model on
directed + random (p=0.01…0.99, 262k bits) streams incl.
modular Hogenauer wrap (`evidence_cic_postfix.log`);
`tb/tb_cic_bits.v` is the harness; `tb_soc_cic` PASS.
Synth (generic yosys, `evidence_cic_synth.log`): 884 → 923
cells per CIC (**+39**, ×3 channels +117). GF180-mapped
timing/STA not run here (PnR stream owns it; output is
registered, comb path grows by one bit — re-measure in PnR,
do not assume).

## CP003-05 — calibration, persistence, scaling, HPF, creep

Implemented (minimal, in budget):
- **Gain**: `gain_q14` in dlms_objects, validated setter
  (8192–24576 = 0.5–1.5× engineering fence, reject leaves old),
  programmed to RTL `M_GAIN_Q14` at boot from the cal record.
  **Q now gain-scaled in firmware** to match RTL P scaling
  (pre-CP003 Q was unscaled — reactive inconsistent at gain≠1);
  verified ratio 1.000000 at gain 1.25, exact P==Q at gain 1.0.
- **Phase cal**: persisted; load validates ±35000 urad (reject,
  not clamp, at record level).
- **Meter-state record** (`fw/meter_state.c/.h`, overlay-only):
  96 B append-only records, 42/sector × 2 sectors @0x0CA000,
  commit-byte-last + CRC-16, torn/corrupt newest falls back to
  previous valid, seq never reused, sector rollover erases the
  older sector. Contents: gain, phase, creep threshold, 4 energy
  registers + 4 remainders (exact restore). Validation on load
  AND save (gain/phase/creep ≤2^48/registers ≥0/remainders
  <2^56); anything else rejected.
- **Missing/corrupt defined behaviour**: defaults gain 1.0,
  phase 3100 urad, creep disabled (0), energy zero,
  `cal_valid=false` — never silently calibrated. Same if the
  STATE_LOAD overlay image is absent.
- **Power-fail energy persistence**: save at most every 60
  windows (120 s) and only when a whole-unit increment landed
  (`state_dirty`); payload copies the persisted block with
  interrupts masked (no torn snapshot, no snapshot global).
  Loss bound 120 s of energy + torn-record fallback
  (0.061 kWh @1840 W, 0.613 kWh @18.4 kW). Wear: erase at most
  every 84 min at max cadence → 16 yr @100k-cycle NOR, 1.6 yr
  @10k-cycle (part endurance unverified — product decision).
  **Hardware power-fail save trigger (holdup) is the real fix
  for both wear and loss; not present — flagged.**
- Host test `fw/meter_state_test.c` (simulated NOR, sanitizer):
  27 checks — missing/corrupt/torn/rollover/validation/Q-gain —
  **ALL PASS**. Failing-first log preserved
  (`evidence_state_prefix.log`).

Qualified only (`cp003_qualify.py`, exact integer models,
`evidence_qualify.log`; HPF RTL is outside stream-B ownership):
- **HPF fixed-point**: DC deadband asymmetry — positive DC
  leaves up to +15 output codes residual (y∈[0,4095] fixed
  point), negative DC decays to exactly 0. Bounded negligible
  for energy (1.3e-8 FS power offset×offset) but now documented.
  50 Hz gain 1.000110, phase +0.285° (both channels, cancels in
  P). Settling consistent with first-window discard.
  **Defect candidate flagged, not fixed**: 26-bit difference
  wraps for sample-to-sample step |dx| ≥ 131072 codes (fault
  transient/mux glitch; mains sine margin 20×). Fix = 27-bit
  state/difference + PPA re-measure, owner decision.
- **Creep/no-load**: threshold 0 default = suppression disabled,
  defined. Engineering example ~5 W = 6.26e10 sum labelled as
  such; **no regulatory threshold asserted** (limits BLOCKED).
  HPF-residual spurious P ≤2.3e-4 W equivalent; real no-load is
  ADC offset/noise dominated, analog characterisation item.
- **Long metrology**: exact-fraction 30-yr register/headroom,
  presentation wrap times, wear/loss bounds (above).

## CP003-06 — budget, regressions, stack, overlay security

- Budget: +274 B of +283 B, reserve 1,648 B, ASSERT intact.
  Nothing security/correctness removed; meter-state code moved
  to overlay (2 slots), `service_dlms` outlined for stack,
  `blk_hook` switch → packed-nibble mapping (verified op→kind/
  slot for all 7 ops; **not** const tables — imem ROM is not
  data-readable on this SoC, caught in disassembly).
- Regressions: all **8 pre-existing host suites PASS** with
  identical ok-check counts to CP002 (58/29/28/15/27/10/21/32)
  + 2 new suites (15/27), sanitizers on meter_cal + new suites
  (`evidence_host_regressions.log`, script
  `run_host_regressions.sh`). RTL: tb_cic_cp003, tb_soc_cic,
  **tb_soc_fw PASS** on the new hex (`evidence_rtl_regressions.log`;
  no flash in sim, so state load/save paths are host-tested only
  — on-target flash integration remains unexercised).
- **Stack** (`evidence_stack.log`): space below overlay window
  732 B. Frames: main 352 (was 432), overlay_run 48,
  STATE_SAVE entry 192 + parse 32, STATE_LOAD 224,
  trap 64 + ISR 96. Save chain 624 B without IRQ nesting
  (margin 108 B), **784 B with IRQ nesting — over by 52 B**
  into bss top. Load (boot, IRQ off) 624 B fits. This
  worst-case IRQ-during-overlay overflow is **pre-existing
  class** (BLK_LAST4 chain was over by ~84 B at CP002 sizes);
  CP003 mitigated (main frame −80, single 96 B scratch, no
  snapshot global) but does not close it. High-water remains
  unmeasured on target. Closing it needs a RAM/call-depth
  decision (profile ring size, ISR stack, masking policy with
  UART-FIFO consequences) — owner/PnR-stream decision, flagged
  as the top residual firmware risk.
- **Authenticated overlay plan update**: surface is now 11
  images + meter-state records. CRC16/CRC32 remain
  corruption-only; a tampered state record with recomputed CRC
  (e.g. gain/energy manipulation) would be accepted, and overlay
  code is privileged. CP002 design (Ed25519 header v2, slot/model
  binding, anti-rollback in sec_store, boot+overlay under one
  signing policy) stands; extend it to (a) STATE_LOAD/SAVE slots
  in the signed set, (b) meter-state record authentication or
  cal-in-OTP/secure-store decision, (c) verify-code size must
  come from reserve/relocation without breaking the 10% floor —
  current margin above floor is only 9 B of image, so
  authentication **requires** a further relocation or imem
  decision. No production provisioning should be trusted yet.

## Files changed

Resident: `fw/dlms_model.c/.h`, `fw/main.c`, `fw/overlay.h`,
`fw/overlay_dlms.h`, `fw/build_overlay.sh`, flash-map comments
in `fw/profile_flash.h`, `fw/sec_store.h`; `rtl/cic_decimator.v`.
New: `fw/meter_state.c/.h`, `fw/overlay_state_load.c`,
`fw/overlay_state_save.c`, `fw/cp003_energy_test.c`,
`fw/meter_state_test.c`; test oracle `fw/meter_cal_test.c`.
Regenerated: `fw/soc_fw.elf/.bin`, `tb/soc_fw.hex`, all
`fw/overlay_*.img` (existing payloads byte-identical CRCs).
Not touched: ADC, PnR, spec, sec_store/crypto logic, HPF RTL.

## Residual risks / next decisions

1. Stack worst-case overflow (above) — decision required.
2. Authenticated overlay + state-record authentication;
   provisioning for 11 images + factory cal record writing
   procedure (ms_save is the write path; factory tooling TBD).
3. Power-fail holdup save trigger vs 120 s cadence wear/loss;
   NOR endurance part selection.
4. HPF step-wrap defect candidate (27-bit fix, PPA).
5. Creep threshold + all numeric standard limits: BLOCKED on
   licensed texts/product definition. cal_valid has no DLMS
   object/mailbox exposure yet (mailbox full) — product decision.
6. On-target flash integration test (state load/save, overlay
   slots) — no flash model in tb_soc_fw.
