# Hardware AES-128 accelerator (milestone 5ai, 2026-12-19)

Priced and built the hardware-AES option flagged in 5ah, since it
feeds the pending die-size + imem decision (5af/5ag) under every
option. Result: real but smaller than hoped on both axes -- area
0.098 mm2 (estimate was 0.02-0.05) and firmware saving only
1,402 B (GHASH/GCM/wrapper dominates the 4,064 B). It does not
save the 8 KB imem; it buys headroom inside 16 KB at 1/13th the
area of the extra SRAM macros.

## What was built (`rtl/aes128.v`, MMIO 0x4000_0600, irq mip[24])

- Byte-serial AES-128 encrypt + decrypt: one S-box + one inverse
  S-box (generated case tables, `tb/gen_aes_rtl.py`), on-the-fly
  key schedule forward for encrypt and *reverse* for decrypt
  (in-place rk_r -> rk_{r-1}), no 176 B round-key store.
- 576 cycles/block encrypt, 776 decrypt (fixed, data-independent
  timing). At 10 MHz a 256 B DLMS frame is ~0.15 ms of AES.
- KEY/DATA write-only (read 0), writes land directly in rk/st
  (no duplicate key/data register copies), zeroize bit clears
  key/data/state, start-while-busy ignored, done sticky + irq.
- Integrated: soc_full decode 0x4000_0600, cpu irq_ext widened
  8->9 bits (both cpu files, mip[24]), chip_top elaborates clean.
- Firmware: `fw/aes_regs.h` (polled block driver + zeroize);
  `fw/dlms_crypto.c` gains `-DDLMS_CRYPTO_HW_AES` build option --
  expand stores the key, encrypt/decrypt call the accelerator,
  GCM/wrap callers unchanged. Default remains software AES.
- Side channels: fixed cycle count; power/EM resistance NOT
  claimed (suite 0 does not require it).

## Verification

- `tb/aes_model.py`: serial algorithm incl. in-place reverse key
  schedule vs FIPS-197 (C.1, all-zero, Appendix B) enc+dec PASS.
- RTL simulated via yosys CXXRTL + `tb/aes_cxxrtl_main.cc`
  (iverilog unavailable on VM): same 3 vectors enc+dec PASS,
  zeroize, write-only key/data, start-while-busy, irq -- PASS.
  `tb/tb_aes128.v` carries the same checks for iverilog regression.
- Host regressions PASS: dlms_crypto_test (27 checks, software
  path unchanged), dlms_host_test, profile_flash_test.
- NOT yet done: gcc firmware boot exercising AES via MMIO on the
  core (tools wiped; clang proxy only), PnR with AES included,
  post-route STA. soc_fw.hex not regenerated (still 5af blocker).

## PPA (GF180MCU as_sc_mcu7t3v3 tt, yosys+abc)

- aes128 alone: **3,600 cells / 0.0983 mm2**, 443 flops
  (`synth/synth_aes.sh`, `synth/aes128_gf180.log`). First cut was
  4,438 / 0.1220 mm2; removing duplicate key/data registers and
  sharing col/temp regs cut 19.5%. Remaining cost is S-box +
  inverse-S-box ROM logic and the st/tmp/rk array muxes.
- chip_top logic with AES: **33,160 cells / 0.934 mm2**
  (5ac: 0.835 mm2; delta +0.099 mm2 = the accelerator).
  SRAM macros (1.865 mm2) and AFE unchanged; die decision open.
- Firmware text (clang rv32imc -Oz, reproduced 5ah exactly):
  software crypto 4,064 B -> HW-AES crypto **2,662 B**
  (saving 1,402 B; GHASH/GCM/wrapper/key-wrap is the rest).
  Firmware total estimate: 9,359 + 2,662 = ~12.0 KB before
  AARQ/AARE (~1-2 KB), so 16 KB imem fits comfortably, 8 KB
  still impossible. HW AES (0.098 mm2) vs +8 KB imem SRAM
  (+1.243 mm2): 12.6x cheaper in area for the headroom it buys,
  but it cannot substitute for the imem growth by itself.
- Power: toggles only while busy (~600 cycles per block, DLMS
  frame rates); idle leakage of 443 flops. No measured mW --
  needs PnR activity-based estimate, do not quote one yet.
- Next PPA lever if area matters: composite-field (Canright)
  S-box shared between enc/dec, and/or dropping decrypt
  (GCM needs encrypt only; key unwrap is the sole decrypt user
  and could stay software or be re-keyed by wrap-only flow).

## Decision impact (unchanged shape, sharper numbers)

2.9 mm / 8 KB imem still needs SPI XIP or ~4 KB firmware
slimming even with HW AES. 3.3 mm / 16 KB imem + HW AES fits
suite-0 security + association with ~2.5-3.5 KB headroom.
HW AES is worth keeping in either 16 KB variant; it is not a
reason to stay at 8 KB. Die + imem decision still needed from
Vishnuu. Next: that decision, AARQ/AARE + glo-GET, DRT
convergence, post-route STA/DRC/LVS, EM/IR+DFM. Synced locally
to repo/smart-meter-soc/ only -- NO push (awaiting morning
approval).
