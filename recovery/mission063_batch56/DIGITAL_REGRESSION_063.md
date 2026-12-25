# Mission063 Batch5 — Digital regression (measured 2026-12-25)

Runner: `run_digital063.py` (bounded: Icarus 60 s/TB cap, Verilator subset).
Machine results: `results063.json`; per-TB logs in `logs/`.
Tools: Icarus 12.0, Verilator 5.020, clang 23.1.8 (pinned FW toolchain).

## Verdict summary

| Suite | Result |
|---|---|
| Icarus, all 36 `tb/tb_*.v` | **27 explicit PASS, 9 print-only, 0 FAIL, 0 timeout** |
| Verilator lint `chip_top -Wall` (run_verilator.sh waivers) | **FAIL** — 1 warning, see below |
| Verilator sim subset (tb_aes128, tb_soc_fw, tb_overlay) | **3/3 PASS** |
| Firmware rebuild (pinned clang, outputs redirected) | **14,718 B, byte-identical to committed `fw/soc_fw.bin`** |

Longest Icarus runs: tb_soc_dlms 17.0 s, tb_adc_dither 6.1 s, tb_soc_fw 4.6 s,
tb_boot_loader 4.2 s — all well inside the 60 s cap. Full 35-TB Verilator
sweep was **not** run (bounded batch); only lint + 3 builds. Second runner
pass reused Verilator obj caches for tb_aes128/tb_overlay (build_s small in
JSON); first pass built them in 8.4 s / 13.4 s, tb_soc_fw 16.9 s.

## FAIL retained: Verilator lint WIDTHTRUNC

```
%Warning-WIDTHTRUNC: rtl/droop_comp.v:83:21: ASSIGNW expects 3 bits,
  RHS COND generates 4 bits  (chip_top.u_droop)
  wire [2:0] term = (term_idx < 5) ? term_idx[2:0] :
                    (term_idx < 10) ? (term_idx - 4'd5) : (term_idx - 4'd10);
```

Branches yield 0–4, so truncation is benign functionally (tb_droop_comp
PASSes bit-exact, 256 vectors) — but `tb/run_verilator.sh` deliberately keeps
WIDTHTRUNC fatal, so the Verilator regression script **fails at lint today**
before any simulation. Registered as `SM-P1-DIGITAL-LINT`. Fix is sizing the
conditional to 3 bits; not done in this batch (no RTL edits in Batch5/6),
and WIDTHTRUNC must not be waived to make it green.

## tb/run_verilator.sh audit — explicit verdicts

36 TBs classified by source: 27 contain both PASS and FAIL verdict strings
(explicit, self-checking); 9 are print-only: tb_metrology, tb_mux, tb_post,
tb_post_serial, tb_small, tb_v3, tb_v4, tb_robust, tb_cic_bits. The script's
print-only list matches this exactly (good), and those 9 print values for
eyeballing — they can never fail the regression. tb_cic_bits is driven by
`adc/run_cic_integration.py` plusargs, correctly skipped standalone.

Defects found in the script (registered `SM-P1-VERDICT-AUDIT`):
1. **HEX map omits tb_overlay.** It needs `-DSOC_TEST_HEX="tb/overlay_test.hex"`;
   without it `rtl/soc_mem.v` falls back to `tb/soc_test.hex`, so the overlay
   bench runs the wrong image under Verilator (here, with the define, it
   PASSes in both simulators). tb_soc_top/tb_soc_full/tb_soc_cic/tb_chip_top
   also take the default image — they PASS, but that dependence is implicit.
2. **ERROR grep false-fails.** Verdict = PASS present AND no FAIL/ERROR.
   Demonstrated in Icarus: tb_droop_comp reads `droop_*.hex` from cwd while
   soc_mem (all-RTL compile) reads `tb/soc_test.hex`; run from `tb/` and a
   `$readmemh` ERROR masks a real `PASS tb_droop_comp`. Scope the grep to
   verdict lines or fix relative paths.
3. **Lint failure aborts nothing but taints everything:** script continues
   after LINT FAIL and exits 1 at the end — correct behaviour, but with the
   current WIDTHTRUNC the whole Verilator regression reports FAILURES even
   if every sim passes. Fix the width, don't soften the gate.
4. Waivers (UNOPTFLAT/BLKSEQ/DECLFILENAME/PINCONNECTEMPTY/UNUSEDSIGNAL/
   WIDTHEXPAND) are each justified in the script header; no new waiver needed.

## Firmware size

Rebuilt with the exact `fw/build_soc_fw.sh` clang command (outputs to
`logs/`, tree not mutated): **14,718 B** of 16,384 B imem, reserve
**1,666 B = 10.17%**, 10% reserve gate **PASS with 27 B margin**,
SHA-256 `03362eb7…d17e`, byte-identical to committed `fw/soc_fw.bin`
(reproducible build confirmed). llvm-size: text 14,850 / data 0 / bss 1,796.
This is the base image only — integrated authz build (16,016 B, reserve
FAIL, Mission012) is unchanged and retained in `SM-P1-FW-MEM`.

## Closure controller (Batch6)

`closure_controller.py` + `closure_register063.json` (21 blockers: Mission047's
19 carried with honest `evidence_kind`/`reserved` fields, FW-MEM text updated
with 063 measured numbers, + DIGITAL-LINT and VERDICT-AUDIT added; **no status
upgraded**). Rules: RETIRED requires measured or owner_decision evidence
(estimate/screen/analytic can never retire); reserved owner gates are never
auto-dispatched; `--gate` exits 1 while any P0 is open.
Current: 8 FAIL / 9 CONDITIONAL / 2 BLOCKED / 2 RETIRED, **6 P0 open**
(ADC-20MV, FLICKER, CHOP-COLD, AFE-AREA, ROUTING, ADC-KICKBACK),
closure **not claimable**. Tests: `test_closure_controller.py` 10/10 pass.
