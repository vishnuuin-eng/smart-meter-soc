# TRNG: ring-oscillator entropy source + DRBG reseed (milestone 5al, 2026-12-19)

Closes the 5ak "DRBG is not a TRNG" limit as far as RTL can: the
StoC challenge DRBG is now reseeded at boot from a true entropy
source, with continuous health tests that catch a dead, stuck,
grossly biased or correlated source and fall back to the
provisioned seed instead of claiming entropy that is not there.

## What was built

- `rtl/ro_entropy.v` — three free-running ring oscillators
  (13/17/19 inverting stages incl. enable NAND, different lengths
  so injection locking must capture all three), XORed to one raw
  bit. Stages are `(* keep *)` modules: measured that bare-assign
  chains collapse in yosys (inverter pairs cancel, 49 stages ->
  8 cells) even with `(* keep *)` on the wires; kept modules
  synthesise to the full 46 inv + 3 nand + xor3.
- `rtl/trng.v` — digital core, MMIO 0x4000_0700, irq mip[25]
  (cpu irq_ext widened 9->10 in both CPU files). Synchroniser +
  decimation (sample every 16 sysclks, 625 ksample/s at 10 MHz),
  health tests, von Neumann debias, 4-word FIFO (DATA read pops),
  RAW_TOTAL + HEALTH (last-window ones/transitions) characterisation
  registers. Health tests (SP 800-90B shaped sanity limits, not a
  90B validation):
  - repetition count: 32 identical consecutive raw bits = fail;
  - adaptive proportion: ones per 512-sample window in [112, 400];
  - transition count: transitions per window in [112, 400] —
    catches the alternating/correlated stream that von Neumann
    would silently turn into constant/low-entropy output and
    that RCT/APT cannot see;
  - startup: first 1024 raw samples discarded, data only after
    two clean windows.
  On failure: sticky fail, FIFO/shift zeroized, sampling and ROs
  stop, irq if enabled; clear_fail honoured only while disabled.
- `fw/trng_regs.h` — `trng_collect()`: bounded polled collection;
  health failure/timeout disables + clears and returns false.
- `fw/sec_store.c` `sec_rng_reseed(entropy[16])` — new DRBG key =
  AES-128 under current key of the entropy block, expanded in
  place, block counter restarts under the new key (no (key,nonce)
  reuse). Mixing under the provisioned seed means the reseed is
  safe at any entropy >= 0 and strictly better with real entropy;
  TRNG output is never used as key material directly.
- `fw/main.c` — after successful sec_init, collect 16 B and reseed;
  failure leaves the provisioned-seed DRBG running (metering never
  blocks on entropy), outcome in mailbox MB_TRNG_STAT (31):
  1 = reseeded, 2 = health/timeout fallback.
- `pnr/config.yaml` — added trng.v + ro_entropy.v, and aes128.v
  which had been missing from VERILOG_FILES since 5ai.

## Verification

- CXXRTL (`tb/trng_cxxrtl_main.cc`, iverilog wiped): PASS.
  Good PRNG stream: data_ready after 1,146 raw samples (startup
  1,024 + first word), last window ones=261 trans=245, 4 words
  collected, all distinct/non-constant, irq asserted.
  Stuck-at-1: RCT fail after exactly 32 samples, no data, irq,
  clear_fail ignored while enabled, recovery after
  disable+clear+good stream. Biased p=0.9: APT fail at first
  window (ones=460), no startup_done. Alternating: transition
  fail at first window (trans=511), no startup, no data.
  Disable zeroizes FIFO and stops ROs.
- `tb/tb_trng.v` written for the iverilog regression (same checks,
  DIV_LOG2=1); not run this step (iverilog absent).
- Host: sec_store_test 32 checks PASS (2 new reseed checks:
  reseed changes stream, second reseed changes it again);
  dlms_assoc / dlms_host / dlms_crypto / profile_flash PASS.
- yosys elaboration of soc_full and chip_top with the new block:
  0 problems (pre-existing soc_top latch + lcd memory warnings).
- Firmware whole-image clang rv32imc -Oz -flto HW-AES: text
  16,011 B (+14 B over 5ak), bss 1,944 B unchanged — fits 16 KB
  imem with 373 B spare.

## PPA (GF180 as_sc_mcu7t3v3 tt, synth/synth_trng.sh)

- trng digital: 1,070 cells / 0.0312 mm2 (285 flops: FIFO 128 +
  shift 32 + counters; FIFO kept over a single-word register so
  association-time reseeds do not need a dedicated polling loop).
- ro_entropy: 50 cells / 0.0005 mm2.
- chip_top logic ~0.966 mm2 by summation (5ai 0.934 + 0.032;
  whole-chip re-synthesis pending the die decision).
- Power: ROs run only during collection (~2.5 ms per 16 B reseed
  at 10 MHz incl. startup test). While running, order 0.1-0.3 mW
  per RO (C_stage*VDD^2/(2*t_stage) estimate, needs PnR
  parasitics) => ~1 uJ per reseed, zero when disabled. Digital
  core toggles only while enabled.

## Honest limits / next

- No entropy claim yet: min-entropy per decimated sample is a
  silicon measurement (SP 800-90B characterisation via the HEALTH
  register), not a simulation result. Health thresholds are
  sanity limits chosen for negligible false-alarm at p=0.5.
- PnR: RO stages need dont_touch + compact placement constraints
  in LibreLane (spread ROs oscillate slower and more
  supply-coupled); queued with pad-ring PnR after the die-size
  decision (5ag).
- Keys still in external NOR (OTP/secure-element decision open,
  5ak). Reseed is boot-only; per-association reseed is a one-line
  call-site addition if a tender asks.
- Next: die + imem decision (2.9/3.1/3.3 mm), pad-ring PnR,
  DRT convergence, post-route STA/DRC/LVS, EM/IR+DFM.
